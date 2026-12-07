"""Copy a finished run into recordings/<label> with what video.py needs. usage: uv run python pin.py native|proxy <label>"""
import glob, json, os, re, shutil, sys
from datetime import datetime
from pathlib import Path
arm, label = sys.argv[1:3]
root = Path(__file__).resolve().parent; src, dst = root / "runs" / label, root / "recordings" / label
shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
summary = json.load(open(src / "summary.json")); t0 = summary["start_wall"]
calls = [json.loads(l) for l in open(root / "runs-work" / label / "game" / "log.jsonl")]
snaps = []
for c in calls:
    st = next(l for l in c["out"] if l.startswith("state"))
    kv = dict(p.split("=") for p in st.split()[1:]); y, m, d = map(int, kv["date"].split("-"))
    snaps.append({"t": round(c["t"] - t0, 2), "cmd": c["cmd"], "date": kv["date"], "day": (y - 1950) * 372 + (m - 1) * 31 + d, "money": int(kv["money"]), "loan": int(kv["loan"]), "net": int(kv["net"]),
                  "planes": sum(l.startswith("plane ") for l in c["out"]), "airports": sum(l.startswith("airport ") for l in c["out"]),
                  "towns": {m[1]: [int(m[3]), int(m[4]), int(m[5]), m[2]] for m in (re.match(r"town (\d+) (.+) pop=(\d+) at=(\d+),(\d+)", l) for l in c["out"]) if m}, "ap": {l.split()[1]: [int(v) for v in l.split(" at=")[1].split()[0].split(",")] for l in c["out"] if l.startswith("airport ")}, "routes": sorted({l.split("route=")[1].split()[0] for l in c["out"] if l.startswith("plane ")})})
spans = []
if arm == "native":
    ts = lambda x: datetime.fromisoformat(x.replace("Z", "+00:00")).timestamp()
    d = os.path.expanduser("~/.claude/projects/" + str(root / "runs-work" / label / "work").replace("/", "-").replace(".", "-"))
    recs = [json.loads(l) for f in glob.glob(d + "/*.jsonl") for l in open(f)]
    spans = [(ts(r["timestamp"]) - t0 - r["compactMetadata"]["durationMs"] / 1000, ts(r["timestamp"]) - t0) for r in recs if r.get("subtype") == "compact_boundary" and "compactMetadata" in r and ts(r["timestamp"]) > t0]
else:
    start = None
    for t, msg in (json.loads(l) for l in open(src / "proxy.jsonl") if l.strip()):
        if "compacting conversation" in msg: start = t
        elif "compacted conversation" in msg and start is not None: spans.append((start, t)); start = None
for f in ("raw.jsonl", "summary.json"): shutil.copy(src / f, dst)
(dst / "log.jsonl").write_text("\n".join(json.dumps(s) for s in snaps))
json.dump({"end": snaps[-1]["t"], "final_net": snaps[-1]["net"], "spans": spans, "prompt_sent_at": summary["prompt_sent_at"], "finished": summary["finished"], "calls": len(snaps),
           "cmds": [c["cmd"] for c in calls]}, open(dst / "result.json", "w"))
print(label, "end", round(snaps[-1]["t"]), "net", snaps[-1]["net"], "calls", len(snaps), "spans", [(round(a), round(b)) for a, b in spans])
