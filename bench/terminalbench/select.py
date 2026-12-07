"""Stratified random sample of Terminal-Bench tasks for the precompact pilot.

usage: uv run python select.py PATH_TO_terminal-bench/original-tasks > tasks.json
Fixed seed, no hand picking. Easy tasks are excluded (they end before compaction
triggers), as are tasks whose instruction asks for network access (a URL, curl, wget, git clone, package install) or whose Dockerfile/compose/instruction mention a GPU, a VM image, an emulator (qemu, qcow, iso, vnc, kvm) or other large download. The harness itself needs network for every task (tests install pytest), so that is not a criterion.
Draws 5 medium and 5 hard tasks, spreading across categories where possible.
"""
import json, os, random, re, sys
SEED = 20261207
NET = re.compile(r"\b(curl|wget|git clone|pip3? install|npm install|apt(-get)? install)\b|https?://(?!localhost|127\.0\.0\.1)", re.I)
GPU = re.compile(r"nvidia|cuda|--gpus|gpus:", re.I)
HEAVY = re.compile(r"qemu|qcow|\.iso\b|\bvnc|emulator|virtual machine|\bvm image|\bkvm\b", re.I)

def read(p):
    return open(p, errors="ignore").read() if os.path.exists(p) else ""

def load(root):
    out = []
    for t in sorted(os.listdir(root)):
        y = read(f"{root}/{t}/task.yaml")
        diff = re.search(r"^difficulty:\s*(\w+)", y, re.M).group(1)
        cat = re.search(r"^category:\s*(.+)", y, re.M).group(1).strip()
        instr = "\n".join(l for l in y.split("author_name")[0].splitlines() if not l.lstrip().startswith("#"))
        net = bool(NET.search(instr))
        gpu = bool(GPU.search(read(f"{root}/{t}/Dockerfile") + read(f"{root}/{t}/docker-compose.yaml") + instr))
        heavy = bool(HEAVY.search(read(f"{root}/{t}/Dockerfile") + read(f"{root}/{t}/docker-compose.yaml") + read(f"{root}/{t}/solution.sh") + instr))
        out.append(dict(id=t, difficulty=diff, category=cat, network=net, gpu=gpu, heavy=heavy))
    return out

def pick(pool, n, rng):
    by = {}
    for t in pool:
        by.setdefault(t["category"], []).append(t)
    cats = sorted(by)
    rng.shuffle(cats)
    for c in cats:
        rng.shuffle(by[c])
    chosen = []
    while len(chosen) < n and any(by.values()):
        for c in cats:
            if by[c] and len(chosen) < n:
                chosen.append(by[c].pop())
    return chosen

if __name__ == "__main__":
    tasks = load(sys.argv[1])
    ok = [t for t in tasks if not t["network"] and not t["gpu"] and not t["heavy"]]
    rng = random.Random(SEED)
    sel = pick([t for t in ok if t["difficulty"] == "medium"], 5, rng) + pick([t for t in ok if t["difficulty"] == "hard"], 5, rng)
    json.dump(dict(seed=SEED, total=len(tasks),
                   by_difficulty={d: sum(t["difficulty"] == d for t in tasks) for d in ("easy", "medium", "hard")},
                   excluded_network=sum(t["network"] for t in tasks), excluded_gpu=sum(t["gpu"] for t in tasks), excluded_vm_or_large_download=sum(t["heavy"] for t in tasks),
                   eligible_medium=sum(t["difficulty"] == "medium" for t in ok), eligible_hard=sum(t["difficulty"] == "hard" for t in ok),
                   selected=sel), sys.stdout, indent=2)
