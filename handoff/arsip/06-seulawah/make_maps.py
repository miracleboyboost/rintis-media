"""Shaded-relief maps from real elevation tiles (Web Mercator). Writes maps/<name>.png + maps/<name>.json (z, origin px)
so Remotion can place lon/lat exactly: px = lon2x(lon,z) - ox, py = lat2y(lat,z) - oy."""
import json, math, sys
import numpy as np
from PIL import Image, ImageFilter
from mosaic import mosaic

def tiles_range(z, lon0, lon1, lat0, lat1):
    tx = lambda lon: int((lon + 180) / 360 * 2 ** z)
    def ty(lat):
        r = math.radians(lat); return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z)
    return tx(lon0), tx(lon1), ty(lat1), ty(lat0)

def relief(E, z):
    land = E > 0.5
    # metres per pixel (approx at the map centre latitude handled by caller-independent mean)
    mpp = 40075016.0 / (256 * 2 ** z)
    gy, gx = np.gradient(np.where(land, E, 0.0) * 1.6, mpp)
    az, alt = math.radians(315), math.radians(42)
    nx, ny, nz = -gx, gy, np.ones_like(gx)
    n = np.sqrt(nx * nx + ny * ny + nz * nz)
    shade = (nx / n * math.cos(alt) * math.sin(az) + ny / n * math.cos(alt) * math.cos(az) + nz / n * math.sin(alt))
    shade = np.clip(shade, 0, 1)
    # land colours: lowland green -> hill green -> highland ochre (muted, realistic atlas tones; no white)
    h = np.clip(E / 2500.0, 0, 1)
    stops = [(0.0, (92, 128, 70)), (0.08, (78, 112, 58)), (0.3, (104, 116, 66)), (0.6, (128, 112, 78)), (1.0, (140, 128, 112))]
    col = np.zeros(E.shape + (3,), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        m = (h >= a) & (h <= b)
        t = ((h - a) / (b - a))[..., None]
        col[m] = (np.array(ca) * (1 - t) + np.array(cb) * t)[m]
    col *= (0.55 + 0.6 * shade)[..., None]
    # sea: depth-graded blue (shallow teal -> deep navy)
    d = np.clip(-E / 4500.0, 0, 1) ** 0.5
    sea = np.array((52, 112, 150)) * (1 - d[..., None]) + np.array((14, 40, 78)) * d[..., None]
    out = np.where(land[..., None], col, sea)
    # thin dark coastline
    edge = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)) > 0
    out[edge] = out[edge] * 0.55
    return np.clip(out, 0, 235).astype(np.uint8)

def make(name, z, lon0, lon1, lat0, lat1):
    x0, x1, y0, y1 = tiles_range(z, lon0, lon1, lat0, lat1)
    E = mosaic(z, x0, x1, y0, y1)
    img = relief(E, z)
    Image.fromarray(img).save(f"maps/{name}.png")
    json.dump({"z": z, "ox": x0 * 256, "oy": y0 * 256, "w": img.shape[1], "h": img.shape[0]}, open(f"maps/{name}.json", "w"))
    print(name, img.shape)

make("bengal", 6, 75, 121, -11, 28)
make("aceh", 8, 93.5, 99.5, 1.5, 6.8)
make("java", 7, 103, 117, -9.5, -4.5)
