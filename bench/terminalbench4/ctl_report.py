"""report of the controlled terminal-bench 4.0 comparison (CONTROLLED.md). usage: uv run --with matplotlib --with numpy python ctl_report.py RUNS.json TB_DIR OUT_DIR"""
import glob, json, os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
runs = [r for r in json.load(open(sys.argv[1])) if r["pass"] == 5]; tb, out = sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
TASKS = ["ontology-kg-querying", "coq-block-bound"]
def held(job):   # longest time the proxy held a request, from its metrics
    p = glob.glob(f"{tb}/out-ctl/{job}/*/agent/proxy.log")
    if not p: return None
    h = [json.loads(l.split("precompact-metric ", 1)[1])["m"].get("held_ms") for l in open(p[0], errors="ignore") if "precompact-metric" in l and '"event":"request"' in l]
    att = [json.loads(l.split("precompact-metric ", 1)[1])["m"] for l in open(p[0], errors="ignore") if "precompact-metric" in l and '"event":"summary_attempt"' in l]
    return max([x for x in h if x is not None] or [0]), len(att), sum(a["outcome"] != "ok" for a in att)
last = {}
for r in sorted(runs, key=lambda r: r["attempt"]):
    if r["state"] == "finished": last[(r["task"], r["arm"], r["repeat"])] = r   # the last finished attempt; an earlier infrastructure failure stays in the listing below
rows = ["| task | rep | arm | attempt | agent s | reward | native compactions | native stall s | turns over 5 s, summed s | proxy applied / started | proxy failures | proxy retried attempts | longest held request ms | ended by |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in sorted(runs, key=lambda r: (TASKS.index(r["task"]) if r["task"] in TASKS else 9, r["repeat"], r["arm"], r["attempt"])):
    h = held(r["job"]) if r["arm"] == "pc" else None
    f = lambda k, d=0: "" if r.get(k) is None else (f"{r[k]:.{d}f}" if isinstance(r[k], float) else str(r[k]))
    fails = "; ".join(f"{v} x {k}" for k, v in (r.get("summary_failures") or {}).items())
    rows.append(f"| {r['task']} | {r['repeat']} | {r['arm']} | {r['attempt']} | {f('agent_seconds')} | {f('reward', 1)} | {f('native_compactions')} | {f('native_stall_s', 1)} | {f('turns_over_5s_s', 0)} | {'' if r['arm'] == 'native' else f(chr(115)+'ummaries_applied') + ' / ' + f('summaries_started')} | {fails} | {'' if not h else h[2]} | {'' if not h else int(h[0])} | {r.get('exception') or ('finished' if r['state'] == 'finished' else r['state'])} |")
pairs = []
for (t, arm, k), n in last.items():
    if arm != "native": continue
    p = last.get((t, "pc", k))
    if p: pairs.append((t, k, n, p))
def counted(n, p): return (n.get("native_compactions") or 0) >= 1 and (p.get("summaries_applied") or 0) >= 1
rng = np.random.default_rng(0)
def boot(v):
    v = np.array(v, float)
    if len(v) == 0: return None
    m = [rng.choice(v, len(v)).mean() for _ in range(10000)]; return v.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)
fmt = lambda b, u="s": "n/a" if b is None else f"{b[0]:+.0f} {u} (95% bootstrap interval {b[1]:+.0f} to {b[2]:+.0f})"
L = ["# controlled terminal-bench 4.0 comparison, results", "", "terminal-bench 4.0 (66 tasks, harbor 0.28.0), claude-sonnet-5-5 through claude code (default effort), precompact v6 (sha256 7524f87e4e66d65fef5c703c1e92e49eda453d127ed36cb875041b30e99d09bd), native `CLAUDE_CODE_AUTO_COMPACT_WINDOW=50000`, proxy arm client window 1,000,000 and `PRECOMPACT_WINDOW=67000`, cap 2400 s per run, system docker 29.1.3, linux x86_64 4 cores 7 GB. design: CONTROLLED.md.", "", "## every run", ""] + rows + ["", "## pairs (precompact minus native)", ""]
L += ["| task | rep | counted | wall-clock native s | precompact s | difference s | stall native s | turns over 5 s native / precompact s | native compactions | proxy applied | reward native / precompact |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for t, k, n, p in sorted(pairs, key=lambda x: (TASKS.index(x[0]), x[1])):
    L.append(f"| {t} | {k} | {'yes' if counted(n, p) else 'no'} | {n['agent_seconds']:.0f} | {p['agent_seconds']:.0f} | {p['agent_seconds'] - n['agent_seconds']:+.0f} | {n.get('native_stall_s', 0):.1f} | {n.get('turns_over_5s_s', 0):.0f} / {p.get('turns_over_5s_s', 0):.0f} | {n.get('native_compactions')} | {p.get('summaries_applied')} | {n.get('reward')} / {p.get('reward')} |")
L += ["", "## summary", ""]
def block(name, sel):
    if not sel: L.append(f"- {name}: no counted pairs."); return None
    w = boot([p["agent_seconds"] - n["agent_seconds"] for t, k, n, p in sel]); st = boot([0 - n.get("native_stall_s", 0) for t, k, n, p in sel]); o5 = boot([p.get("turns_over_5s_s", 0) - n.get("turns_over_5s_s", 0) for t, k, n, p in sel])
    rn = [n.get("reward") or 0 for t, k, n, p in sel]; rp = [p.get("reward") or 0 for t, k, n, p in sel]
    L.append(f"- {name}: {len(sel)} counted pairs. wall-clock {fmt(w)}. native compaction stall removed {fmt(st)} (the precompact arm's stall is its longest held request, listed per run). turns over 5 s {fmt(o5)}. resolved: native {int(sum(rn))} of {len(sel)}, precompact {int(sum(rp))} of {len(sel)}.")
    return w, st, o5, sum(rn), sum(rp)
res = {}
for t in TASKS: res[t] = block(t, [x for x in pairs if x[0] == t and counted(x[2], x[3])])
allc = [x for x in pairs if counted(x[2], x[3])]; res["all"] = block("both tasks", allc)
L.append(f"- listed, not counted: {sum(1 for x in pairs if not counted(x[2], x[3]))} pairs (a native run with no compaction, or a proxy run that applied no summary).")
open(f"{out}/results.md", "w").write("\n".join(L) + "\n"); print("\n".join(L[-10:]))
if pairs:
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.6), dpi=150)
    for i, (key, lab) in enumerate((("agent_seconds", "wall-clock, s"), ("turns_over_5s_s", "turns over 5 s, summed, s"))):
        for t, k, n, p in pairs:
            x = TASKS.index(t) * 3 + (k - 3) * 0.12
            ax[i].plot([x - 0.3, x + 0.3], [n.get(key) or 0, p.get(key) or 0], "-o", color="#555555", ms=3, lw=0.8)
        ax[i].set_xticks([0, 3]); ax[i].set_xticklabels(["ontology-kg-querying", "coq-block-bound"], fontsize=8); ax[i].set_ylabel(lab, fontsize=8); ax[i].spines[["top", "right"]].set_visible(False)
    fig.suptitle("each line is one repeat: native (left end) to precompact (right end), terminal-bench 4.0", fontsize=8); fig.tight_layout(); fig.savefig(f"{out}/pairs.png")
