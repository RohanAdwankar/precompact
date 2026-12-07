"""Replay two recorded maze sessions side by side. usage: uv run --with pyte --with pillow python demo6/video.py native-label proxy-label out-prefix
Trails, step counts and decisions come from the maze tool's own log (every move with the signpost line it was given); the small terminals are the recorded Claude Code screens."""
import base64, json, os, subprocess, sys
from pathlib import Path
import pyte
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE_SECS, INTRO, OUTRO = 1920, 1080, 12, 60.0, 7.0, 9.0
BG, PANE, FG, DIM, HOT, TRAIL = (14, 14, 16), (28, 28, 32), (235, 235, 235), (130, 130, 138), (255, 120, 60), {"native": (235, 235, 235), "proxy": (70, 200, 110)}
root = Path(__file__).resolve().parent
labels = {"native": sys.argv[1], "proxy": sys.argv[2]}; out = sys.argv[3]
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
mono = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)
TF, TFB = mono(15), ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
def text(d, xy, s, size, fill=FG, anchor="la"): d.text(xy, s, font=font(size), fill=fill, anchor=anchor)
ANSI = {"black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121), "brown": (229, 229, 16), "blue": (36, 114, 200), "magenta": (188, 63, 188), "cyan": (17, 168, 205), "white": (229, 229, 229),
        "brightblack": (102, 102, 102), "brightred": (241, 76, 76), "brightgreen": (35, 209, 139), "brightbrown": (245, 245, 67), "brightblue": (59, 142, 234), "brightmagenta": (214, 112, 214), "brightcyan": (41, 184, 219), "brightwhite": (255, 255, 255)}
def color(c, default):
    if c == "default": return default
    if c in ANSI: return ANSI[c]
    try: return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError: return default

M = json.load(open(root / "maze.json")); MW, MH = M["w"], M["h"]; TOTAL = len(M["path"]) - 1; EXIT = tuple(M["exit"]); CELL = 27
MARKS = [50, 100, 150, 200, TOTAL]

class Run:
    def __init__(s, arm):
        d = root / "recordings" / labels[arm]; s.arm = arm
        s.summary = json.load(open(d / "summary.json")); s.res = json.load(open(d / "result.json")); s.off = s.res["prompt_sent_at"]
        s.snaps = [json.loads(l) for l in open(d / "log.jsonl")]
        for x in s.snaps: x["t"] -= s.off
        s.chunks = [(t - s.off, base64.b64decode(b)) for t, b in (json.loads(l) for l in open(d / "raw.jsonl"))]
        s.screen = pyte.Screen(s.summary["cols"], s.summary["rows"]); s.stream = pyte.ByteStream(s.screen); s.next = 0; s.tcache = (None, None)
        s.spans = [(a - s.off, b - s.off) for a, b in s.res["spans"]]; s.won = s.res["won"] - s.off; s.last_t = s.won
        s.mark = {m: next(x["t"] for x in s.snaps if x["step"] >= m) for m in MARKS}
    def upto(s, t): return [x for x in s.snaps if x["t"] <= t]
    def stalled(s, t): return s.arm == "native" and any(a <= t < b for a, b in s.spans)
    def steps(s, t): return len(s.upto(t))
    def terminal(s, t):
        while s.next < len(s.chunks) and s.chunks[s.next][0] <= t: s.stream.feed(s.chunks[s.next][1]); s.next += 1
        if s.tcache[0] == s.next: return s.tcache[1]
        im = Image.new("RGB", (s.summary["cols"] * 9, s.summary["rows"] * 18), PANE); d = ImageDraw.Draw(im)
        for y in range(s.summary["rows"]):
            line = s.screen.buffer[y]
            for x in range(s.summary["cols"]):
                c = line[x]; bg, fg = color(c.bg, PANE), color(c.fg, FG)
                if c.reverse: bg, fg = fg, bg
                if bg != PANE: d.rectangle([x * 9, y * 18, (x + 1) * 9 - 1, (y + 1) * 18 - 1], fill=bg)
                if c.data.strip(): d.text((x * 9, y * 18), c.data, font=TFB if c.bold else TF, fill=fg)
        small = im.resize((250, 170), Image.LANCZOS); s.tcache = (s.next, small); return small

runs = {a: Run(a) for a in labels}
real_end = max(r.last_t for r in runs.values()); speed = real_end / RACE_SECS
prompt = (root / "prompt.txt").read_text().strip()
def clock(t): return f"{int(t) // 60}:{int(t) % 60:02d}"
def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + " " + w).strip()
    return out + [line]

def maze_base():
    im = Image.new("RGB", (MW * CELL, MH * CELL), PANE); d = ImageDraw.Draw(im)
    for y in range(MH):
        for x in range(MW):
            ex = M["open"][f"{x},{y}"]; x0, y0 = x * CELL, y * CELL
            if "north" not in ex: d.line([(x0, y0), (x0 + CELL, y0)], fill=(95, 95, 105), width=2)
            if "west" not in ex: d.line([(x0, y0), (x0, y0 + CELL)], fill=(95, 95, 105), width=2)
            if "south" not in ex: d.line([(x0, y0 + CELL), (x0 + CELL, y0 + CELL)], fill=(95, 95, 105), width=2)
            if "east" not in ex: d.line([(x0 + CELL, y0), (x0 + CELL, y0 + CELL)], fill=(95, 95, 105), width=2)
    ex, ey = EXIT; d.rectangle([ex * CELL + 4, ey * CELL + 4, ex * CELL + CELL - 4, ey * CELL + CELL - 4], outline=(255, 210, 90), width=3)
    return im
BASE = maze_base()

def trail_image(r, t, stalled):
    im = BASE.copy(); d = ImageDraw.Draw(im); col = TRAIL[r.arm]; col = tuple(c // 2 for c in col) if stalled else col
    pos = (0, 0); cells = [(0, 0)]
    for x in r.upto(t): cells.append(tuple(x["to"]))
    for (a, b) in zip(cells, cells[1:]): d.line([(a[0] * CELL + CELL // 2, a[1] * CELL + CELL // 2), (b[0] * CELL + CELL // 2, b[1] * CELL + CELL // 2)], fill=col, width=6)
    cx, cy = cells[-1]; d.ellipse([cx * CELL + 3, cy * CELL + 3, cx * CELL + CELL - 3, cy * CELL + CELL - 3], fill=(255, 255, 255) if not stalled else (255, 120, 60))
    return im

def panel(im, d, x, label, r, t, other):
    done = t >= r.last_t; k = r.steps(t); stalled = r.stalled(t)
    text(d, (x, 55), label, 36, FG); text(d, (x + 900, 55), clock(min(t, r.last_t)), 44, FG, "ra")
    text(d, (x, 115), f"step {k} of {TOTAL}", 54, TRAIL[r.arm] if r.arm == "proxy" else FG)
    lead = k - other.steps(t)
    if lead >= 3: text(d, (x + 900, 125), f"ahead by {lead} steps", 34, (110, 240, 240), "ra")
    mx, my = x, 195; im.paste(trail_image(r, t, stalled), (mx, my))
    if stalled:
        a = t / speed * 360 * 1.5; cx, cy = mx + 70, my + 60
        d.rectangle([mx, my, mx + MW * CELL, my + 120], fill=BG); d.arc([cx - 36, cy - 36, cx + 36, cy + 36], a, a + 270, fill=FG, width=8)
        text(d, (mx + 130, cy), "Compacting conversation…", 36, FG, "lm"); text(d, (mx + 130, cy + 42), f"stuck for {sum(min(b, t) - a_ for a_, b in r.spans if a_ <= t < b):.0f}s", 22, HOT, "lm")
    elif r.arm == "proxy" and any(a <= t < b for a, b in r.spans): d.rectangle([mx, my, mx + 480, my + 36], fill=BG); text(d, (mx + 10, my + 5), "compacting conversation in the background", 24, HOT)
    last = r.upto(t)[-1] if k else None
    if last:
        text(d, (x, 680), "decision at the last signpost", 20, DIM)
        text(d, (x, 710), f"at ({last['from'][0]},{last['from'][1]}) the line for parcel 17 says {last['sign']}", 26, FG)
        text(d, (x, 750), f"it went {last['went']}", 26, TRAIL[r.arm] if last["right"] else HOT)
    reached = [m for m in MARKS if r.mark[m] <= t]
    text(d, (x, 850), "  ".join(f"{m}: {clock(r.mark[m])}" for m in reached), 18, DIM); text(d, (x, 825), "time at step", 16, DIM)
    im.paste(r.terminal(t), (x + 650, 800 - 30))
    text(d, (x + 650, 960 + 20), f"compactions so far: {sum(1 for a, b in r.spans if b <= t)}", 20, DIM)

def race(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    panel(im, d, 20, "claude code", runs["native"], t, runs["proxy"]); panel(im, d, 980, "claude code + precompact", runs["proxy"], t, runs["native"])
    text(d, (W // 2, 1050), f"real sessions at {speed:.0f}x. controlled maze: same maze, a signpost at every cell, one correct move each, so the only difference is the compaction freeze", 18, DIM, "mm")
    return im

def intro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 150), "find the way through a signposted maze", 62, FG, "mm")
    im.paste(BASE.resize((MW * 22, MH * 22)), (W // 2 - MW * 11, 210))
    for i, l in enumerate(wrap(prompt, 80)): text(d, (W // 2, 660 + 40 * i), l, 30, FG, "mm")
    text(d, (W // 2, 880), "every cell has a sign: parcel 17 east, parcel 22 north, ... the agent must remember its parcel and follow that line", 26, DIM, "mm")
    text(d, (W // 2, 930), "the same prompt goes to Claude Code with and without precompact", 26, DIM, "mm")
    return im

def outro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 70), "time to deliver the parcel", 44, FG, "mm")
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        r, x = runs[arm], 480 + k * 960
        text(d, (x, 180), label, 36, FG, "mm"); text(d, (x, 320), clock(r.won), 130, FG, "mm")
        text(d, (x, 440), f"{len(r.spans)} compactions, {sum(b - a for a, b in r.spans):.0f}s of them" + (" with the agent stuck" if arm == "native" else " in the background"), 28, DIM, "mm")
    allruns = json.load(open(root / "recordings" / "all.json"))
    for i, line in enumerate(allruns["lines"]): text(d, (W // 2, 590 + 44 * i), line, 28, FG if i == 0 else DIM, "mm")
    text(d, (W // 2, 1040), allruns["footer"], 18, DIM, "mm")
    return im

frames = int(INTRO * FPS), int(RACE_SECS * FPS), int(OUTRO * FPS)
if os.environ.get("PREVIEW"):
    for item in os.environ["PREVIEW"].split(","):
        name, i = item.split(":"); {"intro": intro, "race": race, "outro": outro}[name](int(i)).save(f"/tmp/qa/f6-{name}-{i}.png")
    raise SystemExit
tmp = Path(os.environ.get("FRAMES", out + "-frames")); tmp.mkdir(parents=True, exist_ok=True); n = 0
for count, fn in ((frames[0], intro), (frames[1], race), (frames[2], outro)):
    for i in range(count): fn(i).save(tmp / f"f{n:05d}.png"); n += 1
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", f"{out}.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf", "fps=8,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", f"{out}.gif"], check=True)
print(speed)
