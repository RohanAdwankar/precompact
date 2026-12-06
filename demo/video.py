"""Side-by-side replay of the median real run of each arm, built from demo/results and the frames in demo/runs.
usage: uv run --with pillow python demo/video.py out.gif"""
import glob, json, os, statistics, sys
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE, END = 1000, 640, 12, 16.0, 6.0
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
        s.wip = sorted((int(f[-8:-4]), Image.open(f).convert("RGB").resize((400, 300))) for f in glob.glob(f"{d}/wip-*.png"))
        s.final = [Image.open(f).convert("RGB").resize((400, 300)) for f in sorted(glob.glob(f"{d}/final-*.png"), key=lambda f: float(f.split("final-")[1][:-4]))]
        s.stalls = [(e["t"] - e["ms"] / 1000, e["t"]) for e in s.events if e["kind"] == "compact"]
        s.tools = [e for e in s.events if e["kind"] == "tool"]
    def lines(s, t):
        out = []
        for e in [e for e in s.tools if e["t"] <= t][-3:]:
            arg = os.path.basename(e["arg"]) if e["name"] == "Read" else " ".join(e["arg"].split())[:34]
            out.append(f"{e['name']} {arg}")
        return out

def draw_side(d, im, x, title, r, t):
    done, stalled = t >= r.wall, any(a <= t < b for a, b in r.stalls)
    text(d, (x, 52), title, 22, DIM)
    clock = min(t, r.wall)
    text(d, (x, 80), f"{int(clock) // 60}:{clock % 60:04.1f}", 64, FG)
    view = r.final[int((t - r.wall) / speed * 3) % len(r.final)] if done else next((f for ts, f in reversed(r.wip) if ts <= t), None)
    box = (x, 165)
    if view is None: d.rectangle([x, 165, x + 400, 465], fill=PANE); text(d, (x + 200, 315), "reading the repo", 22, DIM, "mm")
    else:
        if stalled: view = Image.blend(view, Image.new("RGB", view.size, BG), 0.65)
        im.paste(view, box)
    frozen = sum(min(b, t) - a for a, b in r.stalls if a < t)
    state = ("finished", FG) if done else (f"compacting, frozen {t - next(a for a, b in r.stalls if a <= t < b):.0f}s", HOT) if stalled else ("working", DIM)
    text(d, (x, 478), state[0], 26, state[1])
    text(d, (x, 512), f"time frozen on compaction: {frozen:.0f}s", 20, HOT if frozen else DIM)
    for k, l in enumerate(r.lines(t)): text(d, (x, 548 + 22 * k), l, 16, DIM, mono=True)

def race(f, L, R):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    text(d, (W // 2, 24), "same task, same model: build the phase cube animation", 22, FG, "mm")
    draw_side(d, im, 40, "claude code, native compaction", L, t); draw_side(d, im, 540, "claude code + precompact", R, t)
    text(d, (W // 2, 622), f"real claude -p runs (median run of 5 per arm), played at {speed:.0f}x, window 50k", 16, DIM, "mm")
    return im

def card(f, L, R):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 30), "finish time over 5 runs per arm, same task", 26, FG, "mm")
    lo, hi, x0, x1 = 100, 420, 150, 900
    px = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    for y, a, name in ((150, "native", "native"), (260, "proxy", "precompact")):
        text(d, (20, y), name, 22, FG, "lm"); d.line([x0, y, x1, y], fill=PANE, width=3)
        for v in walls[a]: d.ellipse([px(v) - 9, y - 9, px(v) + 9, y + 9], fill=HOT if a == "native" else FG)
        m = statistics.median(walls[a]); d.line([px(m), y - 26, px(m), y + 26], fill=FG, width=3)
        text(d, (px(m), y + 44), f"median {m:.0f}s, mean {statistics.mean(walls[a]):.0f}s", 20, FG, "mm")
    for v in range(100, 421, 100): text(d, (px(v), 320), f"{v}s", 16, DIM, "mm")
    frozen = [sum(m for m in r["compact_ms"] if m) / 1000 for r in runs["native"]]
    tools = {a: statistics.mean(r["tool_calls"] for r in rs) for a, rs in runs.items()}
    for k, l in enumerate((f"native froze on compaction {min(frozen):.0f}-{max(frozen):.0f}s per run (mean {statistics.mean(frozen):.0f}s of {statistics.mean(walls['native']):.0f}s); precompact froze 0s",
                           f"the gap in median finish time is {statistics.median(walls['native']) - statistics.median(walls['proxy']):.0f}s, inside the run-to-run spread of both arms",
                           f"precompact runs made more tool calls on average ({tools['proxy']:.0f} vs {tools['native']:.0f})")):
        text(d, (W // 2, 370 + 30 * k), l, 19, FG if k == 0 else DIM, "mm")
    for x, arm in ((300, "native"), (700, "proxy")):
        im.paste((R if arm == "proxy" else L).final[3].resize((200, 150)), (x - 100, 455))
    text(d, (W // 2, 626), "all 10 runs produced a working animation (frames checked); context window scaled down to 50k so one task crosses it", 14, DIM, "mm")
    return im

L, R = Replay("native"), Replay("proxy")
frames = [race(i, L, R) for i in range(int(RACE * FPS * 1.0))] + [card(i, L, R) for i in range(int(END * FPS))]
frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
