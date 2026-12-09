"""Collect every Terminal-Bench 4.0 run under a harbor tb4 directory as JSON. usage (on the box that ran them): python3 collect.py TB4_DIR > runs.json
job names: hard-<task>-a<n> (native pass 1), pc-<task>-a<n> (precompact pass 1), rep-<task>-<native|pc>-r<k>-a<n> (pass 2 repeats), v4-<task>-<native|pc>-r<k>-a<n> (pass 3, precompact v4), cap-<task>-<native|pc>-r<k>-a<n> (pass 4, 10 minute cap, shrunken windows).
a run whose trial has no finished agent phase is reported as running (partial) with elapsed time, never as zero."""
import collections, datetime as D, glob, json, os, re, sys
root = sys.argv[1]
now = D.datetime.now(D.timezone.utc)
ts = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00")) if s.endswith("Z") or "+" in s else D.datetime.fromisoformat(s).replace(tzinfo=D.timezone.utc)
runs = []
def reason(line):
    """why one summary call failed, from the proxy log line: an api error, a reply with thinking blocks and no text (with its stop_reason), or a refusal to summarize"""
    i = line.find("{")
    if i < 0: return "nothing to compact" if "nothing to compact" in line or "too small" in line else line.strip()[:60]
    try: d = json.loads(line[i:])
    except Exception: return "unparsed"
    if d.get("type") == "error": return "api error: " + d["error"]["message"][:70]
    kinds = {b["type"] for b in d.get("content", [])}
    return f"{'thinking-block-no-text' if kinds <= {'thinking'} else 'no text'} (stop_reason {d.get('stop_reason')})"
def proxy_stats(path):
    L = open(path, errors="ignore").read().splitlines()
    fails = [reason(l) for l in L if l.startswith("precompact: summary failed") and "returned no text twice" not in l]
    fails += [reason(l) for l in L if l.startswith("precompact: summary call returned no text")]  # v1 and later: each of the two attempts has its own reply, the final 'twice' line only repeats them
    ok = sum("compacted conversation in" in l for l in L)
    return {"summaries_started": sum("compacting conversation" in l for l in L), "summaries_applied": ok, "summary_failures": dict(collections.Counter(fails))}
for out in ("out-hard", "out-pc", "out-rep", "out-v4", "out-cap", "out-ctl", "out-scr"):
    for job in sorted(glob.glob(f"{root}/{out}/*")):
        name = os.path.basename(job)
        m = re.match(r"(?:(hard|pc)-(?P<t1>.+?)-a(?P<a1>\d+)|(?P<pre>rep|v4|cap|ctl|scr)-(?P<t2>.+?)-(?P<arm2>native|pc)-r(?P<rep>\d+)-a(?P<a2>\d+))$", name)
        if not m: continue
        if m["t1"]: arm, task, rep, attempt, pas = ("native" if name.startswith("hard") else "pc"), m["t1"], 0, int(m["a1"]), 1
        else: arm, task, rep, attempt, pas = m["arm2"], m["t2"], int(m["rep"]), int(m["a2"]), {"rep": 2, "v4": 3, "cap": 4, "ctl": 5, "scr": 6}[m["pre"]]
        row = {"job": name, "pass": pas, "arm": arm, "task": task, "repeat": rep, "attempt": attempt, "state": "no trial"}
        trials = glob.glob(f"{job}/*__*")
        if trials:
            d = trials[0]
            try: r = json.load(open(f"{d}/result.json"))
            except Exception: r = {}
            ag = r.get("agent_execution") or {}
            n = msgs = peak = 0; stall = lost5 = 0.0; seen = set(); prev = None
            for p in glob.glob(f"{d}/agent/sessions/projects/**/*.jsonl", recursive=True):
                for l in open(p, errors="ignore"):
                    if not l.startswith("{"): continue
                    try: x = json.loads(l)
                    except Exception: continue
                    if x.get("subtype") == "compact_boundary":
                        cm = x.get("compactMetadata") or x.get("compact_metadata") or {}
                        n += 1; peak = max(peak, cm.get("preTokens", cm.get("pre_tokens", 0))); stall += (cm.get("durationMs", cm.get("duration_ms", 0)) or 0) / 1000
                    t = ts(x["timestamp"]).timestamp() if x.get("timestamp") else None
                    mid = (x.get("message") or {}).get("id") if x.get("type") == "assistant" else None
                    if mid and mid not in seen and t is not None and prev is not None:   # model latency of one turn: first record of an assistant message minus the record before it
                        seen.add(mid); lost5 += (t - prev) if t - prev > 5 else 0
                    if t is not None and x.get("type") in ("user", "assistant"): prev = t
                    u = (x.get("message") or {}).get("usage") if x.get("type") == "assistant" else None
                    if u: msgs += 1; peak = max(peak, sum(u.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
            pl = f"{d}/agent/proxy.log"
            pc = open(pl, errors="ignore").read().count("compacted conversation in") if os.path.exists(pl) else None
            row.update(proxy_stats(pl) if os.path.exists(pl) else {}, started_at=r.get("started_at"))
            exc = (r.get("exception_info") or {})
            row.update(exception=exc.get("exception_type"), exception_text=(exc.get("exception_message") or "")[:200])
            if ag.get("finished_at"):
                row.update(state="finished", agent_seconds=(ts(ag["finished_at"]) - ts(ag["started_at"])).total_seconds(), native_compactions=n, native_stall_s=stall, turns_over_5s_s=lost5, proxy_compactions=pc, messages=msgs, peak=peak,
                           cost_usd=(r.get("agent_result") or {}).get("cost_usd"), reward=((r.get("verifier_result") or {}).get("rewards") or {}).get("reward"))
            else:
                try: start = json.load(open(f"{job}/result.json"))["started_at"]
                except Exception: start = None
                row.update(state="running" if not exc else "failed before agent finished", elapsed_seconds=(now - ts(start)).total_seconds() if start else None)
        runs.append(row)
print(json.dumps(runs, indent=1))
