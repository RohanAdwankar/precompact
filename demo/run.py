"""One real claude -p run of the phase cube task. usage: uv run python demo/run.py native|proxy <run-id> [window]
Writes demo/runs/<arm>-<id>/{events.json,summary.json,frames/}. The proxy arm needs target/release/precompact built."""
import json, os, shutil, subprocess, sys, threading, time
from pathlib import Path

arm, rid = sys.argv[1], sys.argv[2]
window = sys.argv[3] if len(sys.argv) > 3 else "60000"
root = Path(__file__).resolve().parent
run = root / "runs" / f"{arm}-{rid}"; work = run / "work"
shutil.rmtree(run, ignore_errors=True); (run / "frames").mkdir(parents=True)
subprocess.run(["rsync", "-a", "--exclude", "node_modules", "--exclude", ".git", "--exclude", "out", "--exclude", ".next", "--exclude", "demo", f"{Path.home()}/phase/", f"{work}/"], check=True)
shutil.copy(root / "SPEC.md", work); shutil.copy(root / "render.py", work)
(work / "node_modules").symlink_to(Path.home() / "phase/node_modules")
env = {**os.environ, "CLAUDE_CODE_AUTO_COMPACT_WINDOW": window}
proxy = None
if arm == "proxy":
    env |= {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8899", "DISABLE_AUTO_COMPACT": "1"}
    proxy = subprocess.Popen([str(root.parent / "target/release/precompact")], env={**os.environ, "PRECOMPACT_WINDOW": window}, stderr=open(run / "proxy.log", "w"))
    time.sleep(1)

events, start, done, snaps = [], time.time(), False, []
def snapshotter():  # render the work in progress whenever the animation code changes
    last = 0
    while not done:
        f = work / "cube/main.js"
        if f.exists() and f.stat().st_mtime > last and f.stat().st_size > 200:
            last = f.stat().st_mtime; t = round(time.time() - start)
            subprocess.run(["python3", "render.py", "4.2"], cwd=work, capture_output=True)
            if (work / "shots/t4.2.png").exists():
                shutil.copy(work / "shots/t4.2.png", run / "frames" / f"wip-{t:04d}.png"); snaps.append(t)
        time.sleep(4)
threading.Thread(target=snapshotter, daemon=True).start()

p = subprocess.Popen(["claude", "-p", (root / "task.txt").read_text(), "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"],
                     cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
for line in p.stdout:
    try: e = json.loads(line)
    except ValueError: continue
    t = round(time.time() - start, 1); kind = e.get("type")
    if kind == "assistant":
        for b in e["message"]["content"]:
            if b["type"] == "tool_use":
                inp = b["input"]; events.append({"t": t, "kind": "tool", "name": b["name"], "arg": str(inp.get("file_path") or inp.get("command") or inp.get("pattern") or "")[:70]})
    elif kind == "system" and e.get("subtype") == "compact_boundary":
        events.append({"t": t, "kind": "compact", "ms": e.get("compact_metadata", e.get("compactMetadata", {})).get("duration_ms") or e.get("compactMetadata", {}).get("durationMs")})
    elif kind == "result":
        events.append({"t": t, "kind": "result", "text": e.get("result", "")[:200], "usage": e.get("usage")}); result = e
wall = round(time.time() - start, 1); p.wait(); done = True
if proxy: proxy.kill()
for t in (0.5, 2.0, 3.2, 5.5, 8.0, 10.5, 12.5, 14.0):
    subprocess.run(["python3", "render.py", str(t)], cwd=work, capture_output=True)
    if (work / f"shots/t{t}.png").exists(): shutil.copy(work / f"shots/t{t}.png", run / "frames" / f"final-{t}.png")
sid = result.get("session_id") if events else None
log = next(Path.home().joinpath(".claude/projects").glob(f"*/{sid}.jsonl"), None) if sid else None
summary = {"arm": arm, "run": rid, "window": window, "wall_secs": wall, "compactions": sum(e["kind"] == "compact" for e in events),
           "compact_ms": [e["ms"] for e in events if e["kind"] == "compact"], "tool_calls": sum(e["kind"] == "tool" for e in events),
           "cube_exists": (work / "cube/index.html").exists(), "native_boundaries_in_log": log.read_text().count('"compact_boundary"') if log else None}
(run / "events.json").write_text(json.dumps(events, indent=1)); (run / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary))
