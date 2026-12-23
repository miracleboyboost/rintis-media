"""#21 Piramida: ONE continuous camera (rule 47). Keys (t, pos, target, lens); interpolation as cam20
(trapezoid ease <= 1.5 s, geometric distance + frame height, slerped direction)."""
import math
import numpy as np
import tl21 as T

UPZ = np.array([0.0, 0.0, 1.0])


def view(tgt, d, elev_deg, lens, az_deg):
    """camera at distance d from tgt, horizontal azimuth az (deg, 0 = east, -90 = south), elev above horizontal."""
    a, e = math.radians(az_deg), math.radians(elev_deg)
    dirv = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    tgt = np.asarray(tgt, float)
    return (tgt + dirv * d, tgt, lens)


def hook(t_dist, z_cam, lens, side_m):
    """behind Khufu (hook): looking at the pyramid over his shoulder (side_m: metres to his right)."""
    kx, ky = T.KH_HOOK
    h = np.array([kx, ky, 0.0]); h /= np.linalg.norm(h)
    perp = np.array([h[1], -h[0], 0.0])
    tgt = np.array([0.0, 0.0, 48.0]) + perp * 16.0
    pos = np.array([kx, ky, 0.0]) + h * t_dist + perp * side_m
    pos[2] = z_cam
    return (pos, tgt, lens)


G = (T.GNOMON[0], T.GNOMON[1], 1.0)
G2 = (T.GNOMON[0], T.GNOMON[1] + 1.2, 0.9)
K = [
    (0.0, *hook(6.5, 2.4, 17, 1.3)),
    (9.5, *hook(5.0, 2.6, 17, 1.1)),
    (15.6, *hook(4.0, 2.9, 17, 0.5)),
    # rise to the whole base square while the pyramid rewinds and the sand is stripped
    (24.2, *view((0.0, -12.0, 0.0), 760, 31.0, 24, -56)),
    (27.4, *view((10.0, -20.0, 0.0), 700, 32.0, 25, -57)),
    # down to the gnomon, Khufu and the surveyors
    (35.4, *view(G2, 70, 24.0, 80, -62)),
    (38.6, *view(G2, 64, 24.0, 88, -62)),
    # the quarry next door
    (45.6, *view((T.QUARRY[0] + 25, T.QUARRY[1] + 12, -4.0), 96, 22.0, 42, -58)),
    (46.8, *view((T.QUARRY[0] + 27, T.QUARRY[1] + 12, -4.0), 92, 22.0, 42, -58)),
    # boats into the harbour (east)
    (54.6, *view((T.HARBOUR[0] - 10, T.HARBOUR[1] + 5, -19.0), 172, 17.0, 38, -48)),
    (55.4, *view((T.HARBOUR[0] - 12, T.HARBOUR[1] + 5, -19.0), 168, 17.0, 38, -46)),
    # one 2.5 t block on the quay with a man beside it (camera east of it, looking west)
    (63.0, *view((T.BLOCK_DEMO[0], T.BLOCK_DEMO[1], T.QUAY_Z + 1.0), 46, 9.0, 74, -14)),
    (64.8, *view((T.BLOCK_DEMO[0], T.BLOCK_DEMO[1], T.QUAY_Z + 1.0), 43, 9.0, 74, -14)),
    # first courses rising at the south-east corner, seen from above the quay
    (70.6, *view((110.0, -112.0, 8.0), 128, 12.0, 34, -18)),
    (72.0, *view((112.0, -114.0, 8.0), 124, 12.0, 34, -22)),
    # the two sledges side by side (dry vs wet sand), seen from the south
    (77.4, *view((154.0, -133.0, 0.8), 32, 13.0, 36, -44)),
    (84.6, *view((150.0, -133.0, 0.8), 30, 13.0, 36, -46)),
    # pull back: the pyramid grows to the top with the spiral ramp
    (95.6, *view((0.0, 0.0, 62.0), 830, 7.0, 24, -56)),
    (96.6, *view((0.0, 0.0, 62.0), 822, 7.0, 24, -56)),
    # in to the steep approach ramp: posts, rope, stairs
    (105.0, *view((99.5, -146.0, 4.5), 62, 14.0, 44, -66)),
    (108.4, *view((99.5, -143.0, 5.5), 58, 14.0, 44, -66)),
    # the workers' town
    (114.6, *view((T.VILLAGE[0], T.VILLAGE[1], 1.5), 88, 20.0, 40, -62)),
    (116.6, *view((T.VILLAGE[0] + 2, T.VILLAGE[1], 1.5), 78, 20.0, 40, -60)),
    # back out for the casing from the apex down
    (123.4, *view((0.0, 0.0, 62.0), 840, 7.0, 24, -56)),
    (126.6, *view((0.0, 0.0, 62.0), 830, 7.0, 24, -56)),
    # down to the crowd and Khufu at the foot, looking up at the finished pyramid
    (135.0, *view((T.KH_END[0], T.KH_END[1], 1.6), 56, 8.0, 52, -40)),
    (138.4, *view((T.KH_END[0], T.KH_END[1], 1.6), 51, 8.0, 64, -40)),
    # settle: slow pull back to the whole pyramid
    (149.6, *view((0.0, 0.0, 60.0), 900, 6.0, 24, -55)),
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
    out = []
    for f in range(T.NF):
        out.append(sample(f / T.FPS))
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
    return camcheck.report(pos, tgt, fps=T.FPS)


if __name__ == "__main__":
    import sys
    P = path()
    print("camcheck:", check(P))
    pos = np.array([p for p, _, _ in P]); tgt = np.array([g for _, g, _ in P])
    fl = np.linalg.norm(np.diff(pos, axis=0), axis=1) * T.FPS / np.maximum(np.linalg.norm(tgt - pos, axis=1)[1:], 1.0)
    print("flow per s:", " ".join(f"{i}:{fl[i*24:(i+1)*24].mean():.2f}" for i in range(len(fl) // 24) if fl[i*24:(i+1)*24].mean() > 0.22))
    for t in [float(x) for x in sys.argv[1:]]:
        p, g, l = P[T.fr(t)]
        print(t, np.round(p, 1), np.round(g, 1), round(l, 1), "dist", round(float(np.linalg.norm(p - g)), 1))
