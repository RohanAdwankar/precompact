"""Copy a finished run into demo6/recordings/<label> with what video.py needs: terminal output, game snapshots, finish time and compaction spans.
usage: uv run python demo6/pin.py native|proxy <label>"""
import glob, json, os, shutil, sys
from datetime import datetime
from pathlib import Path
arm, label = sys.argv[1:3]
root = Path(__file__).resolve().parent; src, dst = root / "runs" / label, root / "recordings" / label
shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
summary = json.load(open(src / "summary.json")); t0 = summary["start_wall"]
snaps = [json.loads(l) for l in open(src / "log.jsonl")]
won = next((s["t"] - t0 for s in snaps if s["to"] == json.load(open(root / "maze.json"))["exit"]), None)   # when the diamond entered the inventory
spans = []
if arm == "native":
    ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
    recs = [json.loads(l) for l in open(max(glob.glob(os.path.expanduser(f"~/.claude/projects/*{label}-work/*.jsonl")), key=os.path.getmtime))]
    spans = [(ts(r["timestamp"]) - t0 - r["compactMetadata"]["durationMs"] / 1000, ts(r["timestamp"]) - t0) for r in recs if r.get("subtype") == "compact_boundary" and "compactMetadata" in r]
else:
    start = None
    for t, msg in (json.loads(l) for l in open(src / "proxy.jsonl") if l.strip()):
        if "compacting conversation" in msg: start = t
        elif "compacted conversation" in msg and start is not None: spans.append((start, t)); start = None
for f in ("raw.jsonl", "summary.json"): shutil.copy(src / f, dst)
(dst / "log.jsonl").write_text("\n".join(json.dumps({**s, "t": round(s["t"] - t0, 2)}) for s in snaps))
json.dump({"won": won, "spans": spans, "prompt_sent_at": summary["prompt_sent_at"], "end": summary["end"], "finished": summary["finished"], "commands": len(snaps), "steps": len(snaps), "wrong_turns": sum(1 for s in snaps if not s["right"])}, open(dst / "result.json", "w"))
print(label, "won at", won and round(won), "commands", len(snaps), "spans", [(round(a), round(b)) for a, b in spans])
