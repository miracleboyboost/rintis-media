"""#14 Lapindo: ONE continuous camera (rule 47). Keys (time s, position, look-at target, lens mm).
Between keys: trapezoid speed profile (ease in/out <= 1.5 s, steady middle), target moves linearly, the camera's
distance to the target changes geometrically (constant apparent zoom speed), direction slerps. Equal keys = hold.
Baked to one keyframe per frame so Colab renders exactly what camcheck measured."""
import math
import numpy as np
import tl14 as T

K = [
    # hook (today): close to the steaming vent, slow reveal of the whole mud lake
    (0.0, (215, -55, 70), (0, 5, 14), 28),
    (1.0, (212, -54, 69), (0, 5, 14), 28),
    (9.8, (1100, -400, 520), (-150, 0, 0), 28),
    (10.4, (1094, -398, 517), (-150, 0, 0), 28),
    # 2006: back down to the young vent, villagers watching, rig behind
    (17.4, (240, -60, 40), (-40, 20, 6), 30),
    (18.6, (234, -58, 39), (-40, 20, 6), 30),
    # spreading: pull up
    (25.5, (760, -260, 320), (-40, 0, 0), 30),
    # the west village (with the mosque) going under
    (31.0, (180, -330, 110), (-440, -590, 0), 30),
    (31.4, (178, -328, 109), (-440, -590, 0), 30),
    # gas pipe fire on the ring dyke, seen from the east lip of the vent
    (34.6, (60, -10, 31), (-320, -160, 10), 30),
    (35.2, (59, -9, 30.7), (-320, -160, 10), 30),
    # pan to the crane lowering the concrete balls (looking west over the vent)
    (39.2, (56, -8, 30), (-2, 0, 34), 34),
    (43.6, (54, -8, 28), (-2, 0, 16), 34),
    # straight back to the trench rim while the slice sinks
    (51.0, (400, 0, 52), (-2, 0, 16), 26),
    (55.0, (640, 0, 70), (0, 0, -300), 20),
    (55.8, (634, 0, 64), (0, 0, -306), 20),
    # down into the trench: layers, crack, water rising
    (60.6, (520, 0, -330), (0, 0, -390), 22),
    (67.5, (480, 0, -350), (0, 0, -395), 22),
    # up to the rim: mountains on the horizon + magma glow at depth
    (71.0, (720, -60, 60), (-500, -160, -330), 18),
    (73.6, (715, -60, 58), (-500, -160, -330), 18),
    # "gunung lumpur": over the vent while the slice comes back
    (79.5, (260, -40, 160), (0, 0, 10), 26),
    (81.2, (255, -40, 157), (0, 0, 10), 26),
    # dyke raised: wide
    (89.5, (2000, -1100, 1150), (-200, -100, 0), 26),
    # dredger + pipe to Kali Porong
    (95.0, (900, -1800, 420), (200, -1150, 5), 28),
    (96.0, (895, -1795, 418), (200, -1150, 5), 28),
    # ending: same composition as the end of the hook, slow pull back
    (105.0, (1100, -400, 520), (-150, 0, 0), 28),
    (T.END, (1112, -404, 526), (-150, 0, 0), 28),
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
    P, G, Lz = arrays()
    camcheck.report(P, G, fps=T.FPS)
    flow = np.linalg.norm(np.diff(P, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(G - P, axis=1)[1:], 1.0)
    for s in range(0, len(flow) // T.FPS):
        f = flow[s * T.FPS:(s + 1) * T.FPS].mean()
        print(f"{s:4d}s flow {f:.2f} {'#' * int(f * 40)}")
