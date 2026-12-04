"""Livery + surface maps for the DC-3 (side projection). Run with system python3.
col_<side>.png : albedo (sRGB). rm_<side>.png : R=roughness G=metallic B=height (seams).
side 'S' = starboard (viewer at -y, nose on the right), 'P' = port (nose on the left, text mirrored)."""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import dc3_profile as D

PPM = 300
ZMIN, ZMAX = -1.6, 1.7
W, H = int(D.L * PPM), int((ZMAX - ZMIN) * PPM)
def U(s): return int((D.L - s) * PPM)        # u = 0 at tail, nose at right
def V(z): return int((ZMAX - z) * PPM)
METAL = (172, 174, 176)       # ~#acaeb0 aluminium albedo (sRGB)
BLUE = (60, 120, 180)
BLACK = (28, 30, 32)
GLASS = (22, 26, 30)
RED = (170, 32, 30)
WHITE = (208, 208, 202)       # <= #d8d8d2 (rule 42)
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SCRIPT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"

def zline(s, off):
    hw, hh, zc = D.section(s)
    return zc + off * hh / 1.35

def build(side):
    random.seed(7)
    col = Image.new("RGB", (W, H), METAL)
    rough = Image.new("L", (W, H), 145)    # 0.57
    metal = Image.new("L", (W, H), 255)
    height = Image.new("L", (W, H), 128)
    dc, dr, dm, dh = (ImageDraw.Draw(i) for i in (col, rough, metal, height))
    # panel tone variation (aluminium sheets differ slightly)
    s = 0.0
    while s < D.L:
        w = random.uniform(0.9, 1.6)
        for zb in (-1.6, -0.55, 0.5):
            k = random.randint(-4, 4)
            c = tuple(max(0, min(255, v + k)) for v in METAL)
            dc.rectangle([U(s + w), V(zb + 1.05), U(s), V(zb)], fill=c)
            dr.rectangle([U(s + w), V(zb + 1.05), U(s), V(zb)], fill=145 + random.randint(-12, 14))
        s += w
    # frame seams (vertical) + stringer seams (horizontal) + rivet rows
    s = 0.5
    while s < D.L - 0.2:
        dh.line([U(s), 0, U(s), H], fill=70, width=3)
        dc.line([U(s), 0, U(s), H], fill=(118, 120, 122), width=2)
        for z in [i * 0.09 + ZMIN for i in range(int((ZMAX - ZMIN) / 0.09))]:
            dh.point((U(s) + 6, V(z)), fill=150)
        s += 0.51 if 4 < s < 12 else 0.6
    for zz in (-0.95, -0.4, 0.62, 1.12):
        for k in range(0, W, 5):
            sx = D.L - k / PPM
            z = zline(min(max(sx, 0), D.L), zz)
            dh.point((k, V(z)), fill=72)
            if k % 10 == 0:
                dc.point((k, V(z)), fill=(120, 122, 124))
    # blue cheat-line stripes (follow the fuselage centreline)
    def band(off0, off1, fill, painted=True, s0=0.25, s1=D.L - 0.15):
        pts_top, pts_bot = [], []
        n = 400
        for i in range(n + 1):
            sx = s0 + (s1 - s0) * i / n
            pts_top.append((U(sx), V(zline(sx, off1))))
            pts_bot.append((U(sx), V(zline(sx, off0))))
        poly = pts_top + pts_bot[::-1]
        dc.polygon(poly, fill=fill)
        if painted:
            dr.polygon(poly, fill=125)
            dm.polygon(poly, fill=0)
    for i in range(4):
        o = -0.22 + i * 0.125
        band(o, o + 0.07, BLUE)
    # cabin windows (starboard 7, port 6 + rear door)
    wins = [6.15 + k * 0.96 for k in range(7)]
    if side == "P":
        wins = wins[:6]
    for sx in wins:
        zc = zline(sx, 0.47)
        box = [U(sx + 0.2), V(zc + 0.22), U(sx - 0.2), V(zc - 0.22)]
        dc.rounded_rectangle(box, radius=26, fill=GLASS)
        dr.rounded_rectangle(box, radius=26, fill=10)
        dm.rounded_rectangle(box, radius=26, fill=0)
        dh.rounded_rectangle([box[0] - 8, box[1] - 8, box[2] + 8, box[3] + 8], radius=32, outline=60, width=5)
    if side == "P":   # passenger door, rear port side
        d0, d1 = 13.3, 14.35
        dh.rounded_rectangle([U(d1), V(zline(d1, 0.95)), U(d0), V(zline(d0, -0.95))], radius=20, outline=55, width=6)
        dc.rounded_rectangle([U(d1), V(zline(d1, 0.95)), U(d0), V(zline(d0, -0.95))], radius=20, outline=(105, 107, 110), width=4)
    # cockpit side windows: three panes stepping up toward the windscreen
    panes = [(2.05, 2.50, 0.62, 0.90), (2.58, 3.05, 0.68, 0.95), (3.12, 3.45, 0.72, 0.95)]
    for a, b, z0, z1 in panes:
        poly = [(U(a + 0.04), V(z0)), (U(b), V(z0 + 0.02)), (U(b), V(z1)), (U(a + 0.14), V(z1 - 0.02))]
        dc.polygon(poly, fill=GLASS); dr.polygon(poly, fill=10); dm.polygon(poly, fill=0)
        dh.line(poly + [poly[0]], fill=60, width=6)
    # windscreen (front, seen edge-on from the side)
    poly = [(U(1.62), V(0.42)), (U(2.0), V(0.48)), (U(2.02), V(0.93)), (U(1.85), V(0.85))]
    dc.polygon(poly, fill=GLASS); dr.polygon(poly, fill=10); dm.polygon(poly, fill=0)
    # lettering
    def text(s_center, z_center, txt, font, size, fill, mirror):
        f = ImageFont.truetype(font, size)
        bb = f.getbbox(txt)
        tw, th = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
        im = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), txt, font=f, fill=255)
        if mirror:
            im = ImageOps.mirror(im)
        x, y = U(s_center) - tw // 2, V(z_center) - th // 2
        col.paste(Image.new("RGB", (tw, th), fill), (x, y), im)
        rough.paste(Image.new("L", (tw, th), 130), (x, y), im)
        metal.paste(Image.new("L", (tw, th), 0), (x, y), im)
    mirror = side == "P"
    text(8.15, zline(8.15, 0.98), "INDONESIAN  AIRWAYS", BOLD, 120, BLACK, mirror)
    text(1.95, zline(1.95, 0.22), "Seulawah", SCRIPT, 92, BLUE, mirror)
    # oil/exhaust grime along the lower fuselage behind the wing
    grime = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(grime)
    for sx in [9.5 + i * 0.05 for i in range(140)]:
        gd.line([U(sx), V(zline(sx, -0.6)), U(sx), V(zline(sx, -1.4))], fill=int(40 * (1 - (sx - 9.5) / 7)))
    grime = grime.filter(ImageFilter.GaussianBlur(25))
    col = Image.composite(Image.new("RGB", (W, H), (70, 70, 68)), col, grime)
    height = height.filter(ImageFilter.GaussianBlur(1.2))
    rm = Image.merge("RGB", (rough, metal, height))
    col.save(f"tex/col_{side}.png"); rm.save(f"tex/rm_{side}.png")

def fin():
    """vertical fin + rudder, side projection: u = x along the fuselage (same as fuselage), v = z."""
    for side in "SP":
        w, h = int(5.0 * PPM), int(3.6 * PPM)
        col = Image.new("RGB", (w, h), METAL)
        rough = Image.new("L", (w, h), 145); metal = Image.new("L", (w, h), 255); height = Image.new("L", (w, h), 128)
        dc, dr, dm, dh = (ImageDraw.Draw(i) for i in (col, rough, metal, height))
        # coords: s from 15.0 (left of image = tail end side mirrored later) ; z from 0.5 to 4.1
        def fu(s): return int((19.9 - s) * PPM)
        def fv(z): return int((4.1 - z) * PPM)
        for z in [0.9 + i * 0.45 for i in range(8)]:
            dh.line([0, fv(z), w, fv(z)], fill=75, width=3)
        dh.line([fu(18.25), 0, fu(18.25), h], fill=50, width=6)   # rudder hinge
        dc.line([fu(18.25), 0, fu(18.25), h], fill=(110, 112, 114), width=4)
        f = ImageFont.truetype(BOLD, 100)
        txt = "RI-001"
        bb = f.getbbox(txt); tw, th = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
        im = Image.new("L", (tw, th), 0); ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), txt, font=f, fill=255)
        if side == "P": im = ImageOps.mirror(im)
        x, y = fu(17.6) - tw // 2, fv(2.95) - th // 2
        col.paste(Image.new("RGB", (tw, th), BLACK), (x, y), im)
        metal.paste(0, (x, y), im); rough.paste(130, (x, y), im)
        # flag (red over white)
        fx0, fx1, fz = fu(17.95), fu(17.15), 2.3
        dc.rectangle([fx0, fv(fz + 0.22), fx1, fv(fz)], fill=RED)
        dc.rectangle([fx0, fv(fz), fx1, fv(fz - 0.22)], fill=WHITE)
        dm.rectangle([fx0, fv(fz + 0.22), fx1, fv(fz - 0.22)], fill=0)
        dr.rectangle([fx0, fv(fz + 0.22), fx1, fv(fz - 0.22)], fill=135)
        height = height.filter(ImageFilter.GaussianBlur(1.2))
        col.save(f"tex/fin_col_{side}.png"); Image.merge("RGB", (rough, metal, height)).save(f"tex/fin_rm_{side}.png")

def wing():
    """top projection: u = spanwise y (-15..15), v = x from LE-0.3 to TE+0.3 of the root."""
    w, h = 30 * 100, int(5.2 * 100)
    col = Image.new("RGB", (w, h), METAL); height = Image.new("L", (w, h), 128)
    rough = Image.new("L", (w, h), 150); metal = Image.new("L", (w, h), 255)
    dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(height)
    random.seed(3)
    y = -15.0
    while y < 15:
        dw = random.uniform(0.9, 1.4)
        dc.rectangle([int((y + 15) * 100), 0, int((y + dw + 15) * 100), h], fill=tuple(v + kk for v in METAL for kk in [0])[:0] or tuple(v + random.choice([-5,-3,0,3,5]) for v in [METAL[0]]) * 3)
        dh.line([int((y + 15) * 100), 0, int((y + 15) * 100), h], fill=80, width=2)
        y += dw
    for k in range(8):
        dh.line([0, int(0.3 * 100 + k * 0.55 * 100), w, int(0.3 * 100 + k * 0.55 * 100)], fill=85, width=2)
    col.save("tex/wing_col.png"); Image.merge("RGB", (rough, metal, height.filter(ImageFilter.GaussianBlur(1)))).save("tex/wing_rm.png")

for sd in "SP":
    build(sd)
fin(); wing()
print("tex ok", W, H)
