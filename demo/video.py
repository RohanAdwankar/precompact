"""Side-by-side replay of the median real run of each arm, built from demo/results and the frames in demo/runs.
usage: uv run --with pillow python demo/video.py out.gif"""
import glob, json, os, statistics, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE, END = 960, 580, 12, 14.0, 3.5
BG, PANE, FG, DIM, HOT = (12, 12, 14), (24, 24, 28), (240, 240, 240), (125, 125, 133), (255, 70, 60)
fonts = {}
def font(s, mono=False):
    return fonts.setdefault((s, mono), ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'Mono' if mono else ''}-Bold.ttf", s))
def text(d, xy, s, size, fill=FG, anchor="la", mono=False): d.text(xy, s, font=font(size, mono), fill=fill, anchor=anchor)

here = os.path.dirname(os.path.abspath(__file__))
load = lambda arm, i, f: json.load(open(f"{here}/results/{arm}-r{i}/{f}.json"))
runs = {a: [load(a, i, "summary") for i in range(1, 6)] for a in ("native", "proxy")}
walls = {a: [r["wall_secs"] for r in rs] for a, rs in runs.items()}
pick = {a: min(range(5), key=lambda i: abs(walls[a][i] - statistics.median(walls[a]))) + 1 for a in runs}  # the run closest to the median
speed = max(walls[a][pick[a] - 1] for a in runs) / RACE

class Replay:
    def __init__(s, arm):
        s.arm, s.id = arm, pick[arm]
        s.events, s.wall = load(arm, s.id, "events"), walls[arm][s.id - 1]
        d = f"{here}/runs/{arm}-r{s.id}/frames"
        s.wip = sorted((int(f[-8:-4]), Image.open(f).convert("RGB").resize((440, 330))) for f in glob.glob(f"{d}/wip-*.png"))
        s.final = [Image.open(f).convert("RGB").resize((440, 330)) for f in sorted(glob.glob(f"{d}/final-*.png"), key=lambda f: float(f.split("final-")[1][:-4]))]
        s.stalls = [(e["t"] - e["ms"] / 1000, e["t"]) for e in s.events if e["kind"] == "compact"]

def spinner(im, cx, cy, t):
    d = ImageDraw.Draw(im); a = t / speed * 360 * 1.5
    d.arc([cx - 40, cy - 40, cx + 40, cy + 40], a, a + 270, fill=FG, width=8)

def draw_side(d, im, x, label, r, t):
    done, stalled = t >= r.wall, any(a <= t < b for a, b in r.stalls)
    text(d, (x + 220, 92), label, 24, DIM, "mm")
    if done: text(d, (x + 220, 150), f"{r.wall:.0f}s", 72, FG, "mm")
    else: text(d, (x + 220, 150), f"{int(t) // 60}:{int(t) % 60:02d}", 64, FG, "mm")
    view = r.final[int((t - r.wall) / speed * 3) % len(r.final)] if done else next((f for ts, f in reversed(r.wip) if ts <= t), None)
    if view is None:
        d.rectangle([x, 200, x + 440, 530], fill=PANE)
        for k in range(3): d.ellipse([x + 190 + 30 * k, 360, x + 210 + 30 * k, 380], fill=FG if int(t / speed * 3) % 3 == k else DIM)
        return
    if stalled: view = Image.blend(view, Image.new("RGB", view.size, BG), 0.7)
    im.paste(view, (x, 200))
    if stalled:
        spinner(im, x + 220, 350, t); text(d, (x + 220, 420), "frozen", 28, HOT, "mm")

def frame(f, L, R):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    text(d, (W // 2, 36), "build a 3d cube animation", 34, FG, "mm")
    draw_side(d, im, 20, "claude code", L, t); draw_side(d, im, 500, "claude code + precompact", R, t)
    text(d, (W // 2, 560), f"median real run of 5 per arm, {speed:.0f}x speed", 13, DIM, "mm")
    return im

L, R = Replay("native"), Replay("proxy")
frames = [frame(i, L, R) for i in range(int((RACE + END) * FPS))]
frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
