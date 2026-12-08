"""One run of the controlled latency replay. usage: uv run python run.py OUTDIR ARM RUN_ID [TURNS]   ARM = native | proxy
see PREREGISTRATION.md; the claude process gets a fresh config dir and an empty working directory."""
import json, os, random, re, shutil, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
out, arm, run_id = sys.argv[1], sys.argv[2], sys.argv[3]
TURNS = int(sys.argv[4]) if len(sys.argv) > 4 else 60
USER_BLOCKS = os.environ.get("USER_BLOCKS") == "1"  # condition D: the block text is pasted into the user message, one api request per turn, no tool use
HEX = int(os.environ.get("BLOCK_HEX", "0"))  # 0: the original text blocks; N: blocks of N hex characters (condition B, fast context growth)
BIN = os.environ.get("PC_BIN", os.path.expanduser("~/precompact-readme/target/release/precompact"))
token = re.search(r"^CLAUDE_CODE_OAUTH_TOKEN=(.*)$", open(os.path.expanduser("~/.config/oxroute/env")).read(), re.M).group(1).strip("'\"")
d = f"{out}/{run_id}-{arm}"; os.makedirs(d, exist_ok=True)
work = tempfile.mkdtemp(dir=os.path.expanduser("~/.local/share/oxroute/tmp"), prefix="latency-")
os.makedirs(f"{work}/blocks")
answers = {}
for i in range(60):
    rng = random.Random(1000 + i)
    words = ["".join(rng.choice("bcdfghjklmnprstvwz") + rng.choice("aeiou") + rng.choice("bcdfghjklmnprstvwz") for _ in range(rng.randint(1, 3))) for _ in range(1800)]
    answers[i] = str(rng.randint(100, 999))
    lines = [" ".join(words[j:j + 12]) for j in range(0, len(words), 12)]
    if HEX: lines = ["".join(rng.choice("0123456789abcdef") for _ in range(64)) for _ in range(HEX // 64)]  # fast-growth condition: dense hex lines, about 2 characters per token
    open(f"{work}/blocks/block_{i:03d}.txt", "w").write("\n".join(lines) + f"\nANSWER: {answers[i]}\n")
env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "CLAUDE_CODE_OAUTH_TOKEN": token, "CLAUDE_CONFIG_DIR": f"{work}/.claude", "ENABLE_TOOL_SEARCH": "true", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
proxy = None
if arm == "proxy":
    port = str(9000 + random.randint(0, 900))
    penv = dict(os.environ, PRECOMPACT_WINDOW=os.environ.get("PC_LIMIT", "67000"), PRECOMPACT_FRACTION="1", PRECOMPACT_LISTEN=f"127.0.0.1:{port}", PRECOMPACT_METRICS="1")
    proxy = subprocess.Popen([BIN], env=penv, stderr=open(f"{d}/proxy.log", "w"), stdout=subprocess.DEVNULL)
    time.sleep(1)
    env.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{port}", CLAUDE_CODE_AUTO_COMPACT_WINDOW=os.environ.get("PC_CLIENT_WINDOW", "1000000"))
else:
    env["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "50000"
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--model", os.environ.get("CC_MODEL", "claude-haiku-4-5"), "--dangerously-skip-permissions"]
p = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(f"{d}/claude.err", "w"), text=True, bufsize=1)
load = []  # machine load while the run is going: (t, 1-min load average, MemAvailable MB), every 5 s; a run with load above 4 is flagged as contaminated in the analysis
def sample():
    while True:
        load.append((time.time(), float(open("/proc/loadavg").read().split()[0]), int([l for l in open("/proc/meminfo") if l.startswith("MemAvailable")][0].split()[1]) // 1024)); time.sleep(5)
threading.Thread(target=sample, daemon=True).start()
events = []  # (t, event)
lock = threading.Lock()
def reader():
    for line in p.stdout:
        t = time.time()
        try: e = json.loads(line)
        except Exception: continue
        with lock: events.append((t, e))
threading.Thread(target=reader, daemon=True).start()
turns = []
for i in range(TURNS):
    if USER_BLOCKS: msg = f"Data block {i}:\n" + open(f"{work}/blocks/block_{i:03d}.txt").read() + "\nReply with only the number after ANSWER on the last line of the block above."
    else: msg = f"Run `cat blocks/block_{i:03d}.txt` and reply with only the number after ANSWER on its last line."
    with lock: start_idx = len(events)
    t_send = time.time()
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": msg}]}}) + "\n"); p.stdin.flush()
    result = None
    while time.time() - t_send < 600:
        with lock: new = events[start_idx:]
        result = next((x for x in new if x[1].get("type") == "result"), None)
        if result: break
        time.sleep(0.05)
    with lock: new = events[start_idx:]
    first = next((t for t, e in new), None)
    tok = next((t for t, e in new if e.get("type") == "stream_event" and (e.get("event") or {}).get("type") == "content_block_delta"), None)
    sysev = [(t - t_send, e.get("subtype"), (e.get("compact_metadata") or e.get("compactMetadata") or {})) for t, e in new if e.get("type") == "system" and e.get("subtype") not in ("init", "hook_started", "hook_response")]
    turns.append({"i": i, "t_send": t_send, "ttfb_s": first and first - t_send, "ttft_s": tok and tok - t_send, "total_s": result and result[0] - t_send, "timeout": result is None,
                  "answer": (result[1].get("result") or "").strip() if result else None, "correct": bool(result) and answers[i] in (result[1].get("result") or ""), "system": sysev})
    if result is None: break
p.stdin.close(); time.sleep(2); p.terminate()
if proxy: proxy.terminate()
reqs = []  # diagnostic: per api request, when it started streaming, when it ended and its token usage (cache hit or write)
cur = None
for t, e in events:
    ev = e.get("event") or {}
    if e.get("type") == "stream_event" and ev.get("type") == "message_start": cur = {"t_start": t, "usage": (ev.get("message") or {}).get("usage")}
    if e.get("type") == "stream_event" and ev.get("type") == "message_stop" and cur: cur["t_stop"] = t; reqs.append(cur); cur = None
json.dump({"arm": arm, "run": run_id, "turns": turns, "requests": reqs, "load": load, "compact_events": [(t, e) for t, e in events if e.get("type") == "system" and "compact" in str(e.get("subtype"))]}, open(f"{d}/run.json", "w"))
shutil.rmtree(work, ignore_errors=True)
print(json.dumps({"arm": arm, "run": run_id, "session_s": round(sum(t["total_s"] or 0 for t in turns), 1), "turns": len(turns), "correct": sum(t["correct"] for t in turns)}))
