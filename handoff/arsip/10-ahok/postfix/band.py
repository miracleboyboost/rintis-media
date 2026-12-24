import numpy as np
from scipy.ndimage import uniform_filter, binary_opening
def band_mask(a):
    """a: HxWx3 uint8. mask of flat warm 'outside map' ground directly under the sky."""
    f = a.astype(np.float32)
    lum = f.mean(2)
    m = uniform_filter(lum, 7); s = np.sqrt(np.maximum(uniform_filter(lum*lum, 7) - m*m, 0))
    warm = (f[..., 0] - f[..., 2] >= 4) & (f[..., 0] - f[..., 2] <= 40)
    flat = s < 3.2
    cand = warm & flat & (lum > 60)
    H, W = lum.shape
    # keep only candidates in a contiguous run starting right under blue sky in each column
    sky = (f[..., 2] - f[..., 0] >= 4) & (s < 6)
    out = np.zeros_like(cand)
    top = []
    for x in range(W):
        col_s = sky[:, x]; col_c = cand[:, x]
        ys = np.nonzero(col_c[: int(H * 0.6)])[0]
        if len(ys) == 0: continue
        y0 = ys[0]
        if y0 < 3 or not col_s[max(0, y0 - 6):y0].any(): continue
        y = y0
        while y < H and col_c[y]: y += 1
        if y - y0 >= 3: out[y0:y, x] = True
    out = binary_opening(out, np.ones((3, 9)))
    return out
