"""#17 James Webb: ONE continuous camera (rule 47). Keys (time s, position, look-at target, lens mm).
Between keys: trapezoid speed profile (ease in/out <= 1.5 s), target moves linearly, the distance to the target
changes geometrically (constant apparent zoom speed), direction slerps. Equal keys = hold.
Baked to one keyframe per frame so Colab renders exactly what camcheck measured."""
import math
import numpy as np
import tl17 as T

M = (0.0, -1.6, 4.7)                   # primary mirror centre
LOCK = (13.0, 15.0, 9.0)               # where the camera watches the wings latch (and the zoom to MoM-z14 starts)
Z14T = tuple(LOCK[i] + T.D_Z14[i] * 2000.0 for i in range(3))
K = [
    # hook: behind Webb, the telescope looking at the deep sky (hero galaxy above), slow push in
    (0.0, (9.0, -40.0, 15.0), (-3.0, 14.0, 12.0), 26),
    (9.4, (7.0, -29.0, 12.0), (-3.0, 14.0, 12.0), 26),
    (12.8, (6.9, -28.2, 11.8), (-3.0, 14.0, 12.0), 26),
    # the light travels from the galaxy to the mirror (16.2-21.2); push in over the mirror's shoulder
    (24.4, (6.0, -12.0, 12.0), (-2.2, 5.7, 7.5), 26),
    # "melar menjadi inframerah": swing slowly round the right side to the front, the red waves enter the mirror
    # the giant mirror (6,5 m), Hubble comes in beside it, the fairing hoop
    (36.6, (14.0, 17.0, 10.0), (-1.0, -1.0, 6.0), 26),
    (45.4, (13.2, 16.0, 9.6), (-1.0, -1.0, 6.0), 26),
    # 18 hexagonal gold segments, close
    (49.6, (6.0, 8.6, 7.2), (0.0, -1.4, 5.0), 28),
    (51.2, (5.9, 8.4, 7.1), (0.0, -1.4, 5.0), 28),
    # step back to watch the fold (53-55.6)
    (55.0, (11.0, 13.5, 9.0), (0.0, -1.6, 4.6), 28),
    # "masalah kedua": wide, the whole observatory
    (63.0, (24.0, 26.0, 16.0), (0.0, -1.0, 2.0), 26),
    # the 5-layer sunshield from the side
    (68.4, (26.0, 8.0, 4.2), (0.0, -1.0, 0.8), 26),
    # under it: the hot side facing the Sun
    (71.6, (22.0, 4.0, -5.0), (0.0, -1.0, 0.0), 26),
    # up again: the cold side
    (75.6, (22.0, 5.0, 6.5), (0.0, -1.0, 1.2), 26),
    # Dec 2021: back in the fairing on the rocket, Earth near
    (79.6, (34.0, 10.0, 14.0), (0.0, -1.6, 2.0), 24),
    (80.6, (34.0, 10.0, 14.0), (0.0, -1.6, 2.0), 24),
    # deployment, the Earth recedes behind
    (88.0, (24.0, 16.0, 12.0), (0.0, -1.4, 2.4), 26),
    (96.4, LOCK, M, 26),
    (98.2, LOCK, M, 26),
    # "Webb menemukan galaksi ...": tilt up into the sky, then zoom the lens into MoM-z14
    (101.0, LOCK, Z14T, 26),
    (105.8, LOCK, Z14T, 600),
    (106.6, LOCK, Z14T, 600),
    # back out to Webb: "cukup besar, cukup dingin, cukup sabar"
    (108.8, LOCK, Z14T, 26),
    (111.4, LOCK, M, 26),
    # ending: slow pull back
    (T.END, (30.0, 40.0, 20.0), (0.0, -1.0, 2.5), 26),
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
    camcheck.FLOW = 0.33; camcheck.YAW_1S = 12.0
    P, G, Lz = arrays()
    camcheck.report(P, G, fps=T.FPS)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(G - P, axis=1)[1:], 1.0)
    zr = np.abs(np.diff(np.log(Lz))) * T.FPS
    for s in range(0, len(flow) // T.FPS):
        f = flow[s * T.FPS:(s + 1) * T.FPS].mean(); z = zr[s * T.FPS:(s + 1) * T.FPS].mean()
        print(f"{s:4d}s flow {f:.2f} zoom {z:.2f} {'#' * int(f * 40)}")
