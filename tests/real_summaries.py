"""Real summary calls: replay real claude code sessions through the proxy so that its background summaries (claude-haiku-4-5, real API) fire repeatedly, and count attempts, retries and final failures. Other requests are answered by a stub. usage: python tests/real_summaries.py SESSION.jsonl... (needs CLAUDE_CODE_OAUTH_TOKEN; PRECOMPACT_BIN to pick the binary)"""
import concurrent.futures as cf, json, os, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NAMES = set()
def load(path):
    msgs = []
    for l in open(path):
        try: e = json.loads(l)
        except Exception: continue
        if e.get("type") not in ("user", "assistant") or e.get("isSidechain"): continue
        m = e["message"]; c = m["content"]
        if isinstance(c, str): c = [{"type": "text", "text": c}]
        c = [b for b in c if b.get("type") in ("text", "tool_use", "tool_result") and (b["type"] != "text" or b["text"].strip())]
        for b in c:   # tool-search references need the deferred tool definitions the replay does not have; keep their text
            if b["type"] == "tool_result" and isinstance(b.get("content"), list): b["content"] = [x for x in b["content"] if x.get("type") == "text"] or "ok"
            if b["type"] == "tool_use": NAMES.add(b["name"])
        if not c: continue
        if msgs and msgs[-1]["role"] == m["role"]: msgs[-1]["content"] += c
        else: msgs.append({"role": m["role"], "content": c})
    for m in msgs: m["content"].sort(key=lambda b: b["type"] != "tool_result")   # the API wants tool_results first in a user message; claude code logs can interleave a text block
    seen, out = set(), []   # keep the longest prefix in which every tool_result follows its tool_use
    for i, m in enumerate(msgs):
        uses = {b["id"] for b in m["content"] if b["type"] == "tool_use"}; res = {b["tool_use_id"] for b in m["content"] if b["type"] == "tool_result"}
        if res and not res <= seen: break
        if i and out and out[-1]["role"] == m["role"]: break
        if m["role"] == "assistant" and uses and not (i + 1 < len(msgs) and {b.get("tool_use_id") for b in msgs[i + 1]["content"] if b["type"] == "tool_result"} >= uses): break
        seen |= uses; out.append(m)
    while out and out[0]["role"] != "user": out.pop(0)
    return out

class Up(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["content-length"])); body = json.loads(raw)
        if body["model"] == "claude-haiku-4-5":   # a summary call: the real API
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", raw, {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length")} | {"content-length": str(len(raw))})
            try: r = urllib.request.urlopen(req, timeout=300); status, out, hdr = r.status, r.read(), r.headers
            except urllib.error.HTTPError as e: status, out, hdr = e.code, e.read(), e.headers
            except Exception: self.connection.close(); return   # a failure of this harness's own forwarding is shown to the proxy as a dropped connection
        else: status, out, hdr = 200, json.dumps({"type": "message", "role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": "ok"}]}).encode(), {}
        self.send_response(status)
        if hdr.get("retry-after"): self.send_header("retry-after", hdr["retry-after"])
        self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)

def replay(i, path, upstream_port, binary, window):
    msgs = load(path); port = upstream_port + 1 + i
    n, size = 0, 0
    while n < len(msgs) and size < int(os.environ.get("CHARS", "1600000")): size += len(json.dumps(msgs[n])); n += 1
    msgs = msgs[:n]; stride = max(1, len(msgs) // 120)
    log = open(f"/tmp/real-sum-{i}.log", "w")
    env = {**os.environ, "PRECOMPACT_UPSTREAM": f"http://127.0.0.1:{upstream_port}", "PRECOMPACT_LISTEN": f"127.0.0.1:{port}", "PRECOMPACT_WINDOW": str(window), "PRECOMPACT_FRACTION": "1", "PRECOMPACT_METRICS": "1", "PRECOMPACT_LOG": f"/tmp/real-sum-{i}.log"}
    p = subprocess.Popen([binary], env=env); time.sleep(0.5)
    try:
        for k in list(range(1, len(msgs), stride)) + [len(msgs)]:
            if msgs[k - 1]["role"] != "user": continue
            body = json.dumps({"model": "claude-sonnet-5-5", "system": "You are Claude Code, Anthropic's official CLI for Claude.", "tools": [{"name": n, "description": n, "input_schema": {"type": "object"}} for n in sorted(NAMES)], "messages": msgs[:k]}).encode()
            h = {"content-type": "application/json", "anthropic-version": "2023-06-01", "anthropic-beta": "oauth-2025-04-20", "authorization": "Bearer " + os.environ["CLAUDE_CODE_OAUTH_TOKEN"]}
            try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/messages", body, h)).read()
            except Exception: pass
            time.sleep(0.15)
        time.sleep(60)   # let the last summary finish
    finally: p.kill()
    L = open(f"/tmp/real-sum-{i}.log").read().splitlines()
    ev = [json.loads(l.split("precompact-metric ", 1)[1])["m"] for l in L if "precompact-metric" in l]
    att = [e for e in ev if e.get("event") == "summary_attempt"]
    return {"session": os.path.basename(path), "messages": len(msgs), "started": sum("compacting conversation" in l for l in L), "applied": sum("compacted conversation in" in l for l in L),
            "attempts": len(att), "failed_attempts": [e["outcome"] for e in att if e["outcome"] != "ok"], "final_failures": [e["reason"] for e in ev if e.get("event") == "summary_failed"], "skipped": [l for l in L if "summary failed" in l and ("nothing to compact" in l or "too small" in l)].__len__()}

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 18990), Up); threading.Thread(target=srv.serve_forever, daemon=True).start()
    binary = os.environ.get("PRECOMPACT_BIN", "target/release/precompact"); window = int(os.environ.get("WINDOW", "30000"))
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "4"))) as ex: res = list(ex.map(lambda a: replay(a[0], a[1], 18990, binary, window), enumerate(sys.argv[1:])))
    for r in res: print(json.dumps(r))
    print(json.dumps({"total": {"started": sum(r["started"] for r in res), "applied": sum(r["applied"] for r in res), "attempts": sum(r["attempts"] for r in res), "retries": sum(r["attempts"] - r["started"] + len(r["final_failures"]) * 0 for r in res), "final_failures": sum(len(r["final_failures"]) for r in res)}}))
