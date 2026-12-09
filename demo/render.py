"""Replay a pinned run's commands (the game is deterministic) and take real OpenTTD screenshots of the whole map at sampled calls.
usage: uv run --with pillow python render.py <label> <samples> <town-id,town-id,town-id>  -> recordings/<label>/shot-<call>-t<k>.jpg (call index = number of commands applied)"""
import contextlib, io, json, os, shutil, subprocess, sys, time
from pathlib import Path
from PIL import Image
import ttd
label, n = sys.argv[1], int(sys.argv[2])
rec = ttd.HERE / "recordings" / label
cmds = json.load(open(rec / "result.json"))["cmds"]
last = [json.loads(l) for l in open(rec / "log.jsonl")][-1]["towns"]
CENTRES = [tuple(last[t][1:3]) for t in sys.argv[3].split(",")]  # town ids, the same for both arms
idx = sorted({round(i * (len(cmds) - 1) / (n - 1)) for i in range(n)})
ttd.WS = ttd.HERE / "runs-work" / ("replay-" + label)
env = dict(os.environ, LD_LIBRARY_PATH=f"{ttd.HERE}/root/usr/lib/x86_64-linux-gnu:{ttd.HERE}/root/usr/lib/x86_64-linux-gnu/pulseaudio")
saves = ttd.WS.parent / ("saves-" + label); shutil.rmtree(saves, ignore_errors=True); saves.mkdir()
for i, c in enumerate(cmds):
    if i == 0: ttd.setup(1234); ttd.run([["advance"]], 6000, new=True)
    else:
        with contextlib.redirect_stdout(io.StringIO()): ttd.cli(c)
    if i in idx: shutil.copy(ttd.WS / "game.sav", saves / f"{i}.sav")
for i in idx:
    shutil.copy(saves / f"{i}.sav", ttd.WS / "shot.sav")
    p = subprocess.Popen([str(ttd.HERE / "root/usr/games/openttd"), "-D", "-x", "-c", str(ttd.WS / "openttd.cfg"), "-b", "32bpp-simple", "-g", str(ttd.WS / "shot.sav")],
                         env=env, cwd=ttd.WS, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
    time.sleep(3.5); p.stdin.write(f"screenshot giant s{i}\\n".replace("\\n", "\n")); p.stdin.flush(); time.sleep(4.5); p.stdin.write("quit\n"); p.stdin.flush(); p.wait(30)
    im = Image.open(ttd.WS / f"screenshot/s{i}.png").convert("RGB")
    for k, (x, y) in enumerate(CENTRES):  # zoomed crops of the three towns that end up biggest
        sx, sy = (y - x) * 32 + 3908, (x + y) * 16 + 158
        im.crop((sx - 640, sy - 560, sx + 640, sy + 160)).save(rec / f"shot-{i}-t{k}.jpg", quality=88)
    (ttd.WS / f"screenshot/s{i}.png").unlink()
shutil.rmtree(saves)
print(label, idx)
