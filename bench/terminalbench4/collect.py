"""Collect per-task results of the Terminal-Bench 4.0 hard probe from a harbor jobs dir as JSON. usage: python3 collect.py OUT_HARD_DIR TASK... > results.json
a task with no finished trial is reported as partial (running) with its elapsed time, never as zero."""
import datetime as D, glob, json, sys, os
out, tasks = sys.argv[1], sys.argv[2:]
now = D.datetime.now(D.timezone.utc)
ts = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00")) if s.endswith("Z") or "+" in s else D.datetime.fromisoformat(s).replace(tzinfo=D.timezone.utc)
rows = []
for t in tasks:
    jobs = sorted(glob.glob(f"{out}/{os.environ.get('PREFIX', 'hard')}-{t}-a*"))
    row = {"task": t, "state": "not started"}
    for job in jobs:
        trials = glob.glob(f"{job}/*__*")
        if not trials: continue
        d = trials[0]
        try: r = json.load(open(f"{d}/result.json"))
        except Exception: r = {}
        agent = r.get("agent_execution") or {}
        n = msgs = peak = 0
        for p in glob.glob(f"{d}/agent/sessions/projects/**/*.jsonl", recursive=True):
            for l in open(p, errors="ignore"):
                if not l.startswith("{"): continue
                try: x = json.loads(l)
                except Exception: continue
                if x.get("subtype") == "compact_boundary":
                    n += 1; peak = max(peak, (x.get("compactMetadata") or {}).get("preTokens", 0))
                u = (x.get("message") or {}).get("usage") if x.get("type") == "assistant" else None
                if u: msgs += 1; peak = max(peak, sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
        pl = f"{d}/agent/proxy.log"
        pc = open(pl, errors="ignore").read().count("compacted conversation in") if os.path.exists(pl) else None  # precompact arm only
        if agent.get("finished_at"):
            row = {"task": t, "state": "finished", "compactions": n, "messages": msgs, "peak": peak, "agent_seconds": (ts(agent["finished_at"]) - ts(agent["started_at"])).total_seconds(), "proxy_compactions": pc, "cost_usd": (r.get("agent_result") or {}).get("cost_usd"), "reward": ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")}
        else:  # trial dir exists but has no finished agent phase: still running, timed from the job start
            try: start = json.load(open(f"{job}/result.json"))["started_at"]
            except Exception: continue
            row = {"task": t, "state": "running", "elapsed_seconds": (now - ts(start)).total_seconds()}
    rows.append(row)
print(json.dumps(rows, indent=1))
