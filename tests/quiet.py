"""The proxy runs in the user's terminal next to Claude Code, so it must print nothing and must not keep trying summaries that cannot help.
Invariants: no summary is attempted while the compactable prefix is too small or the context is below the start floor; after a failed summary at most one attempt group per growth step; stdout and stderr stay empty whatever happens, diagnostics go to the log file."""
import json, os, subprocess, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MSG = lambda t: {"type": "message", "role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": t}]}
MAINS = []  # estimated tokens of every ordinary request the fake upstream received in the last run
LIMIT = 4000  # tokens (PRECOMPACT_WINDOW with fraction 1); a token is about 4 characters

def run(port, summary_status, steps, extra_env=None, starts=None, headers_of=lambda n: {}):
    """steps: list of message lists, one request each. returns (summary request count, stdout, stderr, log text)"""
    summaries, last = [], [0]
    MAINS.clear()
    status_of = summary_status if callable(summary_status) else (lambda n: summary_status)
    class Up(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            if body["model"] == "claude-haiku-4-5":
                summaries.append(1); status = status_of(len(summaries)); out = json.dumps(MSG("notes " * 200) if status == 200 else {"type": "error", "error": {"type": "api_error", "message": "boom"}}).encode()
                if starts is not None: starts.append((len(summaries), last[0]))
            else: last[0] = len(json.dumps(body["messages"])) / 4; MAINS.append(last[0]); status, out = 200, json.dumps(MSG("ok")).encode()
            self.send_response(status); [self.send_header(k, v) for k, v in (headers_of(len(summaries)) if body["model"] == "claude-haiku-4-5" else {}).items()]; self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Up); threading.Thread(target=srv.serve_forever, daemon=True).start()
    logf = tempfile.mktemp(); env = {**os.environ, "PRECOMPACT_UPSTREAM": f"http://127.0.0.1:{port}", "PRECOMPACT_LISTEN": f"127.0.0.1:{port + 1}", "PRECOMPACT_WINDOW": str(LIMIT), "PRECOMPACT_SUMMARY_BACKOFF": "0.01", "PRECOMPACT_LOG": logf, **(extra_env or {})}
    p = subprocess.Popen(["target/release/precompact"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE); time.sleep(0.5)
    try:
        for msgs in steps:
            try: urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port + 1}/v1/messages", json.dumps({"model": "m", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})).read()
            except Exception: pass
            time.sleep(0.05)
        time.sleep(1.5)
    finally:
        p.terminate(); out, err = p.communicate(timeout=5); srv.shutdown()
    return len(summaries), out.decode(), err.decode(), open(logf).read() if os.path.exists(logf) else ""

def pair(i, n):  # one tool exchange whose result is n characters
    return [{"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {}}]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "y" * n}]}]
def session(sizes): 
    msgs = [{"role": "user", "content": "task"}]; steps = []
    for i, n in enumerate(sizes): steps.append(list(msgs)); msgs += pair(i, n)
    return steps + [list(msgs)]

# 1. below the start floor nothing is attempted, however fast the context grows
n, out, err, _ = run(18100, 200, session([200] * 10))  # about 500 tokens in all, a eighth of the limit
assert n == 0, f"a summary was attempted below the start floor: {n}"
# 1b. above the floor but with nothing worth summarizing before the last exchange (a huge last result) no summary is attempted, on any of 15 requests
n, out, err, _ = run(18110, 200, [session([100] * 3 + [9000])[-1]] * 15)
assert n == 0, f"a summary was attempted although the prefix before the last exchange is too small: {n}"
# 2. after a failed summary at most one attempt group (5 attempts) per growth step of a twentieth of the limit, however many requests arrive
tokens = lambda m: len(json.dumps(m)) / 4
for port, steps in ((18120, session([1200] * 14)), (18130, session([40] * 60))):
    n, _, _, _ = run(port, 500, steps, {"PRECOMPACT_SUMMARY_COOLDOWN": "0", "PRECOMPACT_START_FLOOR": "0.01"})
    groups = n / 5; growth = (tokens(steps[-1]) - tokens(steps[0])) / (LIMIT / 20)
    assert 0 < groups <= growth + 1, f"{groups:.0f} attempt groups for {growth:.1f} growth steps over {len(steps)} requests: retried without waiting for the context to grow"
# 3. nothing is printed whatever happens (success, failure, skip, malformed request); the log has the diagnostics
for port, status in ((18140, 200), (18150, 500)):
    n, out, err, log = run(port, status, session([1200] * 8) + [[]], {"PRECOMPACT_START_FLOOR": "0.1"})
    assert out == "" and err == "", f"output reached the terminal (status {status}): stdout {out!r} stderr {err!r}"
    assert "listening" in log, "the log file should carry the diagnostics"
# 4. a failure must not delay the next summary after a success: the context is already high at the first request, the first summary group fails,
# the retry after growth succeeds and the context shrinks, and the next summary must start as soon as the normal trigger allows (half the limit), below the context of the failure
starts = []
msgs = [{"role": "user", "content": "task"}] + pair(0, 2000) + pair(1, 12000); steps = [list(msgs)]   # about 3500 tokens (88% of the limit) at the first request
for i in range(2, 60): msgs += pair(i, 40); steps.append(list(msgs))   # then about 50 tokens (1% of the limit) per request
run(18160, lambda n: 500 if n <= 5 else 200, steps, {"PRECOMPACT_SUMMARY_COOLDOWN": "0", "PRECOMPACT_PREDICT": "0"}, starts)
failed_at = max(size for k, size in starts if k <= 5)       # the context when the failing group ran
after = [size for k, size in starts if k > 5]               # summary starts after it: the first succeeds, the next ones come after the context shrank
assert len(after) >= 2, f"no second summary after the success: {starts}"
assert after[0] >= failed_at, "the retry after a failure must wait for the context to grow"
assert min(after[1:]) < failed_at, f"after a success the next summary started at {min(after[1:]):.0f} tokens, above the failure point {failed_at:.0f}: the failure still delays it"
# 5. a summary task that dies (here a malformed retry-after header from the API makes it panic) must not stop later summaries for the session
steps = session([1200] * 14)
n, _, _, _ = run(18170, lambda n: 429 if n == 1 else 200, steps, {"PRECOMPACT_START_FLOOR": "0.3", "PRECOMPACT_PREDICT": "0"}, headers_of=lambda n: {"retry-after": "-1"} if n == 1 else {})
assert n >= 2, f"after the first summary task died no summary was started again: {n} summary requests"
assert min(MAINS[len(MAINS) // 2:]) < max(MAINS) * 0.8, "no summary was ever applied after the first one died"
print("ok")
