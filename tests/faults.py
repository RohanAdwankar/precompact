"""Fault injection on the summary call. Invariants, for any fault of a class: a summary is applied only when a complete non-empty message came back; a passing fault is retried until one does; a persistent fault gives up after a bounded number of attempts (one for a request the API rejects) and leaves the session's requests unchanged."""
import json, os, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MSG = lambda content, stop="end_turn": {"type": "message", "role": "assistant", "stop_reason": stop, "content": content}
GOOD = MSG([{"type": "text", "text": "GOODSUMMARY " + "notes " * 100}])
# each example is a function of the attempt number returning (status, headers, body bytes) or "drop" (close without a response) or "slow"
RETRYABLE = {
    "429": lambda n: (429, {"retry-after": "0"}, json.dumps({"type": "error", "error": {"type": "rate_limit_error", "message": "slow down"}}).encode()),
    "529": lambda n: (529, {}, json.dumps({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}).encode()),
    "500": lambda n: (500, {}, json.dumps({"type": "error", "error": {"type": "api_error", "message": "boom"}}).encode()),
    "502 html": lambda n: (502, {}, b"<html>bad gateway</html>"),
    "malformed json": lambda n: (200, {}, b'{"type": "message", "content": [{"type": "te'),
    "one line instead of notes": lambda n: (200, {}, json.dumps(MSG([{"type": "text", "text": "I'll save detailed handover notes for continuing this work."}])).encode()),
    "empty content": lambda n: (200, {}, json.dumps(MSG([])).encode()),
    "thinking only": lambda n: (200, {}, json.dumps(MSG([{"type": "thinking", "thinking": ""}], "max_tokens")).encode()),
    "truncated text": lambda n: (200, {}, json.dumps(MSG([{"type": "text", "text": "PARTIAL"}], "max_tokens")).encode()),
    "not a message": lambda n: (200, {}, json.dumps({"type": "ping"}).encode()),
    "connection dropped": lambda n: "drop",
    "too slow": lambda n: "slow",
}
REJECTED = {"400": lambda n: (400, {}, json.dumps({"type": "error", "error": {"type": "invalid_request_error", "message": "bad"}}).encode()),
            "401": lambda n: (401, {}, json.dumps({"type": "error", "error": {"type": "authentication_error", "message": "no"}}).encode())}

def run_case(port, fault, fail_attempts):
    attempts, sent = [], []
    class Up(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            last = body["messages"][-1]["content"]
            if body["model"] == "claude-haiku-4-5":
                n = len(attempts) + 1; attempts.append(n)
                r = fault(n) if n <= fail_attempts else (200, {}, json.dumps(GOOD).encode())
                if r == "drop": self.connection.close(); return
                if r == "slow": time.sleep(2); r = (200, {}, json.dumps(GOOD).encode())
                status, hdrs, out = r
            else:
                sent.append(body["messages"]); status, hdrs, out = 200, {}, json.dumps(MSG([{"type": "text", "text": "ok"}])).encode()
            try:
                self.send_response(status); [self.send_header(k, v) for k, v in hdrs.items()]; self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)
            except OSError: pass
    srv = ThreadingHTTPServer(("127.0.0.1", port), Up); threading.Thread(target=srv.serve_forever, daemon=True).start()
    env = {**os.environ, "PRECOMPACT_UPSTREAM": f"http://127.0.0.1:{port}", "PRECOMPACT_LISTEN": f"127.0.0.1:{port + 1}", "PRECOMPACT_WINDOW": "4000", "PRECOMPACT_SUMMARY_BACKOFF": "0.05", "PRECOMPACT_SUMMARY_TIMEOUT": "1", "PRECOMPACT_SUMMARY_COOLDOWN": "3600", "PRECOMPACT_METRICS": "1", "PRECOMPACT_LOG": f"/tmp/faults-{port}.log"}
    open(f"/tmp/faults-{port}.log", "w").close(); proxy = subprocess.Popen(["target/release/precompact"], env=env); time.sleep(0.5)
    try:
        def call(msgs):
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port + 1}/v1/messages", json.dumps({"model": "m", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})).read()
        msgs = [{"role": "user", "content": "task " + "x" * 400}]
        for i in range(14):
            call(msgs)
            msgs += [{"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"c": "x" * 400}}]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "y" * 400}]}]
            time.sleep(0.05)
        time.sleep(12 if fail_attempts else 2)  # let every attempt and backoff finish
        call(msgs)
        time.sleep(0.2); margins = [json.loads(l.split("precompact-metric ", 1)[1])["m"] for l in open(f"/tmp/faults-{port}.log") if '"event":"margin"' in l]
        return attempts, json.dumps(sent[-1]), len(sent[-1]) == len(msgs), margins
    finally:
        proxy.kill(); srv.shutdown()

port = 18950
for name, fault in RETRYABLE.items():
    port += 4
    attempts, last, unchanged, _ = run_case(port, fault, 2)  # passes after two failures
    assert attempts[:3] == [1, 2, 3] and "GOODSUMMARY" in last, f"{name}: a passing fault was not retried to a good summary: {len(attempts)} attempts"
    port += 4
    attempts, last, unchanged, margins = run_case(port, fault, 99)  # never passes
    assert 1 < len(attempts) <= 5, f"{name}: retries not bounded: {len(attempts)} attempts"
    assert "GOODSUMMARY" not in last and "PARTIAL" not in last and unchanged, f"{name}: a bad summary was applied or the session changed"
    assert any(m["why"] == "failed" for m in margins) and all(0 <= m["value"] <= 3 for m in margins), f"{name}: a failed summary did not widen the margin within its bounds: {margins}"
for name, fault in REJECTED.items():
    port += 4
    attempts, last, unchanged, _ = run_case(port, fault, 99)
    assert len(attempts) == 1 and unchanged and "GOODSUMMARY" not in last, f"{name}: a rejected request was retried or the session changed"
print("ok")
