"""Seeded draw of 5 easy ProgramBench tasks. usage: uv run --with pyyaml python select.py PROGRAMBENCH_CHECKOUT > tasks.json"""
import json, os, random, subprocess, sys, yaml
root = sys.argv[1]; d = f"{root}/src/programbench/data/tasks"
easy = sorted(i for i in os.listdir(d) if yaml.safe_load(open(f"{d}/{i}/task.yaml")).get("difficulty") == "easy" and json.load(open(f"{d}/{i}/tests.json"))["branches"])
commit = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
print(json.dumps({"seed": 20261208, "source": "ProgramBench easy tasks with tests", "commit": commit, "tasks": random.Random(20261208).sample(easy, 5)}, indent=1))
