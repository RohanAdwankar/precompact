//! Proxy between Claude Code and the Anthropic API that compacts in the background.
//! Claude Code resends the full history on every call, so once a summary of an old prefix
//! is ready the proxy swaps that prefix for the summary on each later request.
use axum::{body::Body, extract::DefaultBodyLimit, extract::State, http::{HeaderMap, Method, Uri}, response::Response, Router};
use bytes::Bytes;
use futures_util::StreamExt;
use serde_json::{json, Value};
use std::{collections::{hash_map::DefaultHasher, HashMap}, hash::{Hash, Hasher}, sync::{Arc, Mutex}, time::Instant};

const SUMMARY_PROMPT: &str = "Write the notes you would need to carry on this work exactly where it stands, as a handover to yourself. Include: the request in the user's words; what is done and what is left; the current state with exact values (positions, numbers, names, paths, inventories); what you learned about how things work (rules, limits, errors and what fixed them); what you tried that did not work; and the very next step. Be specific and keep exact numbers. Reply with the notes only.";

struct Session {
    orig_k: usize,
    prefix_hash: u64,
    sizes: Vec<(u64, usize)>, // per message (hash, serialized length) of the summarized prefix, to say where a mismatch is
    summary: Option<String>,
    pending: bool,
    tokens: f64,
    at: Instant,
    rate: f64,
    rate_now: f64,
    gap: f64,
    ratio: f64,
    summary_secs: f64,
    summary_last: f64,
}

struct App {
    http: reqwest::Client,
    upstream: String,
    limit: f64,
    keep: f64,
    metrics: bool,
    sessions: Mutex<HashMap<u64, Session>>,
}

fn env_f64(k: &str, d: f64) -> f64 {
    std::env::var(k).ok().and_then(|v| v.parse().ok()).unwrap_or(d)
}

fn hash<T: Hash + ?Sized>(v: &T) -> u64 {
    let mut h = DefaultHasher::new();
    v.hash(&mut h);
    h.finish()
}

/// Claude Code moves cache_control markers between requests, so they are ignored when comparing history.
fn strip_cache(v: &mut Value) {
    match v {
        Value::Object(o) => {
            o.remove("cache_control");
            o.values_mut().for_each(strip_cache);
        }
        Value::Array(a) => a.iter_mut().for_each(strip_cache),
        _ => {}
    }
}

fn hash_json(v: &[Value]) -> u64 {
    let mut v = Value::Array(v.to_vec());
    strip_cache(&mut v);
    hash(&serde_json::to_vec(&v).unwrap())
}

fn tokens(v: &Value) -> f64 {
    serde_json::to_vec(v).unwrap().len() as f64 / 4.0
}

fn summary_message(s: &str) -> Value {
    json!({"role": "user", "content": format!("Summary of the earlier conversation:\n\n{s}")})
}

/// A cut is valid where a user message is followed by an assistant message or by the system messages
/// that must directly precede one: tool_use stays with its tool_result, and the summary (a user message)
/// then precedes the tail, so roles still alternate.
fn cut_point(msgs: &[Value], keep_tokens: f64) -> Option<usize> {
    let (mut tail, mut best, mut latest) = (0.0, None, None);
    for (i, m) in msgs.iter().enumerate().rev() {
        tail += tokens(m);
        if i >= 2 && matches!(m["role"].as_str(), Some("assistant" | "system")) && msgs[i - 1]["role"] == "user" {
            latest = latest.or(Some(i));
            if tail <= keep_tokens {
                best = Some(i);
            }
        }
        if tail > keep_tokens && latest.is_some() {
            break;
        }
    }
    best.or(latest).filter(|&c| c < msgs.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn session(n: usize) -> Vec<Value> {
        let mut m = vec![json!({"role": "user", "content": "task"})];
        for i in 0..n {
            m.push(json!({"role": "assistant", "content": [{"type": "tool_use", "id": format!("t{i}"), "name": "Bash", "input": {}}]}));
            m.push(json!({"role": "user", "content": [{"type": "tool_result", "tool_use_id": format!("t{i}"), "content": "y".repeat(400)}]}));
        }
        m
    }
    #[test]
    fn keeps_no_more_than_the_last_exchange_when_asked_for_nothing() {
        let m = session(10);
        let c = cut_point(&m, 0.0).unwrap();
        assert_eq!(m.len() - c, 2, "the tail is the last tool_use and its tool_result");
        assert_eq!(m[c]["role"], "assistant");
    }
    #[test]
    fn keeps_more_when_allowed() {
        let m = session(10);
        let small = cut_point(&m, 0.0).unwrap();
        let big = cut_point(&m, 450.0).unwrap();
        assert!(big < small, "a larger keep budget keeps more of the recent messages");
        assert_eq!(m[big]["role"], "assistant");
    }
}

/// Real input size of a streamed response, from its message_start event.
fn input_tokens(buf: &[u8]) -> Option<f64> {
    String::from_utf8_lossy(buf).lines().filter_map(|l| serde_json::from_str::<Value>(l.strip_prefix("data: ")?).ok()).find(|v| v["type"] == "message_start").map(|v| {
        ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"].iter().map(|k| v["message"]["usage"][k].as_f64().unwrap_or(0.0)).sum()
    })
}

fn forward_headers(h: &HeaderMap) -> reqwest::header::HeaderMap {
    let mut out = reqwest::header::HeaderMap::new();
    for (k, v) in h {
        if !matches!(k.as_str(), "host" | "content-length" | "connection" | "accept-encoding") {
            out.insert(k.clone(), v.clone());
        }
    }
    out
}

fn metric(app: &App, v: Value) {
    if app.metrics {
        let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_millis();
        eprintln!("precompact-metric {}", json!({"t_ms": ms as u64, "m": v}));
    }
}

/// The summary call must not think: on a long conversation adaptive thinking spends the whole token budget and returns no text. Which value turns thinking off differs per model, so ask the models endpoint what the model supports.
async fn thinking_off(app: &App, headers: &reqwest::header::HeaderMap, model: &Value) -> Option<Value> {
    let mut h = headers.clone();
    h.remove(reqwest::header::CONTENT_LENGTH);
    let info: Value = app.http.get(format!("{}/v1/models/{}", app.upstream, model.as_str()?)).headers(h).send().await.ok()?.json().await.ok()?;
    ["disabled", "between_tools"].into_iter().find(|t| info["capabilities"]["thinking"]["types"][t]["supported"] == true).map(|t| json!({"type": t}))
}

async fn summarize(app: Arc<App>, key: u64, ratio: f64, headers: reqwest::header::HeaderMap, body: Value, orig: Vec<Value>) {
    let started = Instant::now();
    let msgs = body["messages"].as_array().unwrap().clone();
    let had_summary = app.sessions.lock().unwrap()[&key].summary.is_some();
    let keep = app.limit * app.keep / ratio;
    let result = async {
        let cut = cut_point(&msgs, keep).ok_or("nothing to compact")?;
        if msgs[..cut].iter().map(tokens).sum::<f64>() * ratio < app.limit * 0.1 {
            return Err("prefix too small to be worth a summary".into());
        }
        eprintln!("precompact: compacting conversation in the background");
        let mut req = json!({"model": body["model"], "max_tokens": 16000, "system": body["system"],
            "tools": body["tools"], "tool_choice": {"type": "none"}, "messages": &msgs[..cut]});
        if let Some(t) = thinking_off(&app, &headers, &body["model"]).await { req["thinking"] = t; }
        req["messages"].as_array_mut().unwrap().push(json!({"role": "user", "content": SUMMARY_PROMPT}));
        let mut text = None;
        for _ in 0..2 {  // the model sometimes answers with an empty message; one retry costs less than another stretch of an oversized context
            let resp: Value = app.http.post(format!("{}/v1/messages", app.upstream)).headers(headers.clone()).json(&req)
                .send().await.map_err(|e| e.to_string())?.json().await.map_err(|e| e.to_string())?;
            text = resp["content"].as_array().and_then(|c| c.iter().find_map(|b| b["text"].as_str())).map(str::to_string);
            if text.is_some() { break; }
            eprintln!("precompact: summary call returned no text: {resp}");
        }
        let text = text.ok_or("summary call returned no text twice")?;
        Ok::<_, String>((cut, text))
    }.await;
    let mut sessions = app.sessions.lock().unwrap();
    let s = sessions.get_mut(&key).unwrap();
    s.pending = false;
    match result {
        Ok((cut, text)) => {
            let new_k = s.orig_k + cut - usize::from(had_summary);
            s.orig_k = new_k;
            s.prefix_hash = hash_json(&orig[..new_k]);
            s.sizes = orig[..new_k].iter().map(|m| (hash_json(std::slice::from_ref(m)), m.to_string().len())).collect();
            s.summary = Some(text);
            s.summary_last = started.elapsed().as_secs_f64();
            s.summary_secs = 0.5 * s.summary_secs + 0.5 * s.summary_last;
            eprintln!("precompact: compacted conversation in {:.1}s, replaces first {new_k} messages", started.elapsed().as_secs_f64());
        }
        Err(e) => eprintln!("precompact: summary failed: {e}"),
    }
}

async fn proxy(State(app): State<Arc<App>>, method: Method, uri: Uri, headers: HeaderMap, body: Bytes) -> Response {
    let arrived = Instant::now();
    let mut out = body.clone();
    let (mut key, mut raw) = (None, 1.0);
    let mut applied = false;
    if uri.path() == "/v1/messages" {
        if let Ok(mut v) = serde_json::from_slice::<Value>(&body) {
            if let Some(orig) = v["messages"].as_array().cloned().filter(|m| !m.is_empty()) {
                let k = hash_json(&orig[..1]);
                key = Some(k);
                let key = k;
                let mut sessions = app.sessions.lock().unwrap();
                let s = sessions.entry(key).or_insert(Session { orig_k: 0, prefix_hash: 0, sizes: vec![], summary: None, pending: false,
                    tokens: 0.0, at: Instant::now(), rate: 0.0, rate_now: 0.0, gap: 1.0, ratio: 1.0, summary_secs: 60.0, summary_last: 0.0 });
                if s.summary.is_some() && (orig.len() < s.orig_k || hash_json(&orig[..s.orig_k]) != s.prefix_hash) {
                    let at = (0..s.orig_k.min(orig.len())).find(|&i| hash_json(std::slice::from_ref(&orig[i])) != s.sizes[i].0);
                    metric(&app, json!({"event": "summary_dropped", "orig_len": orig.len(), "orig_k": s.orig_k, "first_mismatch": at, "role": at.map(|i| orig[i]["role"].clone()), "old_len": at.map(|i| s.sizes[i].1), "new_len": at.map(|i| orig[i].to_string().len())}));
                    s.summary = None;
                    s.orig_k = 0;
                }
                let orig_len = orig.len();
                let mut eff = orig.clone();
                if let Some(sum) = &s.summary {
                    applied = true;
                    eff.splice(..s.orig_k, [summary_message(sum)]);
                }
                v["messages"] = Value::Array(eff);
                raw = tokens(&v);
                let t = raw * s.ratio;
                let dt = s.at.elapsed().as_secs_f64().max(1.0);
                s.gap = 0.5 * s.gap + 0.5 * dt;
                if s.tokens > 0.0 && t > s.tokens {
                    s.rate_now = (t - s.tokens) / dt;
                    s.rate = 0.5 * s.rate + 0.5 * s.rate_now;
                }
                s.tokens = t;
                s.at = Instant::now();
                eprintln!("precompact: {} messages in, {} sent, ~{t:.0} tokens", orig.len(), v["messages"].as_array().unwrap().len());
                // a summary started now lands rate * (summary time + one request interval) tokens later and must land before the limit;
                // the larger of the smoothed and the latest observation is used for the rate and for the summary time, so a burst or a slow summary moves the start earlier
                if !s.pending && t >= app.limit * 0.5 && t + s.rate.max(s.rate_now) * (s.summary_secs.max(s.summary_last) + 2.0 * s.gap) >= app.limit {
                    s.pending = true;
                    tokio::spawn(summarize(app.clone(), key, s.ratio, forward_headers(&headers), v.clone(), orig));
                }
                out = serde_json::to_vec(&v).unwrap().into();
                metric(&app, json!({"event": "request", "msgs_in": orig_len, "msgs_sent": v["messages"].as_array().unwrap().len(), "tokens": t, "summary_applied": applied, "held_ms": arrived.elapsed().as_secs_f64() * 1000.0}));
            }
        }
    }
    let sent_at = Instant::now();
    let resp = app.http.request(method, format!("{}{}", app.upstream, uri.path_and_query().map_or("", |p| p.as_str())))
        .headers(forward_headers(&headers)).body(out).send().await;
    match resp {
        Ok(r) => {
            metric(&app, json!({"event": "headers", "ttfb_ms": sent_at.elapsed().as_secs_f64() * 1000.0}));
            let (app, mut buf, mut done, mut first) = (app.clone(), Vec::new(), false, true);
            let mut b = Response::builder().status(r.status());
            for (k, v) in r.headers() {
                if k != "transfer-encoding" && k != "connection" {
                    b = b.header(k, v);
                }
            }
            b.body(Body::from_stream(r.bytes_stream().map(move |c| {
                if first { first = false; metric(&app, json!({"event": "first_chunk", "ms": sent_at.elapsed().as_secs_f64() * 1000.0})); }
                if let (false, Some(key), Ok(c)) = (done, key, &c) {
                    buf.extend_from_slice(c);
                    if let Some(real) = input_tokens(&buf) {
                        if let Some(s) = app.sessions.lock().unwrap().get_mut(&key) {
                            s.ratio = real / raw;
                        }
                    }
                    done = buf.len() > 16384 || input_tokens(&buf).is_some();
                }
                c
            }))).unwrap()
        }
        Err(e) => Response::builder().status(502).body(Body::from(e.to_string())).unwrap(),
    }
}

#[tokio::main]
async fn main() {
    let app = Arc::new(App {
        http: reqwest::Client::new(),
        upstream: std::env::var("PRECOMPACT_UPSTREAM").unwrap_or("https://api.anthropic.com".into()),
        limit: env_f64("PRECOMPACT_WINDOW", 200_000.0) * env_f64("PRECOMPACT_FRACTION", 0.8),
        keep: env_f64("PRECOMPACT_KEEP", 0.0),
        metrics: std::env::var("PRECOMPACT_METRICS").is_ok(),
        sessions: Mutex::new(HashMap::new()),
    });
    let addr = std::env::var("PRECOMPACT_LISTEN").unwrap_or("127.0.0.1:8899".into());
    eprintln!("precompact: listening on {addr}, run claude with ANTHROPIC_BASE_URL=http://{addr}");
    axum::serve(tokio::net::TcpListener::bind(addr).await.unwrap(), Router::new().fallback(proxy).layer(DefaultBodyLimit::disable()).with_state(app)).await.unwrap();
}
