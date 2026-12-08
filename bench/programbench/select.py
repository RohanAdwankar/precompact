"""Seeded-free draw of the 5 hardest ProgramBench tasks: difficulty hard, most hidden test cases, ties by task id. usage: uv run --with pyyaml python select.py PROGRAMBENCH_CHECKOUT > tasks.json"""
import json, os, subprocess, sys, yaml
root = sys.argv[1]; d = f"{root}/src/programbench/data/tasks"
count = lambda t: sum(len(v) if isinstance(v, (list, dict)) else 1 for v in (lambda b: b.values() if isinstance(b, dict) else b)(json.load(open(f"{d}/{t}/tests.json"))["branches"]))
hard = [t for t in sorted(os.listdir(d)) if yaml.safe_load(open(f"{d}/{t}/task.yaml")).get("difficulty") == "hard" and count(t)]
commit = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
print(json.dumps({"rule": "difficulty hard, top 5 by hidden test case count, ties by task id", "source": "ProgramBench", "commit": commit, "tasks": sorted(hard, key=lambda t: -count(t))[:5]}, indent=1))
