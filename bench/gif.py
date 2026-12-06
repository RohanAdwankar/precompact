"""Social-style gif of the head-to-head, drawn from bench/results-{native,proxy}.json only.
usage: uv run --with pillow python bench/gif.py out.gif"""
import json, sys
from PIL import Image, ImageDraw, ImageFont

W, FPS, HOOK, RACE, END = 800, 15, 1.4, 5.6, 2.2
BG, FG, DIM, HOT = (12, 12, 14), (245, 245, 245), (120, 120, 128), (255, 70, 60)
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
arms = {a: json.load(open(f"bench/results-{a}.json"))["rows"] for a in ("native", "proxy")}
N = len(arms["native"])
# per turn: (start, end, blocked) on the real clock
spans = {}
for a, rows in arms.items():
    t, out = 0.0, []
    for i, r in enumerate(rows):
        out.append((t, t + r["secs"], i > 0 and r["native_compactions"] > rows[i - 1]["native_compactions"]))
        t += r["secs"]
    spans[a] = out
freezes = sum(b for *_, b in spans["native"])
totals = {a: spans[a][-1][1] for a in arms}
speed = totals["native"] / RACE

def text(d, xy, s, size, fill=FG, anchor="la"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor)

def hook(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 250), "claude code", 64, anchor="mm"); text(d, (W // 2, 330), f"froze {freezes} times.", 64, HOT, "mm")
    text(d, (W // 2, 500), "precompact: 0.", 76, anchor="mm")
    return im

def side(d, x, name, a, t):
    text(d, (x, 175), name, 26, DIM)
    done = [i for i, (s, e, b) in enumerate(spans[a]) if e <= t]
    cur = next((i for i, (s, e, b) in enumerate(spans[a]) if s <= t < e), None)
    clock = min(t, totals[a])
    text(d, (x, 215), f"{clock:5.1f}s", 78)
    frozen = cur is not None and spans[a][cur][2]
    text(d, (x, 315), f"turn {len(done)}/{N}", 30, HOT if frozen else FG)
    text(d, (x, 360), "frozen: compacting" if frozen else ("done" if len(done) == N else "working"), 26, HOT if frozen else DIM)
    n_frozen = sum(spans[a][i][2] for i in done) + frozen
    text(d, (x, 410), f"frozen turns: {n_frozen}", 30, HOT if n_frozen else FG)
    bw = (W // 2 - 80) / N                       # one segment per turn
    for i in range(N):
        s, e, b = spans[a][i]
        col = BG
        if i in done: col = HOT if b else FG
        elif i == cur: col = HOT if b else DIM
        d.rectangle([x + i * bw, 480, x + (i + 1) * bw - 2, 560], fill=col if col != BG else (32, 32, 36))

def race(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 70), "same 39-turn session, real time", 28, DIM, "mm")
    t = f / FPS * speed
    side(d, 50, "claude code native", "native", t); side(d, W // 2 + 30, "through precompact", "proxy", t)
    text(d, (W // 2, 740), "real claude -p, 160k window, one run per arm", 20, DIM, "mm")
    return im

def final(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 90), "39 turns, same prompts", 30, DIM, "mm")
    for cx, name, a, n, col in ((W // 4, "native", "native", freezes, HOT), (3 * W // 4, "precompact", "proxy", 0, FG)):
        text(d, (cx, 190), name, 32, DIM, "mm")
        text(d, (cx, 310), f"{totals[a]:.0f}s", 100, col, "mm")
        text(d, (cx, 430), f"{n} frozen", 48, col, "mm")
        text(d, (cx, 490), f"slowest turn {max(r['secs'] for r in arms[a]):.1f}s", 26, DIM, "mm")
    text(d, (W // 2, 640), "both recalled the planted facts", 28, FG, "mm")
    text(d, (W // 2, 740), "real claude -p, 160k window, one run per arm", 20, DIM, "mm")
    return im

frames = [hook(i) for i in range(int(HOOK * FPS))] + [race(i) for i in range(int(RACE * FPS))] + [final(i) for i in range(int(END * FPS))]
frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
