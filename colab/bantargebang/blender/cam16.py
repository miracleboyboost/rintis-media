"""#16 Bantargebang: ONE continuous camera (rule 47). Keys (time s, position, look-at target, lens mm).
Between keys: trapezoid speed profile (ease in/out <= 1.5 s), target moves linearly, the distance to the target
changes geometrically (constant apparent zoom speed), direction slerps. Equal keys = hold.
Baked to one keyframe per frame so Colab renders exactly what camcheck measured."""
import math
import numpy as np
import tl16 as T

HX, HY = T.HOUSE
K = [
    # hook: over the kampung roofs towards the mound, slow push in to the waste on its slope
    (0.0, (300, -640, 34), (10, -60, 30), 40),
    (8.4, (180, -420, 30), (10, -110, 32), 70),
    (10.8, (176, -409, 30), (10, -110, 32), 72),
    # "coba kita ikuti satu kantong sampah dari sebuah rumah": turn and come down to the house
    (15.8, (80, -508, 16), (55, -445, 2.5), 34),
    (20.4, (52, -472, 5.0), (55.5, -443, 1.8), 30),
    # the truck leaves; rise and pull back along the road: the queue of trucks to the gate and the mound
    (26.0, (0, -560, 60), (60, -360, 5), 30),
    (30.6, (-50, -330, 125), (10, -90, 35), 30),
    # to the top deck: the load is tipped, pushed, covered
    (38.4, (-22, -58, 66), (-9, -10, 49.5), 58),
    (41.8, (-20, -54, 65), (-9, -10, 49.4), 60),
    # "begitu terus, setiap hari, sejak 1989": pull back high (rewind 45-47, growth 49.6-57)
    (51.0, (-140, -470, 190), (30, 80, 5), 24),
    (57.0, (-150, -520, 220), (30, 80, 5), 25),
    # "yang terus bertambah adalah kiriman kita": the road, gate and ramp full of trucks
    (62.2, (-120, -560, 120), (80, -270, 10), 32),
    # methane: west face, vents, steep slope
    (67.5, (-300, -230, 60), (-115, -15, 34), 35),
    (71.8, (-262, -186, 52), (-125, -8, 28), 40),
    # landslide
    (76.8, (-300, -200, 60), (-140, -5, 22), 34),
    # "puluhan juta ton": the whole mound
    (82.4, (-200, -760, 170), (10, -60, 10), 28),
    # back to the house: bins appear, ibu sorts
    (92.0, (53, -468, 11), (46.5, -440, 1.6), 34),
    (92.6, (53.2, -469, 11.2), (46.5, -440, 1.6), 34),
    # RDF plant next to the kampung
    (98.6, (-40, -520, 32), (-75, -362, 6), 34),
    (100.0, (-42, -516, 31), (-80, -366, 6), 34),
    # back towards the house (one house) ...
    (104.0, (-20, -570, 40), (20, -440, 3), 32),
    # ... and up: the small house in front of the big mound
    (107.0, (10, -640, 60), (20, -200, 20), 28),
    # ending: slow pull back
    (T.END, (-10, -880, 170), (20, -150, 15), 28),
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
            tgt = ta + (tb - ta) * s
            oa, ob = pa - ta, pb - tb
            da, db = np.linalg.norm(oa), np.linalg.norm(ob)
            if np.linalg.norm(pb - pa) < 0.5 * min(da, db):
                pos = pa + (pb - pa) * s
                ga, gb = ta - pa, tb - pb
                tgt = pos + _slerp(ga, gb, s) * (np.linalg.norm(ga) ** (1 - s) * np.linalg.norm(gb) ** s)
            else:
                d = da ** (1 - s) * db ** s
                # the look-at point travels at a speed proportional to the current distance (constant flow)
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


if __name__ == "__main__":
    import camcheck
    camcheck.FLOW = 0.35; camcheck.YAW_1S = 12.0
    P, G, Lz = arrays()
    camcheck.report(P, G, fps=T.FPS)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(G - P, axis=1)[1:], 1.0)
    zr = np.abs(np.diff(np.log(Lz))) * T.FPS
    for s in range(0, len(flow) // T.FPS):
        f = flow[s * T.FPS:(s + 1) * T.FPS].mean(); z = zr[s * T.FPS:(s + 1) * T.FPS].mean()
        print(f"{s:4d}s flow {f:.2f} zoom {z:.2f} {'#' * int(f * 40)}")
