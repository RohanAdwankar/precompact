"""Animates per-turn latency from bench/results-{native,proxy}.json. usage: uv run --with matplotlib --with pillow python bench/gif.py out.gif"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

arms = {a: json.load(open(f"bench/results-{a}.json"))["rows"] for a in ("native", "proxy")}
titles = {"native": "Claude Code native autocompact", "proxy": "through precompact"}
n, top = len(arms["native"]), max(r["secs"] for rows in arms.values() for r in rows) * 1.1
fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True)

def draw(k):
    for ax, (arm, rows) in zip(axes, arms.items()):
        ax.clear()
        shown = rows[: k + 1]
        blocked = [i > 0 and r["native_compactions"] > rows[i - 1]["native_compactions"] for i, r in enumerate(shown)]
        ax.bar(range(len(shown)), [r["secs"] for r in shown], color=["black" if b else "#bbbbbb" for b in blocked], width=0.8)
        ax.set_xlim(-1, n); ax.set_ylim(0, top)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        ax.set_xlabel("turn")
        total = sum(r["secs"] for r in shown)
        ax.set_title(f"{titles[arm]}\ntotal {total:.0f}s, slowest turn {max(r['secs'] for r in shown):.1f}s, blocked turns {sum(blocked)}", fontsize=10)
    axes[0].set_ylabel("seconds per turn")
    fig.text(0.5, 0.01, "Real claude -p, 39 turns, 160k window, one run per arm. Black bars: turns that blocked on native compaction.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))

frames = list(range(n)) + [n - 1] * 12
FuncAnimation(fig, lambda i: draw(frames[i]), frames=len(frames)).save(sys.argv[1], writer=PillowWriter(fps=8))
