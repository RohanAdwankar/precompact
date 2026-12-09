"""Analysis of a pre-registered batch (PREREG.md): per run table, paired medians with bootstrap intervals, cross-pair win rates.
usage: uv run python analyze_batch.py PREFIX PAIRS   (e.g. ottd6 8, ottd7 6)"""
import sys
PREFIX, NP = sys.argv[1], int(sys.argv[2])
import json, random, statistics as st
from turn_latency import run
random.seed(0)
rows = {}
for k in range(1, NP + 1):
    for a in "np":
        l = f"{PREFIX}-{a}{k}"; r = run(l); rs = json.load(open(f"recordings/{l}/result.json")); last = json.loads(open(f"recordings/{l}/log.jsonl").read().splitlines()[-1])
        first = json.loads(open(f"recordings/{l}/log.jsonl").readline())
        r |= dict(arm=a, i=k, net=last["net"], growth=last["net"] - first["net"], value=rs["final_value"], rating=rs["final_rating"], pop3=rs["final_pop3"], commands=rs["commands"], calls_per_year=round(rs["calls"] / 30, 1))
        rows[(a, k)] = r
print("per run: label net_growth rating pop3 calls/yr lost5_s max_turn native_compactions native_stall_s precompact_compactions")
for k in range(1, NP + 1):
    for a in "np":
        r = rows[(a, k)]; print(r["label"], r["growth"], r["rating"], r["pop3"], r["calls_per_year"], r["lost5_s"], r["max"], r["native_compactions"], r["native_stall_s"], r["precompact_compactions"])
def boot(f, n=4000):
    xs = sorted(f() for _ in range(n)); return xs[int(.025 * n)], xs[int(.975 * n)]
STATS = {}
def report(name, key, better):  # better: +1 higher is better, -1 lower is better
    n = [rows[("n", k)][key] for k in range(1, NP + 1)]; p = [rows[("p", k)][key] for k in range(1, NP + 1)]
    win = lambda pv, nv: 1.0 if (pv - nv) * better > 0 else 0.5 if pv == nv else 0.0
    wr = lambda P, N: sum(win(x, y) for x in P for y in N) / (len(P) * len(N))
    ci_wr = boot(lambda: wr(random.choices(p, k=NP), random.choices(n, k=NP)))
    d = [pv - nv for pv, nv in zip(p, n)]; ci_d = boot(lambda: st.median(random.choices(d, k=NP)))
    same = sum(win(pv, nv) for pv, nv in zip(p, n))
    STATS[key] = dict(median_n=st.median(n), median_p=st.median(p), diff=st.median(d), diff_ci=ci_d, same_wins=same, win_rate=wr(p, n), win_ci=ci_wr)
    print(f"{name}: median native {st.median(n):.1f} precompact {st.median(p):.1f}; paired median diff (p-n) {st.median(d):.1f} CI [{ci_d[0]:.1f}, {ci_d[1]:.1f}]; same-index precompact wins {same:g}/{NP}; cross-pair win rate {wr(p, n):.3f} CI [{ci_wr[0]:.3f}, {ci_wr[1]:.3f}]")
print()
report("time lost (turns > 5 s, s), lower better", "lost5_s", -1)
report("max turn latency (s), lower better", "max", -1)
report("native stall (s), lower better", "native_stall_s", -1)
report("net worth growth, higher better", "growth", 1)
report("rating, higher better", "rating", 1)
report("pop3, higher better", "pop3", 1)
report("calls per game-year, higher = more work done", "calls_per_year", 1)
json.dump({f"{a}{k}": v for (a, k), v in rows.items()}, open(f"{PREFIX}-results.json", "w"), indent=1)
# demo pair by the rule fixed in PREREG.md: same-index pairs where precompact lost less time AND ended with higher net worth; the median net-worth gap (lower middle for an even count, lowest index on a tie)
q = sorted(((rows[("p", k)]["growth"] - rows[("n", k)]["growth"], k) for k in range(1, NP + 1) if rows[("p", k)]["lost5_s"] < rows[("n", k)]["lost5_s"] and rows[("p", k)]["growth"] > rows[("n", k)]["growth"]))
pair = q[(len(q) - 1) // 2][1] if q else None
print("qualifying pairs (gap, index):", q, "demo pair:", pair)
json.dump(dict(stats=STATS, qualifying=q, pair=pair, pairs=NP), open(f"{PREFIX}-stats.json", "w"), indent=1)
