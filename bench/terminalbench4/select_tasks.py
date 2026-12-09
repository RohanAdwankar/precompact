"""phase 2 selection rule (PHASE2.md): tasks whose native screening run compacted at least 2 times. usage: python select_tasks.py RUNS.json > selected.json (also prints the counts)"""
import json, sys
runs = [r for r in json.load(open(sys.argv[1])) if r["pass"] == 6]
sel = sorted(r["task"] for r in runs if r["state"] == "finished" and (r.get("native_compactions") or 0) >= 2)
print(json.dumps({"screened": len(runs), "finished": sum(r["state"] == "finished" for r in runs), "qualifying": sel, "native_compactions": {r["task"]: r.get("native_compactions") for r in runs}}, indent=1))
