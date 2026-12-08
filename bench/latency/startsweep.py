"""start-point sweep: late vs early cost of the summary start rule. usage: uv run python startsweep.py OUT.jsonl [SESSION_JSONL_FOR_REAL_GROWTH]  (rules in PREREGISTRATION.md)"""
import concurrent.futures as cf, json, os, random, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tests"))
L = 67000; INTERVAL = 1.5; BIN = os.environ.get("PC_BIN", os.path.expanduser("~/precompact-readme/target/release/precompact"))
OUT_TOKENS = 1500; PRICE_IN, PRICE_OUT = 1.0, 5.0   # $ per million tokens, haiku-4-5 list prices, assumed

def growth(kind, real):
    r = random.Random(7); g = {"slow": lambda: 1500, "mid": lambda: 3000, "fast": lambda: 7000, "tool-heavy": lambda: 14000 if r.random() < 0.2 else 500}
    if kind == "real": seq = list(real)
    else: seq = [g[kind]() for _ in range(400)]
    out, tot = [], 0
    for x in seq:
        out.append(x); tot += x
        if tot >= 3 * L or len(out) >= 150: break
    return out

def run(idx, rule, kind, S, rep, real, trace=None, scale=1.0, adapt=None):
    adapt = os.environ.get("ADAPT") == "1" if adapt is None else adapt   # the proxy default is adaptation on, so every run states it
    if trace:  # a recorded run: its growth per request and the gaps between requests, in time compressed by `scale` together with the summary delay
        gs, gaps, tot = [], [], 0
        for gap, g in trace:
            gs.append(g); gaps.append(max(0.15, min(gap, 120) * scale)); tot += g
            if tot >= 3 * L: break
        S = S * scale
    else: gs = growth(kind, real); gaps = [INTERVAL] * len(gs)
    reply = 1.0 if not trace else max(0.1, min(1.0, 0.5 * min(gaps)))
    sizes, sums = [], []
    class Up(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            raw = self.rfile.read(int(self.headers["content-length"])); b = json.loads(raw)
            if b["model"] == "claude-haiku-4-5":
                sums.append((len(sizes), len(raw) / 4)); time.sleep(S * random.Random(idx * 31 + rep).uniform(0.8, 1.2))
                txt = "SUMMARY " + "x" * (OUT_TOKENS * 4)
            else: sizes.append(len(raw) / 4); time.sleep(reply); txt = "ok"
            out = json.dumps({"type": "message", "role": "assistant", "stop_reason": "end_turn", "content": [{"type": "text", "text": txt}]}).encode()
            self.send_response(200); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)
    port = int(os.environ.get("PORT_BASE", "20000")) + idx * 3; srv = ThreadingHTTPServer(("127.0.0.1", port), Up); threading.Thread(target=srv.serve_forever, daemon=True).start()
    kind_rule, val = rule
    env = {**os.environ, "PRECOMPACT_UPSTREAM": f"http://127.0.0.1:{port}", "PRECOMPACT_LISTEN": f"127.0.0.1:{port + 1}", "PRECOMPACT_WINDOW": str(L), "PRECOMPACT_FRACTION": "1", "PRECOMPACT_METRICS": "1", "PRECOMPACT_ADAPT": "1" if adapt else "0", "PRECOMPACT_SUMMARY_GUESS": str(60 * scale), "PRECOMPACT_MIN_GAP": str(1.0 * scale)}
    if kind_rule == "fixed": env.update(PRECOMPACT_PREDICT="0", PRECOMPACT_START_FLOOR=str(val))
    elif kind_rule == "predict": env.update(PRECOMPACT_MARGIN=str(val), PRECOMPACT_START_FLOOR="0.5")   # the first sweep: floor 0.5
    else: env.update(PRECOMPACT_MARGIN=str(val))   # "predict-floor": the proxy default floor (0.1)
    errf = open(f"/tmp/sweep-{port}.log", "w"); p = subprocess.Popen([BIN], env=env, stderr=errf); time.sleep(0.5)
    try:
        msgs = [{"role": "user", "content": "task"}]
        for i, g in enumerate(gs):
            t0 = time.time()
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port + 1}/v1/messages", json.dumps({"model": "claude-sonnet-5-5", "system": "s", "tools": [], "messages": msgs}).encode(), {"content-type": "application/json"})).read()
            msgs += [{"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {}}]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "y" * int(g * 4)}]}]
            time.sleep(max(0, gaps[i] - (time.time() - t0)))
        time.sleep(S * 1.3 + 2)
    finally: p.kill(); srv.shutdown()
    if os.environ.get("DUMP"): json.dump({"sizes": sizes, "sums": sums, "gs": gs}, open(os.environ["DUMP"], "w"))
    margins = [(e["why"], round(e["value"], 2)) for e in (json.loads(l.split("precompact-metric ", 1)[1])["m"] for l in open(f"/tmp/sweep-{port}.log") if '"event":"margin"' in l)]
    os.remove(f"/tmp/sweep-{port}.log")
    cum = [0]; [cum.append(cum[-1] + g) for g in gs]
    needed = sum(1 for j, _ in sums if (sizes[j - 1] if j else 0) + (cum[-1] - cum[min(j, len(gs))]) >= L)
    applied = sum(1 for k in range(1, len(sizes)) if sizes[k] < sizes[k - 1] - 100)  # the context dropped: a swap landed
    ins = sum(x for _, x in sums)
    return {"rule": f"{kind_rule} {val}", "session": kind, "S": S / scale, "rep": rep, "late": max(sizes) > L, "late_events": sum(1 for a, b in zip([0] + sizes, sizes) if b > L >= a), "margins": margins, "adapt": adapt, "scale": scale, "max_over_L": round(max(sizes) / L, 3), "started": len(sums), "applied": applied, "not_needed": len(sums) - needed,
            "start_frac": round(sum((sizes[j - 1] if j else 0) / L for j, _ in sums) / max(1, len(sums)), 3), "in_tokens": int(ins), "out_tokens": OUT_TOKENS * len(sums), "usd": round((ins * PRICE_IN + OUT_TOKENS * len(sums) * PRICE_OUT) / 1e6, 4), "hops": max(0, applied - 1)}

if __name__ == "__main__" and sys.argv[1] == "--traces":
    # python startsweep.py --traces OUT.jsonl TRACE_DIR[,TRACE_DIR] MARGIN[,MARGIN...] ADAPT(0/1) SCALE
    out, dirs, margins, adapt, scale = sys.argv[2], sys.argv[3].split(","), [float(x) for x in sys.argv[4].split(",")], sys.argv[5] == "1", float(sys.argv[6])
    traces = [json.load(open(f"{d}/{f}")) for d in dirs for f in sorted(os.listdir(d))]
    jobs = [(("predict", m), t, S) for m in margins for t in traces for S in (10, 30)]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "12"))) as ex, open(out, "a") as f:
        for r in ex.map(lambda a: run(a[0], a[1][0], a[1][1]["name"], a[1][2], 0, None, a[1][1]["points"], scale, adapt), enumerate(jobs)):
            f.write(json.dumps(r) + "\n"); f.flush()
    sys.exit()
if __name__ == "__main__":
    real = [4000]
    if len(sys.argv) > 2:
        import real_summaries as rs
        m = rs.load(sys.argv[2]); real = [min(40000, int((len(json.dumps(m[i])) + len(json.dumps(m[i + 1]))) / 4)) for i in range(0, len(m) - 1, 2)]
    rules = [("fixed", f) for f in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)] + [("predict", m) for m in (0, 0.5, 1, 2)]
    if os.environ.get("RULES") == "floor": rules = [("predict-floor", m) for m in (0, 0.5, 1, 2)]
    jobs = [(rule, k, S, rep) for rule in rules for k in ("slow", "mid", "fast", "tool-heavy", "real") for S in (10, 30) for rep in (0, 1)]
    done = set()
    if os.path.exists(sys.argv[1]): done = {(r["rule"], r["session"], r["S"], r["rep"]) for r in map(json.loads, open(sys.argv[1]))}
    jobs = [j for j in jobs if (f"{j[0][0]} {j[0][1]}", j[1], j[2], j[3]) not in done]
    with cf.ThreadPoolExecutor(int(os.environ.get("PAR", "16"))) as ex, open(sys.argv[1], "a") as f:
        for r in ex.map(lambda a: run(a[0], *a[1], real), enumerate(jobs)):
            f.write(json.dumps(r) + "\n"); f.flush()
