"""Replay two recorded sessions of the diamond task. usage: uv run --with pyte --with pillow python demo4/video.py native-label proxy-label out-prefix
The game panels are drawn from the snapshots the world logged after every command; the small terminals are the recorded Claude Code screens; both run on one real clock."""
import base64, json, os, subprocess, sys
from pathlib import Path
import pyte
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE_SECS, INTRO, OUTRO = 1920, 1080, 12, 60.0, 7.0, 9.0
BG, PANE, FG, DIM, HOT = (14, 14, 16), (24, 24, 28), (235, 235, 235), (130, 130, 138), (255, 120, 60)
root = Path(__file__).resolve().parent
labels = {"native": sys.argv[1], "proxy": sys.argv[2]}; out = sys.argv[3]
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
TF = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15); TFB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
def text(d, xy, s, size, fill=FG, anchor="la"): d.text(xy, s, font=font(size), fill=fill, anchor=anchor)

ANSI = {"black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121), "brown": (229, 229, 16), "blue": (36, 114, 200), "magenta": (188, 63, 188), "cyan": (17, 168, 205), "white": (229, 229, 229),
        "brightblack": (102, 102, 102), "brightred": (241, 76, 76), "brightgreen": (35, 209, 139), "brightbrown": (245, 245, 67), "brightblue": (59, 142, 234), "brightmagenta": (214, 112, 214), "brightcyan": (41, 184, 219), "brightwhite": (255, 255, 255)}
def color(c, default):
    if c == "default": return default
    if c in ANSI: return ANSI[c]
    try: return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError: return default

TILE = {"g": (84, 160, 70), "d": (121, 85, 56), "#": (112, 112, 118), "T": (92, 64, 38), "L": (44, 110, 48), "c": (112, 112, 118), "i": (112, 112, 118), "D": (112, 112, 118), "~": (240, 100, 30),
        "B": (8, 8, 10), "t": (170, 120, 60), "f": (80, 80, 86), "o": (150, 150, 156), "p": (190, 150, 90), "?": (40, 40, 44)}
ORE = {"c": (30, 30, 34), "i": (235, 150, 90), "D": (80, 235, 235)}
SKY, CAVE = (125, 185, 235), (22, 22, 28)
TS = 15
MILESTONES = ["log", "crafting_table", "wooden_pickaxe", "cobblestone", "stone_pickaxe", "coal", "raw_iron", "furnace", "iron_ingot", "iron_pickaxe", "diamond", "diamond_pickaxe"]

class Run:
    def __init__(s, arm):
        d = root / "recordings" / labels[arm]; s.arm = arm
        s.summary = json.load(open(d / "summary.json")); s.res = json.load(open(d / "result.json")); s.off = s.res["prompt_sent_at"]
        s.snaps = [json.loads(l) for l in open(d / "log.jsonl")]
        for x in s.snaps: x["t"] -= s.off
        s.chunks = [(t - s.off, base64.b64decode(b)) for t, b in (json.loads(l) for l in open(d / "raw.jsonl"))]
        s.screen = pyte.Screen(s.summary["cols"], s.summary["rows"]); s.stream = pyte.ByteStream(s.screen); s.next = 0; s.tcache = (None, None)
        s.spans = [(a - s.off, b - s.off) for a, b in s.res["spans"]]; s.won = None if s.res["won"] is None else s.res["won"] - s.off
        s.last_t = (s.won if s.won is not None else s.res["end"] - s.off); s.mcache = (None, None)
    def snap(s, t): return next((x for x in reversed(s.snaps) if x["t"] <= t), s.snaps[0])
    def stalled(s, t): return any(a <= t < b for a, b in s.spans)
    def map_image(s, sn):
        if s.mcache[0] is sn: return s.mcache[1]
        rows = sn["view"]; im = Image.new("RGB", (len(rows[0]) * TS, len(rows) * TS), SKY); d = ImageDraw.Draw(im)
        for x in range(len(rows[0])):
            sky = True
            for y, row in enumerate(rows):
                ch = row[x]
                if ch in " @" : col = SKY if sky else CAVE
                elif ch == "?": col = TILE["?"]; sky = False
                else: col = TILE.get(ch, (60, 60, 60)); sky = sky and ch == "L"
                d.rectangle([x * TS, y * TS, (x + 1) * TS - 1, (y + 1) * TS - 1], fill=col)
                if ch in ORE: d.rectangle([x * TS + 4, y * TS + 4, x * TS + 10, y * TS + 10], fill=ORE[ch])
                if ch == "@": d.rectangle([x * TS + 3, y * TS + 1, x * TS + 11, y * TS + 14], fill=(250, 250, 250)); d.rectangle([x * TS + 5, y * TS + 3, x * TS + 9, y * TS + 6], fill=(200, 60, 60))
        s.mcache = (sn, im); return im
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
        small = im.resize((440, 300), Image.LANCZOS); s.tcache = (s.next, small); return small

runs = {a: Run(a) for a in labels}
real_end = max(r.last_t for r in runs.values()); speed = real_end / RACE_SECS
prompt = (root / "prompt.txt").read_text().strip()

def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + " " + w).strip()
    return out + [line]

def clock(t): return f"{int(t) // 60}:{int(t) % 60:02d}"

def panel(im, d, x, label, r, t, other):
    shown = min(t, r.last_t); done = t >= r.last_t; r.snaps = r.snaps
    text(d, (x, 60), label, 36, FG); text(d, (x + 900, 60), clock(shown), 44, FG, "ra")
    sn = r.snap(t); stalled = r.arm == "native" and r.stalled(t)
    m = r.map_image(sn)
    if stalled: m = Image.blend(m, Image.new("RGB", m.size, BG), 0.35)
    im.paste(m, (x, 125))
    if stalled:
        a = t / speed * 360 * 1.5; cx, cy = x + 60, 125 + 62
        d.rectangle([x, 125, x + m.width, 125 + 124], fill=BG); d.arc([cx - 30, cy - 30, cx + 30, cy + 30], a, a + 270, fill=FG, width=7); text(d, (x + 120, cy), "Compacting conversation…", 34, FG, "lm")
    elif r.arm == "proxy" and any(a <= t < b for a, b in r.spans): text(d, (x + 12, 133), "compacting conversation in the background", 24, HOT)
    n = sum(1 for k in MILESTONES if k in sn["done"])
    for i, k in enumerate(MILESTONES): d.rectangle([x + i * 75, 575, x + i * 75 + 70, 591], fill=FG if k in sn["done"] else PANE)
    for i, name in enumerate(["log", "table", "wood pick", "cobble", "stone pick", "coal", "iron ore", "furnace", "iron", "iron pick", "diamond", "diamond pick"]): text(d, (x + i * 75 + 35, 602), name, 13, FG if MILESTONES[i] in sn["done"] else DIM, "mm")
    text(d, (x, 625), f"step {sn['step']} of {sn['total']}", 24, FG)
    lead = sn["step"] - other.snap(t)["step"]
    if lead >= 3: text(d, (x + 450, 625), f"ahead by {lead} steps", 30, (110, 240, 240), "mt")
    text(d, (x + 900, 625), (sn["done"][-1].replace("_", " ") + " " + clock(next(x["t"] for x in r.snaps if sn["done"][-1] in x["done"])) if sn["done"] else "start"), 24, DIM, "ra")
    im.paste(r.terminal(t), (x, 660)); inv = ", ".join(f"{k} {v}" for k, v in sn["inv"].items()) or "nothing"
    for i, l in enumerate(wrap("carrying: " + inv.replace("_", " "), 38)[:6]): text(d, (x + 470, 670 + 30 * i), l, 22, DIM)
    text(d, (x + 470, 880), f"commands: {sn['steps']}   depth: {sn['depth'] if sn['depth'] > 0 else 'surface'}", 22, DIM)
    if r.arm == "native": text(d, (x + 470, 915), f"compactions so far: {sum(1 for a, b in r.spans if b <= t)}", 22, DIM)
    else: text(d, (x + 470, 915), f"compactions so far: {sum(1 for a, b in r.spans if b <= t)}", 22, DIM)
    if done and r.won is not None: text(d, (x + 450, 380), "diamond pickaxe!", 70, (110, 240, 240), "mm"); d.text((x + 450, 450), clock(r.won), font=font(60), fill=FG, anchor="mm")

def race(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    panel(im, d, 20, "claude code", runs["native"], t, runs["proxy"]); panel(im, d, 980, "claude code + precompact", runs["proxy"], t, runs["native"])
    text(d, (W // 2, 1050), f"real sessions at {speed:.0f}x. controlled environment: same 192 steps for both, so the only difference is the compaction freeze", 18, DIM, "mm")
    return im

def intro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 200), "follow a 192-step tutorial to a diamond pickaxe", 60, FG, "mm")
    for i, l in enumerate(wrap(prompt, 62)): text(d, (W // 2, 360 + 48 * i), l, 34, FG, "mm")
    text(d, (W // 2, 760), "the same prompt goes to Claude Code with and without precompact", 30, DIM, "mm")
    text(d, (W // 2, 830), "the world is a simulation driven by one text command at a time (not the real game)", 26, DIM, "mm")
    return im

def outro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 70), "time to a diamond pickaxe", 44, FG, "mm")
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        r, x = runs[arm], 480 + k * 960
        text(d, (x, 180), label, 36, FG, "mm")
        text(d, (x, 320), clock(r.won) if r.won is not None else "not finished", 130, FG, "mm")
        text(d, (x, 440), f"{sum(1 for a, b in r.spans)} compactions, {sum(b - a for a, b in r.spans):.0f}s of them" + (" with the game waiting" if arm == "native" else " in the background"), 28, DIM, "mm")
    allruns = json.load(open(root / "recordings" / "all.json"))
    for i, line in enumerate(allruns["lines"]): text(d, (W // 2, 600 + 46 * i), line, 28, FG if i == 0 else DIM, "mm")
    text(d, (W // 2, 1040), allruns["footer"], 18, DIM, "mm")
    return im

frames = int(INTRO * FPS), int(RACE_SECS * FPS), int(OUTRO * FPS)
if os.environ.get("PREVIEW"):
    for item in os.environ["PREVIEW"].split(","):
        name, i = item.split(":"); {"intro": intro, "race": race, "outro": outro}[name](int(i)).save(f"/tmp/qa/m-{name}-{i}.png")
    raise SystemExit
tmp = Path(out + "-frames"); tmp.mkdir(exist_ok=True); n = 0
for count, fn in ((frames[0], intro), (frames[1], race), (frames[2], outro)):
    for i in range(count): fn(i).save(tmp / f"f{n:05d}.png"); n += 1
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", f"{out}.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf", "fps=8,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", f"{out}.gif"], check=True)
print(speed, {a: (r.won, r.spans) for a, r in runs.items()})
