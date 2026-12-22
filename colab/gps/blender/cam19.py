"""#19 GPS: cameras. SPACE = one continuous camera (rule 47), keys (t, pos, target, lens, up).
Interpolation as cam18 (trapezoid ease <= 1.5 s, geometric distance, slerped direction + slerped up), baked per frame.
CITY: two segments (into the phone / out of the phone) in city19 metres."""
import math
import numpy as np
import geo19 as G
import tl19 as T

J = G.world(*G.JKT)
DJ = G.DJ
UPZ = np.array([0.0, 0.0, 1.0])
NORTH = G.AXIS


def nz(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


MID_KAL = nz(nz(J - G.C) + nz(G.world(*G.KAL["kamch"]) - G.C))
K12 = G.SAT_SCALE / 1000.0      # model metre -> km


def above(lat, lon, alt):
    p = G.world(lat, lon)
    return G.C + nz(p - G.C) * (G.RE + alt)


# one viewing side for the satellite work: from the south-east, 27 deg above S1's horizon (door faces it)
SD = nz(np.array([0.30, -0.85, 0.45]))
HERO_D, HERO_LENS = 5400.0, 2500.0        # telephoto: whole satellite (~29 km incl. wings) fills the width
HERO = (SD * HERO_D, np.array([0.0, 0.0, -0.6]))
TW = np.array([0.0, 0.0, -14000.0])        # constellation wide: centre between S1 and Earth
TT = J * 0.45                              # S1 -> Jakarta path midpoint
TU = (G.world(*G.DIEGO) + J) * 0.21        # S1 + Diego Garcia + Jakarta


def side(t, d, lens):
    return (t + SD * d, t, lens, UPZ)


K_SPACE = [
    # from the map app: straight down on Jakarta (UPZ projects to north here)
    (12.8, above(*G.JKT, 6400), J, 24, NORTH),
    (14.0, above(*G.JKT, 7200), J, 24, NORTH),
    # 1983: Indonesia to Kamchatka, whole disc
    (20.2, G.C + MID_KAL * 28400, G.C + MID_KAL * 900, 28, NORTH),
    (21.8, G.C + MID_KAL * 28800, G.C + MID_KAL * 900, 28, NORTH),
    # constellation wide (orbit rings draw on, satellites pop in)
    (28.4, *side(TW, 88000, 34)[:2], 34, UPZ),
    (29.0, *side(TW, 87000, 34)[:2], 34, UPZ),
    # dive to S1 ("membawa jam atom")
    (38.4, HERO[0], HERO[1], HERO_LENS, UPZ),
    (44.4, HERO[0] * 0.97, HERO[1], HERO_LENS, UPZ),
    # pull back with the signal: the whole path S1 -> Jakarta
    (50.6, *side(TT, 30500, 26)[:2], 26, UPZ),
    (56.4, *side(TT, 29900, 26)[:2], 26, UPZ),
    # range circles: above Jakarta, Earth fills the frame
    (62.0, above(*G.JKT, 22000), J, 28, UPZ),
    (83.0, above(*G.JKT, 21200), J, 28, UPZ),
    # relativity: back to the clocks
    (92.0, HERO[0], HERO[1], HERO_LENS, UPZ),
    (106.6, HERO[0] * 0.95, HERO[1], HERO_LENS, UPZ),
    # ground station uplink
    (114.4, *side(TU, 31000, 26)[:2], 26, UPZ),
    (118.2, *side(TU, 30400, 26)[:2], 26, UPZ),
    # down to Jakarta again (map-app zoom in follows)
    (125.4, above(*G.JKT, 7600), J, 24, NORTH),
]

def _profile(u, T_):
    r = min(1.5 / max(T_, 1e-6), 0.4)
    vmax = 1.0 / (1.0 - r)
    if u < r:
        return 0.5 * vmax * u * u / r
    if u > 1 - r:
        v = 1 - u
        return 1 - 0.5 * vmax * v * v / r
    return 0.5 * vmax * r + vmax * (u - r)


def _slerp(a, b, s):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b)
    d = float(np.clip(np.dot(a, b), -1, 1))
    if d > 0.9999:
        v = a + (b - a) * s
        return v / np.linalg.norm(v)
    w = math.acos(d)
    return (math.sin((1 - s) * w) * a + math.sin(s * w) * b) / math.sin(w)


def sample_keys(K, t):
    if t <= K[0][0]:
        k = K[0]; return np.array(k[1], float), np.array(k[2], float), k[3], nz(k[4])
    for a, b in zip(K, K[1:]):
        if a[0] <= t <= b[0]:
            T_ = b[0] - a[0]
            s = _profile((t - a[0]) / T_, T_)
            pa, ta, pb, tb = map(lambda v: np.array(v, float), (a[1], a[2], b[1], b[2]))
            oa, ob = pa - ta, pb - tb
            da, db = np.linalg.norm(oa), np.linalg.norm(ob)
            # distance and frame height both geometric; the target follows the frame height so the
            # destination stays inside the frame during long zooms (lens = 24 * d / F)
            Fa, Fb = da * 24.0 / a[3], db * 24.0 / b[3]
            d = da ** (1 - s) * db ** s
            F = Fa ** (1 - s) * Fb ** s
            w = (F - Fa) / (Fb - Fa) if abs(Fb - Fa) > 1e-3 * Fa else s
            tgt = ta + (tb - ta) * w
            pos = tgt + _slerp(oa, ob, s) * d
            up = _slerp(nz(a[4]), nz(b[4]), s)
            return pos, tgt, 24.0 * d / F, up
            lens = math.exp(math.log(a[3]) * (1 - s) + math.log(b[3]) * s)
            up = _slerp(nz(a[4]), nz(b[4]), s)
            return pos, tgt, lens, up
    k = K[-1]
    return np.array(k[1], float), np.array(k[2], float), k[3], nz(k[4])


# fix after the first Colab render: 83 -> 92 kept S1 outside the frame (camera above Jakarta at almost the
# satellite's height). Go through the side view (Earth + S1, like 50.6) and dive along the same axis as the
# other dives; arrive at 93.6 on the old push so the frames after 93.6 stay as rendered.
_p, _g, _l, _u = sample_keys(K_SPACE, 93.6)
_i = [k[0] for k in K_SPACE].index(92.0)
K_SPACE[_i:_i + 1] = [(87.0, *side(TT, 30500, 26)[:2], 26, UPZ), (93.6, tuple(_p), tuple(_g), _l, tuple(_u))]


def space(t):
    p, g, l, u = sample_keys(K_SPACE, t)
    return p, g, l


def space_full(t):
    return sample_keys(K_SPACE, t)


def look_quat(p, g, up):
    """camera quaternion (w,x,y,z): -Z towards g, +Y towards up (made orthogonal)."""
    f = nz(np.asarray(g) - np.asarray(p))
    u = np.asarray(up, float) - f * (np.asarray(up) @ f)
    if np.linalg.norm(u) < 1e-6:
        u = np.array([0, 1.0, 0]) - f * f[1]
    u = nz(u); r = np.cross(f, u)
    M = np.stack([r, u, -f], 1)
    return G.mat_to_quat(M)


def bake(cam, K, t0, t1):
    import bpy
    from mathutils import Quaternion
    cam.rotation_mode = "QUATERNION"
    for f in range(max(0, T.fr(t0) - 2), T.fr(t1) + 3):
        p, g, l, u = sample_keys(K, f / T.FPS)
        cam.location = tuple(p)
        cam.rotation_quaternion = Quaternion(tuple(look_quat(p, g, u)))
        cam.data.lens = l
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def check(K, t0, t1, up_ref=None):
    """camcheck in a frame where up_ref is 'z' (space: Earth's axis meaningless, use each key's up)."""
    import camcheck
    camcheck.FLOW = 0.35; camcheck.YAW_1S = 12.0
    P, Gt, R = [], [], []
    for f in range(T.fr(t0), T.fr(t1)):
        p, g, l, u = sample_keys(K, f / T.FPS)
        # express in the camera's own up frame so yaw/pitch mean pan/tilt
        P.append(p); Gt.append(g); R.append(u)
    P, Gt, R = map(np.array, (P, Gt, R))
    # rotate everything so the mean up is +z
    up = nz(R.mean(0)) if up_ref is None else nz(up_ref)
    z = np.array([0, 0, 1.0]); v = np.cross(up, z); s = np.linalg.norm(v); c = up @ z
    if s > 1e-9:
        K_ = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        Rm = np.eye(3) + K_ + K_ @ K_ * ((1 - c) / s ** 2)
        P, Gt = P @ Rm.T, Gt @ Rm.T
    n = camcheck.report(P, Gt, fps=T.FPS, quiet=True)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(Gt - P, axis=1)[1:], 1e-3)
    # roll rate (deg/s) from the up vector
    rr = np.degrees(np.arccos(np.clip((R[1:] * R[:-1]).sum(1), -1, 1))) * T.FPS
    bad = []
    for s_ in range(0, len(flow) // T.FPS):
        fl = flow[s_ * T.FPS:(s_ + 1) * T.FPS].mean(); ro = rr[s_ * T.FPS:(s_ + 1) * T.FPS].mean()
        if fl > 0.35 or ro > 10:
            bad.append((t0 + s_, round(float(fl), 2), round(float(ro), 1)))
    return n, bad


if __name__ == "__main__":
    n, bad = check(K_SPACE, T.SPACE[0], T.SPACE[1])
    print("space camcheck (pan/tilt in mean-up frame):", n)
    for b in bad:
        print("  t=%.0f flow %.2f roll %.1f" % b)


def coverage(t, K=None, n=48):
    """fraction of the frame covered by Earth + screen positions of key points at time t."""
    p, g, l, u = sample_keys(K or K_SPACE, t)
    f = nz(g - p); uu = np.asarray(u, float) - f * (np.asarray(u) @ f); uu = nz(uu); r = np.cross(f, uu)
    xs = (np.arange(n) + 0.5) / n * 2 - 1; ys = (np.arange(int(n * 16 / 9)) + 0.5) / int(n * 16 / 9) * 2 - 1
    X, Y = np.meshgrid(xs * 6.75 / l, ys * 12.0 / l)
    D = f[None, None, :] + X[..., None] * r + Y[..., None] * uu
    D /= np.linalg.norm(D, axis=-1, keepdims=True)
    oc = p - G.C
    b = (D @ oc); c = oc @ oc - G.RE ** 2
    hit = (b * b - c > 0) & (-b - np.sqrt(np.maximum(b * b - c, 0)) > 0)
    def scr(q):
        d = np.asarray(q) - p; z = d @ f
        return (round(0.5 + (d @ r) / z * l / 13.5, 2), round(0.5 - (d @ uu) / z * l / 24.0, 2)) if z > 0 else None
    return hit.mean(), scr


if __name__ == "__main__" and len(__import__("sys").argv) > 1:
    for t in [float(x) for x in __import__("sys").argv[1:]]:
        cov, scr = coverage(t)
        pts = {"S1": np.zeros(3), "J": J, "kam": G.world(*G.KAL["kamch"]), "sakh": G.world(*G.KAL["sakh"]),
               "diego": G.world(*G.DIEGO)}
        for i, si in enumerate(G.FIX[1:]):
            pts[f"S{i + 2}"] = G.SAT_POS[si]
        print(f"t={t:6.1f} earth {cov:.2f}", {k: scr(v) for k, v in pts.items()})
