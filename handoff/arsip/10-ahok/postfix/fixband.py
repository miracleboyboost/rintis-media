import numpy as np
from scipy.ndimage import uniform_filter, binary_opening, binary_dilation, gaussian_filter1d, gaussian_filter

def bad_mask(a, glint=True, gmin=165):
    f = a.astype(np.float32); H, W = f.shape[:2]
    lum = f.mean(2)
    k = 11
    m = uniform_filter(lum, k); s = np.sqrt(np.maximum(uniform_filter(lum * lum, k) - m * m, 0))
    rb = f[..., 0] - f[..., 2]
    band = (rb >= 3) & (rb <= 40) & (s < 3.5) & (lum > 60)
    gl = (f.min(2) >= gmin) & (f.max(2) - f.min(2) < 22) if glint else np.zeros_like(band)
    cand = band | gl
    sky = (f[..., 2] - f[..., 0] >= 3)
    out = np.zeros((H, W), bool); tops = np.full(W, -1)
    lim = int(H * 0.6)
    for x in range(W):
        cc = cand[:lim, x]
        ys = np.nonzero(cc)[0]
        if len(ys) == 0: continue
        y0 = ys[0]
        if y0 < 6 or not sky[y0 - 8:y0, x].any(): continue
        y = y0
        gap = 0
        while y < lim and (cc[y] or gap < 2):
            gap = 0 if cc[y] else gap + 1
            y += 1
        y -= gap
        if y - y0 >= 4: out[y0:y, x] = True; tops[x] = y0
    out = binary_opening(out, np.ones((3, 15)))
    return out, tops

def fix(a, glint=True):
    m, tops = bad_mask(a, glint)
    if m.mean() < 0.0005: return a, 0.0
    H, W = m.shape
    f = a.astype(np.float32)
    # reference sky colour per column: just above the bad run (or interpolated)
    ref = np.zeros((W, 3), np.float32); ok = np.zeros(W, bool)
    cols = np.nonzero(m.any(0))[0]
    for x in cols:
        y0 = np.nonzero(m[:, x])[0][0]
        if y0 >= 8: ref[x] = np.median(f[y0 - 8:y0 - 2, x], 0); ok[x] = True
    if ok.sum() == 0: return a, 0.0
    xs = np.arange(W)
    for c in range(3):
        ref[:, c] = np.interp(xs, xs[ok], ref[ok, c])
        ref[:, c] = gaussian_filter1d(ref[:, c], 25)
    fill = np.broadcast_to(ref[None], f.shape)
    # soften: 2 px extension downwards into the seam, feathered alpha
    md = binary_dilation(m, np.ones((5, 1)))
    alpha = gaussian_filter(md.astype(np.float32), 1.2)[..., None]
    alpha = np.clip(alpha * 1.3, 0, 1)
    out = f * (1 - alpha) + fill * alpha
    return np.clip(out, 0, 255).astype(np.uint8), m.mean() * 100
