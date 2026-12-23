"""#20 Taipei 101: ONE continuous camera (rule 47). Keys (t, pos, target, lens). Interpolation as cam19
(trapezoid ease <= 1.5 s, geometric distance + frame height, slerped direction). From 83 to 116 s the camera rides
with the swaying tower (weight W), so the ball's swing reads relative to the building."""
import math
import numpy as np
import tl20 as T

UPZ = np.array([0.0, 0.0, 1.0])
D = np.array([-0.30, -0.954, 0.0]); D /= np.linalg.norm(D)      # tower -> camera (south-south-west)


def nz(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def view(tgt, d, elev_deg, lens, side=0.0):
    """camera at distance d from tgt along D (turned by side deg), elev_deg above the horizontal."""
    a = math.radians(side); c, s = math.cos(a), math.sin(a)
    h = np.array([D[0] * c - D[1] * s, D[0] * s + D[1] * c, 0.0])
    e = math.radians(elev_deg)
    dirv = h * math.cos(e) + UPZ * math.sin(e)
    tgt = np.asarray(tgt, float)
    return (tgt + dirv * d, tgt, lens)


WIDE = (0.0, 0.0, 250.0)
CUTZ = (0.0, -4.0, 383.0)       # damper void centre (south side open)
K = [
    (0.0, *view(WIDE, 820, -6.0, 30)),
    (9.0, *view(WIDE, 765, -6.0, 30)),
    # down to the ground section while the tower un-builds
    (14.6, *view((0.0, -22.0, -40.0), 215, 13.0, 30, -8)),
    (22.6, *view((0.0, -22.0, -42.0), 190, 12.0, 30, -8)),
    # mat foundation: a little closer to the pit
    (27.4, *view((0.0, -18.0, -24.0), 160, 14.0, 30, -8)),
    # mega columns rising out of the pit
    (35.2, *view((0.0, -12.0, 22.0), 205, 8.0, 30, -6)),
    # tower grows: rise and pull back to the whole tower
    (43.6, *view(WIDE, 820, -6.0, 30)),
    (48.4, *view(WIDE, 800, -6.0, 30)),
    # zoom to the top (people on floor 89 behind the opened facade), the void, the ball
    (58.0, *view((0.0, -4.0, 379.5), 62, 9.0, 30, 6)),
    (63.2, *view((0.0, -4.0, 380.0), 50, 8.0, 30, 6)),
    (70.8, *view((0.0, -2.0, 381.0), 30, 6.0, 30, 6)),
    (77.6, *view((0.0, -2.0, 382.5), 34, 6.0, 30, 6)),
    # pull back: the tower top is pushed right by the wind (world frame)
    (82.4, *view((0.0, 0.0, 372.0), 86, 3.0, 30, 6)),
    (84.0, *view((0.0, 0.0, 372.0), 84, 3.0, 30, 6)),
    # in again, riding with the tower: the ball swings the other way
    (89.6, *view((0.0, -2.0, 381.0), 27, 6.0, 30, 6)),
    (92.6, *view((0.0, -2.0, 381.0), 26, 6.0, 30, 6)),
    # down to the dampers (energy -> heat)
    (96.0, *view((0.0, -2.0, 377.6), 20, 9.0, 30, 6)),
    (98.8, *view((0.0, -2.0, 377.6), 19, 9.0, 30, 6)),
    # Soudelor: a bit wider, ball + gallery + storm outside
    (103.2, *view((0.0, -3.0, 382.0), 36, 5.0, 30, 6)),
    (112.6, *view((0.0, -3.0, 382.0), 33, 5.0, 30, 6)),
    # settle: back out to the whole tower in the city
    (124.0, *view(WIDE, 900, -6.0, 30)),
]
# building-frame weight (camera rides with the sway)
W_KEYS = [(0.0, 0.0), (83.6, 0.0), (86.4, 1.0), (112.6, 1.0), (116.2, 0.0), (999, 0.0)]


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


def sample(t, Kx=None):
    Kx = Kx or K
    if t <= Kx[0][0]:
        k = Kx[0]; return np.array(k[1], float), np.array(k[2], float), k[3]
    for a, b in zip(Kx, Kx[1:]):
        if a[0] <= t <= b[0]:
            T_ = b[0] - a[0]
            s = _profile((t - a[0]) / T_, T_)
            pa, ta, pb, tb = map(lambda v: np.array(v, float), (a[1], a[2], b[1], b[2]))
            oa, ob = pa - ta, pb - tb
            da, db = np.linalg.norm(oa), np.linalg.norm(ob)
            Fa, Fb = da * 24.0 / a[3], db * 24.0 / b[3]
            d = da ** (1 - s) * db ** s
            F = Fa ** (1 - s) * Fb ** s
            w = (F - Fa) / (Fb - Fa) if abs(Fb - Fa) > 1e-3 * Fa else s
            tgt = ta + (tb - ta) * w
            pos = tgt + _slerp(oa, ob, s) * d
            return pos, tgt, 24.0 * d / F
    k = Kx[-1]
    return np.array(k[1], float), np.array(k[2], float), k[3]


def weight(t):
    xs = [k[0] for k in W_KEYS]; ys = [k[1] for k in W_KEYS]
    w = float(np.interp(t, xs, ys))
    return w * w * (3 - 2 * w)


def ride(p, theta, w):
    """rotate a point about the tower base (y axis) by theta * w (the tower's lean)."""
    a = theta * w
    c, s = math.cos(a), math.sin(a)
    x, y, z = p
    return np.array([x * c + z * s, y, -x * s + z * c])


def path(theta_fn=None):
    """per-frame (pos, target, lens) with the building-frame ride applied."""
    out = []
    for f in range(T.NF):
        t = f / T.FPS
        p, g, l = sample(t)
        if theta_fn is not None:
            w = weight(t)
            if w > 0:
                th = theta_fn(f)
                p, g = ride(p, th, w), ride(g, th, w)
        out.append((p, g, l))
    return out


def look_quat(p, g, up=UPZ):
    from mathutils import Vector
    return (Vector(tuple(g)) - Vector(tuple(p))).to_track_quat("-Z", "Y")


def bake(cam, P, f0=0, f1=None):
    from mathutils import Quaternion
    f1 = T.NF - 1 if f1 is None else f1
    cam.rotation_mode = "QUATERNION"
    for f in range(max(0, f0 - 2), min(T.NF, f1 + 3)):
        p, g, l = P[f]
        cam.location = tuple(p)
        cam.rotation_quaternion = look_quat(p, g)
        cam.data.lens = l
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def check(P=None):
    import camcheck
    camcheck.FLOW = 0.35; camcheck.YAW_1S = 12.0
    P = P or path()
    pos = np.array([p for p, _, _ in P]); tgt = np.array([g for _, g, _ in P])
    lens = np.array([l for _, _, l in P])
    n = camcheck.report(pos, tgt, fps=T.FPS)
    # zoom speed (lens) as an extra flow term
    return n


if __name__ == "__main__":
    import sys
    P = path()
    print("camcheck:", check(P))
    for t in [float(x) for x in sys.argv[1:]]:
        p, g, l = P[T.fr(t)]
        print(t, np.round(p, 1), np.round(g, 1), round(l, 1), "dist", round(float(np.linalg.norm(p - g)), 1))
