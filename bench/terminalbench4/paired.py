"""Paired native vs precompact analysis of the Terminal-Bench 4.0 hard-set runs. usage: uv run --with matplotlib --with numpy python paired.py RUNS.json OUT_DIR
rules are in README.md (selection, infrastructure failures, bootstrap); every run is listed, including failed attempts."""
import json, os, sys, textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

runs = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
ORDER = ["batched-eval-parity", "data-anonymization", "ontology-kg-querying", "rs-archive-clone", "coq-block-bound", "telecom-entity-resolution"]
BUILD = {1: "original proxy (sha256 5301a78f2fe5, no thinking field)", 2: "v1 (sha256 00910f5cf75f, thinking disabled)", 3: "v4 (sha256 f729f798b992)", 4: "v6 (sha256 7524f87e4e66, proxy limit 26000)"}
def build(r): return "" if r["arm"] == "native" else BUILD[r["pass"]]
def noproxy(r): return r["arm"] == "pc" and r["counted"] and not (r.get("summaries_applied") or 0)   # the proxy never applied a summary: not a compaction run
def failed(r): return r["state"] == "finished" and (r.get("messages") or 0) == 0   # died before the agent made a call (setup error): infrastructure, not counted
for r in runs:
    r["counted"] = r["state"] == "finished" and not failed(r)
# keep the last counted attempt per (pass, arm, task, repeat)
best = {}
for r in sorted(runs, key=lambda r: r["attempt"]):
    if r["counted"]: best[(r["pass"], r["arm"], r["task"], r["repeat"])] = r
pairs = []
for (p, arm, t, k), r in best.items():
    if arm != "native": continue
    o = best.get((p, "pc", t, k))
    if o: pairs.append({"pass": p, "task": t, "repeat": k, "n": r, "p": o})
rng = np.random.default_rng(0)
def boot(vals):
    v = np.array(vals, float)
    if len(v) == 0: return None
    m = [rng.choice(v, len(v)).mean() for _ in range(10000)]
    return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
fmt = lambda b: "n/a" if b is None else f"{b[0]:+.0f} s ({b[1]:+.0f} to {b[2]:+.0f}, 95% bootstrap over {{n}} pairs)"
L = ["# paired native vs precompact, terminal-bench 4.0 hard set", "", "## every run", "", "| job | pass | arm | task | rep | attempt | state | agent s | native compactions | proxy summaries applied / started | proxy summary failures | proxy build | messages | peak ctx | cost usd | reward | note |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(runs, key=lambda r: (r["pass"], ORDER.index(r["task"]) if r["task"] in ORDER else 9, r["repeat"], r["arm"], r["attempt"])):
    note = "proxy applied no summary (not a compaction run)" if noproxy(r) and not failed(r) else ""
    note = note or "died before the agent started (infrastructure), not counted" if failed(r) else ("verifier unavailable (harbor docker rejects the task's no-network verifier)" if r["state"] == "finished" and r.get("reward") is None else "")
    f = lambda k, d=0: "" if r.get(k) is None else (f"{r[k]:.{d}f}" if isinstance(r[k], float) else str(r[k]))
    L.append(f"| {r['job']} | {r['pass']} | {r['arm']} | {r['task']} | {r['repeat']} | {r['attempt']} | {r['state']} | {f('agent_seconds')} | {f('native_compactions')} | {'' if r['arm'] == 'native' or r.get('summaries_applied') is None else str(r['summaries_applied']) + ' / ' + str(r['summaries_started'])} | {'; '.join(f'{v} x {k}' for k, v in (r.get('summary_failures') or {}).items())} | {build(r)} | {f('messages')} | {f('peak')} | {f('cost_usd', 2)} | {f('reward', 1)} | {note} |")
L += ["", "## pairs (precompact minus native)", "", "| pass | task | rep | native s | precompact s | difference s | ratio | native reward | precompact reward |", "|---|---|---|---|---|---|---|---|---|"]
for q in sorted(pairs, key=lambda q: (q["pass"], ORDER.index(q["task"]), q["repeat"])):
    n, p = q["n"], q["p"]
    L.append(f"| {q['pass']} | {q['task']} | {q['repeat']} | {n['agent_seconds']:.0f} | {p['agent_seconds']:.0f} | {p['agent_seconds'] - n['agent_seconds']:+.0f} | {p['agent_seconds'] / n['agent_seconds']:.2f} | {n.get('reward')} | {p.get('reward')} |")
L.append("")
def summ(name, sel):
    d = [q["p"]["agent_seconds"] - q["n"]["agent_seconds"] for q in sel]; rt = [np.log(q["p"]["agent_seconds"] / q["n"]["agent_seconds"]) for q in sel]
    b = boot(d); br = boot(rt)
    eq = sum(1 for q in sel if q["n"].get("reward") == q["p"].get("reward")); 
    L.append(f"- {name}: {len(sel)} pairs. mean difference {b[0]:+.0f} s (95% bootstrap interval {b[1]:+.0f} to {b[2]:+.0f}); geometric-mean ratio {np.exp(br[0]):.2f} ({np.exp(br[1]):.2f} to {np.exp(br[2]):.2f}); same reward in {eq} of {len(sel)} pairs; precompact reward higher in {sum(1 for q in sel if (q['p'].get('reward') or 0) > (q['n'].get('reward') or 0))}, lower in {sum(1 for q in sel if (q['p'].get('reward') or 0) < (q['n'].get('reward') or 0))}." if sel else f"- {name}: no pairs yet.")
L.append("## summary")
summ("pass 1, all finished task pairs", [q for q in pairs if q["pass"] == 1])
summ("pass 2 repeats (rs-archive-clone, coq-block-bound; post hoc subset)", [q for q in pairs if q["pass"] == 2])
summ("pass 3 (precompact v4; rs-archive-clone, coq-block-bound; counted only where the proxy applied a summary)", [q for q in pairs if q["pass"] == 3 and not noproxy(q["p"])])
summ("pass 4 (10 minute cap, shrunken windows: native 20000, proxy limit 26000; precompact v6)", [q for q in pairs if q["pass"] == 4])
summ("all pairs", pairs)
summ("pairs where the proxy applied at least one summary (the only pairs that test precompact)", [q for q in pairs if not noproxy(q["p"])])
open(f"{out}/results.md", "w").write("\n".join(L) + "\n"); print("\n".join(L[-8:]))
# figure 1: wallclock per task, native vs precompact (pass 1 bars, pass 2 repeats as dots)
fig, ax = plt.subplots(figsize=(12, 5.6), dpi=150)
for i, t in enumerate(ORDER):
    for j, (arm, col) in enumerate((("native", "#222222"), ("pc", "#aaaaaa"))):
        x = i + (j - 0.5) * 0.36
        r = best.get((1, arm, t, 0))
        if r: ax.bar(x, r["agent_seconds"] / 60, 0.36, color=col, label=("claude code" if arm == "native" else "claude code + precompact") if i == 0 else None)
        elif any(q["arm"] == arm and q["task"] == t and q["pass"] == 1 and q["state"] == "running" for q in runs):
            ax.bar(x, 2, 0.36, color="white", edgecolor="#222222", hatch="////"); ax.text(x, 3, "running", ha="center", fontsize=6.5, rotation=90, va="bottom")
        for k in range(1, 9):
            rr = best.get((2, arm, t, k))
            if rr: ax.scatter([x], [rr["agent_seconds"] / 60], color="white", edgecolor="#222222", s=22, zorder=3, label="pass 2 repeat" if (i == 3 and j == 0 and k == 1) else None)
        if r: ax.text(x, r["agent_seconds"] / 60 + 0.4, "solved" if r.get("reward") == 1 else ("not solved" if r.get("reward") == 0 else "n/a"), ha="center", fontsize=6.5, rotation=90, va="bottom")
ax.set_xticks(range(len(ORDER))); ax.set_xticklabels([t.replace("-", "-\n", 1) for t in ORDER], fontsize=8)
ax.set_ylabel("agent wall-clock to completion, minutes"); ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.spines[["top", "right"]].set_visible(False)
fig.text(0.07, 0.97, "terminal-bench 4.0 (harbor), hard tasks: wall-clock native vs precompact", fontsize=12, va="top")
sub = "claude code via harbor 0.28.0 (claude -p, unmodified), claude-sonnet-5-5, native window 50000 vs precompact proxy (trigger 67000), n=1 per arm per task in pass 1 (bars, solved / not solved above), pass 2 repeats as dots (rs-archive-clone, coq-block-bound only; post hoc subset). arms not interleaved in time in pass 1. batched-eval-parity has no reward (verifier rejected by harbor docker). 8 h task limit."
fig.text(0.07, 0.925, textwrap.fill(sub, 175), fontsize=7.5, va="top", color="#333333"); fig.subplots_adjust(top=0.8, bottom=0.12, left=0.07, right=0.98)
fig.savefig(f"{out}/wallclock.png")
# figure 2: compactions per run (the premise)
fig, ax = plt.subplots(figsize=(12, 5), dpi=150)
cs = sorted([r for r in runs if r["counted"]], key=lambda r: (r["pass"], ORDER.index(r["task"]), r["repeat"], r["arm"]))
for i, r in enumerate(cs):
    c = r["native_compactions"] if r["arm"] == "native" else (r["proxy_compactions"] or 0)
    ax.bar(i, c, 0.7, color="#222222" if r["arm"] == "native" else "#aaaaaa")
ax.set_xticks(range(len(cs))); ax.set_xticklabels([f"{r['task'][:11]}\n{'N' if r['arm'] == 'native' else 'P'} p{r['pass']}{'r' + str(r['repeat']) if r['pass'] == 2 else ''}" for r in cs], fontsize=6, rotation=90)
ax.set_ylabel("compactions in the run (native: claude code's own; precompact: background summaries applied)"); ax.spines[["top", "right"]].set_visible(False)
fig.text(0.07, 0.97, "terminal-bench 4.0 hard tasks: compactions per run (dark = native, light = precompact)", fontsize=12, va="top"); fig.subplots_adjust(top=0.88, bottom=0.25, left=0.07, right=0.98)
fig.savefig(f"{out}/compactions.png")
