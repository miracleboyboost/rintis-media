"""Aged-paper engineering drawing of the DC-3 (side + top view) from the same dimensions as the 3D model."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import dc3_profile as D

W, H = 3000, 2100
PPM = 120
paper = np.zeros((H, W, 3), np.float32)
paper[:] = (196, 182, 150)          # aged paper, kept well below white
rnd = np.random.default_rng(2)
paper += rnd.normal(0, 5, (H, W, 1))
yy, xx = np.mgrid[0:H, 0:W]
vign = 1 - 0.18 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
paper *= vign[..., None]
im = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
INK = (30, 34, 52)
f_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
f_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 34)

# side view, origin
SX0, SY0 = 300, 640
def side(x, z): return (SX0 + (D.NOSE_X - x) * PPM, SY0 - z * PPM)
top, bot = [], []
for i in range(201):
    s = D.L * i / 200
    hw, hh, zc = D.section(s)
    top.append(side(D.NOSE_X - s, zc + hh)); bot.append(side(D.NOSE_X - s, zc - hh))
d.line(top + bot[::-1] + [top[0]], fill=INK, width=7)
# fin
fin = [side(D.NOSE_X - 13.6, 0.9), side(D.NOSE_X - 17.9, 4.1), side(D.NOSE_X - 19.0, 4.15), side(D.NOSE_X - 19.6, 3.2), side(D.NOSE_X - 19.55, 0.7)]
d.line(fin, fill=INK, width=7)
# wing root + nacelle + prop disc (side)
le = D.NOSE_X - D.WING_LE_S
d.polygon([side(le, -0.55), side(le - 4.4, -0.75), side(le - 4.4, -1.05), side(le, -1.0)], outline=INK, width=6)
d.rounded_rectangle([side(le + 1.95, -0.0)[0], side(0, -0.05)[1], side(le - 3.0, 0)[0], side(0, -1.4)[1]], radius=40, outline=INK, width=6)
px = side(le + 2.35, 0)[0]
d.line([(px, side(0, -0.62 + D.PROP_R)[1]), (px, side(0, -0.62 - D.PROP_R)[1])], fill=INK, width=6)
# windows
for k in range(7):
    s = 6.15 + 0.96 * k
    x, y = side(D.NOSE_X - s, 0.47)
    d.rectangle([x - 22, y - 24, x + 22, y + 24], outline=INK, width=5)
# gear
gx, gy = side(le - 0.55, -2.0)
d.ellipse([gx - 68, gy - 68, gx + 68, gy + 68], outline=INK, width=6)

# top view (nose up, span horizontal)
P2 = 50; CX, TY0 = 1100, 1090
def topv(x, y): return (CX + y * P2, TY0 + (D.NOSE_X - x) * P2)
for sgn in (1, -1):
    tip_le = le - D.ROOT_CHORD + 0.3 + D.TIP_CHORD
    pts = [topv(le, sgn * 1.2), topv(le, sgn * D.CENTRE_HALF), topv(tip_le, sgn * D.TIP_Y), topv(tip_le - D.TIP_CHORD, sgn * D.TIP_Y), topv(le - D.ROOT_CHORD, sgn * D.CENTRE_HALF), topv(le - D.ROOT_CHORD, sgn * 1.2)]
    d.line(pts, fill=INK, width=6)
    d.rounded_rectangle(sorted([topv(le + 2.2, sgn * (D.NACELLE_Y - 0.6))[0], topv(le + 2.2, sgn * (D.NACELLE_Y + 0.6))[0]]) and [min(topv(0, sgn*(D.NACELLE_Y-0.6))[0], topv(0, sgn*(D.NACELLE_Y+0.6))[0]), topv(le + 2.2, 0)[1], max(topv(0, sgn*(D.NACELLE_Y-0.6))[0], topv(0, sgn*(D.NACELLE_Y+0.6))[0]), topv(le - 3.0, 0)[1]], radius=18, outline=INK, width=5)
    d.line([topv(le + 2.35, sgn * (D.NACELLE_Y - D.PROP_R)), topv(le + 2.35, sgn * (D.NACELLE_Y + D.PROP_R))], fill=INK, width=5)
fus = [topv(D.NOSE_X - D.L * i / 100, D.section(D.L * i / 100)[0]) for i in range(101)]
fus2 = [topv(D.NOSE_X - D.L * i / 100, -D.section(D.L * i / 100)[0]) for i in range(101)]
d.line(fus + fus2[::-1] + [fus[0]], fill=INK, width=7)
hs0 = D.NOSE_X - 16.3
d.line([topv(hs0, 0.5), topv(hs0 - 0.9, 4.35), topv(hs0 - 2.2, 4.35), topv(hs0 - 2.75, 0.5)], fill=INK, width=5)
d.line([topv(hs0, -0.5), topv(hs0 - 0.9, -4.35), topv(hs0 - 2.2, -4.35), topv(hs0 - 2.75, -0.5)], fill=INK, width=5)
# dimension lines + title block
def dim(a, b, label, off):
    d.line([a, b], fill=INK, width=2)
    for p in (a, b):
        d.line([(p[0], p[1] - 14), (p[0], p[1] + 14)], fill=INK, width=2)
    d.text(((a[0] + b[0]) / 2 - 80, (a[1] + b[1]) / 2 + off), label, font=f_sm, fill=INK)
dim(side(D.NOSE_X, -2.9), side(D.TAIL_X, -2.9), "19,66 m", 10)
dim(topv(le - D.ROOT_CHORD - 1.4, -14.48), topv(le - D.ROOT_CHORD - 1.4, 14.48), "", 0); d.text((topv(0, -9)[0] - 80, topv(le - D.ROOT_CHORD - 1.4, 0)[1] + 12), "28,96 m", font=f_sm, fill=INK)
d.rectangle([2060, 1830, 2920, 2050], outline=INK, width=6)
d.text((2090, 1850), "DOUGLAS DC-3 / C-47", font=f_big, fill=INK)
d.text((2090, 1940), "DAKOTA  -  SKALA 1:160", font=f_sm, fill=INK)
d.text((2090, 1990), "2 x PRATT & WHITNEY R-1830", font=f_sm, fill=INK)
im = im.filter(ImageFilter.GaussianBlur(0.6))
im.save("tex/blueprint.png")
print("ok")
