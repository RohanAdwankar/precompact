"""Seeded draw of 10 SWE-bench Pro HARD-51 tasks, spread over repos. usage: uv run python select.py SWE-bench_Pro-os-checkout > tasks.json"""
import json, random, re, subprocess, sys
root = sys.argv[1]
ids = open(f"{root}/v2/hard51_ids.txt").read().split()
repo = lambda i: re.match(r"instance_(.+?)__(.+?)-", i).group(2)
by = {}
for i in ids: by.setdefault(repo(i), []).append(i)
rng = random.Random(20261207)
pool = [rng.sample(v, len(v)) for v in by.values()]
rng.shuffle(pool)
picked = []
while len(picked) < 10:
    for p in pool:
        if p and len(picked) < 10: picked.append(p.pop())
commit = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
print(json.dumps({"seed": 20261207, "source": "SWE-bench_Pro-os v2/hard51_ids.txt", "commit": commit, "tasks": picked}, indent=1))
