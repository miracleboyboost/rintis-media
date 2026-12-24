"""#22 Autograph Tower: ONE continuous camera (rule 47). Keys (t, pos, target, lens). Interpolation as cam20
(trapezoid ease <= 1.5 s, geometric distance + frame height, slerped direction). Camera from the south-west, the
section plane faces south. `python3 cam22.py` runs camcheck + the underground check."""
import math
import numpy as np
import tl22 as T

UPZ = np.array([0.0, 0.0, 1.0])
D = np.array([-0.6, -0.8, 0.0]); D /= np.linalg.norm(D)      # tower -> camera (south-west)
CUT_Y = -31.0
CUT_BOX = (-150.0, 150.0, -420.0, CUT_Y, -120.0)


def view(tgt, d, elev_deg, lens, side=0.0):
    """camera at distance d from tgt along D turned by side deg (+ = towards the south), elev_deg above horizontal."""
    a = math.radians(side); c, s = math.cos(a), math.sin(a)
    h = np.array([D[0] * c - D[1] * s, D[0] * s + D[1] * c, 0.0])
    e = math.radians(elev_deg)
    dirv = h * math.cos(e) + UPZ * math.sin(e)
    tgt = np.asarray(tgt, float)
    return (tgt + dirv * d, tgt, lens)


WIDE = (4.0, 0.0, 192.0)
HOLE = (0.0, CUT_Y, 0.0)
CORE_T = (9.0, 0.0, 0.0)
SC = 25.0                         # side angle for the section views (more frontal to the plane)
K = [
    # hook: the finished tower in Jakarta, slow push
    (0.0, *view(WIDE, 640, -3.0, 30)),
    (8.4, *view(WIDE, 600, -3.0, 30)),
    (16.4, *view((2.0, 0.0, 178.0), 560, -2.0, 30, 6)),
    # down to the ground: the section opens, the tower sinks + tilts into the mud
    (22.6, *view((0.0, -18.0, 52.0), 330, 6.0, 30, SC * 0.6)),
    # the hero pile: rig on top, bore down (follow the auger), slurry, cage close up, pour
    (31.0, *view((0.0, CUT_Y, -8.0), 80, 5.0, 30, SC)),
    (35.2, *view((0.0, CUT_Y, -46.0), 118, 4.0, 30, SC)),
    (38.0, *view((0.0, CUT_Y, -22.0), 74, 5.0, 30, SC)),
    (39.4, *view((0.0, CUT_Y, -26.0), 76, 5.0, 30, SC)),
    (42.6, *view((0.0, CUT_Y, -48.0), 116, 4.0, 30, SC)),
    # 85 m: the whole pile, then the site from higher up (pile collars appear) + the section
    (46.0, *view((0.0, CUT_Y, -44.0), 205, 8.0, 30, SC)),
    (51.4, *view((0.0, -16.0, -30.0), 250, 18.0, 30, SC * 0.8)),
    # friction arrows
    (55.4, *view((0.0, CUT_Y, -55.0), 150, 5.0, 30, SC)),
    (57.8, *view((0.0, CUT_Y, -52.0), 158, 6.0, 30, SC)),
    # pit dug out (diaphragm walls), raft
    (62.6, *view((0.0, -6.0, -20.0), 178, 24.0, 30, SC * 0.7)),
    (69.6, *view((0.0, -6.0, -24.0), 160, 26.0, 30, SC * 0.7)),
    # basement floors + core to the ground
    (76.6, *view((4.0, -6.0, -8.0), 190, 18.0, 30, SC * 0.5)),
    # core + climbing rig close up
    (80.4, *view((9.0, 0.0, 16.0), 118, 12.0, 30, 4)),
    (85.0, *view((9.0, 0.0, 34.0), 112, 12.0, 30, 4)),
    # time-lapse to the top: rise + pull back to the whole tower
    (94.8, *view(WIDE, 640, -2.0, 30)),
    # wind + quake (no belt)
    (96.6, *view(WIDE, 625, -2.0, 30)),
    (103.0, *view(WIDE, 600, -2.0, 30)),
    # in to floors 32-38: the facade opens, the belt truss appears
    (109.0, *view((0.0, -4.0, 158.0), 180, 4.0, 30, 6)),
    (114.6, *view((0.0, -4.0, 158.0), 158, 4.0, 30, 6)),
    # out again: the same push, much smaller sway
    (120.2, *view(WIDE, 600, -2.0, 30)),
    (124.8, *view(WIDE, 610, -2.0, 30)),
    # the finished tower in the city (tallest in Indonesia)
    (134.6, *view((4.0, 0.0, 200.0), 760, -1.0, 30, -4)),
    # ending: down to the plaza, the section opens: people on top, piles 85 m below
    (142.4, *view((0.0, CUT_Y, -30.0), 175, 7.0, 30, SC)),
    (150.0, *view((0.0, CUT_Y, -32.0), 168, 7.0, 30, SC)),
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


def path():
    return [sample(f / T.FPS) for f in range(T.NF)]


def look_quat(p, g):
    from mathutils import Vector
    return (Vector(tuple(g)) - Vector(tuple(p))).to_track_quat("-Z", "Y")


def bake(cam, P, f0=0, f1=None):
    f1 = T.NF - 1 if f1 is None else f1
    cam.rotation_mode = "QUATERNION"
    for f in range(max(0, f0 - 2), min(T.NF, f1 + 3)):
        p, g, l = P[f]
        cam.location = tuple(p)
        cam.rotation_quaternion = look_quat(p, g)
        cam.data.lens = l
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def underground(P):
    """frames where the camera is below ground but outside the open cut box (would see the inside of the soil)."""
    bad = []
    x0, x1, y0, y1, zb = CUT_BOX
    spans = [T.T_CUT, T.T_CUT2]
    for f, (p, g, l) in enumerate(P):
        if p[2] < 1.5:
            t = f / T.FPS
            open_ = any(a <= t <= b for a, b in spans)
            inside = x0 + 5 < p[0] < x1 - 5 and y0 + 5 < p[1] < y1 - 3 and p[2] > zb + 5
            if not (open_ and inside):
                bad.append(round(t, 2))
    return bad


def check(P=None):
    import camcheck
    camcheck.FLOW = 0.35; camcheck.YAW_1S = 12.0
    P = P or path()
    pos = np.array([p for p, _, _ in P]); tgt = np.array([g for _, g, _ in P])
    return camcheck.report(pos, tgt, fps=T.FPS)


if __name__ == "__main__":
    import sys
    P = path()
    print("camcheck:", check(P))
    ug = underground(P)
    print("underground outside the cut:", len(ug), ug[:10])
    for t in [float(x) for x in sys.argv[1:]]:
        p, g, l = P[T.fr(t)]
        print(t, np.round(p, 1), np.round(g, 1), round(l, 1), "dist", round(float(np.linalg.norm(p - g)), 1))
