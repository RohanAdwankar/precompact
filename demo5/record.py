"""Run one real interactive Claude Code session in a terminal and record everything it prints, with timestamps.
usage: uv run --with pyte python demo2/record.py native|proxy <label> [window] [prompt-file]
Writes demo2/runs/<label>/{raw.jsonl,proxy.jsonl,summary.json}; the session works in /tmp/precompact-runs/<label>/work. The proxy arm needs target/release/precompact built."""
import base64, fcntl, glob, json, os, pty, select, shutil, struct, subprocess, sys, termios, threading, time
from pathlib import Path
import pyte

arm, label = sys.argv[1], sys.argv[2]
window = sys.argv[3] if len(sys.argv) > 3 else "60000"
max_secs = int(sys.argv[4]) if len(sys.argv) > 4 else 2400
trigger = sys.argv[5] if len(sys.argv) > 5 else None  # proxy arm: compact when the real context reaches this many tokens
root = Path(__file__).resolve().parent
prompt = (root / "prompt.txt").read_text().strip()
run = root / "runs" / label; work = Path("/tmp/precompact-runs") / label / "work"  # outside any repo, so the session sees only the pelican project
shutil.rmtree(run, ignore_errors=True); shutil.rmtree(work.parent, ignore_errors=True); run.mkdir(parents=True); shutil.copytree(root / "start", work)
sim = work.parent / "sim"; sim.mkdir(); shutil.copy(root / "migrate", sim / "migrate"); shutil.copy(root / "files.json", sim / "files.json"); shutil.copytree(root / "repo_src", sim / "repo_src"); shutil.copytree(root / "repo_src", work / "repo"); (work / "migrate").symlink_to(sim / "migrate")
COLS, ROWS = 100, 34
env = {**{k: v for k, v in os.environ.items() if not k.startswith("CLAUDE") or k == "CLAUDE_CODE_OAUTH_TOKEN"}, "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": window, "TERM": "xterm-256color", "COLUMNS": str(COLS), "LINES": str(ROWS)}
start = start_wall = time.time()  # t=0 of every timestamp in the recording
proxy_log, proxy = [], None
if arm == "proxy":
    # precompact keeps the context under the window, so Claude Code is told its window is large: it never compacts itself and never warns that context is low
    env |= {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8899", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "1000000", "ENABLE_TOOL_SEARCH": "true"}  # a custom base url turns deferred tool loading off unless asked, which would add tens of thousands of tokens
    proxy = subprocess.Popen([str(root.parent / "target/release/precompact")], env={**os.environ, "PRECOMPACT_WINDOW": trigger or window, **({"PRECOMPACT_FRACTION": "1"} if trigger else {})}, stderr=subprocess.PIPE, text=True)
    threading.Thread(target=lambda: [proxy_log.append((time.time() - start, l.strip())) for l in proxy.stderr], daemon=True).start()
    time.sleep(1)

screen = pyte.Screen(COLS, ROWS); stream = pyte.ByteStream(screen)
master, slave = pty.openpty(); fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
raw = []
child = subprocess.Popen(["claude", "--dangerously-skip-permissions"], cwd=work, env=env, stdin=slave, stdout=slave, stderr=slave, start_new_session=True, close_fds=True)
os.close(slave)
def reader():
    while True:
        r, _, _ = select.select([master], [], [], 0.2)
        if r:
            try: data = os.read(master, 65536)
            except OSError: return
            if not data: return
            raw.append((round(time.time() - start, 3), data)); stream.feed(data)
        elif child.poll() is not None: return
threading.Thread(target=reader, daemon=True).start()
threading.Thread(target=lambda: [((run / 'screen.txt').write_text('\n'.join(screen.display)), time.sleep(2)) for _ in iter(int, 1)], daemon=True).start()
text = lambda: "\n".join(screen.display)
send = lambda b: os.write(master, b if isinstance(b, bytes) else b.encode())

def wait_for(pred, timeout, what):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred(): return
        time.sleep(0.3)
    raise SystemExit(f"timeout waiting for {what}:\n{text()}")

# get past any startup dialogs, then wait for the empty input box
def ready():
    t = text()
    if "Yes, I trust this folder" in t: send("\x1b[B"); time.sleep(0.4); send("\r"); time.sleep(2); return False
    if "Yes, I accept" in t: send("\x1b[B"); time.sleep(0.4); send("\r"); time.sleep(2); return False
    return "? for shortcuts" in t or "bypass permissions" in t
wait_for(ready, 60, "the input box")
time.sleep(1)
t_prompt = time.time() - start
for ch in prompt: send(ch); time.sleep(0.012)
time.sleep(0.4); send("\r")
t_sent = time.time() - start

def session_log():
    fs = [f for f in glob.glob(os.path.expanduser(f"~/.claude/projects/*{label}-work/*.jsonl")) if os.path.getmtime(f) > start_wall]
    return max(fs, key=os.path.getmtime, default=None)
def finished():
    f = session_log()
    if not f: return False
    last = None
    for line in open(f):
        x = json.loads(line)
        if x.get("type") == "assistant": last = x
    return bool(last) and last["message"].get("stop_reason") in ("end_turn", "stop_sequence") and time.time() - os.path.getmtime(f) > 4
try: wait_for(finished, max_secs, "the session to finish"); finished_ok = True
except SystemExit: finished_ok = False
end = time.time() - start
time.sleep(2); send("\x03"); time.sleep(0.5); send("\x03"); time.sleep(1)
if child.poll() is None: child.terminate()
if proxy: proxy.terminate()
compactions = open(session_log()).read().count('"compact_boundary"')
shutil.copy(sim / "log.jsonl", run / "log.jsonl") if (sim / "log.jsonl").exists() else None
(run / "raw.jsonl").write_text("\n".join(json.dumps([t, base64.b64encode(d).decode()]) for t, d in raw))
(run / "proxy.jsonl").write_text("\n".join(json.dumps(x) for x in proxy_log))
summary = {"start_wall": start_wall, "finished": finished_ok, "arm": arm, "label": label, "window": window, "prompt": prompt, "prompt_sent_at": round(t_sent, 1), "end": round(end, 1), "native_compactions": compactions, "cols": COLS, "rows": ROWS}
(run / "summary.json").write_text(json.dumps(summary)); print(json.dumps(summary))
