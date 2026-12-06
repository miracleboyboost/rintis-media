"""Leaf-cluster card (RGBA) from the Poly Haven island_tree_01 leaf atlas (CC0): leaves cut out by luminance,
darkened to the deep green of Jakarta shade trees, arranged as a twig cluster."""
import os, random, math
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
src = Image.open(os.path.join(HERE, "..", "data", "ph", "model", "island_tree_01", "textures", "island_tree_01_leaves_diff_1k.jpg")).convert("RGB")
a = np.asarray(src).astype(np.float32)
lum = a.max(2)
mask = (lum > 28).astype(np.uint8) * 255
from scipy import ndimage
lab, n = ndimage.label(mask > 0)
leaves = []
for i, sl in enumerate(ndimage.find_objects(lab)):
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if h * w < 4000:
        continue
    rgb = a[sl].copy()
    m = (lab[sl] == i + 1).astype(np.float32)
    # deeper green, less yellow
    g = rgb.mean(2, keepdims=True)
    rgb = rgb * np.array([0.55, 0.78, 0.45]) * 0.85
    rgba = np.dstack([np.clip(rgb, 0, 255), m * 255]).astype(np.uint8)
    leaves.append(Image.fromarray(rgba, "RGBA"))
print("leaves", len(leaves))
rnd = random.Random(3)
for variant in range(2):
    S = 1024
    card = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for k in range(70 if variant == 0 else 55):
        lf = rnd.choice(leaves)
        sc = rnd.uniform(0.28, 0.45)
        lf = lf.resize((max(8, int(lf.width * sc)), max(8, int(lf.height * sc))), Image.LANCZOS)
        ang = rnd.uniform(0, 360)
        lf = lf.rotate(ang, expand=True, resample=Image.BICUBIC)
        # random brightness per leaf (sun/shade)
        arr = np.asarray(lf).astype(np.float32); arr[..., :3] *= rnd.uniform(0.6, 1.15); lf = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        r = S * 0.36 * math.sqrt(rnd.random()); t = rnd.uniform(0, 2 * math.pi)
        x = int(S / 2 + r * math.cos(t) - lf.width / 2); y = int(S / 2 + r * math.sin(t) - lf.height / 2)
        card.alpha_composite(lf, (max(0, min(S - lf.width, x)), max(0, min(S - lf.height, y))))
    card.save(os.path.join(HERE, "tex", f"leafcard{variant}.png"))
print("ok")
