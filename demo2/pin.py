"""Copy a finished recording into demo2/recordings/<label> with its finish time and compaction spans, so video.py needs nothing outside the repo.
usage: uv run python demo2/pin.py native|proxy <label>"""
import glob, json, os, shutil, sys
from datetime import datetime
from pathlib import Path
arm, label = sys.argv[1:3]
root = Path(__file__).resolve().parent; src, dst = root / "runs" / label, root / "recordings" / label
shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
summary = json.load(open(src / "summary.json"))
done = max(t for t, _ in map(json.loads, open(src / "raw.jsonl")) if t <= summary["end"] - 0.5)  # the last redraw before the session sat idle
spans = []
if arm == "native":
    ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
    recs = [json.loads(l) for l in open(max(glob.glob(os.path.expanduser(f"~/.claude/projects/*{label}-work/*.jsonl")), key=os.path.getmtime))]
    shift = summary["end"] - 4.5 - max(ts(r["timestamp"]) for r in recs if "timestamp" in r)  # the log's clock mapped onto the recording's (the recorder waits ~4.5s of silence)
    spans = [(ts(r["timestamp"]) + shift - r["compactMetadata"]["durationMs"] / 1000, ts(r["timestamp"]) + shift) for r in recs if r.get("subtype") == "compact_boundary" and "compactMetadata" in r]
else:
    start = None
    for t, msg in (json.loads(l) for l in open(src / "proxy.jsonl") if l.strip()):
        if "compacting conversation" in msg: start = t
        elif "compacted conversation" in msg and start is not None: spans.append((start, t)); start = None
for f in ("raw.jsonl", "summary.json"): shutil.copy(src / f, dst)
json.dump({"done": done, "spans": spans, "prompt_sent_at": summary["prompt_sent_at"]}, open(dst / "compactions.json", "w"))
print(label, "done", round(done, 1), "spans", [(round(a), round(b)) for a, b in spans])
