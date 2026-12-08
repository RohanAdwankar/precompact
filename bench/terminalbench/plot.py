"""Wallclock chart for the original Terminal-Bench pilot: native vs precompact per task, plus totals and median. usage: uv run --with matplotlib python plot.py SUMMARY.json OUT.png"""
import json, statistics, sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

res = json.load(open(sys.argv[1]))
tasks = sorted(res, key=lambda t: -res[t]["native"][0])
COL = {"native": "#222222", "proxy": "#aaaaaa"}
NAME = {"native": "claude code", "proxy": "claude code + precompact"}
fig = plt.figure(figsize=(14, 7), dpi=150)
ax = fig.add_axes([0.06, 0.32, 0.64, 0.52])
for i, arm in enumerate(("native", "proxy")):
    xs = [j + (i - 0.5) * 0.38 for j in range(len(tasks))]
    ax.bar(xs, [res[t][arm][0] for t in tasks], 0.38, color=COL[arm], label=NAME[arm])
    for x, t in zip(xs, tasks):
        s, ok, to = res[t][arm]
        ax.text(x, s * 1.08, f"{s}{'*' if to else ''}", ha="center", va="bottom", fontsize=7)
ax.set_yscale("log"); ax.set_ylim(20, 9000)
yn = lambda t, a: "yes" if res[t][a][1] else "no"
wrap = lambda t: "\n".join(textwrap.wrap(t, 11, break_long_words=False, break_on_hyphens=True))
ax.set_xticks(range(len(tasks))); ax.set_xticklabels([f"{wrap(t)}\nresolved\nnative: {yn(t, 'native')}\nprecompact: {yn(t, 'proxy')}" for t in tasks], fontsize=7)
ax.set_ylabel("agent wallclock, seconds (log scale)")
ax.legend(frameon=False, loc="upper right", fontsize=8)
tot = lambda arm, skip=(): sum(res[t][arm][0] for t in res if t not in skip)
skip = tuple(t for t in res if res[t]["native"][2] or res[t]["proxy"][2])
rows = [("total, 10 tasks", tot("native"), tot("proxy")), (f"total without the\n{len(skip)} timeout tasks", tot("native", skip), tot("proxy", skip)),
        ("median per task", statistics.median(res[t]["native"][0] for t in res), statistics.median(res[t]["proxy"][0] for t in res))]
ax2 = fig.add_axes([0.76, 0.32, 0.22, 0.52])
for k, (lab, n, p) in enumerate(rows):
    for i, v in enumerate((n, p)):
        ax2.bar(k + (i - 0.5) * 0.38, v, 0.38, color=COL[("native", "proxy")[i]])
        ax2.text(k + (i - 0.5) * 0.38, v + 80, f"{v:g}s", ha="center", va="bottom", fontsize=7)
    ax2.text(k, -250, f"{(1 - p / n) * 100:.0f}% lower", ha="center", va="top", fontsize=7.5)
ax2.set_xticks(range(3)); ax2.set_xticklabels([r[0] for r in rows], fontsize=7.5)
ax2.tick_params(axis="x", pad=18); ax2.set_ylabel("seconds"); ax2.set_ylim(0, 7000)
for a in (ax, ax2):
    for s in ("top", "right"): a.spines[s].set_visible(False)
nres = lambda arm: sum(res[t][arm][1] for t in res)
fig.text(0.06, 0.96, "original terminal-bench (241 tasks, tb cli), not terminal-bench 4.0: agent wallclock per task, native vs precompact", fontsize=12, va="top")
setup = (f"10 tasks drawn with a fixed seed (medium and hard), claude code with haiku 4.5, native compaction against precompact, n=1 per arm per task, 50k compaction window, 1800 s agent timeout. "
         f"resolved: {nres('native')} of 10 native, {nres('proxy')} of 10 precompact. * = hit the 1800 s agent timeout.")
fig.text(0.06, 0.92, textwrap.fill(setup, 190), fontsize=8, va="top", color="#333333")
conf = ("caveats: one run per arm per task, so the spread between runs of the same arm is unknown. the total is dominated by two timeouts: fibonacci-server native hit the timeout although its tests passed (precompact 57 s), and train-fasttext timed out in both arms "
        "(its native bar is a rerun after the runner died; the first native run has no result). precompact was slower on tree-directory-parser, sparql-university and organization-json-generator. resolved differs on train-bpe-tokenizer (native yes, precompact no) and "
        "fix-code-vulnerability (native no, precompact yes). whether compaction actually fired in each run was not recorded: most of these tasks are short. not an official score.")
fig.text(0.06, 0.09, textwrap.fill(conf, 215), fontsize=7.2, va="top", color="#333333")
fig.savefig(sys.argv[2])
