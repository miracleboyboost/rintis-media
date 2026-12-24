"""#11 Woyla: real-scale geography in double precision.
World metres: x east, y north, equirectangular around LON0/LAT0 (1:1 for Palembang -> Bangkok 1.900 km, Jakarta -> Bangkok 2.300 km).
Float32 in Blender would shake a camera 2.000 km from the origin, so the scene origin follows the camera: every frame,
each anchored object is keyed at (its geo position - current origin), computed here in double precision."""
import math
import numpy as np
import bpy, mathutils

LON0, LAT0 = 104.0, 4.0
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110574.0


def geo(lon, lat, z=0.0):
    return np.array(((lon - LON0) * KX, (lat - LAT0) * KY, z), float)


def lonlat(x, y):
    return x / KX + LON0, y / KY + LAT0


# real places
PLM = geo(104.700, -2.898)          # Palembang, Talang Betutu (now SMB II)
PEN = geo(100.277, 5.297)           # Penang, Bayan Lepas
MDN = geo(98.672, 3.560)            # Medan, Polonia (destination of GA 206)
DMK = geo(100.6067, 13.9126)        # Bangkok, Don Mueang (airport reference point)
KMY = geo(106.8460, -6.1530)        # Jakarta, Kemayoran (closed 1985)
ORIGINS = {"plm": PLM, "dmk": DMK, "kmy": KMY}

_anchors = []        # (object, fn(frame) -> geo xyz or (xyz, rot_z))


def anchor(ob, fn):
    """fn: frame -> np.array geo position, or a constant np.array"""
    _anchors.append((ob, fn if callable(fn) else (lambda f, p=np.array(fn, float): p)))
    return ob


def set_frame(origin_x, origin_y, x, y, th):
    """local metres (x right, y forward) of a set with origin + heading th (rad, from +X) -> geo"""
    c, s = math.cos(th), math.sin(th)
    return np.array((origin_x + x * c - y * s, origin_y + x * s + y * c), float)


class Frame:
    """a local set frame: geo origin + rotation about z."""
    def __init__(self, org, th):
        self.o = np.array(org, float); self.th = th

    def __call__(self, x, y, z=0.0):
        c, s = math.cos(self.th), math.sin(self.th)
        return np.array((self.o[0] + x * c - y * s, self.o[1] + x * s + y * c, self.o[2] + z), float)


# ---------------------------------------------------------------- interpolation (monotone cubic, like auto-clamped)
def pchip(t, y, tq):
    t = np.asarray(t, float); y = np.asarray(y, float)
    if len(t) == 1:
        return np.full_like(np.asarray(tq, float), y[0])
    h = np.diff(t); d = np.diff(y) / h
    m = np.zeros_like(y)
    for k in range(1, len(y) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    # ends: zero slope (ease in / ease out)
    tq = np.clip(np.asarray(tq, float), t[0], t[-1])
    i = np.clip(np.searchsorted(t, tq, side="right") - 1, 0, len(t) - 2)
    s = (tq - t[i]) / h[i]
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s; h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
    return h00 * y[i] + h10 * h[i] * m[i] + h01 * y[i + 1] + h11 * h[i] * m[i + 1]


def path(keys, frames, logz=True):
    """keys: [(frame, xyz)] -> array (len(frames), 3). z interpolated in log space so climbs from a few metres to
    hundreds of km stay smooth (the camera leaves the ground gently and accelerates, like a real drone/aircraft)."""
    f = [k[0] for k in keys]; P = np.array([k[1] for k in keys], float)
    out = np.zeros((len(frames), 3))
    out[:, 0] = pchip(f, P[:, 0], frames); out[:, 1] = pchip(f, P[:, 1], frames)
    if logz:
        out[:, 2] = np.exp(pchip(f, np.log(np.maximum(P[:, 2], 0.0) + 20.0), frames)) - 20.0
    else:
        out[:, 2] = pchip(f, P[:, 2], frames)
    return out


def origin_for(cam_xyz):
    """nearest place to the camera (horizontal)."""
    best = min(ORIGINS.items(), key=lambda kv: (kv[1][0] - cam_xyz[0]) ** 2 + (kv[1][1] - cam_xyz[1]) ** 2)
    return best[1]


def bake(cam, cam_pos, cam_tgt, lens, nf, roll=None, origin_override=None):
    """cam_pos/cam_tgt: arrays (nf, 3) geo; lens: array (nf,). Keys camera + all anchors every frame (CONSTANT)."""
    sc = bpy.context.scene
    origins = []
    for f in range(nf):
        o = origin_override(f) if origin_override else origin_for(cam_pos[f])
        origins.append(np.array((o[0], o[1], 0.0)))
    cam.rotation_mode = "QUATERNION"
    for f in range(nf):
        o = origins[f]
        p = cam_pos[f] - o; t = cam_tgt[f] - o
        cam.location = tuple(p)
        d = mathutils.Vector(tuple(t - p))
        q = d.to_track_quat("-Z", "Y")
        if roll is not None and roll[f]:
            q = q @ mathutils.Quaternion((0, 0, 1), roll[f])
        cam.rotation_quaternion = q
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.lens = float(lens[f]); cam.data.keyframe_insert("lens", frame=f)
    for ob, fn in _anchors:
        last = None
        ob.rotation_mode = "XYZ"
        for f in range(nf):
            r = fn(f)
            if isinstance(r, tuple):
                p, rz = r
            else:
                p, rz = r, None
            loc = tuple(np.asarray(p, float) - origins[f])
            key = (loc, rz)
            if key == last and f not in (0, nf - 1):
                # unchanged: only key at origin switches (keeps the action small)
                if not np.allclose(origins[f], origins[f - 1]):
                    pass
                else:
                    continue
            ob.location = loc; ob.keyframe_insert("location", frame=f)
            if rz is not None:
                if isinstance(rz, (tuple, list)):
                    ob.rotation_euler = rz
                else:
                    ob.rotation_euler = (0, 0, rz)
                ob.keyframe_insert("rotation_euler", frame=f)
            last = key
    import common as C
    for idb in [cam, cam.data] + [a[0] for a in _anchors]:
        for fc in C.fcurves(idb):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    return origins
