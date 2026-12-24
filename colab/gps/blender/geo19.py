"""#19 GPS: space geometry (numpy only; shared by Blender scripts, camera, checks).
World units = km. The hero satellite S1 sits at the world origin (best float precision for its close-ups);
Earth's centre is C = (0, 0, -RS). Earth orientation is a rotation matrix R (ECEF -> world) about C.
Satellites are drawn x SAT_SCALE (illustration: real GPS satellites would be invisible at these distances)."""
import math
import numpy as np

RE = 6371.0                     # Earth radius
ALT = 20200.0                   # GPS altitude
RS = RE + ALT                   # orbit radius 26571
C = np.array([0.0, 0.0, -RS])
SAT_SCALE = 2000.0              # model built in metres -> km * SAT_SCALE
C_KMS = 299792.458
JKT = (-6.175, 106.827)         # Jakarta (Monas)
KAL = {"anc": (61.17, -149.99), "sel": (37.46, 126.44), "bethel": (60.79, -161.76),
       "kamch": (53.0, 158.6), "sakh": (46.57, 141.3), "nemo": (52.0, 163.0)}
DIEGO = (-7.32, 72.42)          # GPS ground antenna, Diego Garcia


def ecef(lat, lon, r=RE):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la)])


def enu(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    e = np.array([-math.sin(lo), math.cos(lo), 0.0])
    n = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    u = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    return e, n, u


def frame_rot(lat, lon, up_w, north_w):
    """rotation (ECEF->world) that maps the local up of (lat,lon) to up_w and its north to north_w (made tangent)."""
    e, n, u = enu(lat, lon)
    up_w = np.asarray(up_w, float); up_w /= np.linalg.norm(up_w)
    nw = np.asarray(north_w, float); nw = nw - up_w * (nw @ up_w); nw /= np.linalg.norm(nw)
    ew = np.cross(nw, up_w)
    A = np.stack([e, n, u], 1)          # ECEF basis
    B = np.stack([ew, nw, up_w], 1)     # world basis
    return B @ A.T


# Jakarta placed so that S1 (origin) is ~55 deg above its northern horizon
def _central_angle_for_elev(el_deg):
    best = None
    for g in np.linspace(0.0, 1.4, 14001):
        p = np.array([0, -RE * math.sin(g), RE * math.cos(g)]) + C
        d = -p; up = (p - C) / RE
        el = math.degrees(math.asin(d @ up / np.linalg.norm(d)))
        if best is None or abs(el - el_deg) < best[0]:
            best = (abs(el - el_deg), g)
    return best[1]


GJ = _central_angle_for_elev(55.0)
DJ = np.array([0.0, -math.sin(GJ), math.cos(GJ)])             # world direction of Jakarta from C
R0 = frame_rot(*JKT, DJ, (0.0, 1.0, 0.0))                     # Earth orientation for the GPS part


def world(lat, lon, alt=0.0, R=R0):
    return C + R @ ecef(lat, lon, RE + alt)


def rot_axis(axis, ang):
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def mat_to_quat(M):
    m = M
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s])
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    if i == 0:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        return np.array([(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s])
    if i == 1:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        return np.array([(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s])
    s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
    return np.array([(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s])


# ------------------------------------------------------------------ constellation: 6 planes x 5-6, inclination 55
INC = math.radians(55.0)
AXIS = R0 @ np.array([0, 0, 1.0])                            # Earth's spin axis in world


def plane_basis(raan):
    """orthonormal (p, q) spanning an orbit plane (world), Earth-centred; p = ascending node."""
    k = AXIS
    x0 = R0 @ np.array([1.0, 0, 0]); y0 = np.cross(k, x0)
    node = math.cos(raan) * x0 + math.sin(raan) * y0
    q0 = np.cross(k, node)
    q = math.cos(INC) * q0 + math.sin(INC) * k
    return node, q


def orbit_pt(raan, u):
    p, q = plane_basis(raan)
    return C + RS * (math.cos(u) * p + math.sin(u) * q)


def _solve_s1():
    """RAAN + argument of latitude so that plane 0 passes through the origin (S1)."""
    d = -C / RS                       # unit vector from C to S1
    best = None
    for raan in np.radians(np.arange(0, 360, 0.05)):
        p, q = plane_basis(raan)
        n = np.cross(p, q)
        e = abs(d @ n)
        if best is None or e < best[0]:
            best = (e, raan)
    raan = best[1]
    p, q = plane_basis(raan)
    u = math.atan2(d @ q, d @ p)
    return raan, u


RAAN0, U0 = _solve_s1()
PLANES = [RAAN0 + math.radians(60 * k) for k in range(6)]
PER_PLANE = [6, 5, 5, 5, 5, 5]                               # 31 satellites


def constellation():
    """list of (plane, u) for all 31; satellite 0 is S1 at the origin."""
    out = []
    for k, n in enumerate(PER_PLANE):
        off = U0 + math.radians(17.0 * k)
        for j in range(n):
            out.append((k, off + 2 * math.pi * j / n))
    return out


SATS = constellation()
SAT_POS = np.array([orbit_pt(PLANES[k], u) for k, u in SATS])


def elev_az(p, lat=JKT[0], lon=JKT[1]):
    g = world(lat, lon)
    e, n, u = (R0 @ v for v in enu(lat, lon))
    d = p - g; r = np.linalg.norm(d); d = d / r
    return math.degrees(math.asin(d @ u)), math.degrees(math.atan2(d @ e, d @ n)) % 360, r


def _pick_trio():
    """three more satellites in view of Jakarta, elevation 30-75, spread in azimuth around S1 (az ~0)."""
    vis = []
    for i, p in enumerate(SAT_POS):
        if i == 0:
            continue
        el, az, r = elev_az(p)
        if 28 <= el <= 78:
            vis.append((i, el, az))
    best = None
    import itertools
    for trio in itertools.combinations(vis, 3):
        azs = sorted([0.0] + [t[2] for t in trio])
        gaps = [b - a for a, b in zip(azs, azs[1:])] + [360 - azs[-1] + azs[0]]
        sc = max(gaps) - 0.5 * min(t[1] for t in trio)
        if best is None or sc < best[0]:
            best = (sc, [t[0] for t in trio])
    return best[1]


TRIO = _pick_trio()
FIX = [0] + TRIO                                              # S1..S4 indices in SATS


def range_circle(sat, dr=0.0):
    """circle on Earth's surface at range |sat - x| = d_true + dr: (centre dir n, angular radius th)."""
    s = sat - C; r = np.linalg.norm(s); n = s / r
    d = np.linalg.norm(sat - world(*JKT)) + dr
    cth = (RE * RE + r * r - d * d) / (2 * RE * r)
    return n, math.acos(max(-1, min(1, cth)))


def circle_pts(n, th, m=256, lift=12.0):
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, a); u /= np.linalg.norm(u); v = np.cross(n, u)
    ph = np.linspace(0, 2 * math.pi, m, endpoint=False)
    rr = RE + lift
    return C + rr * (math.cos(th) * n[None, :] + math.sin(th) * (np.cos(ph)[:, None] * u + np.sin(ph)[:, None] * v))


def circle_intersections(c1, c2):
    """intersection points (on the unit sphere around C) of two small circles."""
    (n1, t1), (n2, t2) = c1, c2
    a, b = math.cos(t1), math.cos(t2)
    d = n1 @ n2
    den = 1 - d * d
    x = (a - b * d) / den; y = (b - a * d) / den
    p0 = x * n1 + y * n2
    w = np.cross(n1, n2)
    h2 = (1 - p0 @ p0) / (w @ w)
    if h2 < 0:
        return []
    h = math.sqrt(h2)
    return [C + RE * (p0 + h * w), C + RE * (p0 - h * w)]


if __name__ == "__main__":
    print("central angle Jakarta-S1 %.2f deg" % math.degrees(GJ))
    print("S1 elev/az/range", ["%.1f" % v for v in elev_az(np.zeros(3))])
    for i in TRIO:
        print("sat", i, ["%.1f" % v for v in elev_az(SAT_POS[i])])
    cs = [range_circle(SAT_POS[i]) for i in FIX]
    for c in cs:
        print("circle th %.1f deg" % math.degrees(c[1]))
    pts = circle_intersections(cs[0], cs[1])
    j = world(*JKT)
    print("C1xC2 to Jakarta km:", [round(float(np.linalg.norm(p - j))) for p in pts])
    nvis = sum(1 for p in SAT_POS if elev_az(p)[0] > 0)
    print("sats above Jakarta horizon:", nvis, "of", len(SAT_POS))
