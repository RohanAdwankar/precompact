"""tables and the curve from the start-point sweep outputs in results/start-sweep. usage: uv run --with matplotlib python sweep_report.py"""
import collections, json, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results/start-sweep")
load = lambda f: [json.loads(l) for l in open(f"{D}/{f}")]
def agg(R, key):
    by = collections.defaultdict(list)
    for r in R: by[key(r)].append(r)
    return {k: dict(runs=len(v), late_runs=sum(r["late"] for r in v), late_events=sum(r.get("late_events", 0) for r in v), max_over_L=max(r["max_over_L"] for r in v), started=sum(r["started"] for r in v), not_needed=sum(r["not_needed"] for r in v),
                    start_frac=sum(r["start_frac"] for r in v) / len(v), usd_per_run=sum(r["usd"] for r in v) / len(v), in_tokens=sum(r["in_tokens"] for r in v) / len(v), hops=sum(r["hops"] for r in v)) for k, v in by.items()}
S1, S2, S3 = load("sweep1-floor0.5.jsonl"), load("sweep3-floor0.1-adapt-off.jsonl"), load("sweep2-floor0.1-adapt-on.jsonl")
L = ["# start-point sweep (limit L = 67000 estimated tokens, real time, fake upstream; sessions slow 1.5k, mid 3k, fast 7k tokens per 1.5 s request, tool-heavy, one real replayed session; summary delay 10 s and 30 s; 2 reps)", "",
     "| rule | runs | late runs | late events | max request / L | summaries started | not needed | mean start / L | $ per run | summary input tokens per run | hops |", "|---|---|---|---|---|---|---|---|---|---|---|"]
pts = []
for name, R in (("floor 0.5, no adaptation", S1), ("floor 0.1, adaptation off", S2), ("floor 0.1, adaptation on", S3)):
    for k, a in sorted(agg(R, lambda r: r["rule"]).items(), key=lambda kv: (kv[0].split()[0], float(kv[0].split()[1]))):
        L.append(f"| {name}: {k} | {a['runs']} | {a['late_runs']} | {a['late_events']} | {a['max_over_L']:.2f} | {a['started']} | {a['not_needed']} | {a['start_frac']:.2f} | {a['usd_per_run']:.3f} | {a['in_tokens']:.0f} | {a['hops']} |")
        pts.append((name, k, a))
L += ["", "late runs by session and summary delay (of 2 reps):", "", "| rule | slow 10 s | slow 30 s | mid 10 s | mid 30 s | fast 10 s | fast 30 s | tool-heavy 10 s | tool-heavy 30 s | real 10 s | real 30 s |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for name, R in (("floor 0.5, no adaptation", S1), ("floor 0.1, adaptation off", S2), ("floor 0.1, adaptation on", S3)):
    for rule in sorted({r["rule"] for r in R}, key=lambda k: (k.split()[0], float(k.split()[1]))):
        row = []
        for k in ("slow", "mid", "fast", "tool-heavy", "real"):
            for S in (10, 30):
                v = [r for r in R if r["rule"] == rule and r["session"] == k and r["S"] == S]; row.append(f"{sum(r['late'] for r in v)}/{len(v)}")
        L.append(f"| {name}: {rule} | " + " | ".join(row) + " |")
FEASIBLE = {("slow", 10), ("mid", 10), ("real", 10), ("real", 30)}   # cells where 2 x growth rate x summary delay + the post-swap floor (about 8k) fits in L (slow 1.0k tokens/s, mid 2.0k, fast 4.7k, tool-heavy about 2.2k mean with 14k bursts; slow 30 s needs 68k, mid 30 s 128k): a swap cannot land before the limit in the others whatever the start rule
L += ["", "# only the cells where landing before L is possible (slow 10 s, mid 10 s, real 10 s and 30 s; 8 runs per rule)", "", "| rule | runs | late runs | summaries started | not needed | mean start / L | $ per run |", "|---|---|---|---|---|---|---|"]
for name, R in (("floor 0.5, no adaptation", S1), ("floor 0.1, adaptation off", S2), ("floor 0.1, adaptation on", S3)):
    for k, a in sorted(agg([r for r in R if (r["session"], r["S"]) in FEASIBLE], lambda r: r["rule"]).items(), key=lambda kv: (kv[0].split()[0], float(kv[0].split()[1]))):
        L.append(f"| {name}: {k} | {a['runs']} | {a['late_runs']} | {a['started']} | {a['not_needed']} | {a['start_frac']:.2f} | {a['usd_per_run']:.3f} |")
C = load("calibration-tb-traces.jsonl")
L += ["", "# calibration: terminal-bench 4.0 hard-set native sessions replayed with their recorded growth and gaps, time x0.1, adaptation off, L = 67000", "", "| margin | runs | late runs | summaries started | not needed | mean start / L | $ per run | hops |", "|---|---|---|---|---|---|---|---|"]
for k, a in sorted(agg(C, lambda r: float(r["rule"].split()[1])).items()):
    L.append(f"| {k} | {a['runs']} | {a['late_runs']} | {a['started']} | {a['not_needed']} | {a['start_frac']:.2f} | {a['usd_per_run']:.3f} | {a['hops']} |")
H0, H1 = load("heldout-adapt-off.jsonl"), load("heldout-adapt-on.jsonl")
L += ["", "# held-out (never used to choose the default): default margin 0, adaptation off against on, time x0.1, L = 67000", "", "| workload | summary delay | adaptation | late events | max request / L | started | not needed | $ | hops | margin trace |", "|---|---|---|---|---|---|---|---|---|---|"]
for R, a in ((H0, "off"), (H1, "on")):
    for r in sorted(R, key=lambda r: (r["session"], r["S"])):
        L.append(f"| {r['session']} | {r['S']:.0f} s | {a} | {r['late_events']} | {r['max_over_L']:.2f} | {r['started']} | {r['not_needed']} | {r['usd']:.3f} | {r['hops']} | {' '.join(f'{w}:{v}' for w, v in r['margins'])} |")
open(f"{D}/results.md", "w").write("\n".join(L) + "\n")
fig, ax = plt.subplots(1, 2, figsize=(11, 4), dpi=150)
for name, mk in (("floor 0.5, no adaptation", "o"), ("floor 0.1, adaptation off", "s"), ("floor 0.1, adaptation on", "^")):
    for kind, col in (("fixed", "#999999"), ("predict", "#222222"), ("predict-floor", "#222222")):
        p = [(a["start_frac"], a["late_runs"] / a["runs"], a["usd_per_run"], k) for n, k, a in pts if n == name and k.split()[0] == kind]
        if p: ax[0].plot([x[0] for x in p], [x[1] for x in p], mk + "-", color=col, label=f"{kind}, {name}", fillstyle="none"); ax[1].plot([x[0] for x in p], [x[2] for x in p], mk + "-", color=col, fillstyle="none")
ax[0].set_xlabel("mean summary start, fraction of limit"); ax[0].set_ylabel("fraction of runs late"); ax[1].set_xlabel("mean summary start, fraction of limit"); ax[1].set_ylabel("summary $ per run (haiku list price, assumed)")
ax[0].legend(frameon=False, fontsize=7)
for a in ax: a.spines[["top", "right"]].set_visible(False)
fig.suptitle("start point: late rate and cost, limit 67000 tokens (shrunken), fake upstream", fontsize=9); fig.tight_layout(); fig.savefig(f"{D}/curve.png")
