# Mapzen/Tilezen terrain tiles (AWS open data, terrarium encoding) -> 16-bit height maps
import math, sys, io, urllib.request, numpy as np
from PIL import Image
def tile(lon, lat, z):
    n = 2 ** z; x = (lon + 180) / 360 * n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    return x, y
def fetch(z, lon0, lat0, lon1, lat1, out):
    x0, y0 = tile(lon0, lat0, z); x1, y1 = tile(lon1, lat1, z)
    tx = range(int(x0), int(x1) + 1); ty = range(int(y0), int(y1) + 1)
    W = Image.new("RGB", (256 * len(tx), 256 * len(ty)))
    for i, x in enumerate(tx):
        for j, y in enumerate(ty):
            u = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
            W.paste(Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())).convert("RGB"), (256 * i, 256 * j))
    a = np.asarray(W).astype(np.float64)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    # crop to requested bbox
    px0 = int((x0 - tx[0]) * 256); px1 = int((x1 - tx[0]) * 256); py0 = int((y0 - ty[0]) * 256); py1 = int((y1 - ty[0]) * 256)
    h = h[py0:py1, px0:px1]
    np.save(out + ".npy", h.astype(np.float32))
    print(out, h.shape, "min", h.min(), "max", h.max())
fetch(13, 105.30, -6.04, 105.52, -6.22, "data/krakatau_z13")
fetch(9, 104.2, -5.0, 106.8, -7.2, "data/sunda_z9")
