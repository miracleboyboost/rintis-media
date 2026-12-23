"""#19 map-app portals between the city shot (phone screen) and the space shot (Earth), drawn with PIL.

A: 10.45 -> 15.0 s  phone screen -> street map -> Jakarta -> Java / SE Asia -> the 3D Earth (zoom out)
B: 122.6 -> 127.35 s  the 3D Earth -> SE Asia -> Jakarta -> street map -> phone screen (zoom in)

The map is one continuous log zoom: frame width W(t) km. The Earth render is digitally zoomed so that its
Jakarta point sits where the map's blue dot is, with the same scale and north direction, and the map
cross-fades into it between 1200 and 2400 km (like a map app switching to the globe).

usage: python3 portal.py A|B RENDER_DIR OUT_DIR       (RENDER_DIR: the Colab parts, parts.json)
"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw

ROOT = "/home/user/rintis-media"
sys.path.insert(0, f"{ROOT}/colab/gps/blender")
import geo19 as G, cam19 as CAM, tl19 as T   # noqa: E402

WIDTH, HEIGHT = 1080, 1920
SPOT_LL = (-6.1913, 106.8230)          # the person on Jl. MH Thamrin (Monas -440 m E, -1800 m N)
SPOT_M = np.array([-440.0, -1800.0])   # Monas-relative metres (jkt_base frame)
DOT = (539.0, 1278.0)                  # blue dot on the phone screen in the city frames (FIN camera, measured)
DS = 0.88                              # screen px -> frame px there (dot 53 px vs 60 on screen_map.png)
W_SCREEN = 0.62 / DS                   # km across the frame width when the screen fills it
MARGIN = 1.2                           # level images cover 1.2x the frame (room for rotation)
SS = 2                                 # level supersampling
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "portal_levels")

BG, SEA, GREEN, BLD, MINOR, MAJOR = (196, 196, 188), (150, 190, 228), (172, 204, 160), (184, 182, 176), (214, 213, 209), (238, 206, 130)
URBAN = (188, 187, 181)


# ------------------------------------------------------------------ levels
def _canvas(Wl):
    w = int(WIDTH * SS * MARGIN); h = int(HEIGHT * SS * MARGIN)
    s = WIDTH * SS / Wl                # px per km
    return w, h, s


def level_local(Wl):
    """street map from the #10 Jakarta data (metres, Monas-relative); buildings only when close."""
    w, h, s = _canvas(Wl)
    im = Image.new("RGB", (w, h), BG); dr = ImageDraw.Draw(im)
    halfx, halfy = w / s / 2 * 1000, h / s / 2 * 1000          # metres
    def P(v):
        return [(w / 2 + (x - SPOT_M[0]) / 1000 * s, h / 2 - (y - SPOT_M[1]) / 1000 * s) for x, y in v]
    d = np.load(f"{ROOT}/colab/ahok/data/jkt_base.npz")
    for k, col in (("sea", SEA), ("green", GREEN), ("water", SEA), ("road_minor", MINOR), ("road_major", MAJOR)):
        if k == "road_minor" and Wl > 6:
            col = (204, 203, 198)
        v, f = d[k + "_v"], d[k + "_f"]
        c = v[f].mean(1) - SPOT_M
        m = (np.abs(c[:, 0]) < halfx * 1.1) & (np.abs(c[:, 1]) < halfy * 1.1)
        for t in v[f[m]]:
            dr.polygon(P(t), fill=col)
        if k == "water" and Wl <= 2.5:      # buildings under the roads, over green/water
            b = np.load(f"{ROOT}/colab/gps/data/thamrin.npz")
            bv, loops, st, ln, roof = b["b_v"], b["b_loops"], b["b_start"], b["b_len"], b["b_roof"]
            for a, n in zip(st[roof == 1], ln[roof == 1]):
                pts = bv[loops[a:a + n]][:, :2] + SPOT_M      # thamrin is spot-centred
                if np.abs(pts[:, 0] - SPOT_M[0]).min() < halfx and np.abs(pts[:, 1] - SPOT_M[1]).min() < halfy:
                    dr.polygon(P(pts), fill=BLD, outline=(170, 168, 162))
    return im


_NE = None
def _ne():
    global _NE
    if _NE is None:
        ne = os.environ.get("NE_DIR", "/tmp/claude-0/s/911403996824/scratchpad/ne")
        lat0, lon0 = SPOT_LL
        kx, ky = 111.32 * math.cos(math.radians(lat0)), 110.57
        out = {}
        for name in ("land", "minor_islands", "urban_areas"):
            gj = json.load(open(f"{ne}/ne_10m_{name}.geojson"))
            polys = []
            for ft in gj["features"]:
                g = ft["geometry"]
                if g is None:
                    continue
                parts = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
                for poly in parts:
                    rings = []
                    for ring in poly:
                        a = np.asarray(ring, float)
                        lon = a[:, 0] - lon0          # no wrap: the antimeridian is far from SE Asia
                        rings.append(np.stack([lon * kx, (a[:, 1] - lat0) * ky], 1))
                    polys.append(rings)
            out[name] = polys
        _NE = out
    return _NE


def level_ne(Wl):
    w, h, s = _canvas(Wl)
    im = Image.new("RGB", (w, h), SEA); dr = ImageDraw.Draw(im)
    hx, hy = w / s / 2, h / s / 2
    def P(a):
        return list(zip(w / 2 + a[:, 0] * s, h / 2 - a[:, 1] * s))
    for name, col in (("land", BG), ("minor_islands", BG), ("urban_areas", URBAN)):
        if name == "urban_areas" and Wl > 800:
            continue
        for rings in _ne()[name]:
            ext = rings[0]
            if ext[:, 0].max() < -hx or ext[:, 0].min() > hx or ext[:, 1].max() < -hy or ext[:, 1].min() > hy:
                continue
            if len(ext) > 3:
                dr.polygon(P(ext), fill=col)
            for hole in rings[1:]:
                if len(hole) > 3:
                    dr.polygon(P(hole), fill=SEA if name != "urban_areas" else BG)
    return im


LOCAL_W = [0.5, 1.0, 2.0, 4.0, 8.0]
NE_W = [6.0 * 2 ** i for i in range(11)]       # 6 .. 6144 km


def levels():
    os.makedirs(CACHE, exist_ok=True)
    L = {}
    for kind, ws, fn in (("local", LOCAL_W, level_local), ("ne", NE_W, level_ne)):
        L[kind] = []
        for Wl in ws:
            p = f"{CACHE}/{kind}_{Wl:g}.png"
            if not os.path.exists(p):
                fn(Wl).save(p); print("level", p, flush=True)
            L[kind].append((Wl, Image.open(p).convert("RGB")))
    return L


def draw_level(lv, W, A, th):
    """map layer for frame width W km, spot at screen point A, north rotated by th (rad, clockwise)."""
    Wl, img = next(((a, b) for a, b in lv if a >= W), lv[-1])
    k = (WIDTH * SS / Wl) / (WIDTH / W)          # level px per output px
    c, s_ = math.cos(th), math.sin(th)
    # output (X, Y) -> level (x, y): x = cx + k * R(-th) (X - Ax, Y - Ay)
    cx, cy = img.size[0] / 2, img.size[1] / 2
    a, b = k * c, k * s_
    d, e = -k * s_, k * c
    data = (a, b, cx - a * A[0] - b * A[1], d, e, cy - d * A[0] - e * A[1])
    return img.transform((WIDTH, HEIGHT), Image.AFFINE, data, resample=Image.BICUBIC, fillcolor=BG)


# ------------------------------------------------------------------ camera / projection of the space shot
def proj(t, P):
    p, g, l, u = CAM.sample_keys(CAM.K_SPACE, t)
    f = CAM.nz(np.asarray(g) - p); uu = CAM.nz(u - f * (u @ f)); r = np.cross(f, uu)
    q = np.asarray(P) - p; z = q @ f
    return np.array([540 + (q @ r) / z * l / 12 * 960, 960 - (q @ uu) / z * l / 12 * 960]), z, l


J = G.world(*G.JKT)
JN = G.world(G.JKT[0] + 1.0, G.JKT[1])         # 111 km north


def video_geom(t):
    """Jakarta on screen (px), north angle (rad, clockwise from up) and frame width at Jakarta (km)."""
    pj, z, l = proj(t, J)
    pn, _, _ = proj(t, JN)
    v = pn - pj
    th = math.atan2(v[0], -v[1])
    Wv = 2 * z * 12 / l * WIDTH / HEIGHT
    return pj, th, Wv


# ------------------------------------------------------------------ frames from the render
class Frames:
    def __init__(self, rdir):
        self.rdir = rdir
        self.parts = json.load(open(f"{rdir}/parts.json"))
        self.cache = {}

    def get(self, f):
        if f in self.cache:
            return self.cache[f]
        for q in self.parts:
            if q["f0"] <= f < q["f0"] + q["n"]:
                n = f - q["f0"]
                raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{self.rdir}/{q['file']}", "-vf", f"select=eq(n\\,{n})",
                                      "-vsync", "0", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                     capture_output=True).stdout
                im = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
                self.cache[f] = im
                return im
        raise KeyError(f)


def zoom_video(im, J_, A, z):
    """video digitally zoomed by z about its Jakarta point J_, which lands on A."""
    k = 1.0 / z
    data = (k, 0, J_[0] - k * A[0], 0, k, J_[1] - k * A[1])
    return im.transform((WIDTH, HEIGHT), Image.AFFINE, data, resample=Image.BICUBIC, fillcolor=(46, 66, 108))


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def blue_dot(im, A, alpha):
    if alpha <= 0:
        return im
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    x, y = A
    a = lambda v: int(v * alpha)
    r1, r2, r3 = 150 * DS, 40 * DS, 30 * DS
    dr.ellipse([x - r1, y - r1, x + r1, y + r1], fill=(66, 133, 244, a(46)), outline=(66, 133, 244, a(90)), width=3)
    dr.ellipse([x - r2, y - r2, x + r2, y + r2], fill=(212, 214, 216, a(255)))
    dr.ellipse([x - r3, y - r3, x + r3, y + r3], fill=(40, 118, 236, a(255)))
    return Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")


def map_frame(L, W, A, th):
    """local street map blended into the Natural Earth map between 5 and 8 km."""
    m = smooth((math.log(W) - math.log(5.0)) / (math.log(8.0) - math.log(5.0)))
    if m <= 0:
        return draw_level(L["local"], W, A, th)
    if m >= 1:
        return draw_level(L["ne"], W, A, th)
    return Image.blend(draw_level(L["local"], W, A, th), draw_level(L["ne"], W, A, th), m)


# ------------------------------------------------------------------ the two portals
PORTALS = {
    #      t0     t1     zoom from/to  map<->city fade  video span (first..last frame of the space render)
    "A": dict(t0=10.45, t1=15.0, z0=10.6, z1=15.0, city=(10.45, 10.80), out=True, xf=(1200, 2400)),
    # B: the render has the blue "kamu" pin at Jakarta; switch to the map before it is zoomed up into a blob
    "B": dict(t0=122.6, t1=127.35, z0=122.6, z1=127.0, city=(127.0, 127.35), out=False, xf=(2600, 4200)),
}
SPACE_F = (T.fr(T.SPACE[0]) - 6, T.fr(T.SPACE[1]) + 6)


def build(which, rdir, odir):
    P = PORTALS[which]
    os.makedirs(odir, exist_ok=True)
    L = levels()
    FR = Frames(rdir)
    f0, f1 = T.fr(P["t0"]), T.fr(P["t1"])
    for f in range(f0, f1 + 1):
        t = f / T.FPS
        u = (t - P["z0"]) / (P["z1"] - P["z0"])
        tv = min(max(t, SPACE_F[0] / T.FPS), SPACE_F[1] / T.FPS)
        pj, thv, Wv = video_geom(tv)
        if P["out"]:
            e = smooth(u)                   # 0 at the screen, 1 at the globe
        else:
            e = 1 - smooth(u)
        g = math.log(Wv / W_SCREEN) * (1 - e)
        W = Wv / math.exp(g)                # = W_SCREEN at e=0, = Wv at e=1 (video untouched)
        al = smooth((e - 0.30) / 0.45)      # anchor: phone dot -> video Jakarta
        A = (DOT[0] + (pj[0] - DOT[0]) * al, DOT[1] + (pj[1] - DOT[1]) * al)
        th = thv * smooth((e - 0.2) / 0.5)
        lo, hi = P["xf"]
        nu = smooth((math.log(W) - math.log(lo)) / (math.log(hi) - math.log(lo)))
        if nu < 1:
            im = map_frame(L, W, A, th)
            im = blue_dot(im, A, 1 - nu)
        if nu > 0:
            fv = min(max(f, SPACE_F[0]), SPACE_F[1])
            vid = zoom_video(FR.get(fv), pj, A, Wv / W)
            im = vid if nu >= 1 else Image.blend(im, vid, nu)
        c0, c1 = P["city"]
        if t < c1 and P["out"] or t > c0 and not P["out"]:
            cw = 1 - smooth((t - c0) / (c1 - c0)) if P["out"] else smooth((t - c0) / (c1 - c0))
            if cw > 0:
                im = Image.blend(im, FR.get(min(max(f, 0), T.NF - 1)), cw)
        im.save(f"{odir}/f_{f:04d}.jpg", quality=95)
        if f % 12 == 0:
            print(which, f, f"t={t:.2f} W={W:.2f} km nu={nu:.2f}", flush=True)
    return f0, f1


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])
