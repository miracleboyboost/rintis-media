"""Preview overlays in the channel style: 1-line caption with yellow keyword, white pills, big number."""
import sys
from PIL import Image, ImageDraw, ImageFont
F = "/home/user/kisahdaribumi/09-n250-gatotkaca/blender/fonts/LiberationSans-Bold.ttf"
Y = (255, 214, 0)
def caption(dr, W, y, parts, size=62):
    f = ImageFont.truetype(F, size)
    tw = sum(dr.textlength(t, font=f) for t, _ in parts)
    while tw > W - 90:
        size -= 2; f = ImageFont.truetype(F, size); tw = sum(dr.textlength(t, font=f) for t, _ in parts)
    x = (W - tw) / 2
    for t, key in parts:
        dr.text((x, y), t, font=f, fill=Y if key else (255, 255, 255), stroke_width=7, stroke_fill=(18, 23, 26))
        x += dr.textlength(t, font=f)
def pill(dr, x, y, text, size=36, dot=None):
    f = ImageFont.truetype(F, size)
    w = dr.textlength(text, font=f); h = size * 1.5
    if dot:
        dr.line([x, y, dot[0], dot[1]], fill=(255, 255, 255), width=4)
        dr.ellipse([dot[0] - 9, dot[1] - 9, dot[0] + 9, dot[1] + 9], fill=(255, 255, 255))
    dr.rounded_rectangle([x - w / 2 - 24, y - h / 2, x + w / 2 + 24, y + h / 2], radius=h / 2, fill=(255, 255, 255))
    dr.text((x - w / 2, y - size * 0.58), text, font=f, fill=(18, 23, 26))
def bignum(dr, x, y, num, sub, size=170):
    f = ImageFont.truetype(F, size); f2 = ImageFont.truetype(F, 44)
    w = dr.textlength(num, font=f)
    dr.text((x - w / 2, y), num, font=f, fill=(255, 255, 255), stroke_width=9, stroke_fill=(18, 23, 26))
    w2 = dr.textlength(sub, font=f2)
    dr.text((x - w2 / 2, y + size * 1.02), sub, font=f2, fill=Y, stroke_width=6, stroke_fill=(18, 23, 26))
src, dst, shot = sys.argv[1:4]
im = Image.open(src).convert("RGB"); W, H = im.size; s = W / 1080
dr = ImageDraw.Draw(im)
if shot == "P1":
    bignum(dr, W / 2, 330 * s, "2.200", "TITIK BANJIR · 2012")
    pill(dr, 600 * s, 1180 * s, "Monas", dot=(615 * s, 1340 * s))
    caption(dr, W, 1560 * s, [("Jakarta punya ", 0), ("2.200 titik", 1), (" banjir", 0)])
elif shot == "P2":
    pill(dr, 300 * s, 960 * s, "Ciliwung · Kampung Pulo", dot=(470 * s, 1080 * s))
    pill(dr, 760 * s, 1240 * s, "Menyempit", dot=(860 * s, 1150 * s))
    pill(dr, 300 * s, 1470 * s, "Lumpur + sampah", dot=(420 * s, 1360 * s))
    caption(dr, W, 1640 * s, [("Bantaran ", 0), ("penuh rumah", 1), (", dasarnya dangkal", 0)], size=56)
elif shot == "P3":
    pill(dr, 300 * s, 760 * s, "Pasukan oranye", dot=(300 * s, 880 * s))
    pill(dr, 760 * s, 1180 * s, "Kulit kabel", dot=(860 * s, 1060 * s))
    pill(dr, 540 * s, 1240 * s, "Gorong-gorong · depan Balai Kota", size=32, dot=(540 * s, 1370 * s))
    caption(dr, W, 1640 * s, [("Berton-ton ", 0), ("kulit kabel", 1), (" di gorong-gorong", 0)], size=56)
im.save(dst, quality=92)
