"""Replay two recorded Claude Code sessions side by side. usage: uv run --with pyte --with pillow python demo2/video.py native-label proxy-label out-prefix
Everything on screen is replayed from demo2/recordings/<label> (made by pin.py from record.py): the real terminal output with timestamps, plus compaction times; the game pictures come from demo2/shots.py."""
import base64, json, os, subprocess, sys
from pathlib import Path
import pyte
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, RACE_SECS, INTRO, OUTRO = 1920, 1080, 15, 34.0, 6.0, 8.0
BG, PANE, FG, DIM, HOT = (14, 14, 16), (22, 22, 26), (235, 235, 235), (130, 130, 138), (255, 120, 60)
root = Path(__file__).resolve().parent
labels = {"native": sys.argv[1], "proxy": sys.argv[2]}; out = sys.argv[3]
TF = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15); TFB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
CW, CH = 9, 18
font = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
def text(d, xy, s, size, fill=FG, anchor="la"): d.text(xy, s, font=font(size), fill=fill, anchor=anchor)

ANSI = {"black": (0, 0, 0), "red": (205, 49, 49), "green": (13, 188, 121), "brown": (229, 229, 16), "blue": (36, 114, 200), "magenta": (188, 63, 188), "cyan": (17, 168, 205), "white": (229, 229, 229),
        "brightblack": (102, 102, 102), "brightred": (241, 76, 76), "brightgreen": (35, 209, 139), "brightbrown": (245, 245, 67), "brightblue": (59, 142, 234), "brightmagenta": (214, 112, 214), "brightcyan": (41, 184, 219), "brightwhite": (255, 255, 255)}
def color(c, default):
    if c == "default": return default
    if c in ANSI: return ANSI[c]
    try: return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError: return default

class Session:
    def __init__(s, arm):
        d = root / "recordings" / labels[arm]
        s.summary = json.load(open(d / "summary.json")); c = json.load(open(d / "compactions.json"))
        s.off = c["prompt_sent_at"]   # the clock starts when the prompt is sent
        s.chunks = [(t - s.off, base64.b64decode(b)) for t, b in (json.loads(l) for l in open(d / "raw.jsonl"))]
        s.screen = pyte.Screen(s.summary["cols"], s.summary["rows"]); s.stream = pyte.ByteStream(s.screen); s.next = 0; s.cache = {}
        s.done = c["done"] - s.off; s.spans = [(a - s.off, b - s.off) for a, b in c["spans"]]
    def image_at(s, t):
        while s.next < len(s.chunks) and s.chunks[s.next][0] <= t: s.stream.feed(s.chunks[s.next][1]); s.next += 1
        key = (s.next,)
        if key in s.cache: return s.cache[key]
        im = Image.new("RGB", (s.summary["cols"] * CW, s.summary["rows"] * CH), PANE); d = ImageDraw.Draw(im)
        for y in range(s.summary["rows"]):
            line = s.screen.buffer[y]
            for x in range(s.summary["cols"]):
                c = line[x]
                bg, fg = color(c.bg, PANE), color(c.fg, FG)
                if c.reverse: bg, fg = fg, bg
                if bg != PANE: d.rectangle([x * CW, y * CH, (x + 1) * CW - 1, (y + 1) * CH - 1], fill=bg)
                if c.data.strip(): d.text((x * CW, y * CH), c.data, font=TFB if c.bold else TF, fill=fg)
        s.cache = {key: im}; return im

def timeline(d, x, y, w, s, t, run_end):
    d.rectangle([x, y, x + w, y + 14], fill=PANE)
    d.rectangle([x, y, x + w * min(t, s.done) / run_end, y + 14], fill=(70, 70, 76))
    for a, b in s.spans: d.rectangle([x + w * a / run_end, y, x + w * max(b, a + 1) / run_end, y + 14], fill=HOT)
    cx = x + w * min(t, s.done) / run_end; d.line([(cx, y - 4), (cx, y + 18)], fill=FG, width=2)

def wrap(s, n):
    out, line = [], ""
    for w in s.split():
        if len(line) + len(w) + 1 > n: out.append(line); line = w
        else: line = (line + " " + w).strip()
    return out + [line]

sess = {a: Session(a) for a in labels}
real_end = max(s.done for s in sess.values()); speed = real_end / RACE_SECS
prompts = {1: (root / "prompt1.txt").read_text().strip(), 2: (root / "prompt2.txt").read_text().strip()}
start_imgs = [Image.open(f"{root}/shots/start/s{i}.png").convert("RGB").resize((800, 450)) for i in (0, 1)]
game = {a: [Image.open(f"{root}/shots/{a}/s{i}.png").convert("RGB").resize((440, 248)) for i in (0, 3)] for a in labels}

def intro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); n = int(f / FPS * 2) % 2
    im.paste(start_imgs[n], (80, 120)); text(d, (480, 600), "the project we start from", 28, DIM, "mm")
    text(d, (980, 130), "first prompt, run once before the demo", 26, DIM)
    for i, l in enumerate(wrap(prompts[1], 70)): text(d, (980, 180 + 34 * i), l, 22)
    text(d, (980, 600), "the prompt both sessions get", 26, DIM)
    for i, l in enumerate(wrap(prompts[2], 40)): text(d, (980, 650 + 46 * i), l, 34)
    return im

def race(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        s, x = sess[arm], 40 + k * 940
        text(d, (x, 60), label, 36, FG)
        shown = min(t, s.done); text(d, (x + 900, 60), f"{int(shown) // 60}:{int(shown) % 60:02d}" + ("  done" if t >= s.done else ""), 36, FG if t < s.done else DIM, "ra")
        im.paste(s.image_at(t), (x, 120)); timeline(d, x, 760, 900, s, t, real_end)
        if arm == "proxy":
            active = [l for a, b in s.spans if a <= t < b for l in ["compacting conversation in the background"]]
            text(d, (x, 800), active[0] if active else "", 26, HOT)
    text(d, (W // 2, 1040), f"real sessions replayed at {speed:.0f}x. orange marks: compaction. context window set to 40k tokens on purpose so compaction happens in minutes", 20, DIM, "mm")
    return im

def outro(f):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 50), "what each session finished", 38, FG, "mm")
    for k, (arm, label) in enumerate((("native", "claude code"), ("proxy", "claude code + precompact"))):
        s, x = sess[arm], 40 + k * 940
        text(d, (x + 450, 140), label, 34, FG, "mm"); text(d, (x + 450, 230), f"{s.done:.0f}s", 100, FG, "mm")
        for i, g in enumerate(game[arm]): im.paste(g, (x + 5 + i * 450, 340))
        text(d, (x + 225, 610), "start screen", 24, DIM, "mm"); text(d, (x + 675, 610), "after enter, space, right arrow", 24, DIM, "mm")
        text(d, (x + 450, 700), f"compactions: {len(s.spans)}", 34, FG, "mm")
    text(d, (W // 2, 1040), "the median session of 3 per arm, same prompt, same project, same machine", 20, DIM, "mm")
    return im

frames = int(INTRO * FPS), int(RACE_SECS * FPS), int(OUTRO * FPS)
if os.environ.get("PREVIEW"):  # PREVIEW=intro:10,race:200,outro:5 renders just those frames to /tmp/qa
    for item in os.environ["PREVIEW"].split(","):
        name, i = item.split(":"); {"intro": intro, "race": race, "outro": outro}[name](int(i)).save(f"/tmp/qa/preview-{name}-{i}.png")
    raise SystemExit
tmp = Path(out + "-frames"); tmp.mkdir(exist_ok=True)
n = 0
for part, count, fn in (("intro", frames[0], intro), ("race", frames[1], race), ("outro", frames[2], outro)):
    for i in range(count): fn(i).save(tmp / f"f{n:05d}.png"); n += 1
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/f%05d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", f"{out}.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}.mp4", "-vf", "fps=10,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer", f"{out}.gif"], check=True)
print(speed, [s.done for s in sess.values()], {a: s.spans for a, s in sess.items()})
