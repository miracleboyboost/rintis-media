"""#19: map card for "titik birumu bergeser 10 km per hari" (Remotion animates the dot). 760x860 px,
north up, the spot at (380, 515), 42.2 px per km (10 km = 422 px)."""
import sys
sys.argv = sys.argv[:1]
import portal as P
from PIL import Image
CW, CH, SX, SY, PXKM = 760, 860, 380, 515, 42.2
big = P.level_local(28.0)               # 28 km wide at 2160 px (x1.2 margin), spot at the image centre
s = (P.WIDTH * P.SS / 28.0)             # px per km in big
k = PXKM / s
im = big.resize((round(big.size[0] * k), round(big.size[1] * k)), Image.LANCZOS)
cx, cy = im.size[0] / 2, im.size[1] / 2
im.crop((round(cx - SX), round(cy - SY), round(cx - SX) + CW, round(cy - SY) + CH)).save("public/drift_map.png")
print("ok", im.size)
