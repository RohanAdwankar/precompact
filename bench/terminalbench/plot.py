"""Grouped bar chart of agent wallclock per task, native vs precompact. usage: uv run --with matplotlib python plot.py SUMMARY.json OUT.png"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res = json.load(open(sys.argv[1]))
tasks = sorted(res, key=lambda t: -res[t]["native"][0])
fig, ax = plt.subplots(figsize=(11, 5), dpi=150)
for i, (arm, color) in enumerate((("native", "#222222"), ("proxy", "#aaaaaa"))):
    xs = [j + (i - 0.5) * 0.38 for j in range(len(tasks))]
    ax.bar(xs, [res[t][arm][0] for t in tasks], 0.38, color=color, label="claude code" if arm == "native" else "claude code + precompact")
    for x, t in zip(xs, tasks):
        s, ok, to = res[t][arm]
        ax.text(x, s * 1.08, f"{s}s" + ("*" if to else ""), ha="center", va="bottom", fontsize=7)
ax.set_yscale("log"); ax.set_ylim(20, 6000)
ax.set_xticks(range(len(tasks))); ax.set_xticklabels(tasks, rotation=25, ha="right", fontsize=8)
ax.set_ylabel("agent wallclock, seconds (log scale)")
ax.set_title("original terminal-bench pilot, n=1 per arm per task, haiku, 1800s agent timeout", loc="left", fontsize=10)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc="upper right")
fig.text(0.01, 0.01, "* hit the 1800s agent timeout. fibonacci-server native passed its tests anyway. train-fasttext native is the rerun after the runner died.", fontsize=7)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(sys.argv[2])
