"""#09 shots E+G on the Bandung set (one continuous camera, split for rendering):
E  1214..1636  inside the IPTN hangar, the N250 parked, lights go off row by row; engineers carry their bags out
G  1637..1879  camera leaves through the door and rises: 2017, PTDI's N219 takes off from the same runway -> follow it up
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import common as C, env_ph as E, n250 as A, bandung as B, mh_human as H, people as PP, people08 as P8, people09 as Q, jkt_lib as J

o = C.args()
SHOT = o.get("shot", "E")
RANGES = {"E": (1214, 1636), "G": (1637, 1879)}
F0, F1 = RANGES[SHOT]
sc = C.reset(o)
V = Vector

E.hdri_world("qwantani_late_afternoon_puresky", sun_az=float(o.get("az", 95)), light=0.9, sun=2.6, sun_color=(1.0, 0.86, 0.7))
Hm = B.build(o, year=1995, city=True, trees=True)
B.rows_off(Hm["rows"], 1250, step=24)

# N250 PA-1 parked inside, nose to the door
P = A.build_n250()
P["root"].location = (0, 292, 0); P["root"].rotation_euler = (0, 0, -math.pi / 2)
for side in (1, -1):
    P[f"prop{side}"].animation_data_clear()
# work stands next to it (yellow steps) + tool trolleys
yel = J.flat("stand_yellow", (180, 140, 30), 0.6)
for i, (x, y) in enumerate(((11.0, 290.0), (-11.5, 296.0))):
    J.box(f"stand{i}", (x, y, 1.2), (1.6, 2.4, 2.4), yel)
    J.box(f"stand_top{i}", (x, y, 2.45), (1.8, 2.6, 0.1), J.flat("grating", (70, 72, 74), 0.6, 0.5))
for i, (x, y) in enumerate(((-9.0, 300.0), (9.5, 282.0), (-11.0, 280.0))):
    J.box(f"trolley{i}", (x, y, 0.5), (1.2, 0.7, 1.0), J.flat("trolley_red", (130, 30, 26), 0.5, 0.2))

# N219 (2017) waiting at the runway threshold; takes off toward -X
N9 = A.build_n219()
r9 = N9["root"]


def n219_states():
    st = {}
    x, z, v, pitch = 150.0, 0.0, 18.0, 0.0
    for f in range(1637, 1900):
        dt = 1 / 24
        gam = 0.0
        if f < 1700:
            a = 0.0; v = 18.0 if f < 1690 else v
        else:
            a = 3.2 if v < 38 else 0.6
        if f > 1772:
            gam = math.radians(9.0) * min(1, (f - 1772) / 30)
        if 1760 <= f <= 1775:
            pitch = math.radians(7.0) * (f - 1760) / 15
        elif f > 1775:
            pitch = gam + math.radians(2.0)
        st[f] = (V((x, 0.0, z)), pitch)
        if f >= 1690:
            v += a * dt
            x -= v * math.cos(gam) * dt
            z += v * math.sin(gam) * dt
    return st


N9S = n219_states()


def m219(f):
    f = max(1637, min(1899, f))
    loc, pitch = N9S[f]
    return Matrix.Translation(loc) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y")


r9.rotation_mode = "XYZ"
for f in range(max(F0 - 2, 1630), F1 + 3):
    M = m219(f)
    r9.location = M.to_translation(); r9.rotation_euler = M.to_euler("XYZ")
    r9.keyframe_insert("location", frame=f); r9.keyframe_insert("rotation_euler", frame=f)
C.set_linear(r9)
for side in (1, -1):
    N9[f"prop{side}"].animation_data_clear(); A.spin(N9[f"prop{side}"], 0.2, f0=1600, f1=1950)
if SHOT == "E":
    r9.hide_render = True

# engineers leave with their bags (walk out through the door toward the apron)
bagm = [J.flat("bag_black", (26, 26, 28), 0.6), J.flat("bag_brown", (74, 48, 30), 0.55), J.flat("bag_navy", (26, 34, 60), 0.6)]
walkers = [((-3.0, 288.0), (-5.5, 236.0), 1428), ((-1.0, 284.0), (-2.0, 232.0), 1440), ((2.2, 286.0), (3.5, 230.0), 1422),
           ((4.0, 282.0), (7.0, 234.0), 1452), ((-5.5, 281.0), (-10.0, 238.0), 1466), ((0.8, 279.0), (0.0, 226.0), 1475),
           ((-2.4, 276.0), (-6.0, 224.0), 1490), ((5.6, 289.0), (9.0, 240.0), 1500), ((-7.5, 290.0), (-12.0, 242.0), 1512),
           ((3.0, 292.0), (4.5, 244.0), 1525)]
for i, (a_, b_, fs) in enumerate(walkers):
    arm, parts = Q.engineer(f"eng{i}", 60 + i)
    arm.location = (a_[0], a_[1], 0); H.relax_arms(arm, down=62)
    dist = (V(b_) - V(a_)).length
    fe = fs + int(dist / 1.35 * 24)
    # stand still before walking
    arm.rotation_euler = (0, 0, math.atan2(b_[1] - a_[1], b_[0] - a_[0]) + math.pi / 2)
    arm.keyframe_insert("location", frame=1200); arm.keyframe_insert("rotation_euler", frame=1200)
    P8.walk(arm, [a_, b_], fs, fe, stride=0.7, swing=22, knee=28)
    # bag in the right hand (box parented to the wrist bone)
    bag = J.box(f"bag{i}", (0, 0, 0), (0.42, 0.14, 0.32) if i % 3 else (0.36, 0.12, 0.28), bagm[i % 3])
    bag.parent = arm; bag.parent_type = "BONE"; bag.parent_bone = "wrist.R"
    bag.location = (0.0, 0.16, 0.0)

# ------------------------------------------------------------------ camera (continuous)
cam = C.camera("Cam", 24)
cam.rotation_mode = "QUATERNION"


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


KEYS = [
    (1214, V((-19.0, 320.0, 4.6)), V((-2.0, 293.0, 3.2)), 24),
    (1414, V((-12.5, 302.0, 2.9)), V((0.0, 272.0, 2.6)), 24),
    (1560, V((-7.0, 290.0, 1.9)), V((-1.5, 250.0, 1.8)), 26),
    (1636, V((-5.5, 278.0, 2.3)), V((-2.0, 240.0, 2.4)), 26),
    (1700, V((-8.0, 228.0, 6.0)), None, 24),
    (1790, V((-22.0, 115.0, 10.0)), None, 26),
    (1879, V((-38.0, 95.0, 18.0)), None, 30),
]


def cam_state(f):
    for a, b_ in zip(KEYS, KEYS[1:]):
        if a[0] <= f <= b_[0]:
            t = (f - a[0]) / (b_[0] - a[0])
            t = 0.65 * t + 0.35 * ss(t)
            p = a[1].lerp(b_[1], t)
            la = a[2] if a[2] is not None else m219(a[0]) @ V((0, 0, 2.0))
            lb = b_[2] if b_[2] is not None else m219(f) @ V((0, 0, 2.0))
            if a[2] is None:
                la = m219(f) @ V((0, 0, 2.0))
            return p, la.lerp(lb, ss(t)), a[3] + (b_[3] - a[3]) * ss(t)
    k = KEYS[-1]
    return k[1], m219(f) @ V((0, 0, 2.0)), k[3]


for f in range(F0 - 2, F1 + 3):
    p, lk, lens = cam_state(f)
    d = (lk - p).normalized()
    if f < 1228:   # whip settles (arriving from the room's whip to the right)
        w_ = (1 - ss((f - 1214) / 14)) ** 1.3
        d = d.lerp(V((-1.0, 0.2, 0.0)).normalized(), w_).normalized()
    if f > 1867:   # tilt up past the climbing N219 into the sky (bridge to the convoy shot)
        w_ = ss((f - 1867) / 12)
        d = d.lerp(V((d.x, d.y, 0.9)).normalized(), w_).normalized()
    cam.location = p; cam.rotation_quaternion = d.to_track_quat("-Z", "Y"); cam.data.lens = lens
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
C.set_linear(cam, cam.data)

ANCH = {"n250": lambda f: V((0.0, 280.0, 4.6)), "n219": lambda f: m219(f) @ V((0, 0, 4.2)), "door": lambda f: V((-2.0, 255.0, 6.0))}


def project(out):
    import json
    from bpy_extras.object_utils import world_to_camera_view
    res = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        res[f] = {k: [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), v.z > 0] for k, fn in ANCH.items()
                  for v in [world_to_camera_view(sc, sc.camera, fn(f))]}
    os.makedirs(out, exist_ok=True); json.dump(res, open(os.path.join(out, "proj.json"), "w"))


if o.get("proj"):
    project(os.path.join(o["out"], f"shot_{SHOT}"))
else:
    C.render(o, f"shot_{SHOT}", F0, F1)
