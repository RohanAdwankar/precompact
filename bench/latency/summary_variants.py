"""summary prompt and token cap comparison on a real session, scored by a fact quiz. usage: python summary_variants.py SESSION.jsonl N OUT.json
quiz: opus reads the full history once and writes 15 questions a fresh session would need answered to continue (paths, commands, findings, state, next step) with answers; each summary variant is given to a fresh sonnet-5-5 that answers the questions from the summary alone; opus grades each answer against the truth. score = fraction right. also records latency, tokens and cost of the summary call: haiku-4-5 (no cache reuse, different model) against the session model sonnet-5-5 with and without a warm prompt cache."""
import json, os, sys, time, urllib.request, concurrent.futures as cf
SHORT = "Write the notes you would need to carry on this work exactly where it stands, as a handover to yourself. Include: the request in the user's words; what is done and what is left; the current state with exact values (positions, numbers, names, paths, inventories); what you learned about how things work (rules, limits, errors and what fixed them); what you tried that did not work; and the very next step. Be specific and keep exact numbers. Reply with the notes only."
STRUCTURED = """Your task is to create a detailed summary of the conversation so far, so that work can continue without the earlier messages. Cover, in these sections:
1. Primary request and intent: every explicit request and instruction of the user, in detail.
2. Key technical concepts: technologies, frameworks and rules that matter.
3. Files and code: each file examined, modified or created, why it matters, and the important code or exact values.
4. Errors and fixes: every error hit, how it was fixed, and any user feedback on it.
5. Problem solving: problems solved and ongoing efforts, including what was tried and did not work.
6. All user messages that are not tool results.
7. Pending tasks: everything still asked for and not done.
8. Current work: precisely what was being worked on immediately before this summary, with file names and code.
9. Next step: the single next step that follows directly from the current work, quoting the user's latest request.
Keep exact numbers, paths and commands. Reply with the summary only."""
NATIVE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "native_compact_prompt.txt")).read()  # claude code 2.1.284's compaction prompt, verbatim; asks for an <analysis> scratchpad and then a <summary>
PRICE = {"claude-haiku-4-5": (1.0, 5.0, 0.1, 1.25), "claude-sonnet-5-5": (3.0, 15.0, 0.3, 3.75)}  # $/MTok input, output, cache read, cache write: assumed public list prices, not read from the API
def api(b, beta=True):
    r = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(b).encode(), {"content-type": "application/json", "anthropic-version": "2023-06-01", "anthropic-beta": "oauth-2025-04-20", "authorization": "Bearer " + os.environ["CLAUDE_CODE_OAUTH_TOKEN"]})
    for wait in (20, 60, 120, 240, 480, 900, 1200):  # 429 from the shared subscription: back off, the other jobs on it must not starve
        try: t = time.time(); d = json.load(urllib.request.urlopen(r)); d["_s"] = time.time() - t; return d
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(wait)
    raise RuntimeError("rate limited")
text = lambda d: "".join(x.get("text", "") for x in d["content"] if x["type"] == "text")
def body(t):  # the <summary> block when the prompt asked for one, the scratchpad stripped
    return t[t.index("<summary>") + 9:t.rindex("</summary>")].strip() if "<summary>" in t and "</summary>" in t else t.strip()
msgs = []; names = set()
for l in open(sys.argv[1]):
    e = json.loads(l)
    if e.get("type") not in ("user", "assistant") or e.get("isSidechain"): continue
    m = e["message"]; c = m["content"]
    if isinstance(c, str): c = [{"type": "text", "text": c}]
    c = [b for b in c if b["type"] in ("text", "tool_use", "tool_result")]
    names |= {b["name"] for b in c if b["type"] == "tool_use"}
    if not c: continue
    if msgs and msgs[-1]["role"] == m["role"]: msgs[-1]["content"] += c
    else: msgs.append({"role": m["role"], "content": c})
K = len(msgs)
while K > 0 and (msgs[K - 1]["role"] != "user" or len(json.dumps(msgs[:K])) / 3.5 > 70000): K -= 1
hist = msgs[:K]; tools = [{"name": n, "description": n, "input_schema": {"type": "object"}} for n in names]
SYS = "You are Claude Code, Anthropic's official CLI for Claude."
def summ(model, prompt, cap, thinking, cache=False):
    ms = json.loads(json.dumps(hist))
    if cache: ms[-1]["content"][-1]["cache_control"] = {"type": "ephemeral"}
    last = ms[-1]["content"]; last.append({"type": "text", "text": prompt}) if isinstance(last, list) else None
    d = api({"model": model, "max_tokens": cap, "system": SYS, "tools": tools, "tool_choice": {"type": "none"}, "thinking": thinking, "messages": ms})
    u = d["usage"]; p = PRICE[model]
    cost = (u["input_tokens"] * p[0] + u.get("cache_read_input_tokens", 0) * p[2] + u.get("cache_creation_input_tokens", 0) * p[3] + u["output_tokens"] * p[1]) / 1e6
    return {"text": body(text(d)), "s": d["_s"], "stop": d["stop_reason"], "out": u["output_tokens"], "in": u["input_tokens"], "cache_read": u.get("cache_read_input_tokens", 0), "cost": cost}
# quiz
q = api({"model": "claude-sonnet-5-5", "max_tokens": 16000, "thinking": {"type": "between_tools"}, "messages": [{"role": "user", "content": "Below is a coding agent's real work history (JSON). Write exactly 15 questions that a fresh session must be able to answer to continue this work correctly (specific paths, commands, numbers, findings about how things work, what was tried and failed, current state, the next step). Spread them over the whole history, not only the end. Answer each from the history. Output JSON only: [{\"q\": ..., \"a\": ...}, ...]\n\nHISTORY:\n" + json.dumps(hist)}]})
quiz = json.loads(text(q)[text(q).index("["):text(q).rindex("]") + 1])
if os.path.exists(sys.argv[3] + ".quiz"): quiz = json.load(open(sys.argv[3] + ".quiz"))   # the same questions across resumed runs
else: json.dump(quiz, open(sys.argv[3] + ".quiz", "w"))
def score(summary):
    qs = "\n".join(f"{i+1}. {x['q']}" for i, x in enumerate(quiz))
    a = text(api({"model": "claude-sonnet-5-5", "max_tokens": 8000, "thinking": {"type": "between_tools"}, "messages": [{"role": "user", "content": f"Handover notes from a previous session:\n\n{summary}\n\nUsing only these notes, answer each question briefly; say 'not in the notes' if it is missing.\n{qs}"}]}))
    g = text(api({"model": "claude-sonnet-5-5", "max_tokens": 8000, "thinking": {"type": "between_tools"}, "messages": [{"role": "user", "content": "Grade each answer against the truth: 1 if it states the same fact, else 0. Output JSON only: a list of 15 integers.\n\nQUESTIONS, TRUTH:\n" + "\n".join(f"{i+1}. {x['q']} TRUTH: {x['a']}" for i, x in enumerate(quiz)) + "\n\nANSWERS:\n" + a}]}))
    v = json.loads(g[g.index("["):g.rindex("]") + 1]); return sum(v) / len(quiz)
VARIANTS = {"haiku short cap4096": ("claude-haiku-4-5", SHORT, 4096), "haiku short cap16000": ("claude-haiku-4-5", SHORT, 16000), "haiku structured cap16000": ("claude-haiku-4-5", STRUCTURED, 16000), "haiku native cap20000": ("claude-haiku-4-5", NATIVE, 20000), "sonnet short cap16000": ("claude-sonnet-5-5", SHORT, 16000), "sonnet native cap20000": ("claude-sonnet-5-5", NATIVE, 20000)}
n = int(sys.argv[2]); out = {"history_messages": len(hist), "quiz": quiz, "variants": {}}
CACHE = sys.argv[3] + ".partial"   # finished (variant, index) results, so a rate-limited run resumes instead of starting over
done = {(d["k"], d["i"]): d["r"] for d in map(json.loads, open(CACHE))} if os.path.exists(CACHE) else {}
def one(k, i):
    if (k, i) in done: return k, done[(k, i)]
    m, p, c = VARIANTS[k]; time.sleep(15); r = summ(m, p, c, {"type": "disabled"} if "haiku" in m else {"type": "between_tools"}); r["score"] = score(r["text"])
    open(CACHE, "a").write(json.dumps({"k": k, "i": i, "r": r}) + "\n"); return k, r
with cf.ThreadPoolExecutor(1) as ex:
    for k, r in ex.map(lambda a: one(*a), [(k, i) for k in VARIANTS for i in range(n)]): out["variants"].setdefault(k, []).append(r)
# session model with a warm prompt cache: first call writes the cache, the next three read it
lat = []; summ("claude-sonnet-5-5", SHORT, 16000, {"type": "between_tools"}, cache=True)
for _ in range(3): lat.append(summ("claude-sonnet-5-5", SHORT, 16000, {"type": "between_tools"}, cache=True))
out["sonnet short cap16000 warm cache"] = lat
json.dump(out, open(sys.argv[3], "w"), indent=1)
for k, v in out["variants"].items(): print(f"{k}: score {sum(r['score'] for r in v)/len(v):.2f} out_tokens {sum(r['out'] for r in v)/len(v):.0f} latency {sum(r['s'] for r in v)/len(v):.1f}s cost ${sum(r['cost'] for r in v)/len(v):.3f} truncated {sum(r['stop']=='max_tokens' for r in v)}/{len(v)}")
print(f"sonnet warm cache: latency {sum(r['s'] for r in lat)/3:.1f}s cost ${sum(r['cost'] for r in lat)/3:.3f} cache_read {lat[0]['cache_read']}")
