"""Serve the repo and render /cube/index.html?t=<t> with headless Chrome. usage: python3 render.py 0.5 3.1 ..."""
import functools, glob, http.server, os, subprocess, sys, threading
chrome = glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell"))[0]
env = {**os.environ, "LD_LIBRARY_PATH": os.path.expanduser("~/chromelibs/root/usr/lib/x86_64-linux-gnu")}
os.makedirs("shots", exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
handler = functools.partial(Quiet, directory=".")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
for t in sys.argv[1:]:
    out = f"shots/t{t}.png"
    subprocess.run([chrome, "--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--window-size=800,600",
                    "--virtual-time-budget=4000", f"--screenshot={out}", f"http://127.0.0.1:{srv.server_address[1]}/cube/index.html?t={t}"], capture_output=True, timeout=60, env=env)
    print(out)
