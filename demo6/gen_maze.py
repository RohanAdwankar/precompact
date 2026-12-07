"""Builds the maze every run uses, with a signpost at every junction: demo6/maze.json. Pure arithmetic from a fixed seed, no randomness at run time.
usage: python3 demo6/gen_maze.py [seed]"""
import json, os, sys
from collections import deque
here = os.path.dirname(os.path.abspath(__file__))
W, H = 25, 17
D = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}; OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
PARCELS = ["03", "11", "17", "22", "29"]; MINE = "17"

def build(seed):
    s = seed
    def rnd(n):
        nonlocal s
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        return (s >> 8) % n
    open_ = {(x, y): set() for x in range(W) for y in range(H)}
    seen = {(0, 0)}; stack = [(0, 0)]
    while stack:
        x, y = stack[-1]
        nb = [(d, (x + dx, y + dy)) for d, (dx, dy) in D.items() if (x + dx, y + dy) in open_ and (x + dx, y + dy) not in seen]
        if not nb: stack.pop(); continue
        d, c = nb[rnd(len(nb))]; open_[(x, y)].add(d); open_[c].add(OPP[d]); seen.add(c); stack.append(c)
    # distances from the start, the exit is the farthest cell
    dist = {(0, 0): 0}; q = deque([(0, 0)])
    while q:
        c = q.popleft()
        for d in open_[c]:
            n = (c[0] + D[d][0], c[1] + D[d][1])
            if n not in dist: dist[n] = dist[c] + 1; q.append(n)
    return open_, dist

best = None
for seed in ([int(sys.argv[1])] if len(sys.argv) > 1 else range(1, 400)):
    open_, dist = build(seed); far = max(dist.values())
    if best is None or abs(far - 250) < abs(best[0] - 250): best = (far, seed, open_, dist)
far, seed, open_, dist = best
exit_ = max(dist, key=dist.get)
# direction toward the exit from every cell (the maze is a tree): walk back from the exit
toward = {}; q = deque([exit_]); seen = {exit_}
while q:
    c = q.popleft()
    for d in open_[c]:
        n = (c[0] + D[d][0], c[1] + D[d][1])
        if n not in seen: seen.add(n); toward[n] = OPP[d]; q.append(n)
signs = {}
for c, ex in open_.items():
    if c != exit_:
        opts = sorted(ex); right = toward.get(c)
        if right is None: right = opts[0]  # the exit cell itself is never a junction in practice
        others = [d for d in opts if d != right] or opts; pairs = {MINE: right}
        for k, p in enumerate([p for p in PARCELS if p != MINE]): pairs[p] = others[k % len(others)]
        signs[f"{c[0]},{c[1]}"] = {p: pairs[p] for p in PARCELS}
path = [exit_]
while path[-1] != (0, 0):
    c = path[-1]; path.append(next((c[0] + D[d][0], c[1] + D[d][1]) for d in sorted(open_[c]) if dist[(c[0] + D[d][0], c[1] + D[d][1])] == dist[c] - 1))
path.reverse()
json.dump({"w": W, "h": H, "seed": seed, "start": [0, 0], "exit": list(exit_), "mine": MINE, "open": {f"{x},{y}": sorted(v) for (x, y), v in open_.items()}, "signs": signs, "path": [list(p) for p in path]}, open(f"{here}/maze.json", "w"))
junc_on_path = sum(1 for p in path if f"{p[0]},{p[1]}" in signs)
print("seed", seed, "path cells", len(path) - 1, "signposts", len(signs))
