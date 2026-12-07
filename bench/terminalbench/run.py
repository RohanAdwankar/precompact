"""Run the pilot: for each task in tasks.json, native and precompact back to back (order alternates), one run each.

usage: PC_PROXY_URL=http://HOST:8899 uv run python run.py OUTDIR   (from the terminal-bench checkout, CLAUDE_CODE_OAUTH_TOKEN in env)
"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
TB = os.path.expanduser("~/tb/terminal-bench")
out = sys.argv[1]
only = sys.argv[2:]  # optional task ids override
tasks = [t["id"] for t in json.load(open(f"{HERE}/tasks.json"))["selected"]]
tasks = only or tasks
env = dict(os.environ, PYTHONPATH=HERE)
for i, t in enumerate(tasks):
    arms = ["Native", "Proxy"] if i % 2 == 0 else ["Proxy", "Native"]
    for arm in arms:
        run_id = f"{t}-{arm.lower()}"
        t0 = time.time()
        subprocess.run(["uv", "run", "tb", "run", "--dataset-path", f"{TB}/original-tasks", "-t", t,
                        "--agent-import-path", f"pc_agents:{arm}", "--model", "anthropic/claude-haiku-4-5",
                        "--output-path", out, "--run-id", run_id, "--n-concurrent", "1",
                        "--global-agent-timeout-sec", "1500", "--no-upload-results"], cwd=TB, env=env)
        print(run_id, "outer wall", round(time.time() - t0), flush=True)
