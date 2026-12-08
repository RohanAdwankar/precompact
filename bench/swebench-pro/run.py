"""Run Claude Code (haiku) on SWE-bench Pro tasks inside each task's image, native compaction or behind precompact, and grade with the task's own verifier.

usage: uv run python run.py OUTDIR ARMS REPS [TASK_SUBSTRING ...]   e.g. run.py out native 1   or   run.py out native,proxy 3
setup (once): SBP=checkout of scaleapi/SWE-bench_Pro-os, CC=tar of node + @anthropic-ai/claude-code (see README), PC_BIN=precompact binary (default ~/precompact/target/release/precompact)
the oauth token is read from ~/.config/oxroute/env and passed per exec, never written into an image.
"""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.expanduser("~/.local/share/oxroute/tmp/swepro")
SBP = os.environ.get("SBP", f"{SCRATCH}/os")
CC = os.environ.get("CC", f"{SCRATCH}/cc.tar")
BIN = os.environ.get("PC_BIN", os.path.expanduser("~/precompact/target/release/precompact"))
TRIGGER = os.environ.get("TRIGGER", "67000")  # claude code compacts natively at about 67k real tokens whatever the window setting
WINDOW = os.environ.get("WINDOW", "50000")  # CLAUDE_CODE_AUTO_COMPACT_WINDOW for the native arm; at the default window haiku never compacted on a 76k-token run
PCT = os.environ.get("PCT")  # CLAUDE_AUTOCOMPACT_PCT_OVERRIDE: compact at this percent of the window instead (the window setting does not move the trigger below about 65k)
SUFFIX = os.environ.get("SUFFIX")
MODEL = os.environ.get("MODEL", "claude-haiku-4-5")
TIMEOUT = int(os.environ.get("AGENT_TIMEOUT", "1800"))
out, arms, reps, only = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]), sys.argv[4:]
token = re.search(r"^CLAUDE_CODE_OAUTH_TOKEN=(.*)$", open(os.path.expanduser("~/.config/oxroute/env")).read(), re.M).group(1).strip("'\"")

def sh(*a, **k):
    return subprocess.run(["sg", "docker", "-c", " ".join(map(__import__("shlex").quote, a))], capture_output=True, text=True, **k)

def run(task, arm, rep):
    name = f"{task.split('__')[1][:40]}-{arm}-{rep}"
    d = f"{out}/{name}"; os.makedirs(d, exist_ok=True)
    img = f"ghcr.io/scaleapi/swe-bench_pro-v2:{task}"
    tdir = f"{SBP}/v2/tasks/{task}"
    if sh("docker", "image", "inspect", img).returncode: sh("docker", "pull", img)
    cid = sh("docker", "run", "-d", "--cpus", "2", "--memory", "5g", img, "sleep", "infinity").stdout.strip()
    try:
        # glibc images get the prebuilt node + claude code tar; musl (alpine) images install the same claude code version with their own node
        sh("docker", "cp", CC, f"{cid}:/tmp/cc.tar"); sh("docker", "exec", cid, "sh", "-c", "mkdir -p /opt/cc && if [ -f /etc/alpine-release ]; then npm install -g @anthropic-ai/claude-code@2.1.337 --prefix /opt/cc; else tar -C /opt/cc -xf /tmp/cc.tar; fi; rm /tmp/cc.tar")
        instr = open(f"{tdir}/instruction.md").read() + (open(f"{HERE}/{SUFFIX}").read() if SUFFIX else "")  # SUFFIX: extra process steps appended identically for both arms
        open(f"{d}/instruction.md", "w").write(instr); sh("docker", "cp", f"{d}/instruction.md", f"{cid}:/tmp/instruction.md")
        env = {"CLAUDE_CODE_OAUTH_TOKEN": token, "ANTHROPIC_MODEL": MODEL, "IS_SANDBOX": "1", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": WINDOW, "ENABLE_TOOL_SEARCH": "true", "PATH": "/opt/cc/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"}
        if PCT: env.pop("CLAUDE_CODE_AUTO_COMPACT_WINDOW"); env["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = PCT
        if arm == "proxy":
            sh("docker", "cp", BIN, f"{cid}:/opt/precompact")
            sh("docker", "exec", "-d", "-e", f"PRECOMPACT_WINDOW={TRIGGER}", "-e", "PRECOMPACT_FRACTION=1", "-e", "PRECOMPACT_LISTEN=127.0.0.1:8899", cid, "sh", "-c", "/opt/precompact > /tmp/proxy.log 2>&1")
            env.update(ANTHROPIC_BASE_URL="http://127.0.0.1:8899", CLAUDE_CODE_AUTO_COMPACT_WINDOW="1000000"); time.sleep(1)
        ef = sum((["-e", f"{k}={v}"] for k, v in env.items()), [])
        cmd = f'cd /app 2>/dev/null || cd /testbed; timeout {TIMEOUT} claude -p "$(cat /tmp/instruction.md)" --model {MODEL} --dangerously-skip-permissions --output-format stream-json --verbose > /tmp/agent.jsonl 2> /tmp/agent.err'
        t0 = time.time(); p = sh("docker", "exec", *ef, cid, "bash", "-c", cmd); wall = time.time() - t0
        for f in ("agent.jsonl", "agent.err", "proxy.log"): sh("docker", "cp", f"{cid}:/tmp/{f}", f"{d}/{f}")
        sh("docker", "cp", f"{cid}:/root/.claude/projects", f"{d}/projects")
        sh("docker", "cp", tdir + "/tests", f"{cid}:/tests"); sh("docker", "exec", cid, "mkdir", "-p", "/logs/verifier")
        g = sh("docker", "exec", cid, "bash", "/tests/test.sh"); open(f"{d}/grade.txt", "w").write(g.stdout[-3000:] + g.stderr[-1000:])
        reward = sh("docker", "exec", cid, "cat", "/logs/verifier/reward.txt").stdout.strip()
    finally:
        sh("docker", "rm", "-f", cid); sh("docker", "rmi", img)  # images are about 5 GB each, so they are pulled per run and dropped after
    lines = [json.loads(l) for l in open(f"{d}/agent.jsonl") if l.startswith("{")] if os.path.exists(f"{d}/agent.jsonl") else []
    res = next((l for l in reversed(lines) if l.get("type") == "result"), {})
    sessions = [json.loads(l) for f in subprocess.run(["find", f"{d}/projects", "-name", "*.jsonl"], capture_output=True, text=True).stdout.split() for l in open(f) if l.startswith("{")]
    pl = open(f"{d}/proxy.log").read() if os.path.exists(f"{d}/proxy.log") else ""
    r = dict(task=task, arm=arm, rep=rep, wall=round(wall, 1), timeout=wall >= TIMEOUT - 2, resolved=reward == "1", turns=res.get("num_turns"), cost_usd=res.get("total_cost_usd"),
             native_compactions=sum(s.get("subtype") == "compact_boundary" for s in sessions), proxy_compactions=pl.count("compacted conversation in"), peak_input=max([sum(s["message"]["usage"].get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) for s in sessions if s.get("type") == "assistant" and "usage" in s.get("message", {})] or [0]))
    json.dump(r, open(f"{d}/result.json", "w"), indent=1); print(json.dumps(r), flush=True)

tasks = [t for t in json.load(open(f"{HERE}/tasks.json"))["tasks"] if not only or any(o in t for o in only)]
for rep in range(reps):
    for i, t in enumerate(tasks):
        for arm in (arms if (i + rep) % 2 == 0 else arms[::-1]): run(t, arm, rep)
