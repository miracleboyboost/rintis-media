"""#18 Panama: ONE continuous camera (rule 47). Keys (time s, position, look-at target, lens mm).
Same interpolation as cam16 (trapezoid ease <= 1.5 s, geometric distance, slerped direction), baked per frame."""
import math
import numpy as np
import tl18 as T

K = [
    # hook: south-west of the locks, low; ship D (west lane, middle chamber) is lifted. Slow push in.
    (0.0, (-230, -380, 62), (-25, 0, 18), 34),
    (8.8, (-165, -262, 52), (-25, 0, 18), 36),
    # "dulu, kapal ... memutari ujung Amerika Selatan": rise, look out to sea (ships at anchor)
    (15.0, (150, -150, 420), (650, 1400, -60), 28),
    # "Atlantik dan Pasifik cuma dipisah daratan" -> turn east to the hills along the coast (works vanish at 24.2,
    # behind the camera)
    (23.6, (600, 720, 70), (1100, 680, 70), 30),
    # "berbukit, berhutan, dan penuh nyamuk": down to the swamp, mosquitoes right in front of the lens
    (26.2, (570, 608, 54), (720, 545, 2.0), 30),
    (30.0, (652, 590, 6.0), (720, 545, 2.0), 30),
    (30.6, (653, 589, 6.0), (720, 545, 2.0), 30),
    # 1881, the French dig: the cut in the hill, excavators ride down with the floor
    (36.0, (720, 470, 95), (960, 200, 40), 30),
    (41.0, (880, 310, 115), (975, 150, 20), 32),
    # landslide
    (43.6, (900, 260, 112), (952, 70, 30), 32),
    (45.4, (900, 256, 112), (952, 68, 30), 32),
    # sickness, cemetery, the flag comes down: the French camp
    (49.6, (885, 120, 125), (835, -180, 48), 45),
    (54.2, (875, -15, 105), (830, -185, 48), 45),
    # 1904 the Americans: camp, swamp drained, screens
    (59.6, (790, -190, 95), (670, -390, 8), 32),
    (62.4, (765, -235, 80), (668, -392, 8), 32),
    (65.6, (725, -285, 62), (650, -360, 20), 34),
    # "ganti akal": rise high, the valley: the dam rises, the lake fills
    (73.2, (150, -380, 260), (-700, -760, 0), 30),
    (75.8, (151, -381, 260), (-690, -760, 0), 30),
    # locks rise out of the ground, chambers fill, ships float up
    (82.6, (280, 0, 160), (30, 125, 5), 28),
    # "tangga air ... kolam 320 m ... pintu baja": ship H enters the sea chamber, gate closes
    (89.0, (155, 288, 44), (40, 372, 2), 30),
    # cutaway: valve, culvert, water
    (93.0, (95, 303, 6), (50, 320, -8), 26),
    (98.4, (92, 304, 5), (50, 321, -8), 26),
    # "pelan-pelan kapal terangkat"
    # "tiga tingkat, sampai di danau"
    (105.6, (225, 268, 125), (25, 125, 12), 28),
    # 60 cm gap: look along the slot between the hull and the wall; the mules
    (112.0, (42.2, 230, 48), (42.2, 40, 17.4), 70),
    (113.8, (42.2, 228, 48), (42.2, 38, 17.4), 70),
    # Pacific side the other way: ship D goes down; pull back
    (116.6, (60, 330, 90), (-25, -20, 12), 32),
    # 1914 opened: wide
    (121.4, (150, 760, 280), (0, -150, 0), 28),
    (125.8, (152, 765, 281), (0, -150, 0), 28),
    # 1999: the flags on the control house
    (131.6, (20, 95, 85), (0, -130, 52), 55),
    (134.0, (20, 94, 85), (0, -130, 52), 55),
    # 2016: new locks dug + built east of the old ones
    (140.4, (100, 700, 200), (300, 150, 10), 32),
    # "200 juta liter terbuang ke laut": the outflow boils at the sea end
    (144.6, (120, 1050, 150), (20, 560, 0), 40),
    (148.8, (121, 1052, 150), (20, 561, 0), 40),
    # 2023 drought: the lake falls, mud shows, ships wait
    (154.0, (-100, 700, 300), (-300, -1200, 22), 30),
    (158.6, (-101, 698, 300), (-300, -1198, 22), 30),
    # rain water; "manusia cuma membuka pintunya": the lake gate opens
    (166.4, (110, -260, 70), (25, -480, 22), 34),
    (169.0, (111, -262, 71), (25, -480, 22), 34),
    # ending: slow pull back
    (T.END, (150, -40, 140), (20, -480, 20), 32),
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


def sample(t):
    if t <= K[0][0]:
        k = K[0]; return np.array(k[1], float), np.array(k[2], float), k[3]
    for a, b in zip(K, K[1:]):
        if a[0] <= t <= b[0]:
            T_ = b[0] - a[0]
            s = _profile((t - a[0]) / T_, T_)
            pa, ta, pb, tb = map(lambda v: np.array(v, float), (a[1], a[2], b[1], b[2]))
            oa, ob = pa - ta, pb - tb
            da, db = np.linalg.norm(oa), np.linalg.norm(ob)
            if np.linalg.norm(pb - pa) < 0.5 * min(da, db):
                pos = pa + (pb - pa) * s
                ga, gb = ta - pa, tb - pb
                tgt = pos + _slerp(ga, gb, s) * (np.linalg.norm(ga) ** (1 - s) * np.linalg.norm(gb) ** s)
            else:
                d = da ** (1 - s) * db ** s
                w = (d - da) / (db - da) if abs(db - da) > 1e-3 * da else s
                tgt = ta + (tb - ta) * w
                pos = tgt + _slerp(oa, ob, s) * d
            lens = math.exp(math.log(a[3]) * (1 - s) + math.log(b[3]) * s)
            return pos, tgt, lens
    k = K[-1]
    return np.array(k[1], float), np.array(k[2], float), k[3]


def arrays(nf=None):
    nf = nf or T.NF
    P, G, Lz = [], [], []
    for f in range(nf):
        p, g, l = sample(f / T.FPS)
        P.append(p); G.append(g); Lz.append(l)
    return np.array(P), np.array(G), np.array(Lz)


def bake(cam, f0=0, f1=None):
    import bpy, mathutils
    f1 = T.NF - 1 if f1 is None else f1
    cam.rotation_mode = "QUATERNION"
    for f in range(max(0, f0 - 2), min(T.NF - 1, f1 + 2) + 1):
        p, g, l = sample(f / T.FPS)
        cam.location = p
        d = mathutils.Vector(g) - mathutils.Vector(p)
        cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
        cam.data.lens = l
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def project(p, g, lens, pts):
    """pixel coords (0..1, 0..1, depth) of world points for the camera at p looking at g (portrait 1080x1920)."""
    f = g - p; f = f / np.linalg.norm(f)
    up = np.array([0, 0, 1.0])
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    q = np.asarray(pts, float) - p
    z = q @ f
    x = (q @ r) / np.maximum(z, 1e-6) * lens / 36.0          # sensor width 36 mm across 1080 px
    y = (q @ u) / np.maximum(z, 1e-6) * lens / 36.0
    return np.stack([0.5 + x, 0.5 - y * 1080 / 1920, z], 1)


if __name__ == "__main__":
    import camcheck
    camcheck.FLOW = 0.35; camcheck.YAW_1S = 12.0
    P, G, Lz = arrays()
    camcheck.report(P, G, fps=T.FPS)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(G - P, axis=1)[1:], 1.0)
    for s in range(0, len(flow) // T.FPS):
        f = flow[s * T.FPS:(s + 1) * T.FPS].mean()
        p, g, l = sample(s + 0.5)
        hd = math.degrees(math.atan2(g[1] - p[1], g[0] - p[0]))
        print(f"{s:4d}s flow {f:.2f} hd {hd:6.1f} {'#' * int(f * 40)}")
