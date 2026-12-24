"""phone-screen map (map-app look) of the #19 spot, north up, the spot at the centre. Colours kept under the QC
white limit (no channel above 214 except the blue dot / yellow roads). Also used by Remotion for the first frame."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter
d = np.load("thamrin.npz")
W, H = 1080, 2340
SPAN = float(sys.argv[1]) if len(sys.argv) > 1 else 620.0     # metres across the screen width
out = sys.argv[2] if len(sys.argv) > 2 else "screen_map.png"
SS = 2
s = W * SS / SPAN
im = Image.new("RGB", (W * SS, H * SS), (196, 196, 188)); dr = ImageDraw.Draw(im)
def P(x, y):
    return (W * SS / 2 + x * s, H * SS / 2 - y * s)
def tri(k, col):
    v, f = d[k + "_v"], d[k + "_f"]
    c = v[f].mean(1); R = SPAN * 1.3
    m = (np.abs(c[:, 0]) < R) & (np.abs(c[:, 1]) < R * 2.3)
    for t in v[f[m]]:
        dr.polygon([P(x, y) for x, y in t], fill=col)
tri("green", (172, 204, 160)); tri("water", (150, 190, 228))
# building footprints (roof faces)
v, loops, st, ln, roof = d["b_v"], d["b_loops"], d["b_start"], d["b_len"], d["b_roof"]
for a, n in zip(st[roof == 1], ln[roof == 1]):
    pts = v[loops[a:a + n]]
    if np.abs(pts[:, 0]).min() < SPAN and np.abs(pts[:, 1]).min() < SPAN * 2.3:
        dr.polygon([P(x, y) for x, y, _ in pts], fill=(184, 182, 176), outline=(170, 168, 162))
tri("road_minor", (214, 213, 209)); tri("road_major", (238, 206, 130))
im = im.resize((W, H), Image.LANCZOS)
dr = ImageDraw.Draw(im, "RGBA")
cx, cy = W / 2, H / 2
dr.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=(66, 133, 244, 46), outline=(66, 133, 244, 90), width=3)   # accuracy
dr.polygon([(cx, cy), (cx - 70, cy - 190), (cx + 70, cy - 190)], fill=(66, 133, 244, 60))                          # heading
dr.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=(212, 214, 216))
dr.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(40, 118, 236))
# search bar
dr.rounded_rectangle([60, 150, W - 60, 290], radius=70, fill=(208, 208, 204), outline=(176, 176, 172), width=2)
dr.ellipse([100, 190, 160, 250], outline=(120, 120, 120), width=6); dr.line([(152, 242), (176, 266)], fill=(120, 120, 120), width=7)
# status bar
dr.rectangle([0, 0, W, 90], fill=(186, 186, 180))
im.save(out)
a = np.asarray(im).astype(int); print(out, "near-white %.3f" % (a.min(2) >= 216).mean())
