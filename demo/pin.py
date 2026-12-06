"""Copy one run's summary, events, context and frames into demo/pinned/<label> so later runs cannot overwrite what a gif shows.
usage: python3 demo/pin.py native 5 native-A"""
import shutil, sys
from pathlib import Path
arm, rid, label = sys.argv[1:4]
root = Path(__file__).resolve().parent; dst = root / "pinned" / label
shutil.rmtree(dst, ignore_errors=True); dst.mkdir(parents=True)
for f in ("summary", "events", "context"): shutil.copy(root / "results" / f"{arm}-r{rid}" / f"{f}.json", dst)
shutil.copytree(root / "runs" / f"{arm}-r{rid}" / "frames", dst / "frames")
print(label, "<-", f"{arm}-r{rid}")
