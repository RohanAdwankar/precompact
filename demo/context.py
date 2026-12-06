"""Extract the context size over time of a run from its Claude Code session log into demo/results/<arm>-r<id>/context.json.
Each assistant message records the input tokens of its API call, which for the proxy arm is what the model really saw.
usage: uv run python demo/context.py native 2"""
import glob, json, os, sys
from datetime import datetime

arm, rid = sys.argv[1], sys.argv[2]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", f"{arm}-r{rid}")
wall = json.load(open(f"{out}/summary.json"))["wall_secs"]
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
best = None
for f in glob.glob(os.path.expanduser(f"~/.claude/projects/*runs-{arm}-r{rid}-work/*.jsonl")):
    pts = []
    for line in open(f):
        x = json.loads(line); m = x.get("message")
        if x.get("type") == "assistant" and isinstance(m, dict) and m.get("usage"):
            u = m["usage"]; pts.append((ts(x["timestamp"]), u["input_tokens"] + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)))
    if pts and (best is None or abs(pts[-1][0] - pts[0][0] - wall) < abs(best[-1][0] - best[0][0] - wall)): best = sorted(pts)  # the session whose length matches the run
end = best[-1][0]
json.dump([[round(wall + t - end, 1), n] for t, n in best], open(f"{out}/context.json", "w"))
print(arm, rid, [n for _, n in best])
