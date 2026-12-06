"""Open each arm's finished game in headless Chrome, press enter, space and the right arrow with a screenshot after each, and record whether the page logged errors. Whether it plays is judged by looking at the screenshots.
usage: uv run --with playwright --with pillow python demo2/verdict.py native-label proxy-label"""
import json, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent
jobs = {"start": root / "start/index.html", "native": Path(f"/tmp/precompact-runs/{sys.argv[1]}/work/index.html"), "proxy": Path(f"/tmp/precompact-runs/{sys.argv[2]}/work/index.html")}
verdict = {}
for arm, page in jobs.items():
    r = subprocess.run(["uv", "run", "--with", "playwright", "--with", "pillow", "python", str(root / "shots.py"), str(page), str(root / "shots" / arm), "Enter", "Space", "ArrowRight"], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-800:])
    errors = json.loads(r.stdout.strip().splitlines()[-1])["errors"]
    verdict[arm] = {"errors": errors}
(root / "shots" / "verdict.json").write_text(json.dumps(verdict, indent=1)); print(json.dumps(verdict, indent=1))
