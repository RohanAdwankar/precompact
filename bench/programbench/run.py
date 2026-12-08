"""Run Claude Code (haiku) on ProgramBench tasks inside the task images, native compaction or behind precompact; the tasks, images, rules text and grader are ProgramBench's own, the agent is Claude Code instead of mini-SWE-agent.

usage: uv run --with pyyaml python run.py OUTDIR ARMS REPS [TASK_SUBSTRING ...]   e.g. run.py out native 1
OUTDIR/<task>-<arm>-<rep>/ holds submission.tar.gz in the layout `programbench eval` reads once copied to OUTDIR/<task>/ (see eval.sh).
"""
import json, os, re, subprocess, sys, time, yaml
HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.expanduser("~/.local/share/oxroute/tmp")
PB, CC = f"{SCRATCH}/pb", f"{SCRATCH}/swepro/cc.tar"
BIN = os.environ.get("PC_BIN", os.path.expanduser("~/precompact/target/release/precompact"))
MODEL, WINDOW, TRIGGER = os.environ.get("MODEL", "claude-haiku-4-5"), os.environ.get("WINDOW", "50000"), os.environ.get("TRIGGER", "67000")
TIMEOUT, MAX_TURNS = int(os.environ.get("AGENT_TIMEOUT", "21600")), os.environ.get("MAX_TURNS", "1000")
out, arms, reps, only = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3]), sys.argv[4:]
token = re.search(r"^CLAUDE_CODE_OAUTH_TOKEN=(.*)$", open(os.path.expanduser("~/.config/oxroute/env")).read(), re.M).group(1).strip("'\"")
cfg = yaml.safe_load(open(f"{SCRATCH}/msa_programbench.yaml"))["agent"]  # mini-swe-agent's ProgramBench config, copied unchanged
# rules and task text only: the mini-swe-agent command protocol (echo COMPLETE_TASK...) does not apply to Claude Code's own tools
PROMPT = cfg["system_template"].split("\n", 1)[1].strip() + "\n\n" + cfg["instance_template"].split("## Command Execution Rules")[0].strip()
sh = lambda *a: subprocess.run(["sg", "docker", "-c", " ".join(map(__import__("shlex").quote, a))], capture_output=True, text=True)

def run(task, arm, rep):
    d = f"{out}/{task}-{arm}-{rep}"; os.makedirs(d, exist_ok=True)
    img = f"programbench/{task.replace('__', '_1776_')}:task_cleanroom_v6"
    if sh("docker", "image", "inspect", img).returncode: sh("docker", "pull", img)
    cid = sh("docker", "run", "-d", "--cpus", "2", "--memory", "5g", img, "sleep", "infinity").stdout.strip()
    try:
        sh("docker", "cp", CC, f"{cid}:/tmp/cc.tar")
        sh("docker", "exec", cid, "sh", "-c", "mkdir -p /opt/cc && if [ -f /etc/alpine-release ]; then npm install -g @anthropic-ai/claude-code@2.1.337 --prefix /opt/cc; else tar -C /opt/cc -xf /tmp/cc.tar; fi; rm /tmp/cc.tar; cd /workspace && git config user.name bench && git config user.email bench@example.com")
        open(f"{d}/prompt.md", "w").write(PROMPT); sh("docker", "cp", f"{d}/prompt.md", f"{cid}:/tmp/prompt.md")
        env = {"CLAUDE_CODE_OAUTH_TOKEN": token, "ANTHROPIC_MODEL": MODEL, "IS_SANDBOX": "1", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": WINDOW, "ENABLE_TOOL_SEARCH": "true", "PATH": "/opt/cc/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"}
        if arm == "proxy":
            sh("docker", "cp", BIN, f"{cid}:/opt/precompact")
            sh("docker", "exec", "-d", "-e", f"PRECOMPACT_WINDOW={TRIGGER}", "-e", "PRECOMPACT_FRACTION=1", "-e", "PRECOMPACT_LISTEN=127.0.0.1:8899", cid, "sh", "-c", "/opt/precompact > /tmp/proxy.log 2>&1")
            env.update(ANTHROPIC_BASE_URL="http://127.0.0.1:8899", CLAUDE_CODE_AUTO_COMPACT_WINDOW="1000000"); time.sleep(1)
        ef = sum((["-e", f"{k}={v}"] for k, v in env.items()), [])
        cmd = f'cd /workspace; timeout {TIMEOUT} claude -p "$(cat /tmp/prompt.md)" --model {MODEL} --dangerously-skip-permissions --disallowedTools WebSearch WebFetch --max-turns {MAX_TURNS} --output-format stream-json --verbose > /tmp/agent.jsonl 2> /tmp/agent.err'
        t0 = time.time(); sh("docker", "exec", *ef, cid, "bash", "-c", cmd); wall = time.time() - t0
        for f in ("agent.jsonl", "agent.err", "proxy.log"): sh("docker", "cp", f"{cid}:/tmp/{f}", f"{d}/{f}")
        sh("docker", "cp", f"{cid}:/root/.claude/projects", f"{d}/projects")
        sh("docker", "exec", cid, "tar", "-czf", "/tmp/_submission.tar.gz", "-C", "/workspace", "."); sh("docker", "cp", f"{cid}:/tmp/_submission.tar.gz", f"{d}/submission.tar.gz")
    finally:
        sh("docker", "rm", "-f", cid); sh("docker", "rmi", img)
    lines = [json.loads(l) for l in open(f"{d}/agent.jsonl") if l.startswith("{")] if os.path.exists(f"{d}/agent.jsonl") else []
    res = next((l for l in reversed(lines) if l.get("type") == "result"), {})
    sessions = [json.loads(l) for f in subprocess.run(["find", f"{d}/projects", "-name", "*.jsonl"], capture_output=True, text=True).stdout.split() for l in open(f) if l.startswith("{")]
    pl = open(f"{d}/proxy.log").read() if os.path.exists(f"{d}/proxy.log") else ""
    r = dict(task=task, arm=arm, rep=rep, wall=round(wall, 1), timeout=wall >= TIMEOUT - 2, turns=res.get("num_turns"), stop=res.get("subtype"), cost_usd=res.get("total_cost_usd"),
             native_compactions=sum(s.get("subtype") == "compact_boundary" for s in sessions), proxy_compactions=pl.count("compacted conversation in"),
             peak_input=max([sum(s["message"]["usage"].get(k, 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) for s in sessions if s.get("type") == "assistant" and "usage" in s.get("message", {})] or [0]))
    json.dump(r, open(f"{d}/result.json", "w"), indent=1); print(json.dumps(r), flush=True)

tasks = [t for t in json.load(open(f"{HERE}/tasks.json"))["tasks"] if not only or any(o in t for o in only)]
for rep in range(reps):
    for i, t in enumerate(tasks):
        for arm in (arms if (i + rep) % 2 == 0 else arms[::-1]): run(t, arm, rep)
