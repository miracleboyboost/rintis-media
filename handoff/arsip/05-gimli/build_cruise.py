"""ground colour texture for the cruise/glide shots: local tangent plane around (LON0, LAT0), +-HALF km, north up.
Lakes from the elevation data (water bodies are perfectly flat), forest/farmland from Natural Earth land cover.
Processed in strips to keep memory low."""
import sys, numpy as np
sys.path.insert(0, '.')
from mosaic import mosaic, sample, flat_mask
from PIL import Image
from scipy.ndimage import gaussian_filter, binary_opening, binary_closing
Image.MAX_IMAGE_PIXELS = None
LON0, LAT0, HALF, N = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
z, x0, x1, y0, y1 = 10, 232, 251, 333, 352
OUT = sys.argv[5]
E = mosaic(z, x0, x1, y0, y1).astype(np.float32)
flat = flat_mask(E, 1).astype(np.float32)
ne = np.asarray(Image.open('data/ne_crop.png').convert('RGB'), dtype=np.float32) / 255
NH, NW = ne.shape[:2]
yel_ne = np.clip((ne[..., 0] - ne[..., 2]) * 6 - 0.3, 0, 1)
yel_ne = gaussian_filter(yel_ne, 2.0)

def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0
def vnoise(x, y, cell, seed):
    fx, fy = x / cell, y / cell
    ix, iy = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    tx, ty = fx - ix, fy - iy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a, b = hash2(ix, iy, seed), hash2(ix + 1, iy, seed)
    c, d = hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty

crops = np.array([[150, 142, 86], [118, 132, 70], [96, 118, 62], [168, 152, 98], [132, 112, 74], [84, 104, 58]], np.float32) / 255
base = np.array([40, 62, 40], np.float32) / 255
light = np.array([70, 88, 52], np.float32) / 255
rock = np.array([92, 96, 86], np.float32) / 255
deep = np.array([17, 38, 58], np.float32) / 255
shallow = np.array([30, 58, 72], np.float32) / 255
out = np.zeros((N, N, 3), np.uint8)
k = np.linspace(-HALF, HALF, N, dtype=np.float32)
S = 512
for r0 in range(0, N, S):
    pad = 8
    ra, rb = max(0, r0 - pad), min(N, r0 + S + pad)
    X, Y = np.meshgrid(k, -k[ra:rb])
    lat = LAT0 + Y / 111.2
    lon = LON0 + X / (111.2 * np.cos(np.radians(lat)))
    e = sample(E, z, x0, y0, lon, lat)
    fl = sample(flat, z, x0, y0, lon, lat) > 0.5
    water = (fl & ((lon > -95.6) | (np.abs(e - 217.6) < 1.2) | (np.abs(e - 248.0) < 0.8) | (np.abs(e - 254.0) < 0.8))) | ((lon < -95.6) & (e < 217.9) & (lat > 50.2))
    water = binary_closing(binary_opening(water, iterations=1), iterations=1)
    nx = (lon + 103) / 15 * NW; ny = (55.5 - lat) / 8 * NH
    yellow = yel_ne[np.clip(ny.astype(int), 0, NH - 1), np.clip(nx.astype(int), 0, NW - 1)]
    n1 = vnoise(X, Y, 9.0, 1); n2 = vnoise(X, Y, 2.2, 2); n3 = vnoise(X, Y, 0.45, 3)
    t = np.clip(n1 * 0.7 + n2 * 0.5 - 0.45, 0, 1)[..., None]
    forest = (base * (1 - t) + light * t) * (0.85 + 0.3 * n3[..., None])
    rk = (np.clip((n2 - 0.82) * 6, 0, 1) * np.clip(n1 - 0.4, 0, 1) * 2)[..., None]
    forest = forest * (1 - rk) + rock * rk
    gx = np.floor((lon + 100) * 111.2 * np.cos(np.radians(51)) / 0.805).astype(np.int64)
    gy = np.floor((lat - 48) * 111.2 / 0.805).astype(np.int64)
    h = hash2(gx, gy, 7)
    farm = crops[(h * len(crops)).astype(int) % len(crops)] * (0.9 + 0.15 * n3[..., None])
    col = forest * (1 - yellow[..., None]) + farm * yellow[..., None]
    wf = water.astype(np.float32)
    dist = gaussian_filter(wf, 3)[..., None]
    wc = deep * dist + shallow * (1 - dist)
    shore = np.clip(gaussian_filter(wf, 2) * 1.5, 0, 1)[..., None]
    col = np.where(water[..., None], wc, col * (1 - 0.25 * shore))
    c = (np.clip(col, 0, 1) * 255).astype(np.uint8)
    out[r0:min(N, r0 + S)] = c[r0 - ra: r0 - ra + min(S, N - r0)]
    print(r0, flush=True, end=' ')
Image.fromarray(out).save(OUT, quality=92)
Image.fromarray(out).resize((1024, 1024)).save('/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/ground_small.jpg')
print('ok')
