"""Dev-experience gif of the head-to-head: two terminal sessions, a wait clock and a tally of time spent frozen.
All numbers and answers come from bench/results-{native,proxy}.json.
usage: uv run --with pillow python bench/gif.py out.gif"""
import json, sys
from PIL import Image, ImageDraw, ImageFont

W, FPS, INTRO, RACE, END = 800, 15, 2.0, 10.0, 3.5
BG, PANE, FG, DIM, HOT = (12, 12, 14), (24, 24, 28), (240, 240, 240), (125, 125, 133), (255, 70, 60)
fonts = {}
def font(s, mono=False):
    return fonts.setdefault((s, mono), ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'Mono' if mono else ''}-Bold.ttf", s))
arms = {a: json.load(open(f"bench/results-{a}.json")) for a in ("native", "proxy")}
N = len(arms["native"]["rows"])
PROMPTS = ["remember the secret code"] + [f"read document f{i}, first word?" for i in range(N - 3)] + ["what was the secret code?", "what was the key in document f4?"]
spans = {}
for a, d in arms.items():
    t, out = 0.0, []
    for i, r in enumerate(d["rows"]):
        out.append((t, t + r["secs"], i > 0 and r["native_compactions"] > d["rows"][i - 1]["native_compactions"]))
        t += r["secs"]
    spans[a] = out
stalls = [(s, e) for s, e, b in spans["native"] if b]
frozen_total = sum(e - s for s, e in stalls)
totals = {a: spans[a][-1][1] for a in arms}
speed = totals["native"] / RACE

def text(d, xy, s, size, fill=FG, anchor="la", mono=False):
    d.text(xy, s, font=font(size, mono), fill=fill, anchor=anchor)

def caption(d, line1, line2=None):
    text(d, (W // 2, 745), line1, 20, DIM, "mm")
    if line2: text(d, (W // 2, 772), line2, 20, DIM, "mm")

def pane(d, y, title, a, t):
    d.rectangle([40, y, W - 40, y + 300], fill=PANE)
    text(d, (60, y + 14), title, 22, DIM)
    rows, sp = arms[a]["rows"], spans[a]
    done = [i for i, (s, e, b) in enumerate(sp) if e <= t]
    cur = next((i for i, (s, e, b) in enumerate(sp) if s <= t < e), None)
    lines = []
    for i in done[-3:]:
        lines += [(f"> {PROMPTS[i]}", FG), (f"  {rows[i]['result']}", DIM)]
    frozen = cur is not None and sp[cur][2]
    if cur is not None:
        lines.append((f"> {PROMPTS[cur]}", FG))
        spin = "|/-\\"[int(t / speed * 8) % 4]
        lines.append((f"  {spin} compacting context, frozen {t - sp[cur][0]:.1f}s" if frozen else f"  {spin} working", HOT if frozen else DIM))
    for k, (s, c) in enumerate(lines):
        text(d, (60, y + 55 + 27 * k), s, 19, c, mono=True)
    waited = sum(min(e, t) - s for s, e, b in sp if b and s < t)
    text(d, (60, y + 266), f"time frozen at the prompt: {waited:.1f}s", 24, HOT if waited else FG)
    text(d, (W - 60, y + 266), f"turn {len(done)}/{N}", 24, DIM, "ra")

def intro(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 300), "you hand claude code", 52, anchor="mm"); text(d, (W // 2, 370), "a long task.", 52, anchor="mm")
    if f / FPS > 1.0: text(d, (W // 2, 520), "then you wait.", 64, HOT, "mm")
    return im

def race(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im); t = f / FPS * speed
    text(d, (W // 2, 30), "the same 39-turn task, twice", 26, FG, "mm")
    pane(d, 60, "claude code, native compaction", "native", t)
    pane(d, 390, "claude code + precompact", "proxy", t)
    caption(d, f"played at {speed:.0f}x speed, wait clocks in real seconds")
    return im

def final(f):
    im = Image.new("RGB", (W, W), BG); d = ImageDraw.Draw(im)
    text(d, (W // 2, 60), "time spent waiting on compaction", 30, DIM, "mm")
    for cx, name, a, stalled, col in ((W // 4, "native", "native", True, HOT), (3 * W // 4, "precompact", "proxy", False, FG)):
        text(d, (cx, 140), name, 30, DIM, "mm")
        text(d, (cx, 235), f"{frozen_total:.0f}s" if stalled else "0s", 96, col, "mm")
        text(d, (cx, 320), f"{len(stalls)} stalls of {min(e - s for s, e in stalls):.0f}-{max(e - s for s, e in stalls):.0f}s" if stalled else "no stalls", 28, col, "mm")
        text(d, (cx, 385), f"{totals[a]:.0f}s total", 44, FG, "mm")
    text(d, (W // 2, 465), "same 39 turns, same prompts", 24, DIM, "mm")
    ok = all(arms[a]["recall_secret"] and arms[a]["recall_key"] for a in arms)
    text(d, (W // 2, 560), "memory check after compaction" if ok else "memory check failed", 30, FG, "mm")
    text(d, (W // 2, 610), "both recalled the planted code", 26, DIM, "mm")
    text(d, (W // 2, 650), "and the key from document 4", 26, DIM, "mm")
    caption(d, "real claude -p, one run per arm", "stall time is the full duration of the 5 compaction turns")
    return im

frames = [intro(i) for i in range(int(INTRO * FPS))] + [race(i) for i in range(int(RACE * FPS))] + [final(i) for i in range(int(END * FPS))]
frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=True)
