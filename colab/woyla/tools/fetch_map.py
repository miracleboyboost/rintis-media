"""#11 Woyla: real ground textures for the one continuous world.
Land cover = ESA WorldCover 2021 (10 m, CC-BY 4.0, read from its public COGs on AWS at a coarser overview),
relief = Mapzen/AWS terrarium elevation tiles. Output (equirectangular, lon/lat box in the json):
  data/map/<name>_col.jpg  colour (satellite-like tones per class, hillshade, noise)
  data/map/<name>_lit.png  built-up mask (night city lights)
  data/map/<name>_dem.npy  heights (m, float16)
run: python3 fetch_map.py   (needs rasterio, numpy, pillow, scipy)"""
import io, json, math, os, sys, urllib.request, concurrent.futures as cf
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "data", "map"))
CACHE = os.environ.get("MAP_CACHE", "/tmp/woyla_map_cache")
os.makedirs(OUT, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "KisahBumiResearch/1.0 (educational video research)"}

# name: lon0, lon1, lat0, lat1, pixel size (deg), dem zoom
BOXES = {
    "region": (93.5, 112.5, -10.5, 21.0, 0.006, 7),
    "plm": (104.05, 105.05, -3.40, -2.40, 0.00025, 11),     # Palembang: take-off + climb of PK-GNJ
    "bkk": (100.40, 100.82, 13.70, 14.12, 0.0001, 12),       # Don Mueang
    "jkt": (106.66, 107.04, -6.34, -5.96, 0.0001, 12),       # Kemayoran
}

CLASS = {0: (14, 34, 52), 10: (30, 50, 26), 20: (76, 80, 46), 30: (92, 102, 56), 40: (98, 108, 60), 50: (112, 106, 98),
         60: (142, 130, 106), 70: (170, 170, 168), 80: (20, 38, 50), 90: (50, 68, 46), 95: (28, 46, 30), 100: (90, 96, 70)}


def wc_tiles(lon0, lon1, lat0, lat1):
    for la in range(int(math.floor(lat0 / 3) * 3), int(math.ceil(lat1 / 3) * 3), 3):
        for lo in range(int(math.floor(lon0 / 3) * 3), int(math.ceil(lon1 / 3) * 3), 3):
            ns = f"N{la:02d}" if la >= 0 else f"S{-la:02d}"
            yield lo, la, f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{ns}E{lo:03d}_Map.tif"


def landcover(lon0, lon1, lat0, lat1, d):
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds
    W, H = int(round((lon1 - lon0) / d)), int(round((lat1 - lat0) / d))
    out = np.zeros((H, W), np.uint8)
    for lo, la, url in wc_tiles(lon0, lon1, lat0, lat1):
        a0, a1, b0, b1 = max(lon0, lo), min(lon1, lo + 3), max(lat0, la), min(lat1, la + 3)
        if a0 >= a1 or b0 >= b1:
            continue
        try:
            with rasterio.open(url) as ds:
                win = from_bounds(a0, b0, a1, b1, ds.transform)
                w, h = int(round((a1 - a0) / d)), int(round((b1 - b0) / d))
                arr = ds.read(1, window=win, out_shape=(h, w), resampling=Resampling.mode)
        except Exception as e:        # no tile = open sea
            print("  sea/no tile", url.rsplit("_", 3)[-2], type(e).__name__)
            continue
        i0, j0 = int(round((a0 - lon0) / d)), int(round((lat1 - b1) / d))
        out[j0:j0 + arr.shape[0], i0:i0 + arr.shape[1]] = arr[:H - j0, :W - i0]
    return out


def tile_xy(lon, lat, z):
    x = (lon + 180) / 360 * 2 ** z
    r = math.radians(lat)
    y = (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z
    return x, y


def dem(lon0, lon1, lat0, lat1, d, z):
    xa, ya = tile_xy(lon0, lat1, z); xb, yb = tile_xy(lon1, lat0, z)
    tx0, tx1, ty0, ty1 = int(xa), int(xb), int(ya), int(yb)

    def get(xy):
        x, y = xy; fn = f"{CACHE}/t{z}_{x}_{y}.png"
        if not (os.path.exists(fn) and os.path.getsize(fn) > 100):
            for _ in range(5):
                try:
                    b = urllib.request.urlopen(urllib.request.Request(
                        f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", headers=UA), timeout=60).read()
                    open(fn, "wb").write(b); break
                except Exception as e:
                    err = e
        a = np.asarray(Image.open(fn).convert("RGB"), np.float32)
        return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    with cf.ThreadPoolExecutor(12) as ex:
        tiles = {xy: t for xy, t in zip([(x, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)],
                                        ex.map(get, [(x, y) for y in range(ty0, ty1 + 1) for x in range(tx0, tx1 + 1)]))}
    E = np.concatenate([np.concatenate([tiles[(x, y)] for x in range(tx0, tx1 + 1)], 1) for y in range(ty0, ty1 + 1)], 0)
    W, H = int(round((lon1 - lon0) / d)), int(round((lat1 - lat0) / d))
    lon = lon0 + (np.arange(W) + 0.5) * d
    lat = lat1 - (np.arange(H) + 0.5) * d
    px = (lon + 180) / 360 * 2 ** z * 256 - tx0 * 256
    r = np.radians(lat)
    py = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * 2 ** z * 256 - ty0 * 256
    PX, PY = np.meshgrid(px, py)
    i0 = np.clip(np.floor(PX).astype(int), 0, E.shape[1] - 2); j0 = np.clip(np.floor(PY).astype(int), 0, E.shape[0] - 2)
    fx = np.clip(PX - i0, 0, 1); fy = np.clip(PY - j0, 0, 1)
    return (E[j0, i0] * (1 - fx) * (1 - fy) + E[j0, i0 + 1] * fx * (1 - fy) + E[j0 + 1, i0] * (1 - fx) * fy
            + E[j0 + 1, i0 + 1] * fx * fy)


def colour(lc, E, d, seed):
    rnd = np.random.default_rng(seed)
    H, W = lc.shape
    col = np.zeros((H, W, 3), np.float32)
    for k, c in CLASS.items():
        col[lc == k] = c
    sea = (lc == 0) | (lc == 80)
    # natural variation: two octaves of smooth noise + per-pixel grain (fields, canopy texture)
    def smooth_noise(scale):
        n = rnd.standard_normal((max(2, H // scale), max(2, W // scale))).astype(np.float32)
        return np.asarray(Image.fromarray(n).resize((W, H), Image.BICUBIC))
    var = 1 + 0.10 * smooth_noise(40) + 0.06 * smooth_noise(8) + 0.05 * rnd.standard_normal((H, W)).astype(np.float32)
    col[~sea] *= var[~sea][:, None]
    # built-up: mixed roofs (terracotta, zinc grey, rust, light concrete) in ~20 m blocks instead of one flat grey
    roofs = np.array([(128, 92, 74), (108, 104, 100), (138, 118, 96), (92, 88, 84), (146, 136, 122), (116, 80, 62), (84, 86, 80)], np.float32)
    bs = max(1, int(round(0.0002 / d)))
    pick = rnd.integers(0, len(roofs), (H // bs + 1, W // bs + 1))
    pick = np.repeat(np.repeat(pick, bs, 0), bs, 1)[:H, :W]
    bu = lc == 50
    shade = 0.85 + 0.3 * rnd.random((H // bs + 1, W // bs + 1)).astype(np.float32)
    shade = np.repeat(np.repeat(shade, bs, 0), bs, 1)[:H, :W]
    col[bu] = (0.6 * roofs[pick[bu]] + 0.4 * np.array((104, 100, 94), np.float32)) * shade[bu][:, None]
    # sea: shallow near the coast (lighter teal), deep further out
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    t = np.clip(-gaussian_filter(np.minimum(E, 0), 1.5) / 120.0, 0, 1)[..., None] ** 0.6   # bathymetry: shelf teal -> deep navy
    seac = np.array((26, 56, 68), np.float32) * (1 - t) + np.array((12, 30, 50), np.float32) * t
    col = np.where(((lc == 0) | ((lc == 80) & (E <= 0.5)))[..., None], seac, col)
    # hillshade (sun from the north-west like an atlas, mild)
    mpp = d * 111000.0
    Es = gaussian_filter(np.where(sea, 0, E), max(1.0, 90.0 / mpp))   # DEM is ~30-40 m: smooth away its building noise
    gy, gx = np.gradient(Es * 1.5, mpp)
    az, alt = math.radians(315), math.radians(45)
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    sh = np.clip((-gx * nz) * math.cos(alt) * math.sin(az) + (gy * nz) * math.cos(alt) * math.cos(az) + nz * math.sin(alt), 0, 1)
    k = 0.75 if d > 0.002 else 0.35
    col[~sea] *= ((1 - k * 0.6) + k * sh)[~sea][:, None]
    col = gaussian_filter(col, (0.6, 0.6, 0))
    return np.clip(col, 0, 200).astype(np.uint8)


def main(names):
    meta = json.load(open(f"{OUT}/maps.json")) if os.path.exists(f"{OUT}/maps.json") else {}
    for name in names:
        lon0, lon1, lat0, lat1, d, z = BOXES[name]
        print(name, "landcover ...", flush=True)
        lc = landcover(lon0, lon1, lat0, lat1, d)
        print(name, "dem ...", flush=True)
        E = dem(lon0, lon1, lat0, lat1, d, z).astype(np.float32)
        E[(lc == 0) & (E > 0)] = -1.0
        col = colour(lc, E, d, hash(name) & 0xffff)
        Image.fromarray(col).save(f"{OUT}/{name}_col.jpg", quality=90)
        lit = ((lc == 50) * 255).astype(np.uint8)
        Image.fromarray(lit).save(f"{OUT}/{name}_lit.png", optimize=True)
        ds = 5 if name == "region" else 8          # mesh resolution (region ~2.7 km, patches ~35-90 m per vertex)
        Hh, Ww = E.shape[0] // ds * ds, E.shape[1] // ds * ds
        np.save(f"{OUT}/{name}_dem.npy", E[:Hh, :Ww].reshape(Hh // ds, ds, Ww // ds, ds).mean((1, 3)).astype(np.float16))
        meta[name] = dict(lon0=lon0, lon1=lon1, lat0=lat0, lat1=lat1, d=d, w=int(lc.shape[1]), h=int(lc.shape[0]))
        print(name, lc.shape, "ok", flush=True)
    json.dump(meta, open(f"{OUT}/maps.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:] or list(BOXES))
