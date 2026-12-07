"""Stateless OpenTTD runner. Each call loads the savegame in the workspace, runs one command inside the game
(a GameScript acting as the first company), advances a fixed number of ticks with the null video driver and saves."""
import os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = Path(os.environ.get("TTD_DIR", HERE / "game")).resolve()
TICKS_PER_DAY = 74
CFG = HERE / "openttd.cfg"


def setup(seed):
    shutil.rmtree(WS, ignore_errors=True)
    d = WS
    (d / "game").mkdir(parents=True)
    (d / "save/autosave").mkdir(parents=True)
    shutil.copy(CFG, WS / "openttd.cfg")
    for n in ["baseset", "lang", "scripts"]:
        (d / n).symlink_to(HERE / "root/usr/share/games/openttd" / n)
    (d / "ai").mkdir()
    for f in (HERE / "root/usr/share/games/openttd/ai").iterdir():
        (d / "ai" / f.name).symlink_to(f)
    (d / "ai/idle").symlink_to(HERE / "ai-src/idle")
    for f in (HERE / "root/usr/share/games/openttd/game").iterdir():
        (d / "game" / f.name).symlink_to(f)
    (d / "game/ttd").mkdir()
    (WS / "seed").write_text(str(seed))


def run(cmds, ticks, new=False):
    mutating = any(c[0] not in ("towns", "models", "state") for c in cmds)
    ticks = max(ticks, 300 if mutating else 10)  # script commands complete one tick each
    d = WS
    for f in ["info.nut"]:
        shutil.copy(HERE / "gs" / f, d / "game/ttd" / f)
    gs = (HERE / "gs/main.nut").read_text()
    lit = "[" + ",".join("[" + ",".join(f'"{a}"' if isinstance(a, str) else str(a) for a in c) + "]" for c in cmds) + "]"
    (d / "game/ttd/main.nut").write_text(f"CMDS <- {lit};\nWAIT <- {ticks - 2 if mutating and not new else 0};\n" + gs)
    env = dict(os.environ,
               LD_LIBRARY_PATH=f"{HERE}/root/usr/lib/x86_64-linux-gnu:{HERE}/root/usr/lib/x86_64-linux-gnu/pulseaudio")
    sav = WS / "save/autosave/exit.sav"
    start = ["-g", "-G", (WS / "seed").read_text()] if new else ["-g", str(WS / "game.sav")]
    r = subprocess.run([str(HERE / "root/usr/games/openttd"), "-v", f"null:ticks={ticks}", "-s", "null", "-m", "null",
                        "-b", "32bpp-simple", "-x", "-c", str(WS / "openttd.cfg"), "-d", "script=9", *start],
                       env=env, capture_output=True, text=True, cwd=WS)
    if not sav.exists():
        sys.exit("run failed:\n" + "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "AIInfo" not in l and l.startswith("[")  or "rror" in l)[-1500:])
    shutil.move(sav, WS / "game.sav")
    if os.environ.get("TTD_DEBUG"): print(r.stdout[-3000:], r.stderr[-3000:])
    return [l.split(" OUT ", 1)[1] for l in (r.stdout + r.stderr).splitlines() if " OUT " in l]


END_YEAR = 1953


def cli(argv):
    """ttd <towns|models|state|airport TOWN [TYPE]|buy FROM TO MODEL N|sell PLANE|loan AMOUNT|advance DAYS|new SEED>"""
    import json, time
    if argv[0] == "new":
        setup(int(argv[1])); run([["advance"]], 6000, new=True)
        argv = ["state"]
    name, args = argv[0], [int(a) for a in argv[1:]]
    if name == "advance":
        args = [max(1, min(args[0], 5))]
    query = name in ("towns", "models", "state")
    out = run([[name, *args]] + ([["state"]] if query and name != "state" else []), TICKS_PER_DAY * args[0] if name == "advance" else 0)
    year = int([l for l in out if l.startswith("state")][-1].split("date=")[1].split("-")[0])
    print("\n".join(out))
    if year >= END_YEAR:
        print("FINISHED: the game reached 1953-01-01. Report the final company value and stop.")
    with open(WS / "log.jsonl", "a") as f:
        f.write(json.dumps({"t": time.time(), "cmd": argv, "out": out}) + "\n")


if __name__ == "__main__":
    cli(sys.argv[1:])
