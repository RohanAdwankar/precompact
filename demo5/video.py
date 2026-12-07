"""Replay two recorded code-migration sessions side by side. usage: uv run --with pyte --with pillow python demo5/video.py native-label proxy-label out-prefix
The file grid, counter and diffs come from the migrate tool's own log (every verified file, with its real diff); the small terminals are the recorded Claude Code screens."""
import base64, json, os, subprocess, sys
from pathlib import Path
import pyte
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE_SECS, INTRO, OUTRO = 1920, 1080, 12, 60.0, 7.0, 9.0
BG, PANE, FG, DIM, HOT, GREEN = (14, 14, 16), (28, 28, 32), (235, 235, 235), (130, 130, 138), (255, 120, 60), (70, 200, 110)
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

FILES = json.load(open(root / "files.json")); TOTAL = len(FILES); MARKS = [30, 60, 90, TOTAL]

class Run:
    def __init__(s, arm):
        d = root / "recordings" / labels[arm]; s.arm = arm
        s.summary = json.load(open(d / "summary.json")); s.res = json.load(open(d / "result.json")); s.off = s.res["prompt_sent_at"]
        s.snaps = [json.loads(l) for l in open(d / "log.jsonl")]
        for x in s.snaps: x["t"] -= s.off
        s.chunks = [(t - s.off, base64.b64decode(b)) for t, b in (json.loads(l) for l in open(d / "raw.jsonl"))]
        s.screen = pyte.Screen(s.summary["cols"], s.summary["rows"]); s.stream = pyte.ByteStream(s.screen); s.next = 0; s.tcache = (None, None)
        s.spans = [(a - s.off, b - s.off) for a, b in s.res["spans"]]; s.won = s.res["won"] - s.off; s.last_t = s.won
        s.mark = {m: next(x["t"] for x in s.snaps if x["k"] >= m) for m in MARKS}
    def snap(s, t): return next((x for x in reversed(s.snaps) if x["t"] <= t), None)
    def stalled(s, t): return s.arm == "native" and any(a <= t < b for a, b in s.spans)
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
def clock(t): return f"{int(t) // 60}:{int(t) % 60:02d}"
def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + " " + w).strip()
    return out + [line]

def done_count(r, t): sn = r.snap(t); return sn["k"] if sn else 0

def panel(im, d, x, label, r, t, other):
    done = t >= r.last_t; k = done_count(r, t); stalled = r.stalled(t); sn = r.snap(t)
    text(d, (x, 60), label, 36, FG); text(d, (x + 900, 60), clock(min(t, r.last_t)), 44, FG, "ra")
    text(d, (x, 150), f"files migrated {k}/{TOTAL}", 54, GREEN if k == TOTAL else FG)
    gx, gy, cell = x, 235, 25                                                    # one cell per file, green once its edit passed the check
    for i in range(TOTAL):
        cx, cy = gx + (i % 17) * (cell + 3), gy + (i // 17) * (cell + 3)
        col = (50, 90, 60) if (stalled and i < k) else GREEN if i < k else (255, 255, 255) if i == k and not done else PANE
        d.rectangle([cx, cy, cx + cell, cy + cell], fill=col)
    if sn:
        lines = [(f"repo/{sn['file']}", FG)] + [(l[:58], GREEN if l.startswith("+") and not l.startswith("+++") else HOT if l.startswith("-") and not l.startswith("---") else DIM) for l in sn["diff"][2:10]]
        for i, (l, c) in enumerate(lines): d.text((x + 480, 240 + 26 * i), l, font=mono(17), fill=c)
    if not done and k < TOTAL: text(d, (x + 480, 480), f"next: repo/{FILES[k]}", 20, DIM)
    if stalled:
        a = t / speed * 360 * 1.5; cx, cy = x + 60, 530
        d.rectangle([x, 505, x + 900, 560], fill=BG); d.arc([cx - 22, cy - 22, cx + 22, cy + 22], a, a + 270, fill=FG, width=6); text(d, (x + 100, cy), "Compacting conversation…", 32, FG, "lm")
    elif r.arm == "proxy" and any(a <= t < b for a, b in r.spans): text(d, (x, 535), "compacting conversation in the background", 24, HOT)
    lead = k - done_count(other, t)
    if lead >= 3: text(d, (x + 900, 535), f"ahead by {lead} files", 32, (110, 240, 240), "ra")
    reached = [m for m in MARKS if r.mark[m] <= t]
    text(d, (x, 595), "  ".join(f"{m} files {clock(r.mark[m])}" for m in reached) or "", 22, DIM)
    im.paste(r.terminal(t), (x, 660))
    text(d, (x + 470, 680), f"compactions so far: {sum(1 for a, b in r.spans if b <= t)}", 22, DIM)

def race(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    panel(im, d, 20, "claude code", runs["native"], t, runs["proxy"]); panel(im, d, 980, "claude code + precompact", runs["proxy"], t, runs["native"])
    text(d, (W // 2, 1050), f"real sessions at {speed:.0f}x. controlled task: same {TOTAL} files, one edit and one check each, so the only difference is the compaction freeze", 18, DIM, "mm")
    return im

def intro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 170), f"rename one function across {TOTAL} files", 62, FG, "mm")
    text(d, (W // 2, 250), "get_user_record  →  load_account_profile", 40, GREEN, "mm")
    for i, l in enumerate(wrap(prompt, 70)): text(d, (W // 2, 380 + 46 * i), l, 32, FG, "mm")
    text(d, (W // 2, 760), "the same prompt goes to Claude Code with and without precompact", 30, DIM, "mm")
    text(d, (W // 2, 820), "a tool shows each file and verifies each edit, so both runs do identical work", 26, DIM, "mm")
    return im

def outro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 70), f"time to migrate {TOTAL} files", 44, FG, "mm")
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        r, x = runs[arm], 480 + k * 960
        text(d, (x, 180), label, 36, FG, "mm"); text(d, (x, 320), clock(r.won), 130, FG, "mm")
        text(d, (x, 440), f"{len(r.spans)} compactions, {sum(b - a for a, b in r.spans):.0f}s of them" + (" with the work waiting" if arm == "native" else " in the background"), 28, DIM, "mm")
    allruns = json.load(open(root / "recordings" / "all.json"))
    for i, line in enumerate(allruns["lines"]): text(d, (W // 2, 600 + 46 * i), line, 28, FG if i == 0 else DIM, "mm")
    text(d, (W // 2, 1040), allruns["footer"], 18, DIM, "mm")
    return im

frames = int(INTRO * FPS), int(RACE_SECS * FPS), int(OUTRO * FPS)
if os.environ.get("PREVIEW"):
    for item in os.environ["PREVIEW"].split(","):
        name, i = item.split(":"); {"intro": intro, "race": race, "outro": outro}[name](int(i)).save(f"/tmp/qa/f5-{name}-{i}.png")
    raise SystemExit
tmp = Path(out + "-frames"); tmp.mkdir(exist_ok=True); n = 0
for count, fn in ((frames[0], intro), (frames[1], race), (frames[2], outro)):
    for i in range(count): fn(i).save(tmp / f"f{n:05d}.png"); n += 1
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", f"{out}.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf", "fps=8,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", f"{out}.gif"], check=True)
print(speed)
