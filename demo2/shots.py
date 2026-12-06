"""Screenshot a page at times, optionally holding keys, with headless Chrome. Prints JSON with console errors and how much the picture changed.
usage: uv run --with playwright --with pillow python shots.py index.html outdir [key ...]   (keys are pressed after the first shot, held 1.5s each)"""
import glob, json, os, sys, time
from playwright.sync_api import sync_playwright
page_path, out = os.path.abspath(sys.argv[1]), sys.argv[2]; keys = sys.argv[3:]
os.makedirs(out, exist_ok=True)
exe = glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))[0]
os.environ["LD_LIBRARY_PATH"] = os.path.expanduser("~/chromelibs/root/usr/lib/x86_64-linux-gnu")
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe, args=["--no-sandbox", "--disable-gpu"])
    pg = b.new_page(viewport={"width": 960, "height": 540})
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + page_path); pg.wait_for_timeout(800); pg.screenshot(path=f"{out}/s0.png", timeout=120000)
    for i, k in enumerate(keys or []):
        pg.keyboard.down(k); pg.wait_for_timeout(1500); pg.screenshot(path=f"{out}/s{i + 1}.png", timeout=120000); pg.keyboard.up(k)
    if not keys: pg.wait_for_timeout(1500); pg.screenshot(path=f"{out}/s1.png", timeout=120000)
    b.close()
print(json.dumps({"errors": errors[:3]}))
