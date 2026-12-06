"""Export terrain data for the Remotion/three.js version (no rendering).
Krakatau: heights (metres) for 3 states + satellite-like colour maps. Sunda Strait: heights + colour map.
Output in video/public/k3d/. Units in three.js: Krakatau 1 u = 10 m, Sunda 1 u = 100 m."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage
from PIL import Image
import islands, lib, sunda

OUT = os.path.join(os.path.dirname(lib.HERE), "video", "public", "k3d")
os.makedirs(OUT, exist_ok=True)
M_PER_PX = 19.0


def fn(shape, sig, seed):
    z = ndimage.gaussian_filter(np.random.RandomState(seed).randn(*shape), sig)
    return z / (z.std() + 1e-9)


def srgb(c):
    return np.array(c, np.float32) / 255.0


def colour(h, state, up=2, off=(0, 0)):
    """satellite-like colour, upsampled `up`x with fine canopy noise. h in metres."""
    H = np.asarray(Image.fromarray(h.astype(np.float32), mode="F").resize((h.shape[1] * up, h.shape[0] * up), Image.BICUBIC))
    gy, gx = np.gradient(H, M_PER_PX / up)
    slope = np.hypot(gx, gy)
    sh = H.shape
    n1, n2, n3 = fn(sh, 1.2, 11), fn(sh, 5, 12), fn(sh, 25, 13)
    forest = srgb((34, 50, 24))[None, None] * (1 + 0.16 * n1[..., None] + 0.1 * n2[..., None])
    forest = forest + (srgb((58, 70, 34)) - srgb((34, 50, 24)))[None, None] * np.clip(0.5 + 0.5 * n3, 0, 1)[..., None] * 0.6
    rock = srgb((70, 62, 54))[None, None] * (1 + 0.12 * n1[..., None] + 0.12 * n2[..., None])
    sand = srgb((150, 136, 106))[None, None] * (1 + 0.05 * n1[..., None])
    sea_floor = srgb((120, 116, 96))[None, None] * np.ones(sh + (1,), np.float32)
    rockw = np.clip((slope - 0.85) / 0.5, 0, 1)
    c = forest * (1 - rockw[..., None]) + rock * rockw[..., None]
    land = H > 0.5
    dist_coast = ndimage.distance_transform_edt(land)
    beach = np.clip(1 - (dist_coast - 2) / (4 * up), 0, 1) * np.clip(1 - (slope - 0.25) / 0.3, 0, 1)
    c = c * (1 - beach[..., None]) + sand * beach[..., None]
    if state in ("before", "collapse"):
        # 1883: eruption since May; ash dusting everywhere, heavier near Perbuwatan (north)
        yy, xx = np.mgrid[0:sh[0], 0:sh[1]] / up
        yy = yy + off[1]; xx = xx + off[0]
        near = np.exp(-(((xx - 728) ** 2 + (yy - 330) ** 2) / (2 * 140 ** 2)))
        ash = np.clip((0.35 if state == "before" else 0.75) + 0.5 * near + 0.08 * n2, 0, 1)
        ashc = srgb((118, 110, 100))[None, None] * (1 + 0.08 * n1[..., None])
        c = c * (1 - ash[..., None]) + ashc * ash[..., None]
    if state == "today":
        # Anak Krakatau: bare black-grey tephra with rusty-brown crater area, sparse green on the old east flank
        yy, xx = np.mgrid[0:sh[0], 0:sh[1]] / up
        yy = yy + off[1]; xx = xx + off[0]
        r = np.hypot(xx - 721, yy - 362)
        anak = np.clip(1 - (r - 55) / 12, 0, 1)
        bare = srgb((52, 48, 45))[None, None] * (1 + 0.15 * n1[..., None] + 0.1 * n2[..., None])
        rust = np.clip(1 - r / 20, 0, 1) * 0.6
        bare = bare * (1 - rust[..., None]) + srgb((110, 86, 64))[None, None] * rust[..., None]
        veg_patch = np.clip(n3 * 0.8 - 0.2, 0, 1) * np.clip((r - 35) / 15, 0, 1) * ((xx - 721) > 10)
        bare = bare * (1 - veg_patch[..., None]) + forest * veg_patch[..., None]
        c = c * (1 - anak[..., None]) + bare * anak[..., None]
    c = np.where(land[..., None], c, sea_floor)
    # baked cavity / crest shading for depth (gullies darker)
    cav = H - ndimage.gaussian_filter(H, 3 * up)
    c = c * np.clip(1 + cav[..., None] * 0.012, 0.65, 1.15)
    return (np.clip(c, 0, 1) * 255).astype(np.uint8)


no_anak, before, full = islands.heights()
land = (np.maximum(before, full) > 1)
ys, xs = np.where(land)
pad = 70
x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, islands.NX)
y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, islands.NY)
meta = {"crop_px": [int(x0), int(y0), int(x1), int(y1)], "m_per_px": M_PER_PX, "nx_full": islands.NX, "ny_full": islands.NY,
        "unit_m": 10.0}
# world (three.js): x east, z south (y up). Full DEM centred at origin, same as Blender px2bu (x east, y north)
cx_u = ((x0 + x1) / 2 - islands.NX / 2) * M_PER_PX / 10
cz_u = -(islands.NY / 2 - (y0 + y1) / 2) * M_PER_PX / 10
meta["center_u"] = [cx_u, cz_u]
meta["size_u"] = [(x1 - x0) * M_PER_PX / 10, (y1 - y0) * M_PER_PX / 10]
meta["grid"] = [int(x1 - x0), int(y1 - y0)]
for name, arr in (("before", before), ("collapse", no_anak), ("today", full)):
    crop = arr[y0:y1, x0:x1].astype(np.float32)
    crop = np.maximum(crop, -90)
    crop.tofile(os.path.join(OUT, f"krk_h_{name}.bin"))
    Image.fromarray(colour(arr[y0:y1, x0:x1], name, off=(x0, y0))).save(os.path.join(OUT, f"krk_c_{name}.jpg"), quality=92)
    print("terrain", name, crop.shape, float(crop.max()))
# named places (u = 10 m), three.js coords: x east, z = -north
def px2u(px, py):
    return [(px - islands.NX / 2) * M_PER_PX / 10, -(islands.NY / 2 - py) * M_PER_PX / 10]
meta["places"] = {"rakata": px2u(818, 622), "danan": px2u(770, 470), "perbuwatan": px2u(728, 330), "anak": px2u(721, 362),
                  "center": px2u(780, 470)}
# shallow-water mask over the crop (for turquoise band)
for name, arr in (("before", before), ("collapse", no_anak), ("today", full)):
    lnd = arr[y0:y1, x0:x1] > 0.5
    d = ndimage.distance_transform_edt(~lnd)
    v = np.clip(1 - d / 14.0, 0, 1) ** 1.6
    v[lnd] = 1
    Image.fromarray((v * 255).astype(np.uint8)).save(os.path.join(OUT, f"krk_s_{name}.png"))
# before-1883 coastline (polyline, u) for the dashed overlay
from skimage import measure
cs = measure.find_contours(before[y0:y1, x0:x1], 0.5)
cs = sorted(cs, key=len, reverse=True)[:3]
meta["before_coast"] = [[[round(float((p[1] + x0 - islands.NX / 2) * M_PER_PX / 10), 1),
                          round(float(-(islands.NY / 2 - (p[0] + y0)) * M_PER_PX / 10), 1)] for p in c[::4]] for c in cs if len(c) > 60]
json.dump(meta, open(os.path.join(OUT, "krk_meta.json"), "w"))
print(meta["crop_px"], meta["size_u"], meta["places"])

# ---------------- Sunda Strait map (1 u = 100 m)
hs = sunda._patch_1883(lib.load_dem("sunda_z9").astype(np.float64)) if hasattr(sunda, "_patch_1883") else lib.load_dem("sunda_z9")
hs = np.asarray(hs, np.float32)
hs.tofile(os.path.join(OUT, "sunda_h.bin"))
Image.open(os.path.join(lib.HERE, "data", "sunda_col.png")).convert("RGB").save(os.path.join(OUT, "sunda_c.jpg"), quality=92)
sm = {"grid": [int(hs.shape[1]), int(hs.shape[0])], "m_per_px": sunda.PXM, "size_u": [hs.shape[1] * sunda.PXM / 100, hs.shape[0] * sunda.PXM / 100]}
def ll2u(lon, lat):
    px, py = sunda.ll2px(lon, lat)
    return [(px - hs.shape[1] / 2) * sunda.PXM / 100, -(hs.shape[0] / 2 - py) * sunda.PXM / 100]
sm["places"] = {"krakatau": ll2u(105.42, -6.10), "anyer": ll2u(105.88, -6.06), "merak": ll2u(105.99, -5.93),
                "telukbetung": ll2u(105.26, -5.45), "jakarta": ll2u(106.82, -6.18)}
json.dump(sm, open(os.path.join(OUT, "sunda_meta.json"), "w"))
print("sunda", hs.shape, float(hs.max()), sm["places"])
