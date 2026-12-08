"""Analysis fixed in PREREGISTRATION.md. usage: uv run --with matplotlib --with numpy python analyze.py RUNS_DIR OUT_PREFIX"""
import glob, json, os, re, statistics, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

runs_dir, prefix = sys.argv[1], sys.argv[2]
runs = []
for f in sorted(glob.glob(f"{runs_dir}/*/run.json")):
    r = json.load(open(f)); d = os.path.dirname(f)
    turns = r["turns"]; ev = []  # (t_unix, kind)
    group = r["run"].split("-")[1] if r["run"].startswith("c-") else r["arm"]  # condition C compares two proxy builds, the others compare the arms
    ncomp = sum(1 for t, e in r["compact_events"] if e.get("subtype") == "compact_boundary")  # claude code's own compactions, in either arm
    maxload = max((x[1] for x in r.get("load", [])), default=None)
    if r["arm"] == "native":
        ev = [(t, "compaction") for t, e in r["compact_events"] if e.get("subtype") == "compact_boundary"]
        held = []
    else:
        last = 0; prev_sent = None; held = []
        for line in open(f"{d}/proxy.log", errors="ignore"):
            if line.startswith("precompact-metric "):
                x = json.loads(line[len("precompact-metric "):]); last = x["t_ms"] / 1000; m = x["m"]
                if m["event"] == "request":
                    held.append(m["held_ms"])
                    if prev_sent is not None and m["msgs_sent"] < prev_sent: ev.append((last, "swap"))
                    prev_sent = m["msgs_sent"]
                if m["event"] == "summary_dropped": ev.append((last, "dropped"))
    tot = [t["total_s"] if t["total_s"] is not None else float("nan") for t in turns]
    marks = []
    for t in turns:
        a, b = t["t_send"], t["t_send"] + (t["total_s"] or 0)
        marks.append(any(a <= te <= b + 0.5 for te, _ in ev))
    base_idx = [i for i in range(len(turns)) if not any(marks[max(0, i - 1):i + 2])]
    base = statistics.median(tot[i] for i in base_idx) if base_idx else float("nan")
    excess = sum(tot[i] - base for i in range(len(turns)) if marks[i])
    runs.append({"arm": group, "run": r["run"], "native_compactions": ncomp, "maxload": maxload, "contaminated": maxload is not None and maxload > 4, "turns": len(turns), "session": float(np.nansum(tot)), "p95": float(np.nanpercentile(tot, 95)), "max": float(np.nanmax(tot)), "median": float(np.nanmedian(tot)),
                 "ttft_med": float(np.nanmedian([t["ttft_s"] if t["ttft_s"] is not None else np.nan for t in turns])), "events": len(ev), "marks": marks, "excess": excess, "max_held_ms": max(held) if held else None,
                 "held_over_100ms": sum(h > 100 for h in held) if held else None, "dropped": sum(k == "dropped" for _, k in ev), "swaps": sum(k == "swap" for _, k in ev),
                 "correct": sum(t["correct"] for t in turns), "tot": tot})
import re
for r in runs: r["idx"] = re.sub(r"-try\d+$", "", r["run"])
all_runs = runs; runs = [r for r in runs if not r["contaminated"]]  # contaminated runs stay in the table, flagged, and are left out of the intervals
rng = np.random.default_rng(0)
ARMS = sorted({r["arm"] for r in runs}, key=lambda a: (a != "native", a))  # first group is the reference; every other group is compared against it
def boot(key, g=None):
    g = g or ARMS[1]
    n = [r[key] for r in runs if r["arm"] == ARMS[0]]; p = [r[key] for r in runs if r["arm"] == g]
    if not n or not p: return None
    diffs = [np.mean(rng.choice(p, len(p))) - np.mean(rng.choice(n, len(n))) for _ in range(10000)]
    return float(np.mean(p) - np.mean(n)), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))
lines = ["| run | arm | turns | session s | median s | p95 s | max s | median ttft s | claude code compactions | compaction or swap turns | excess s | max held ms | max load | correct |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(all_runs, key=lambda r: (r["idx"], r["arm"])):
    lines.append(f"| {r['run']} | {r['arm']} | {r['turns']} | {r['session']:.0f} | {r['median']:.2f} | {r['p95']:.1f} | {r['max']:.1f} | {r['ttft_med']:.2f} | {r['native_compactions']} | {r['events']} | {r['excess']:.0f} | {r['max_held_ms'] if r['max_held_ms'] is None else round(r['max_held_ms'], 1)} | {r['maxload']}{' (contaminated, excluded)' if r['contaminated'] else ''} | {r['correct']}/{r['turns']} |")
lines.append("")
lines.append(f"reference group {ARMS[0]}; runs per group: " + ", ".join(f"{a} {sum(1 for r in runs if r['arm'] == a)}" for a in ARMS))
for g in ARMS[1:]:
  lines.append(f"### {g} minus {ARMS[0]}")
  for key, name in (("native_compactions", "claude code's own compactions per run"), ("session", "M1 session time s"), ("p95", "M2 p95 turn s"), ("max", "M2 max turn s"), ("excess", "M3 compaction-turn excess s"), ("median", "median turn s")):
    b = boot(key, g); lines.append(f"{name}: {b[0]:+.1f} (95% bootstrap interval {b[1]:+.1f} to {b[2]:+.1f})" if b else f"{name}: needs both groups")
open(prefix + ".md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), dpi=150, sharey=True)
for ax, arm, title in zip(axes, ARMS, ARMS):
    for r in (x for x in runs if x["arm"] == arm):
        ax.plot(range(len(r["tot"])), r["tot"], color="#999999", linewidth=0.8)
        ax.scatter([i for i, m in enumerate(r["marks"]) if m], [r["tot"][i] for i, m in enumerate(r["marks"]) if m], color="#222222", s=14, zorder=3)
    ax.set_title(title, fontsize=10, loc="left"); ax.set_xlabel("turn"); ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("seconds from sending the turn to its result")
fig.text(0.06, 0.995, "controlled replay: per-turn latency, same 60-turn session, no game. one line per run, dots = turns with a compaction event", fontsize=10, va="top")
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(prefix + ".png")
