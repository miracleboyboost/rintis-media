import numpy as np, math
from PIL import Image
def mosaic(z, x0, x1, y0, y1):
    rows = []
    for y in range(y0, y1 + 1):
        rows.append(np.concatenate([np.asarray(Image.open(f"data/tiles/{z}/{x}_{y}.png").convert("RGB"), dtype=np.float32) for x in range(x0, x1 + 1)], 1))
    a = np.concatenate(rows, 0)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
def lon2x(lon, z): return (lon + 180) / 360 * 2**z * 256
def lat2y(lat, z):
    r = np.radians(lat); return (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * 2**z * 256
def sample(E, z, x0, y0, lon, lat):
    """bilinear sample of mosaic E (tile origin x0,y0) at lon/lat arrays"""
    px = lon2x(lon, z) - x0 * 256; py = lat2y(lat, z) - y0 * 256
    i0 = np.clip(np.floor(px).astype(int), 0, E.shape[1] - 2); j0 = np.clip(np.floor(py).astype(int), 0, E.shape[0] - 2)
    fx = np.clip(px - i0, 0, 1); fy = np.clip(py - j0, 0, 1)
    return (E[j0, i0] * (1 - fx) * (1 - fy) + E[j0, i0 + 1] * fx * (1 - fy) + E[j0 + 1, i0] * (1 - fx) * fy + E[j0 + 1, i0 + 1] * fx * fy)
def flat_mask(E, r=1):
    from scipy.ndimage import maximum_filter, minimum_filter
    return (maximum_filter(E, 2 * r + 1) - minimum_filter(E, 2 * r + 1)) < 0.02
