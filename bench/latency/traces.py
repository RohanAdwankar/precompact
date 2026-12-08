"""growth traces (gap seconds before a request, tokens the context grew by) from recorded runs. usage: python traces.py OUT_DIR NAME=KIND:PATH ...
KIND session: a claude code session jsonl (assistant usage per request, positive context deltas; drops from native compaction are ignored)
KIND proxylog: the lines [t, 'precompact: N messages in, M sent, ~T tokens'] of a precompact proxy log
KIND requests: a latency-replay run.json (per-request usage with t_start)"""
import datetime as D, json, os, re, sys
def from_session(path):
    last = {}
    for l in open(path, errors="ignore"):
        try: e = json.loads(l)
        except Exception: continue
        m = e.get("message") or {}
        if e.get("type") == "assistant" and m.get("usage") and e.get("timestamp"):
            u = m["usage"]; last[m.get("id") or e["uuid"]] = (D.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).timestamp(), u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0))
    return sorted(last.values())
def from_proxylog(path):
    out = []
    for l in open(path):
        try: t, s = json.loads(l)
        except Exception: continue
        m = re.search(r"~(\d+) tokens", s)
        if m: out.append((t, int(m.group(1))))
    return out
def from_requests(path):
    r = json.load(open(path))["requests"]
    return [(x["t_start"], sum(x["usage"].get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))) for x in r]
def points(series):
    series = [p for p in series if p[1] > 0]; out = []
    for (t0, c0), (t1, c1) in zip(series, series[1:]): out.append([round(t1 - t0, 2), max(0, c1 - c0)])
    return out
if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for a in sys.argv[2:]:
        name, spec = a.split("=", 1); kind, path = spec.split(":", 1)
        pts = points({"session": from_session, "proxylog": from_proxylog, "requests": from_requests}[kind](path))
        json.dump({"name": name, "points": pts}, open(f"{sys.argv[1]}/{name}.json", "w")); print(name, len(pts), "requests", sum(p[1] for p in pts), "tokens of growth", round(sum(p[0] for p in pts)), "s")
