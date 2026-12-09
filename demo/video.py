"""Replay the median OpenTTD session of each arm side by side on one real clock. usage: uv run --with pyte --with pillow python video.py out-prefix
The towns are real OpenTTD screenshots (render.py); the small terminals are the recorded Claude Code screens."""
import base64, json, os, subprocess, sys
from pathlib import Path
import pyte
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE_SECS, INTRO, OUTRO = 1920, 1080, 12, 60.0, 7.0, 9.0
BG, PANE, FG, DIM, HOT = (14, 14, 16), (24, 24, 28), (235, 235, 235), (130, 130, 138), (255, 120, 60)
root = Path(__file__).resolve().parent
out = sys.argv[1]
results = {p.parent.name: json.load(open(p)) for p in sorted((root / "recordings").glob("ottd2-*/result.json"))}
median = lambda arm: sorted((l for l in results if l.startswith("ottd2-" + arm)), key=lambda l: results[l]["end"])[len([l for l in results if l.startswith("ottd2-" + arm)]) // 2]
labels = {"native": median("n"), "proxy": median("p")}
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


TOWNS = json.load(open(root / "recordings" / "towns.json"))  # ids of the three towns shown, the same for both arms
class Run:
    def __init__(s, arm):
        d = root / "recordings" / labels[arm]; s.arm = arm; s.dir = d
        s.summary = json.load(open(d / "summary.json")); s.res = results[labels[arm]]; s.off = s.res["prompt_sent_at"]
        s.snaps = [json.loads(l) for l in open(d / "log.jsonl")]
        for x in s.snaps: x["t"] -= s.off
        s.chunks = [(t - s.off, base64.b64decode(b)) for t, b in (json.loads(l) for l in open(d / "raw.jsonl"))]
        s.screen = pyte.Screen(s.summary["cols"], s.summary["rows"]); s.stream = pyte.ByteStream(s.screen); s.next = 0; s.tcache = (None, None)
        s.spans = [(a - s.off, b - s.off) for a, b in s.res["spans"]]; s.last_t = s.snaps[-1]["t"]
        s.shots = sorted({int(p.stem.split("-")[1]) for p in d.glob("shot-*-t0.jpg")}); s.mcache = {}
        for x in s.snaps: x["top"] = sum(sorted((v[0] for v in x["towns"].values()), reverse=True)[:3])
    def idx(s, t): return max((i for i, x in enumerate(s.snaps) if x["t"] <= t), default=0)
    def snap(s, t): return s.snaps[s.idx(t)]
    def stalled(s, t): return any(a <= t < b for a, b in s.spans)
    def crop(s, t, k, size):
        j = max(i for i in s.shots if i <= s.idx(t))
        if (j, k, size) not in s.mcache: s.mcache[(j, k, size)] = Image.open(s.dir / f"shot-{j}-t{k}.jpg").resize(size, Image.LANCZOS)
        return s.mcache[(j, k, size)]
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
TOPMAX = max(x["top"] for r in runs.values() for x in r.snaps)

def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + " " + w).strip()
    return out + [line]

def clock(t): return f"{int(t) // 60}:{int(t) % 60:02d}"
money = lambda v: f"{v:,}"
year = lambda sn: int(sn["date"].split("-")[0])

def graph(d, x, y, w, h, r, other, t):
    d.line([x, y + h, x + w, y + h], fill=DIM); d.line([x, y, x, y + h], fill=DIM)
    text(d, (x + 8, y), "people in the three towns against time", 18, DIM)
    for rr, col in ((other, DIM), (r, FG)):
        pts = [(x + min(s["t"], real_end) / real_end * w, y + h - s["top"] / TOPMAX * h) for s in rr.snaps if s["t"] <= t]
        if len(pts) > 1: d.line(pts, fill=col, width=3 if rr is r else 2)
    text(d, (x + w, y + h + 6), clock(real_end), 16, DIM, "ra"); text(d, (x, y + h + 6), "0:00", 16, DIM)

def panel(im, d, x, label, r, t, other):
    shown = min(t, r.last_t); done = t >= r.last_t
    text(d, (x, 52), label, 34, FG); text(d, (x + 900, 52), clock(shown), 42, FG, "ra")
    sn = r.snap(t); stalled = r.arm == "native" and r.stalled(t)
    big = r.crop(t, 0, (540, 304))
    if stalled: big = Image.blend(big, Image.new("RGB", big.size, BG), 0.45)
    im.paste(big, (x, 105))
    for k in (1, 2):
        c = r.crop(t, k, (350, 197))
        if stalled: c = Image.blend(c, Image.new("RGB", c.size, BG), 0.45)
        im.paste(c, (x + 550, 105 + (k - 1) * 207))
    if stalled:
        a = t / speed * 360 * 1.5; cx, cy = x + 40, 105 + 40
        d.rectangle([x, 105, x + 540, 105 + 80], fill=BG); d.arc([cx - 24, cy - 24, cx + 24, cy + 24], a, a + 270, fill=FG, width=6); text(d, (x + 80, cy), "Compacting conversation…", 28, FG, "lm")
    elif r.arm == "proxy" and any(a <= t < b for a, b in r.spans): text(d, (x + 10, 113), "compacting conversation in the background", 22, HOT)
    text(d, (x, 425), sn["date"], 40, FG); text(d, (x + 280, 437), f"{sn['planes']} planes, {sn['airports']} airports", 20, DIM)
    for k, tid in enumerate(TOWNS):
        v = sn["towns"].get(str(tid)) or [0, 0, 0, "?"]
        text(d, (x, 485 + 36 * k), v[3], 26, DIM); text(d, (x + 540, 485 + 36 * k), f"{money(v[0])} people", 28, FG, "ra")
    lead = sn["day"] - other.snap(t)["day"]
    if done: text(d, (x + 540, 592), "reached 2000", 30, FG, "ra")
    elif lead >= 372: text(d, (x + 540, 592), f"ahead by {lead // 372} game years", 28, FG, "ra")
    im.paste(r.terminal(t), (x, 640)); graph(d, x + 480, 650, 410, 260, r, other, t)
    text(d, (x, 960), f"{sum(1 for a, b in r.spans if b <= t)} compactions so far", 22, DIM)

def race(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    panel(im, d, 20, "claude code", runs["native"], t, runs["proxy"]); panel(im, d, 980, "claude code + precompact", runs["proxy"], t, runs["native"])
    text(d, (W // 2, 1040), f"real sessions at {speed:.0f}x, real OpenTTD screenshots of the three biggest towns. fixed seed, same game and tools in both arms; the agent's own choices differ between runs", 17, DIM, "mm")
    return im

def intro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 200), "grow towns in OpenTTD from 1950 to 2000", 60, FG, "mm")
    for i, l in enumerate(wrap(prompt, 90)): text(d, (W // 2, 310 + 36 * i), l, 24, FG, "mm")
    text(d, (W // 2, 840), "the same prompt goes to Claude Code with and without precompact", 30, DIM, "mm")
    text(d, (W // 2, 900), "real OpenTTD 15.1, fixed map seed, the game only moves when the agent runs a command", 26, DIM, "mm")
    text(d, (W // 2, 960), "setup: 128x128 map, no breakdowns or disasters, very fast town growth, passenger generation x4; every command prints the full state", 22, DIM, "mm")
    return im

def outro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 70), "time to reach 2000 (shown run is the median of each arm)", 44, FG, "mm")
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        r, x = runs[arm], 480 + k * 960
        text(d, (x, 180), label, 36, FG, "mm"); text(d, (x, 320), clock(r.last_t), 130, FG, "mm")
        text(d, (x, 440), f"{len(r.spans)} compactions, {sum(b - a for a, b in r.spans):.0f}s of them" + (" with the game waiting" if arm == "native" else " in the background"), 28, DIM, "mm")
        text(d, (x, 490), f"people in the three towns at the end: {money(r.snaps[-1]['top'])}", 28, DIM, "mm")
    for i, line in enumerate(summary_lines()): text(d, (W // 2, 620 + 46 * i), line, 28, FG if i == 0 else DIM, "mm")
    text(d, (W // 2, 1040), FOOTER, 18, DIM, "mm")
    return im

def summary_lines():
    def reach(l, th):
        sn = [json.loads(x) for x in open(root / "recordings" / l / "log.jsonl")]; off = results[l]["prompt_sent_at"]
        return next(x["t"] - off for x in sn if sum(sorted((v[0] for v in x["towns"].values()), reverse=True)[:3]) >= th)
    f = lambda arm: sorted(l for l in results if l.startswith("ottd2-" + arm))
    med = lambda arm, fn: sorted(fn(l) for l in f(arm))[len(f(arm)) // 2]
    end = lambda l: results[l]["end"] - results[l]["prompt_sent_at"]
    rows = lambda arm, fn: "  ".join(f"{round(fn(l))}s" for l in f(arm))
    return [f"seconds to 2000, all runs: native {rows('n', end)}   precompact {rows('p', end)}",
            f"seconds until 40,000 people live in the three towns: native {rows('n', lambda l: reach(l, 40000))}   precompact {rows('p', lambda l: reach(l, 40000))}",
            f"medians: 40,000 people at native {med('n', lambda l: reach(l, 40000)):.0f}s, precompact {med('p', lambda l: reach(l, 40000)):.0f}s; 2000 at native {med('n', end):.0f}s, precompact {med('p', end):.0f}s",
            "earlier flat-map 1950 to 1953 run: precompact ahead by 22% at the median (kept in the README)"]
FOOTER = "same seed, map, tools and prompt; each arm is an interleaved set of real sessions, so model latency and the agent's own strategy vary between runs"

frames = int(INTRO * FPS), int(RACE_SECS * FPS), int(OUTRO * FPS)
if os.environ.get("PREVIEW"):
    for item in os.environ["PREVIEW"].split(","):
        name, i = item.split(":"); {"intro": intro, "race": race, "outro": outro}[name](int(i)).save(f"/tmp/qa/o2-{name}-{i}.png")
    raise SystemExit
tmp = Path(out + "-frames"); tmp.mkdir(exist_ok=True); n = 0
for count, fn in ((frames[0], intro), (frames[1], race), (frames[2], outro)):
    for i in range(count): fn(i).save(tmp / f"f{n:05d}.png"); n += 1
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", f"{out}.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf", "fps=8,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", f"{out}.gif"], check=True)
print(speed, labels)
