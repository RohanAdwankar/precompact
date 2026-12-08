"""The proxy must start a summary early enough that the swap lands before the limit when the context suddenly grows several times faster than it has been (the growth estimate must not lag behind the burst)."""
import json, os, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

summaries = [0]
sent = []  # estimated tokens of every non-summary request as the upstream saw it

class Up(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        last = body["messages"][-1]["content"]; summarizing = isinstance(last, str) and last.startswith("Write the notes")
        if summarizing:
            summaries[0] += 1; time.sleep(0.4)
        else: sent.append(len(json.dumps(body)) / 4)
        out = json.dumps({"type": "message", "role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": "SUMMARY " + "notes " * 100}]}).encode()
        self.send_response(200); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)

srv = ThreadingHTTPServer(("127.0.0.1", 18911), Up)
threading.Thread(target=srv.serve_forever, daemon=True).start()
LIMIT = 3000
proxy = subprocess.Popen(["target/release/precompact"], env={**os.environ, "PRECOMPACT_UPSTREAM": "http://127.0.0.1:18911", "PRECOMPACT_LISTEN": "127.0.0.1:18912", "PRECOMPACT_WINDOW": str(LIMIT), "PRECOMPACT_FRACTION": "1"})
time.sleep(0.5)

def call(msgs):
    req = urllib.request.Request("http://127.0.0.1:18912/v1/messages", json.dumps({"model": "m", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})
    urllib.request.urlopen(req).read()

try:
    msgs = [{"role": "user", "content": "task"}]
    phases = [(140, 40), (40, 150)]  # (calls, tokens added per call); a call every 0.1 s: 0.4k tokens per second, then a burst at 1.5k
    marks = []
    for calls, tok in phases:
        for _ in range(calls):
            msgs += [{"role": "assistant", "content": [{"type": "tool_use", "id": f"t{len(msgs)}", "name": "Bash", "input": {"command": "x" * 8}}]},
                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{len(msgs)}", "content": "y" * (tok * 4)}]}]
            call(msgs); time.sleep(0.1)
        marks.append(len(sent))
    burst = sent[marks[0]:]  # the burst and what follows
    assert max(burst) <= LIMIT * 1.15, f"a request went out well above the limit during a burst: max {max(burst):.0f} tokens against {LIMIT}"
    print("ok")
finally:
    proxy.kill()
