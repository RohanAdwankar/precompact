"""Plays the world once with full knowledge and writes the exact command sequence to script.json (the tutorial the agents follow).
usage: python3 demo4/solver.py   (needs demo4/mc.base, the world without tutorial mode)"""
import heapq, importlib.machinery, importlib.util, json, os
here = os.path.dirname(os.path.abspath(__file__))
l = importlib.machinery.SourceFileLoader("mcbase", f"{here}/mc.base"); mc = importlib.util.module_from_spec(importlib.util.spec_from_loader("mcbase", l)); l.exec_module(mc)

S = {"pos": [mc.SPAWN_X, mc.surface(mc.SPAWN_X) - 1], "inv": {}, "mods": {}, "health": 10, "done": [], "deaths": 0, "steps": 0}
script = []
def run(line):
    cmd, *a = line.split(); msg = mc.act(S, cmd, a); script.append(line)
    assert "died" not in msg and "Blocked" not in msg and "need" not in msg.lower() and "Missing" not in msg and "no " not in msg[:4], (line, msg)
    return msg

def neighbors(x, y, tier):
    out = []
    for dx, name in ((-1, "left"), (1, "right")):
        nx = x + dx; b = mc.block(S, nx, y)
        if b in ("lava", "bedrock"): continue
        if b in ("air", "leaves"): cmds, cost = [f"move {name} 1"], 1; ny = y
        elif mc.solid(S, nx, y - 1) is False and mc.block(S, nx, y - 1) != "lava" and not mc.solid(S, x, y - 1): cmds, cost = [f"move {name} 1"], 1; ny = y - 1   # step up
        elif mc.TIER.get(b, 9) <= tier: cmds, cost = [f"dig {name}", f"move {name} 1"], 3; ny = y
        else: continue
        if mc.block(S, nx, y - 1) == "lava" and False: continue
        ny2 = ny
        while not mc.solid(S, nx, ny2 + 1) and mc.block(S, nx, ny2 + 1) != "lava" and ny2 < mc.H - 2: ny2 += 1
        if mc.block(S, nx, ny2 + 1) == "lava" or mc.block(S, nx, ny2) == "lava": continue
        out.append((nx, ny2, cost, cmds))
    if S["inv"].get("cobblestone", 0) + S["inv"].get("dirt", 0) >= 1 and mc.block(S, x, y - 1) not in ("lava", "bedrock") and mc.TIER.get(mc.block(S, x, y - 1), 0) <= tier and mc.block(S, x, y - 2) != "lava":
        out.append((x, y - 1, 4, (["dig up"] if mc.block(S, x, y - 1) not in ("air", "leaves") else []) + ["pillar"]))
    b = mc.block(S, x, y + 1)
    if b not in ("air", "lava", "bedrock", "leaves") and mc.TIER.get(b, 9) <= tier:
        ny = y + 1
        while not mc.solid(S, x, ny + 1) and mc.block(S, x, ny + 1) != "lava" and ny < mc.H - 2: ny += 1
        if mc.block(S, x, ny + 1) != "lava" and mc.block(S, x, ny) != "lava": out.append((x, ny, 3, ["dig down"]))
    return out

def tier(): return mc.best_pick(S)

def plan(goals):
    start = tuple(S["pos"]); dist = {start: 0}; prev = {}; heap = [(0, start)]
    while heap:
        d, p = heapq.heappop(heap)
        if p in goals:
            path = []
            while p != start: p, c = prev[p]; path.append(c)
            return path[::-1]
        if d > dist[p]: continue
        for nx, ny, cost, cmds in neighbors(p[0], p[1], tier()):
            if 0 <= nx < mc.W and d + cost < dist.get((nx, ny), 1e9): dist[(nx, ny)] = d + cost; prev[(nx, ny)] = (p, cmds); heapq.heappush(heap, (d + cost, (nx, ny)))
    raise SystemExit(f"no path to {sorted(goals)[:3]} from {start}")

def goto(goals):
    goals = set(goals)
    while tuple(S["pos"]) not in goals:
        cmds = plan(goals)[0]
        for c in cmds: run(c)

def standing_next_to(kind_tiles):
    """Tiles from which any of the given block tiles is horizontally or vertically adjacent, with the direction to face it."""
    out = {}
    for (x, y) in kind_tiles:
        for name, (dx, dy) in mc.DIRS.items():
            sx, sy = x - dx, y - dy
            if mc.block(S, sx, sy) not in ("lava", "bedrock") and (sx, sy) != (x, y): out[(sx, sy)] = name
    return out

def mine(kind, n):
    for _ in range(n):
        tiles = [(x, y) for x in range(max(0, S["pos"][0] - 90), min(mc.W, S["pos"][0] + 90)) for y in range(mc.H) if mc.block(S, x, y) == kind]
        want = {}
        for t in tiles:
            for pos, name in standing_next_to([t]).items():
                if mc.solid(S, pos[0], pos[1] + 1): want[pos] = name   # supported standing tile
        # choose the cheapest reachable one
        goals = set(want); path = plan(goals)
        goto(goals); run(f"dig {want[tuple(S['pos'])]}"); print(kind, S["pos"], len(script))

def free_dir():
    """A direction with an empty tile next to the player; digs one open if there is none."""
    for name in ("left", "right", "up"):
        dx, dy = mc.DIRS[name]
        if mc.block(S, S["pos"][0] + dx, S["pos"][1] + dy) == "air": return name
    for name in ("left", "right"):
        dx, dy = mc.DIRS[name]
        if mc.block(S, S["pos"][0] + dx, S["pos"][1] + dy) not in ("lava", "bedrock"): run(f"dig {name}"); return name
    raise SystemExit("no room")

def place_table():
    run("craft crafting_table"); run(f"place crafting_table {free_dir()}")

# 1. logs from six trees
for _ in range(6):
    s0 = mc.surface(mc.SPAWN_X)
    tiles = [(x, mc.surface(x) - 1) for x in range(mc.SPAWN_X - 45, mc.SPAWN_X + 45) if mc.block(S, x, mc.surface(x) - 1) == "log"]
    want = {}
    for t in tiles:
        for pos, name in standing_next_to([t]).items():
            if mc.solid(S, pos[0], pos[1] + 1): want[pos] = name
    goto(set(want)); run(f"dig {want[tuple(S['pos'])]}")
for _ in range(6): run("craft planks")
place_table(); run("craft stick"); run("craft stick"); run("craft wooden_pickaxe")
mine("coal_ore", 3)
place_table(); run("craft stone_pickaxe")
mine("iron_ore", 3)
if S["inv"].get("cobblestone", 0) < 8: mine("stone", 8 - S["inv"].get("cobblestone", 0))
place_table(); run("craft furnace")
run(f"place furnace {free_dir()}")
for _ in range(3): run("smelt raw_iron")
run("craft iron_pickaxe")
mine("diamond_ore", 3)
place_table(); run("craft diamond_pickaxe")
assert "diamond_pickaxe" in S["inv"], S["inv"]
json.dump(script, open(f"{here}/script.json", "w"))
print(len(script), "commands;", "diamond pickaxe:", "diamond_pickaxe" in S["inv"], "deaths", S["deaths"])
