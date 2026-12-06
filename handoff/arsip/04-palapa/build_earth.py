"""Earth textures for the Palapa video: realistic satellite-like colours, built from open data.
 - land colour: Natural Earth I (shaded relief + land cover), regraded to dark natural tones
 - ocean colour: terrarium bathymetry (AWS open data) -> depth tinted like true-colour imagery
 outputs: public/k3d/earth_day.jpg (8192x4096), earth_mask.png (water=255),
          indo_day.jpg + indo_mask.png (92..144E, 14S..10N at 90 px/deg)"""
import numpy as np, glob, os, math
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
OUT = "video/public/k3d"; os.makedirs(OUT, exist_ok=True)
NE = Image.open("/home/user/kisahdaribumi/03-krakatau/blender/data/ne/NE1_LR_LC_SR_W.tif")

def terr(z, x0, x1, y0, y1):
    rows = []
    for y in range(y0, y1 + 1):
        rows.append(np.concatenate([np.asarray(Image.open(f"data/tiles/{z}/{x}_{y}.png").convert("RGB"), dtype=np.float32) for x in range(x0, x1 + 1)], 1))
    a = np.concatenate(rows, 0)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

def merc_sample(E, z, x0, y0, lon, lat):
    n = 2 ** z * 256
    px = (lon + 180) / 360 * n - x0 * 256
    lat = np.clip(lat, -85, 85)
    py = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - y0 * 256
    px = np.clip(px, 0, E.shape[1] - 1.001); py = np.clip(py, 0, E.shape[0] - 1.001)
    ix, iy = px.astype(int), py.astype(int); fx, fy = px - ix, py - iy
    a = E[iy, ix] * (1 - fx) + E[iy, ix + 1] * fx
    b = E[iy + 1, ix] * (1 - fx) + E[iy + 1, ix + 1] * fx
    return a * (1 - fy) + b * fy

def s2l(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255

def grade(ne, elev, shade=None):
    """ne: HxWx3 uint8 Natural Earth colours; elev: HxW metres"""
    ne = ne.astype(np.float32)
    r, g, b = ne[..., 0], ne[..., 1], ne[..., 2]
    water = (b > r + 25) & (b > g - 5) & (elev < 5)
    lin = s2l(ne)
    L = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])[..., None]
    chroma = lin / np.maximum(L, 1e-4)
    # land: much darker and more saturated (true-colour forests are very dark), bright deserts/ice keep some brightness
    Lt = 0.014 + 0.40 * np.clip((L - 0.30) / 0.62, 0, 1) ** 2.2
    sat = 1.9
    c = L + (lin - L) * sat
    c = np.maximum(c, 0) / np.maximum(L, 1e-4) * Lt
    # nudge greens toward natural olive (NE greens are minty)
    c[..., 0] *= 0.82; c[..., 1] *= 1.0; c[..., 2] *= 0.62
    if shade is not None: c *= shade[..., None]
    # ocean by depth (true colour look)
    d = np.clip(-elev, 0, 9000)
    stops = [(0, (30, 74, 84)), (10, (22, 58, 74)), (40, (16, 46, 68)), (120, (11, 34, 60)), (800, (8, 26, 54)), (3000, (6, 20, 46)), (9000, (5, 16, 40))]
    oc = np.zeros(d.shape + (3,), np.float32)
    for (d0, c0), (d1, c1) in zip(stops[:-1], stops[1:]):
        m = (d >= d0) & (d <= d1); k = ((d - d0) / (d1 - d0))[m][:, None]
        oc[m] = s2l(np.array(c0, np.float32)) * (1 - k) + s2l(np.array(c1, np.float32)) * k
    out = np.where(water[..., None], oc, c)
    return l2s(out).astype(np.uint8), (water * 255).astype(np.uint8)

# ---------------- global 8192x4096
W, H = 8192, 4096
ne = np.asarray(NE.resize((W, H), Image.LANCZOS))
E4 = terr(4, 0, 15, 0, 15)
lon = (np.arange(W) + 0.5) / W * 360 - 180
lat = 90 - (np.arange(H) + 0.5) / H * 180
LON, LAT = np.meshgrid(lon, lat)
el = merc_sample(E4, 4, 0, 0, LON, LAT)
el[np.abs(LAT) > 84.9] = np.where(np.asarray(ne)[np.abs(LAT) > 84.9][..., 2] > 230, 100, -4000) if False else el[np.abs(LAT) > 84.9]
day, mask = grade(ne, el)
Image.fromarray(day).save(f"{OUT}/earth_day.jpg", quality=92)
Image.fromarray(mask).resize((4096, 2048), Image.BILINEAR).save(f"{OUT}/earth_mask.png")
print("global done")

# ---------------- Indonesia 92..144E, -14..10 at 90 px/deg
L0, L1, A0, A1, PPD = 92, 144, -14, 10, 90
w, h = (L1 - L0) * PPD, (A1 - A0) * PPD
ne_c = NE.crop((int((L0 + 180) / 360 * NE.width), int((90 - A1) / 180 * NE.height), int((L1 + 180) / 360 * NE.width), int((90 - A0) / 180 * NE.height))).resize((w, h), Image.BICUBIC)
E7 = terr(7, 96, 115, 59, 69)
lon = L0 + (np.arange(w) + 0.5) / PPD; lat = A1 - (np.arange(h) + 0.5) / PPD
LON, LAT = np.meshgrid(lon, lat)
el = merc_sample(E7, 7, 96, 59, LON, LAT)
# hillshade from the detailed DEM (sun from NW), cell size ~1.23 km
gy, gx = np.gradient(np.maximum(el, 0), 1235.0)
nx, ny, nz = -gx * 1.0, gy * 1.0, np.ones_like(el)
nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
sh = (nx * -0.5 + ny * 0.5 + nz * 0.7) / nl / 0.7
sh = np.clip(0.8 + 0.2 * sh, 0.6, 1.1)
day, mask = grade(np.asarray(ne_c), el, sh)
Image.fromarray(day).save(f"{OUT}/indo_day.jpg", quality=93)
Image.fromarray(mask).save(f"{OUT}/indo_mask.png")
print("indo done", w, h)
