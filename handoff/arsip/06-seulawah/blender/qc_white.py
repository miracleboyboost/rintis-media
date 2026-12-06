"""Rule 42/43 check: near-white pixels (all channels >= 216 i.e. ~#d8d8d8) as % of the WHOLE frame, at >= 540x960."""
import sys
import numpy as np
from PIL import Image
for f in sys.argv[1:]:
    a = np.asarray(Image.open(f).convert("RGB")).astype(int)
    nw = (a.min(2) >= 216).mean() * 100
    sat_low = ((a.min(2) >= 200) & (a.max(2) - a.min(2) < 25)).mean() * 100
    print(f"{f}: {a.shape[1]}x{a.shape[0]} near-white {nw:.2f}%  pale-grey(>=200) {sat_low:.2f}%  {'OK' if nw <= 3 else 'FAIL'}")
