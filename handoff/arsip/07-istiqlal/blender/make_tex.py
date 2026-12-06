"""Prop textures (PIL): 1955 competition drawings, motto tags, envelope + name card, 1978 inauguration plaque.
Paper albedo is kept <= ~205 (rule 42: nothing near white)."""
import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/"
MONO = F + "freefont/FreeMonoBold.ttf"
SANS = F + "dejavu/DejaVuSans.ttf"
SANSC = F + "dejavu/DejaVuSansCondensed.ttf" if os.path.exists(F + "dejavu/DejaVuSansCondensed.ttf") else SANS
SERIF = F + "freefont/FreeSerif.ttf"
PAPER = (200, 190, 164)
PENCIL = (62, 58, 54)


def paper(w, h, base=PAPER, seed=0):
    rnd = random.Random(seed)
    im = Image.new("RGB", (w, h), base)
    px = im.load()
    noise = Image.effect_noise((w // 4, h // 4), 18).resize((w, h), Image.BICUBIC)
    np_ = noise.load()
    for y in range(0, h):
        for x in range(0, w):
            n = (np_[x, y] - 128) / 128.0
            px[x, y] = tuple(max(0, min(255, int(c * (1 + 0.035 * n)))) for c in base)
    # age: slightly darker edges
    ov = Image.new("L", (w, h), 0); d = ImageDraw.Draw(ov)
    for i in range(40):
        d.rectangle((i, i, w - 1 - i, h - 1 - i), outline=int(60 * (1 - i / 40)))
    dark = Image.new("RGB", (w, h), tuple(int(c * 0.82) for c in base))
    im = Image.composite(dark, im, ov)
    return im


def font(path, size):
    return ImageFont.truetype(path, size)


def line(d, pts, w=3, col=PENCIL):
    d.line(pts, fill=col, width=w)


def elevation_istiqlal(d, W, H, ox, oy, s):
    """front elevation of Silaban's entry: square hall with vertical fins, dome on a low drum, minaret left,
    arcade wing (from the 1955-62 drawings / 1962 stamp)."""
    g = oy  # ground line y
    line(d, [(ox - 40 * s, g), (ox + 120 * s, g)], 4)
    # hall
    hx0, hx1, ht = ox + 30 * s, ox + 100 * s, 30 * s
    d.rectangle((hx0, g - ht, hx1, g), outline=PENCIL, width=4)
    for k in range(1, 20):
        x = hx0 + k * (hx1 - hx0) / 20
        line(d, [(x, g - ht + 2 * s), (x, g - 3 * s)], 2)
    for z in (9, 14.5, 20, 25):
        line(d, [(hx0, g - z * s), (hx1, g - z * s)], 2)
    # dome
    cx, R = (hx0 + hx1) / 2, 22.5 * s
    d.rectangle((cx - R - 2 * s, g - ht - 4 * s, cx + R + 2 * s, g - ht), outline=PENCIL, width=3)
    d.arc((cx - R, g - ht - 4 * s - R, cx + R, g - ht - 4 * s + R), 180, 360, fill=PENCIL, width=4)
    for k in range(1, 8):
        a = math.pi * k / 8
        d.arc((cx - R * abs(math.cos(a)), g - ht - 4 * s - R, cx + R * abs(math.cos(a)), g - ht - 4 * s + R), 180, 360, fill=PENCIL, width=1)
    line(d, [(cx, g - ht - 4 * s - R), (cx, g - ht - 4 * s - R - 6 * s)], 3)
    # arcade wing
    ax0 = ox - 20 * s
    d.rectangle((ax0, g - 11 * s, hx0, g), outline=PENCIL, width=3)
    for k in range(int((hx0 - ax0) / (6 * s))):
        x = ax0 + k * 6 * s
        d.arc((x + 0.6 * s, g - 9 * s, x + 5.4 * s, g - 4 * s), 180, 360, fill=PENCIL, width=2)
        line(d, [(x + 0.6 * s, g - 6.5 * s), (x + 0.6 * s, g)], 2); line(d, [(x + 5.4 * s, g - 6.5 * s), (x + 5.4 * s, g)], 2)
    # minaret
    mx = ox - 32 * s
    d.rectangle((mx - 3 * s, g - 64 * s, mx + 3 * s, g), outline=PENCIL, width=3)
    for z in range(4, 64, 4):
        line(d, [(mx - 3 * s, g - z * s), (mx + 3 * s, g - z * s)], 1)
    d.rectangle((mx - 4 * s, g - 67 * s, mx + 4 * s, g - 64 * s), outline=PENCIL, width=3)
    line(d, [(mx, g - 67 * s), (mx, g - 96 * s)], 3)


def elevation_alt(d, W, H, ox, oy, s, kind):
    g = oy
    line(d, [(ox - 40 * s, g), (ox + 120 * s, g)], 4)
    if kind == 0:   # onion dome + four minarets
        d.rectangle((ox, g - 20 * s, ox + 80 * s, g), outline=PENCIL, width=4)
        cx = ox + 40 * s
        d.ellipse((cx - 18 * s, g - 58 * s, cx + 18 * s, g - 20 * s), outline=PENCIL, width=4)
        line(d, [(cx, g - 58 * s), (cx, g - 68 * s)], 3)
        for mx in (ox - 6 * s, ox + 86 * s, ox + 10 * s, ox + 70 * s):
            d.rectangle((mx - 2 * s, g - 55 * s, mx + 2 * s, g), outline=PENCIL, width=2)
            d.polygon([(mx - 3 * s, g - 55 * s), (mx + 3 * s, g - 55 * s), (mx, g - 64 * s)], outline=PENCIL)
    elif kind == 1:  # stacked Javanese tajug roofs
        d.rectangle((ox + 5 * s, g - 12 * s, ox + 95 * s, g), outline=PENCIL, width=4)
        for k, (w, z) in enumerate(((100, 12), (70, 24), (40, 34))):
            cx = ox + 50 * s
            d.polygon([(cx - w / 2 * s, g - z * s), (cx + w / 2 * s, g - z * s), (cx + w / 3 * s, g - (z + 10) * s), (cx - w / 3 * s, g - (z + 10) * s)], outline=PENCIL)
        line(d, [(ox + 50 * s, g - 44 * s), (ox + 50 * s, g - 52 * s)], 3)
    else:           # three domes, long hall
        d.rectangle((ox - 20 * s, g - 18 * s, ox + 110 * s, g), outline=PENCIL, width=4)
        for cx, R in ((ox + 45 * s, 20 * s), (ox + 5 * s, 10 * s), (ox + 85 * s, 10 * s)):
            d.arc((cx - R, g - 18 * s - R, cx + R, g - 18 * s + R), 180, 360, fill=PENCIL, width=4)
        for k in range(14):
            x = ox - 16 * s + k * 9 * s
            d.rectangle((x, g - 14 * s, x + 4 * s, g - 3 * s), outline=PENCIL, width=2)


def drawing(name, kind, motto, seed):
    W, H = 1600, 1150
    im = paper(W, H, seed=seed)
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, W - 40, H - 40), outline=PENCIL, width=4)
    s = 8.6
    if kind == "ist":
        elevation_istiqlal(d, W, H, 470, 840, s)
        title = "MESDJID NASIONAL  —  TAMPAK DEPAN"
    else:
        elevation_alt(d, W, H, 470, 840, s, kind)
        title = "MESDJID NASIONAL  —  TAMPAK"
    # title block (no names: entries carried only a motto)
    d.rectangle((W - 560, H - 230, W - 40, H - 40), outline=PENCIL, width=3)
    d.line((W - 560, H - 150, W - 40, H - 150), fill=PENCIL, width=2)
    d.text((W - 540, H - 215), title, font=font(SANSC, 26), fill=PENCIL)
    d.text((W - 540, H - 180), "SKALA 1 : 200", font=font(SANSC, 22), fill=PENCIL)
    d.text((W - 540, H - 135), "SANDI :", font=font(SANSC, 26), fill=PENCIL)
    d.text((W - 420, H - 140), motto, font=font(SANS, 54), fill=(40, 36, 34))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(os.path.join(OUT, name + ".png"))


def tag(name, text, seed):
    im = paper(700, 220, base=(196, 180, 140), seed=seed)
    d = ImageDraw.Draw(im)
    d.rectangle((14, 14, 686, 206), outline=(90, 70, 50), width=4)
    f = font(MONO, 62)
    tw = d.textlength(text, font=f)
    d.text(((700 - tw) / 2, 74), text, font=f, fill=(34, 30, 30))
    im.filter(ImageFilter.GaussianBlur(0.5)).save(os.path.join(OUT, name + ".png"))


def envelope():
    im = paper(1200, 760, base=(150, 118, 78), seed=3)
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (1200, 0), (600, 360)], outline=(110, 84, 54))
    d.text((300, 470), "SANDI :  KETUHANAN", font=font(MONO, 64), fill=(40, 30, 24))
    d.text((300, 560), "SAJEMBARA MESDJID ISTIQLAL", font=font(MONO, 40), fill=(52, 40, 30))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, "envelope.png"))


def card():
    im = paper(1000, 600, base=(198, 188, 160), seed=4)
    d = ImageDraw.Draw(im)
    d.text((80, 90), "SANDI :  KETUHANAN", font=font(MONO, 50), fill=(46, 40, 38))
    d.line((80, 170, 920, 170), fill=(90, 80, 70), width=3)
    d.text((80, 230), "NAMA  :", font=font(MONO, 50), fill=(46, 40, 38))
    d.text((80, 320), "F. SILABAN", font=font(MONO, 104), fill=(24, 22, 22))
    d.text((80, 470), "BOGOR", font=font(MONO, 50), fill=(46, 40, 38))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, "card.png"))


def prasasti():
    """light marble plaque with gold lettering (refs/prasasti.jpg)"""
    W, H = 1600, 1100
    im = Image.new("RGB", (W, H), (186, 178, 160))
    noise = Image.effect_noise((W // 6, H // 6), 30).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    veins = Image.merge("RGB", [noise.point(lambda v: int(150 + (v - 128) * 0.25))] * 3)
    im = Image.blend(im, veins, 0.35)
    d = ImageDraw.Draw(im)
    gold = (118, 92, 44)
    d.rectangle((20, 20, W - 20, H - 20), outline=(130, 126, 118), width=14)
    try:
        fa = ImageFont.truetype(SERIF, 64, layout_engine=ImageFont.Layout.RAQM)
        d.text((W / 2, 110), "بسم الله الرحمن الرحيم", font=fa, fill=gold, anchor="mm", direction="rtl")
    except Exception:
        pass
    def c(y, t, size):
        f = font(SANS, size)
        d.text((W / 2, y), t, font=f, fill=gold, anchor="mm")
    c(215, "MASJID   ISTIQLAL", 92)
    c(305, "DIRESMIKAN  PENGGUNAANNYA", 46)
    d.text((170, 390), "PADA HARI RABU", font=font(SANS, 46), fill=gold)
    d.text((820, 370), "14  RABI'UL AWWAL 1398 H", font=font(SANS, 44), fill=gold)
    d.text((820, 430), "22  PEBRUARI          1978 M", font=font(SANS, 44), fill=gold)
    c(510, "OLEH", 44)
    c(640, "PRESIDEN   REPUBLIK   INDONESIA", 74)
    # signature
    pts = [(700, 800), (720, 740), (735, 800), (760, 760), (790, 790), (830, 770), (880, 785), (920, 760)]
    d.line(pts, fill=gold, width=5)
    d.line((640, 830, 960, 830), fill=gold, width=4)
    c(900, "SOEHARTO", 60)
    im.filter(ImageFilter.GaussianBlur(0.7)).save(os.path.join(OUT, "prasasti.png"))


if __name__ == "__main__":
    drawing("draw_ist", "ist", "KETUHANAN", 1)
    for k in range(3):
        drawing(f"draw_alt{k}", k, ["· · · · ·", "· · · · · ·", "· · · ·"][k], 10 + k)
    tag("tag_ketuhanan", "KETUHANAN", 5)
    for k in range(3):
        tag(f"tag_alt{k}", "SANDI  " + "·" * (4 + k), 20 + k)
    envelope(); card(); prasasti()
    print(sorted(os.listdir(OUT)))
