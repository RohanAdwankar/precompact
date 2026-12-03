"""Runs the proxy against a fake slow upstream and checks async compaction behavior."""
import json, os, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

seen = []

class Up(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        summarizing = body["messages"][-1]["content"].startswith("Write a summary")
        seen.append((summarizing, body["messages"]))
        if summarizing:
            time.sleep(1.5)
        out = json.dumps({"content": [{"type": "text", "text": "SUMMARY" if summarizing else "ok"}]}).encode()
        self.send_response(200); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)

srv = ThreadingHTTPServer(("127.0.0.1", 18901), Up)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "PRECOMPACT_UPSTREAM": "http://127.0.0.1:18901", "PRECOMPACT_LISTEN": "127.0.0.1:18902", "PRECOMPACT_WINDOW": "4000"}
proxy = subprocess.Popen(["target/release/precompact"], env=env)
time.sleep(0.5)

def call(msgs):
    req = urllib.request.Request("http://127.0.0.1:18902/v1/messages", json.dumps({"model": "m", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})
    t = time.time(); urllib.request.urlopen(req).read(); return time.time() - t

def convo(n):
    msgs = []
    for i in range(n):
        msgs += [{"role": "user", "content": f"q{i} " + "x" * 400}, {"role": "assistant", "content": f"a{i} " + "y" * 400}]
    return msgs + [{"role": "user", "content": "latest"}]

try:
    lat = [call(convo(n)) for n in range(1, 13)]
    assert max(lat) < 1.0, f"a call blocked on summarization: {lat}"
    assert any(s for s, _ in seen), "no background summary started"
    time.sleep(2)
    full = convo(13)
    call(full)
    sent = seen[-1][1]
    assert len(sent) < len(full) and "SUMMARY" in sent[0]["content"], "summary not spliced in"
    assert sent[-1] == full[-1] and sent[2:] == full[len(full) - len(sent) + 2:], "recent messages not preserved verbatim"
    call([{"role": "user", "content": "q0 " + "x" * 400}, {"role": "assistant", "content": "different"}, {"role": "user", "content": "new"}])
    call(full[:1] + [{"role": "assistant", "content": "rewritten"}] + full[2:])
    assert "SUMMARY" not in json.dumps(seen[-1][1]), "stale summary applied after history changed"
    print("ok")
finally:
    proxy.kill()
