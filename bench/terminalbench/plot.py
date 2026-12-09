"""Wallclock chart for the original Terminal-Bench pilot. usage: uv run --with matplotlib python plot.py results.json OUT.png"""
import json, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = json.load(open(sys.argv[1]))
res = {}
for r in rows:
    res.setdefault(r["task"], {})[r["arm"]] = (r["agent_seconds"], r["failure_mode"] == "agent_timeout")
tasks = sorted(res, key=lambda t: -res[t]["native"][0])
COL = {"native": "#222222", "precompact": "#aaaaaa"}
fig, ax = plt.subplots(figsize=(13, 5.5), dpi=150)
for i, arm in enumerate(COL):
    xs = [j + (i - 0.5) * 0.38 for j in range(len(tasks))]
    ax.bar(xs, [res[t][arm][0] for t in tasks], 0.38, color=COL[arm], label=arm)
    for x, t in zip(xs, tasks):
        s, to = res[t][arm]
        ax.text(x, s * 1.08, f"{s:.0f}{'*' if to else ''}", ha="center", va="bottom", fontsize=8)
ax.set_yscale("log"); ax.set_ylim(20, 4000)
ax.set_xticks(range(len(tasks)))
ax.set_xticklabels(["\n".join(textwrap.wrap(t, 12, break_long_words=False)) for t in tasks], fontsize=8)
ax.set_ylabel("seconds (log)")
ax.set_title("agent wallclock per task", loc="left", fontsize=13)
ax.legend(frameon=False, loc="upper right")
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(length=0)
fig.tight_layout()
fig.savefig(sys.argv[2])
