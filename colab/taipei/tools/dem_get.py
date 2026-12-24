"""AWS Terrain Tiles (terrarium, public S3) around Taipei 101 -> data/dem.npz (heights in m on a local grid, origin = tower).
Sources of the tiles: SRTM / NASADEM etc. (see registry.opendata.aws/terrain-tiles)."""
import io, math, urllib.request, numpy as np
from PIL import Image
LON0, LAT0 = 121.56481, 25.03364
Z = 14
def tile(lon, lat):
    n = 2 ** Z; x = (lon + 180) / 360 * n
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n
    return x, y
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574.0
X0, X1, Y0, Y1 = -9000, 9000, -9000, 9000
xa, ya = tile(LON0 + X0 / KX, LAT0 + Y1 / KY); xb, yb = tile(LON0 + X1 / KX, LAT0 + Y0 / KY)
tx = range(int(xa), int(xb) + 1); ty = range(int(ya), int(yb) + 1)
big = np.zeros((len(ty) * 256, len(tx) * 256), np.float32)
for j, y in enumerate(ty):
    for i, x in enumerate(tx):
        u = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png"
        a = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())).convert("RGB"), np.float32)
        big[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
# resample to a 20 m local grid
G = 20.0
xs = np.arange(X0, X1 + 1, G); ys = np.arange(Y0, Y1 + 1, G)
XX, YY = np.meshgrid(xs, ys)
px, py = tile(LON0 + XX / KX, LAT0 + YY / KY)
fx = (px - tx[0]) * 256 - 0.5; fy = (py - ty[0]) * 256 - 0.5
x0 = np.clip(np.floor(fx).astype(int), 0, big.shape[1] - 2); y0 = np.clip(np.floor(fy).astype(int), 0, big.shape[0] - 2)
wx = fx - x0; wy = fy - y0
H = (big[y0, x0] * (1 - wx) * (1 - wy) + big[y0, x0 + 1] * wx * (1 - wy) + big[y0 + 1, x0] * (1 - wx) * wy + big[y0 + 1, x0 + 1] * wx * wy)
np.savez_compressed("../data/dem.npz", h=H.astype(np.float32), x0=X0, y0=Y0, g=G)
print(H.shape, "min/max", H.min(), H.max(), "at tower", H[H.shape[0] // 2, H.shape[1] // 2])
