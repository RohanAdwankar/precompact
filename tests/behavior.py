"""Runs the proxy against a fake slow upstream and checks async compaction behavior."""
import json, os, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

seen = []
state = {"empty_next": False}

class Up(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        last = body["messages"][-1]["content"]; summarizing = isinstance(last, str) and last.startswith("Stop the work now")
        seen.append((summarizing, body["messages"]))
        if summarizing:
            time.sleep(1.5)
        empty = summarizing and state["empty_next"]
        if empty: state["empty_next"] = False
        # summary requests go to the small model with thinking disabled, or an upstream error comes back
        out = json.dumps({"error": {"message": "wrong thinking value"}} if summarizing and (any(m["role"] == "system" or "output_config" in m for m in body["messages"]) or body.get("thinking") != {"type": "disabled"} or body["model"] != "claude-haiku-4-5") else {"type": "message", "role": "assistant", "stop_reason": "end_turn", "content": [] if empty else [{"type": "text", "text": "SUMMARY " + "notes " * 100 if summarizing else "ok"}]}).encode()
        self.send_response(200); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)

srv = ThreadingHTTPServer(("127.0.0.1", 18901), Up)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, "PRECOMPACT_UPSTREAM": "http://127.0.0.1:18901", "PRECOMPACT_LISTEN": "127.0.0.1:18902", "PRECOMPACT_WINDOW": "4000"}
proxy = subprocess.Popen(["target/release/precompact"], env=env)
time.sleep(0.5)

def call(msgs):
    req = urllib.request.Request("http://127.0.0.1:18902/v1/messages", json.dumps({"model": "m", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})
    t = time.time(); urllib.request.urlopen(req).read(); return time.time() - t

def last_main():  # the last ordinary request; a background summary request may arrive after it
    return [m for summ, m in seen if not summ][-1]

def convo(n):
    msgs = []
    for i in range(n):
        msgs += [{"role": "user", "content": f"q{i} " + "x" * 400}] + ([{"role": "system", "content": [{"type": "text", "text": "env"}], "output_config": {"effort": "medium"}}] if i % 4 == 1 else []) + [{"role": "assistant", "content": f"a{i} " + "y" * 400}]
    return msgs + [{"role": "user", "content": "latest"}]

try:
    lat = [call(convo(n)) for n in range(1, 13)]
    assert max(lat) < 1.0, f"a call blocked on summarization: {lat}"
    assert any(s for s, _ in seen), "no background summary started"
    time.sleep(2)
    full = convo(13)
    call(full)
    sent = last_main()
    assert len(sent) < len(full) and "SUMMARY" in sent[0]["content"], "summary not spliced in"
    assert sent[-1] == full[-1] and sent[1:] == full[len(full) - len(sent) + 1:], "recent messages not preserved verbatim"
    # an agentic session: one user prompt, then only tool_use / tool_result pairs
    def agentic(n):
        msgs = [{"role": "user", "content": "do the task"}]
        for i in range(n):
            if i % 3 == 2: msgs.append({"role": "system", "content": "reminder"})  # a system message must directly precede an assistant message
            msgs += [{"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": "x" * 400}}]},
                     {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "y" * 400}]}]
        return msgs
    for n in range(1, 14): call(agentic(n))
    time.sleep(2)
    call(agentic(14))
    sent = next(m for summ, m in reversed(seen) if not summ)
    assert len(sent) < 33 and "SUMMARY" in sent[0]["content"], "agentic session was not compacted"
    roles = [m["role"] for m in sent if m["role"] != "system"]
    assert all(a != b for a, b in zip(roles, roles[1:])), f"roles stopped alternating: {roles}"
    assert all(b["role"] != "system" or a["role"] == "user" and nxt["role"] == "assistant" for a, b, nxt in zip(sent, sent[1:], sent[2:])), "system message misplaced"
    ids = [b["id"] for m in sent if m["role"] == "assistant" for b in m["content"]]
    assert ids == [b["tool_use_id"] for m in sent[1:] if m["role"] == "user" for b in m["content"]], "tool_use and tool_result no longer pair up"
    call([{"role": "user", "content": "z" * 3_000_000}])  # over axum's default 2MB body limit
    call([{"role": "user", "content": "q0 " + "x" * 400}, {"role": "assistant", "content": "different"}, {"role": "user", "content": "new"}])
    call(full[:1] + [{"role": "assistant", "content": "rewritten"}] + full[2:])
    assert "SUMMARY" not in json.dumps(last_main()), "stale summary applied after history changed"
    # a summary call that comes back empty must be retried, not skipped
    def other(n):
        return [{"role": "user", "content": "other-session " + m["content"]} if m["role"] == "user" else m for m in convo(n)]
    state["empty_next"] = True; before = sum(1 for s, _ in seen if s)
    for n in range(1, 13): call(other(n))
    time.sleep(5)
    call(other(13))
    sent = last_main()
    assert sum(1 for s, _ in seen if s) - before >= 2, "an empty summary response was not retried"
    assert "SUMMARY" in sent[0]["content"], "no summary applied after an empty summary response"
    print("ok")
finally:
    proxy.kill()
