"""Derives the tutorial world ./mc from mc.base: the same world, but every output says the next command and only that command is accepted.
usage: python3 demo4/build_mc.py   (after solver.py has written script.json)"""
import os
here = os.path.dirname(os.path.abspath(__file__)); s = open(f"{here}/mc.base").read()
a = s.index("def main():"); b = s.index("if __name__")
main = '''def main():
    time.sleep(1.0)  # every command takes a second, like a game client
    S = load(); script = json.load(open(os.path.join(HERE, "script.json")))
    step = S.get("step", 0); line = " ".join(sys.argv[1:]); total = len(script)
    if step >= total: msg = "Tutorial complete. You have a diamond pickaxe. You win!"
    elif not line: msg = "Guided tutorial of a Minecraft-like world. Every output ends with the next command. Run exactly that command, one command per call."
    elif line == script[step]:
        cmd, *a = line.split()
        try: msg = act(S, cmd, a)
        except (KeyError, IndexError, ValueError): msg = "Bad arguments."
        step += 1; S["step"] = step; S["steps"] += 1
    else: msg = "That is not the next step of the tutorial."
    px, py = S["pos"]; depth = py - surface(px)
    rows = view(S, 80, 34)
    print(msg.strip()); print("\\n".join(rows)); print(f"x={px} depth={'surface' if depth <= 0 else depth} health={S['health']}  " + ("inventory: " + (", ".join(f"{k} x{v}" for k, v in S["inv"].items()) or "empty")))
    print(f"Step {min(step, total)} of {total}." + (f" Next: ./mc {script[step]}" if step < total else " Done."))
    json.dump(S, open(STATE, "w"))
    with open(LOG, "a") as f: f.write(json.dumps({"t": time.time(), "cmd": line, "pos": S["pos"], "depth": depth, "inv": S["inv"], "done": S["done"], "deaths": S["deaths"], "steps": S["steps"], "step": step, "total": total, "view": view(S, 30, 14)}) + "\\n")

'''
open(f"{here}/mc", "w").write(s[:a] + main + s[b:]); os.chmod(f"{here}/mc", 0o755)
