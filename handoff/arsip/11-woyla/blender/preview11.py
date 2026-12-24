"""Rule 45: full camera-path preview before Colab. Renders every STEP frames locally (res 0.25, 8 samples),
one Blender process per shot, then contact sheets (frame number + near-white % on each tile).
run (plain python, not bpy):
  python3 preview11.py out=/tmp/prev                      # whole film
  python3 preview11.py out=/tmp/prev ranges=748-796,916-985 step=8
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tl11 import SHOTS

o = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
OUT = o.get("out", "/tmp/prev11"); STEP = int(o.get("step", 12))
PY = o.get("py", "/home/user/bpyenv/bin/python")
want = None
if o.get("ranges"):
    want = set()
    for r in o["ranges"].split(","):
        a, b = map(int, r.split("-")); want |= set(range(a, b + 1))

frames_all = []
for sh, (a, b) in SHOTS.items():
    fr = [f for f in range(a, b + 1, STEP) if want is None or f in want]
    if want is not None:      # also the first/last frame of every range inside this shot
        fr += [f for f in range(a, b + 1) if f in want and (f - 1 not in want or f + 1 not in want)]
    fr = sorted(set(fr))
    if not fr:
        continue
    todo = [f for f in fr if not os.path.exists(f"{OUT}/shot_{sh}/still_{f:04d}.png")]
    if todo:
        os.makedirs(OUT, exist_ok=True); log = open(f"{OUT}/log_{sh}.txt", "w")
        cmd = [PY, "shots11.py", "--", f"shot={sh}", "engine=CYCLES", "samples=8", "res=0.25",
               "still=" + ",".join(map(str, todo)), f"out={OUT}"]
        rc = subprocess.call(cmd, cwd=HERE, stdout=log, stderr=subprocess.STDOUT)
        print(sh, len(todo), "frames rc", rc, flush=True)
    frames_all += [(sh, f) for f in fr]

W, H, COLS = 180, 320, 10
for k in range(0, len(frames_all), 30):
    grp = frames_all[k:k + 30]
    rows = (len(grp) + COLS - 1) // COLS
    sheet = Image.new("RGB", (W * COLS, H * rows), "black"); d = ImageDraw.Draw(sheet)
    for i, (sh, f) in enumerate(grp):
        p = f"{OUT}/shot_{sh}/still_{f:04d}.png"
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        a = np.asarray(im).astype(int); nw = (a.min(2) >= 216).mean() * 100
        x, y = (i % COLS) * W, (i // COLS) * H
        sheet.paste(im.resize((W, H)), (x, y))
        d.text((x + 4, y + 4), f"{f} ({f / 24:.1f}s)", fill="yellow")
        if nw > 3:
            d.text((x + 4, y + 18), f"PUTIH {nw:.0f}%", fill="red")
    sheet.save(f"{OUT}/sheet_{k // 30:02d}.jpg", quality=85)
print("sheets:", (len(frames_all) + 29) // 30, "in", OUT)
