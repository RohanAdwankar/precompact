"""Bar chart of native compactions per run for the Terminal-Bench 4.0 hard probe. usage: uv run --with matplotlib python plot.py RESULTS.json OUT.png
RESULTS.json comes from collect.py; a run still in progress is drawn hatched and labelled partial, never as zero."""
import json, statistics, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = json.load(open(sys.argv[1]))

done = [r for r in rows if r["state"] == "finished"]
import textwrap
fig, ax = plt.subplots(figsize=(11, 6), dpi=150)
labels = []
for i, r in enumerate(rows):
    if r["state"] == "finished":
        ax.bar(i, r["compactions"], 0.55, color="#222222")
        ax.text(i, r["compactions"] + 0.08, str(r["compactions"]), ha="center", va="bottom", fontsize=10)
        solved = {1.0: "solved", 0.0: "not solved", None: "result unavailable"}.get(r["reward"], "reward %s" % r["reward"])
        labels.append(f'{r["task"]}\n{r["messages"]} messages, {r["agent_seconds"] / 60:.0f} min\n{solved}')
    else:
        el = r.get("elapsed_seconds")
        ax.bar(i, 0.4, 0.55, color="white", edgecolor="#222222", hatch="////", linewidth=0.8)
        ax.text(i, 0.5, "partial: still running" + (f"\n{el / 3600:.1f} h so far" if el else ""), ha="center", va="bottom", fontsize=8)
        labels.append(f'{r["task"]}\nnot finished')
ax.axhline(3, color="#888888", linestyle="--", linewidth=1)
ax.text(-0.45, 3.07, "gate: median of 3 compactions per run", ha="left", va="bottom", fontsize=8, color="#555555")
med = statistics.median(r["compactions"] for r in done)
ax.set_xticks(range(len(rows))); ax.set_xticklabels(labels, fontsize=8)
ax.set_ylim(0, 5.2); ax.set_ylabel("native compactions in the run")
for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
sub = (f"claude code via harbor 0.28.0 (claude -p, unmodified), claude-sonnet-5-5, native compaction only (no precompact arm), window 50000 (compacts at about 66k tokens), n=1 per task, 8 h task limit. "
       f"{len(done)} of {len(rows)} runs finished, median {med:g} compactions. tasks: the 6 with the largest expert time estimate that fit the run box. result unavailable: harbor docker rejected that task's verifier network mode.")
fig.text(0.07, 0.95, "terminal-bench 4.0 (harbor), hard tasks: native compactions per run", fontsize=12, va="top")
fig.text(0.07, 0.915, textwrap.fill(sub, 150), fontsize=7.5, va="top", color="#333333")
fig.subplots_adjust(left=0.07, right=0.97, bottom=0.2, top=0.8)
fig.savefig(sys.argv[2])
