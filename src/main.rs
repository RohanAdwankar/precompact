//! Proxy between Claude Code and the Anthropic API that compacts in the background.
//! Claude Code resends the full history on every call, so once a summary of an old prefix
//! is ready the proxy swaps that prefix for the summary on each later request.
use axum::{body::Body, extract::DefaultBodyLimit, extract::State, http::{HeaderMap, Method, Uri}, response::Response, Router};
use bytes::Bytes;
use futures_util::StreamExt;
use serde_json::{json, Value};
use std::{collections::{hash_map::DefaultHasher, HashMap}, hash::{Hash, Hasher}, sync::{Arc, Mutex}, time::{Duration, Instant}};

/// summaries always come from the smallest model: cheap and fast, accepts thinking disabled, and does not depend on the session's model
const SUMMARY_MODEL: &str = "claude-haiku-4-5";
const SUMMARY_ATTEMPTS: u32 = 5;
const MARGIN_UP: f64 = 0.5; // a late or failed summary widens the session's margin by this, up to MARGIN_MAX
const MARGIN_DOWN: f64 = 0.25; // a summary that landed with more than SLACK of the limit to spare narrows it, down to 0
const MARGIN_MAX: f64 = 3.0;
const SLACK: f64 = 0.3;
const MIN_SUMMARY_CHARS: usize = 400;
const SUMMARY_MAX_TOKENS: u32 = 8192;
const SUMMARY_CONTEXT: f64 = 170_000.0; // estimated tokens of prefix the summary model can take, with headroom under its 200k window
const SUMMARY_PROMPT: &str = "Stop the work now. Do not continue the task, do not call tools and do not say you will write the notes; reply with the notes themselves as plain text. Write the notes you would need to carry on this work exactly where it stands, as a handover to yourself. Include: the request in the user's words; what is done and what is left; the current state with exact values (positions, numbers, names, paths, inventories); what you learned about how things work (rules, limits, errors and what fixed them); what you tried that did not work; and the very next step. Be specific and keep exact numbers. Reply with the notes only.";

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
    retry_at: Option<Instant>, // after a failed summary request, no new one until then
    retry_tokens: f64,         // and not until the context has grown by a step (a twentieth of the limit)
    margin: f64,   // this session's extra lead on the predicted landing time, adapted from outcomes
    over: bool,    // the last request was above the limit
}

struct App {
    http: reqwest::Client,
    upstream: String,
    limit: f64,
    keep: f64,
    metrics: bool,
    summary_timeout: f64,
    summary_backoff: f64,
    summary_cooldown: f64,
    start_floor: f64, // no summary starts below this fraction of the limit
    predict: bool,    // false: start at the floor alone (the fixed-fraction rule)
    margin: f64,      // starting value of every session's margin
    adapt: bool,      // widen the margin after a late or failed summary, narrow it after one that landed with large slack
    summary_guess: f64, // seconds a first summary is assumed to take
    min_gap: f64,     // smallest request interval used for the growth rate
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
    fn a_cut_never_separates_a_tool_use_from_its_result() {
        let m = session(6);
        assert!((1..m.len()).filter(|&c| m[c - 1]["role"] == "user").all(|c| tool_pairs_intact(&m, c)), "cuts after a user message keep every pair whole");
        assert!(!tool_pairs_intact(&m, 2), "a cut between a tool_use and its tool_result");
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

/// diagnostics go to the proxy's own log file and never to the terminal: Claude Code runs in the same terminal and the user must see nothing
fn log(line: &str) {
    use std::io::Write;
    let path = std::env::var("PRECOMPACT_LOG").unwrap_or_else(|_| format!("{}/precompact/proxy.log", std::env::var("XDG_STATE_HOME").unwrap_or_else(|_| format!("{}/.local/state", std::env::var("HOME").unwrap_or_default()))));
    let _ = std::fs::create_dir_all(std::path::Path::new(&path).parent().unwrap());
    let ms = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_millis();
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) { let _ = writeln!(f, "{ms} {line}"); }
}

fn metric(app: &App, v: Value) {
    if app.metrics { log(&format!("precompact-metric {}", json!({"m": v}))); }
}

/// one summary attempt: Ok(text) only for a complete, non-empty message; Err((retryable, reason, retry-after)) otherwise
async fn summary_attempt(app: &App, headers: &HeaderMap, req: &Value) -> Result<String, (bool, String, Option<Duration>)> {
    let resp = app.http.post(format!("{}/v1/messages", app.upstream)).headers(headers.clone()).timeout(Duration::from_secs_f64(app.summary_timeout)).json(req)
        .send().await.map_err(|e| (true, format!("transport: {e}"), None))?;
    let status = resp.status();
    let after = resp.headers().get("retry-after").and_then(|v| v.to_str().ok()).and_then(|v| v.parse::<f64>().ok()).filter(|v| v.is_finite() && *v >= 0.0).map(Duration::from_secs_f64);
    let bytes = resp.bytes().await.map_err(|e| (true, format!("transport: {e}"), after))?;
    let passing = status.is_success() || status.is_server_error() || matches!(status.as_u16(), 408 | 409 | 429); // the failures that can pass; any other 4xx means the request itself is rejected
    let v: Value = serde_json::from_slice(&bytes).map_err(|_| (passing, format!("http {status}: not json"), after))?;
    if !status.is_success() || v["type"] != "message" {
        return Err((passing, format!("http {status}: {}", v["error"]["message"].as_str().unwrap_or("not a message")), after));
    }
    if v["stop_reason"] != "end_turn" {
        return Err((true, format!("incomplete: stop_reason {}", v["stop_reason"]), after));
    }
    let text: String = v["content"].as_array().map(|c| c.iter().filter_map(|b| b["text"].as_str()).collect()).unwrap_or_default();
    let text = text.split_once("<summary>").and_then(|(_, t)| t.rsplit_once("</summary>")).map_or(text.as_str(), |(t, _)| t).trim().to_string();
    if text.len() < MIN_SUMMARY_CHARS { Err((true, format!("not a summary ({} chars)", text.len()), after)) } else { Ok(text) } // the small model sometimes answers a line like "I'll save the notes" instead of writing them
}

/// bounded retries with backoff for the failures that can pass (429, 5xx and 529 overloaded, transport errors and timeouts, empty or truncated replies); a request the API rejects is not retried
async fn summary_text(app: &App, headers: &HeaderMap, req: &Value) -> Result<String, String> {
    let mut last = String::new();
    for attempt in 1..=SUMMARY_ATTEMPTS {
        let t = Instant::now();
        let outcome = summary_attempt(app, headers, req).await;
        metric(app, json!({"event": "summary_attempt", "attempt": attempt, "ms": t.elapsed().as_millis() as u64, "outcome": match &outcome { Ok(_) => "ok".to_string(), Err((_, r, _)) => r.clone() }}));
        match outcome {
            Ok(text) => return Ok(text),
            Err((false, reason, _)) => return Err(reason),
            Err((true, reason, after)) => {
                last = reason;
                if attempt < SUMMARY_ATTEMPTS {
                    tokio::time::sleep(after.unwrap_or(Duration::from_secs_f64(app.summary_backoff * 2f64.powi(attempt as i32 - 1))).min(Duration::from_secs(30))).await;
                }
            }
        }
    }
    Err(format!("{last} after {SUMMARY_ATTEMPTS} attempts"))
}

/// the summary replaces messages[..cut], so no tool_use may lose its tool_result across the cut, in either direction
fn tool_pairs_intact(msgs: &[Value], cut: usize) -> bool {
    let ids = |ms: &[Value], kind: &str| -> Vec<String> {
        ms.iter().filter_map(|m| m["content"].as_array()).flatten().filter(|b| b["type"] == kind).filter_map(|b| b[if kind == "tool_use" { "id" } else { "tool_use_id" }].as_str().map(str::to_string)).collect()
    };
    let (head, tail) = msgs.split_at(cut);
    let (head_results, tail_uses) = (ids(head, "tool_result"), ids(tail, "tool_use"));
    ids(head, "tool_use").iter().all(|u| head_results.contains(u)) && ids(tail, "tool_result").iter().all(|r| tail_uses.contains(r)) && head.last().map_or(false, |m| m["role"] == "user")
}

fn adapt(app: &App, s: &mut Session, up: bool, why: &str) {
    if !app.adapt { return; }
    s.margin = if up { (s.margin + MARGIN_UP).min(MARGIN_MAX) } else { (s.margin - MARGIN_DOWN).max(0.0) };
    metric(app, json!({"event": "margin", "value": s.margin, "why": why}));
}

/// where a summary may cut, or None when no summary is worth starting: the prefix it would replace must be large enough
/// (a tenth of the limit), must not separate a tool_use from its tool_result, and must fit the summary model's context
fn summary_cut(msgs: &[Value], limit: f64, keep: f64, ratio: f64) -> Option<usize> {
    let cut = cut_point(msgs, keep / ratio)?;
    let prefix = msgs[..cut].iter().map(tokens).sum::<f64>() * ratio;
    (prefix >= limit * 0.1 && prefix <= SUMMARY_CONTEXT && tool_pairs_intact(msgs, cut)).then_some(cut)
}

/// clears the session's pending flag when the summary task ends however it ends (a panic included), so one dead task cannot stop every later summary
struct PendingGuard(Arc<App>, u64);
impl Drop for PendingGuard {
    fn drop(&mut self) {
        if let Some(s) = self.0.sessions.lock().unwrap_or_else(|e| e.into_inner()).get_mut(&self.1) { s.pending = false; }
    }
}

async fn summarize(app: Arc<App>, key: u64, cut: usize, headers: reqwest::header::HeaderMap, body: Value, orig: Vec<Value>) {
    let _pending = PendingGuard(app.clone(), key);
    let started = Instant::now();
    let msgs = body["messages"].as_array().unwrap().clone();
    let had_summary = app.sessions.lock().unwrap()[&key].summary.is_some();
    let requested = std::sync::atomic::AtomicBool::new(false); // a summary request was actually made
    let result = async {
        log("compacting conversation in the background");
        let mut req = json!({"model": SUMMARY_MODEL, "max_tokens": SUMMARY_MAX_TOKENS, "system": body["system"], "thinking": {"type": "disabled"},
            "tools": body["tools"], "tool_choice": {"type": "none"},
            "messages": msgs[..cut].iter().filter(|m| m["role"] != "system").collect::<Vec<_>>()}); // mid-conversation system messages carry per-turn controls (output_config.effort) that other models reject, and nothing a summary needs
        req["messages"].as_array_mut().unwrap().push(json!({"role": "user", "content": SUMMARY_PROMPT}));
        requested.store(true, std::sync::atomic::Ordering::Relaxed);
        let text = summary_text(&app, &headers, &req).await?;
        Ok::<_, String>((cut, text))
    }.await;
    let mut sessions = app.sessions.lock().unwrap();
    let s = sessions.get_mut(&key).unwrap();
    match result {
        Ok((cut, text)) => {
            let new_k = s.orig_k + cut - usize::from(had_summary);
            s.orig_k = new_k;
            s.prefix_hash = hash_json(&orig[..new_k]);
            s.sizes = orig[..new_k].iter().map(|m| (hash_json(std::slice::from_ref(m)), m.to_string().len())).collect();
            s.summary = Some(text);
            s.retry_at = None;   // a success ends the backoff of earlier failures; a stale growth step would hold back the next summary after the context shrank
            s.retry_tokens = 0.0;
            if 1.0 - s.tokens / app.limit > SLACK { adapt(&app, s, false, "slack"); }
            s.summary_last = started.elapsed().as_secs_f64();
            s.summary_secs = 0.5 * s.summary_secs + 0.5 * s.summary_last;
            log(&format!("compacted conversation in {:.1}s, replaces first {new_k} messages", started.elapsed().as_secs_f64()));
        }
        Err(e) => {
            if requested.load(std::sync::atomic::Ordering::Relaxed) {   // only a request that was made and failed backs off; skipping a summary that is not worth it costs nothing
                s.retry_at = Some(Instant::now() + Duration::from_secs_f64(app.summary_cooldown));
                s.retry_tokens = s.tokens + app.limit / 20.0;
                adapt(&app, s, true, "failed");
            }
            metric(&app, json!({"event": "summary_failed", "reason": e}));
            log(&format!("summary failed: {e}"));
        }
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
                    tokens: 0.0, at: Instant::now(), rate: 0.0, rate_now: 0.0, gap: 1.0, ratio: 1.0, summary_secs: app.summary_guess, summary_last: 0.0, retry_at: None, retry_tokens: 0.0, margin: app.margin, over: false });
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
                if t > app.limit && !s.over { adapt(&app, s, true, "late"); }
                s.over = t > app.limit;
                let dt = s.at.elapsed().as_secs_f64().max(app.min_gap);
                s.gap = 0.5 * s.gap + 0.5 * dt;
                if s.tokens > 0.0 && t > s.tokens {
                    s.rate_now = (t - s.tokens) / dt;
                    s.rate = 0.5 * s.rate + 0.5 * s.rate_now;
                }
                s.tokens = t;
                s.at = Instant::now();
                // a summary started now lands rate * (summary time + one request interval) tokens later and must land before the limit;
                // the larger of the smoothed and the latest observation is used for the rate and for the summary time, so a burst or a slow summary moves the start earlier
                if !s.pending && s.retry_at.map_or(true, |at| Instant::now() >= at) && t >= s.retry_tokens && t >= app.limit * app.start_floor && (!app.predict || t + s.rate.max(s.rate_now) * (s.summary_secs.max(s.summary_last) + 2.0 * s.gap) * (1.0 + s.margin) >= app.limit) {
                    if let Some(cut) = summary_cut(v["messages"].as_array().unwrap(), app.limit, app.limit * app.keep, s.ratio) {
                        s.pending = true;
                        tokio::spawn(summarize(app.clone(), key, cut, forward_headers(&headers), v.clone(), orig));
                    }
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
    std::panic::set_hook(Box::new(|p| log(&format!("panic: {p}"))));
    let app = Arc::new(App {
        http: reqwest::Client::new(),
        upstream: std::env::var("PRECOMPACT_UPSTREAM").unwrap_or("https://api.anthropic.com".into()),
        limit: env_f64("PRECOMPACT_WINDOW", 200_000.0) * env_f64("PRECOMPACT_FRACTION", 0.8),
        keep: env_f64("PRECOMPACT_KEEP", 0.0),
        metrics: std::env::var("PRECOMPACT_METRICS").is_ok(),
        summary_timeout: env_f64("PRECOMPACT_SUMMARY_TIMEOUT", 180.0),
        summary_backoff: env_f64("PRECOMPACT_SUMMARY_BACKOFF", 1.0),
        summary_cooldown: env_f64("PRECOMPACT_SUMMARY_COOLDOWN", 30.0),
        start_floor: env_f64("PRECOMPACT_START_FLOOR", 0.5),
        predict: env_f64("PRECOMPACT_PREDICT", 1.0) != 0.0,
        margin: env_f64("PRECOMPACT_MARGIN", 0.0),
        adapt: env_f64("PRECOMPACT_ADAPT", 1.0) != 0.0,
        summary_guess: env_f64("PRECOMPACT_SUMMARY_GUESS", 60.0),
        min_gap: env_f64("PRECOMPACT_MIN_GAP", 1.0),
        sessions: Mutex::new(HashMap::new()),
    });
    let addr = std::env::var("PRECOMPACT_LISTEN").unwrap_or("127.0.0.1:8899".into());
    log(&format!("listening on {addr}"));
    axum::serve(tokio::net::TcpListener::bind(addr).await.unwrap(), Router::new().fallback(proxy).layer(DefaultBodyLimit::disable()).with_state(app)).await.unwrap();
}
