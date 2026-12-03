"""Head-to-head: native Claude Code autocompact (arm native) vs precompact (arm proxy), real claude -p.
usage: uv run python bench/headtohead.py native|proxy [window] [proxy_window]"""
import json, os, random, shutil, subprocess, sys, tempfile, time
from pathlib import Path

arm, window, proxy_window = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "80000", sys.argv[3] if len(sys.argv) > 3 else "120000"
TURNS, SECRET, KEY = 36, "ZEBRA-4417", "KEY-9083"
work = Path(tempfile.mkdtemp(prefix=f"h2h-{arm}-"))
random.seed(1)
words = ["".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=random.randint(3, 9))) for _ in range(3000)]
for i in range(TURNS):
    note = f" NOTE the deploy key is {KEY}." if i == 4 else ""
    (work / f"f{i}.txt").write_text(f"ALPHA{i}{note} " + " ".join(random.choices(words, k=2800)))

env = {**os.environ, "CLAUDE_CODE_AUTO_COMPACT_WINDOW": window}
proxy = None
if arm == "proxy":
    env["ANTHROPIC_BASE_URL"] = "http://127.0.0.1:8899"
    env["DISABLE_AUTO_COMPACT"] = "1"  # Claude Code counts its own local history, so its native compaction would fire regardless
    proxy = subprocess.Popen(["target/release/precompact"], env={**os.environ, "PRECOMPACT_WINDOW": proxy_window}, stderr=open(work / "proxy.log", "w"))
    time.sleep(1)

sid, rows = None, []
def ask(prompt):
    global sid
    t = time.time()
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--dangerously-skip-permissions", *(["--resume", sid] if sid else [])],
                       cwd=work, env=env, capture_output=True, text=True)
    secs = round(time.time() - t, 1)
    d = json.loads(r.stdout); sid = d["session_id"]
    log = next(Path.home().joinpath(".claude/projects").glob(f"*/{sid}.jsonl"))
    rows.append({"turn": len(rows), "secs": secs, "native_compactions": log.read_text().count('"compact_boundary"'), "result": d["result"][:80]})
    print(rows[-1], flush=True)

try:
    ask(f"Remember this secret code: {SECRET}. Reply with ok.")
    for i in range(TURNS):
        ask(f"Document f{i}.txt follows. Reply with only its first word.\n\n" + (work / f"f{i}.txt").read_text())
    ask("What secret code did I ask you to remember at the start? Reply with the code only.")
    ask("What was the deploy key mentioned in the note inside document f4.txt? Reply with the key only.")
finally:
    if proxy:
        proxy.kill()
out = {"arm": arm, "window": window, "proxy_window": proxy_window if proxy else None, "rows": rows, "recall_secret": SECRET in rows[-2]["result"], "recall_key": KEY in rows[-1]["result"]}
Path(f"bench/results-{arm}.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != "rows"}))
if proxy:
    print(Path(work / "proxy.log").read_text()[-1500:])
