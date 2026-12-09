"""per-run proxy statistics of pass 4 from the proxy logs: requests, late events (a request above the limit), summaries started, summary input tokens (the context size at each start, an estimate), attempts, retries, margin events. usage: python pass4_proxy.py TB_DIR RUNS.json LIMIT"""
import glob, json, re, sys
tb, runs, LIM = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3])
print("| task | rep | arm | agent s | reward | native compactions | summaries applied / started | failures | requests | max request / limit | late events | summary input tokens (est.) | attempts | retried attempts | margin events | exception |"); print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(runs, key=lambda r: (r["task"], r["repeat"], r["arm"])):
    s = ["", "", "", "", "", "", ""]
    if r["arm"] == "pc":
        L = open(glob.glob(f"{tb}/out-cap/{r['job']}/*/agent/proxy.log")[0], errors="ignore").read().splitlines(); toks, starts, att, mar, cur = [], [], [], [], 0
        for l in L:
            m = re.search(r"~(\d+) tokens", l)
            if m and l.startswith("precompact:"): cur = int(m.group(1)); toks.append(cur)
            if "compacting conversation" in l: starts.append(cur)
            if "precompact-metric" in l:
                e = json.loads(l.split("precompact-metric ", 1)[1])["m"]
                if e.get("event") == "summary_attempt": att.append(e["outcome"])
                if e.get("event") == "margin": mar.append(f"{e['why']}:{e['value']:.2f}")
        s = [len(toks), f"{max(toks) / LIM:.2f}", sum(1 for a, b in zip([0] + toks, toks) if b > LIM >= a), sum(starts), len(att), sum(a != "ok" for a in att), " ".join(mar)]
    fails = "; ".join(f"{v} x {k}" for k, v in (r.get("summary_failures") or {}).items())
    ap = "" if r["arm"] == "native" else f"{r.get('summaries_applied')} / {r.get('summaries_started')}"
    print(f"| {r['task']} | {r['repeat']} | {r['arm']} | {r.get('agent_seconds', 0):.0f} | {r.get('reward')} | {r.get('native_compactions')} | {ap} | {fails} | " + " | ".join(str(x) for x in s) + f" | {r.get('exception') or ''} |")
