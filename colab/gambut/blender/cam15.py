"""#15 Gambut: ONE continuous camera (rule 47). Keys (time s, position, look-at target, lens mm).
Between keys: trapezoid speed profile (ease in/out <= 1.5 s, steady middle), target moves linearly, the camera's
distance to the target changes geometrically (constant apparent zoom speed), direction slerps. Equal keys = hold.
Baked to one keyframe per frame so Colab renders exactly what camcheck measured."""
import math
import numpy as np
import tl15 as T

K = [
    # hook: low over the burning degraded peat, the fire front coming towards us; one long slow rise to the wide view
    (0.0, (-46, 196, 9), (-40, 236, 2), 28),
    (1.0, (-46.5, 195, 9.5), (-40, 234, 2), 28),
    (15.6, (-90, -150, 260), (-50, 190, 0), 28),
    # down to the canal-side site (the slice sinks on the way) and into the trench: the peat wall
    (29.8, (-14, -23, -5.5), (-14, 0, -6), 26),
    (32.6, (-14.5, -23, -5.4), (-14.5, 0, -5.9), 26),
    # canal + water table drop
    (35.6, (-19, -23, -3.0), (-24, 0, -2.4), 32),
    (40.6, (-19.3, -23, -2.9), (-24, 0, -2.3), 32),
    # dry upper peat
    (44.0, (-16, -20, -1.6), (-15.5, 0, -1.2), 40),
    # fire arrives at the top edge (look up a little)
    (48.6, (-15, -22, -1.0), (-14.5, 4, 2.4), 30),
    # embers spreading inside the wall
    (54.4, (-15.5, -20, -1.6), (-15, 0, -1.6), 40),
    # rise to the trench rim, wide lens: helicopter dropping water
    (58.2, (-14, -24, 5.5), (-15, 14, 22), 18),
    (60.2, (-14.1, -24, 5.5), (-15, 14, 22), 18),
    # back down: embers still alive below
    (63.4, (-15.5, -20, -1.6), (-15, 0, -1.6), 40),
    # smoke appears elsewhere
    (66.8, (-6, -22, 2.0), (1, 9, 3), 30),
    (67.8, (-6.2, -22.3, 2.1), (1, 9, 3), 30),
    # big pull up: 2026 picture (smoke everywhere)
    (79.6, (150, -380, 300), (-40, 200, 0), 28),
    (80.6, (149, -378, 299), (-40, 200, 0), 28),
    # back down towards the canal (south-west of the site): canal block rising
    (88.2, (-58, -112, 40), (-24, -34, 0), 28),
    (90.6, (-52, -100, 32), (-22, -32, 0), 28),
    # sumur bor + rewetted wall
    (96.2, (-18, -40, 9), (-10, 0, -2), 28),
    # rise out before the slice returns, look north to the dry burnt land still smoking
    (100.4, (-14, -48, 24), (-26, 60, 0), 28),
    (104.4, (-20, -70, 60), (-38, 210, 0), 28),
    # ending: slow pull back, whole landscape
    (T.END, (-20, -250, 210), (-40, 150, 0), 28),
]


def _profile(u, T_):
    """trapezoid speed: ramps of r (fraction) at both ends; returns travelled fraction 0..1."""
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
            if np.linalg.norm(pb - pa) < 0.5 * min(da, db):      # mostly a pan: line move + even angular turn
                pos = pa + (pb - pa) * s
                ga, gb = ta - pa, tb - pb
                tgt = pos + _slerp(ga, gb, s) * (np.linalg.norm(ga) ** (1 - s) * np.linalg.norm(gb) ** s)
            else:
                d = da ** (1 - s) * db ** s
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
    """keyframe location / rotation / lens on every frame."""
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
    camcheck.FLOW = 0.33; camcheck.YAW_1S = 12.0
    P, G, Lz = arrays()
    camcheck.report(P, G, fps=T.FPS)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(G - P, axis=1)[1:], 1.0)
    for s in range(0, len(flow) // T.FPS):
        f = flow[s * T.FPS:(s + 1) * T.FPS].mean()
        print(f"{s:4d}s flow {f:.2f} {'#' * int(f * 40)}")
