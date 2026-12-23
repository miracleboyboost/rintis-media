"""#21 Piramida Giza: render frames of the single shot.
run: blender -b -P shots21.py -- f0= f1= samples=24 res=1 out=/path [step=1]
     still=F,F,..  views=<json [[name, t], ...]>  proj=1 (label anchors)  norender=1  nopeople=1 (fast tests)"""
import os, sys, json, time, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Vector
import common as C
import jkt_lib as J
import tl21 as T
import cam21
import lib21 as L
import world21 as W
import pyr21 as PY
import props21 as PR

o = C.args()
F0 = int(o.get("f0", 0)); F1 = int(o.get("f1", T.NF - 1))
o.setdefault("exposure", "-1.0")
o["engine"] = "CYCLES"
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.cycles.transmission_bounces = 1; sc.cycles.transparent_max_bounces = 4; sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
try:
    sc.cycles.volume_biased = True
except Exception:
    pass
sc.frame_start, sc.frame_end = 0, T.NF - 1
t0 = time.time()
NOPEOPLE = bool(o.get("nopeople"))

# ---------------------------------------------------------------- light: clear Egyptian sky, equinox sun at Giza (30 N)
H_BASE = 22.0
d0 = PR.sun_dir(H_BASE)
sun = C.sky(sun_elev=math.degrees(math.asin(d0.z)), sun_rot=math.degrees(math.atan2(d0.y, d0.x)), strength=0.36,
            sun_energy=4.3, dust=0.6, sun_color=(1.0, 0.91, 0.8), cam_sky=((62, 116, 188), (166, 192, 214)), cam_sky_strength=1.0)


def sun_key(Hh, f):
    d = PR.sun_dir(Hh)
    el = math.asin(d.z); az = math.atan2(d.y, d.x)
    sun.rotation_euler = (math.pi / 2 - el, 0, az + math.pi / 2)
    sun.keyframe_insert("rotation_euler", frame=f)


s0, s1 = T.T_SHADOW
sweep = [(0, H_BASE), (s0 - 1.8, H_BASE), (s0, -45.0), (s1, 45.0), (s1 + 2.2, H_BASE), (T.END, H_BASE)]
ts_ = [a for a, _ in sweep]; hs_ = [b for _, b in sweep]
for f in range(0, T.NF, 3):
    t = f / T.FPS
    if s0 - 2.2 <= t <= s1 + 2.6 or f == 0 or f >= T.NF - 3:
        sun_key(float(np.interp(t, ts_, hs_)), f)
sun_key(H_BASE, T.fr(s0 - 2.2)); sun_key(H_BASE, T.fr(s1 + 2.6))
L.linear_keys(sun)

# ---------------------------------------------------------------- world + pyramid + props
WD = W.build()
print(f"world {time.time() - t0:.0f}s", flush=True)
PYR = PY.build()
gn = PR.gnomon(); tips = PR.shadow_markers(); PR.cord(tips)
PR.quarry_blocks()
hs, bak = PR.village()
M = PR.mats()

# quay: stockpiles of white Tura limestone and the demo block
PR.stockpile("quay_white", (T.QUAY_X - 1.0, -160.0, T.QUAY_Z), 3, 4, 2, kind="white", seed=2)
PR.stockpile("quay_lime", (T.QUAY_X - 1.0, -96.0, T.QUAY_Z), 3, 5, 2, seed=3)
demo = PR.block_obj("demo_block", (T.BLOCK_DEMO[0], T.BLOCK_DEMO[1], T.QUAY_Z))
# stockpiles near the approach ramp foot
PR.stockpile("ramp_stock", (108.0, -186.0, 0.0), 5, 3, 2, seed=5)

# boats into the harbour
b0, b1 = T.T_BOATS
boats = []
for i, (load, yq, dx0) in enumerate((("white", -150.0, 260.0), ("granite", -112.0, 330.0), ("white", -74.0, 400.0))):
    bt = PR.boat(f"boat{i}", load=load, seed=i)
    xq = T.QUAY_X + 15.5
    def pth(u, yq=yq, dx0=dx0, xq=xq):
        uu = u * u * (3 - 2 * u)
        x = xq + dx0 * (1 - uu)
        y = yq + 40.0 * (1 - uu) ** 2
        return (x, y, T.WATER_Z + 0.05), 0.08 * (1 - uu)
    PR.move_linear(bt, [(0, 0.0), (b0, 0.0), (b1 - i * 1.2, 1.0), (T.END, 1.0)], pth)
    boats.append(bt)

# sledges on the causeway: dry lane (8 haulers) and wet lane (4 haulers + water pourer)
l0, l1 = T.T_SLEDGE
sx0, sx1 = T.LANE_X
sl_dry = PR.sledge("sledge_dry"); sl_wet = PR.sledge("sledge_wet")
for sl, y in ((sl_dry, T.LANE_Y[0]), (sl_wet, T.LANE_Y[1])):
    zoff = -0.05 if sl is sl_dry else 0.0
    PR.move_linear(sl, [(0, 0.0), (l0, 0.0), (l1, 1.0), (T.END, 1.0)],
                   lambda u, y=y, z=zoff: ((sx0 + (sx1 - sx0) * u, y, z), 0.0))
# ropes (rigid relative to the sledge): nose -> first hauler -> last hauler
ROPE_OUT = 0.55
for sl, nh in ((sl_dry, 4), (sl_wet, 2)):
    for s in (-1, 1):
        a = (-0.05, s * 0.42, 0.33); b = (-2.0, s * ROPE_OUT, 0.98); c = (-2.0 - 1.3 * (nh - 1) - 0.6, s * ROPE_OUT, 1.0)
        for k, (p, q) in enumerate(((a, b), (b, c))):
            r = L.segment(f"{sl.name}_rope{s}{k}", M["rope"], r=0.022); L.set_segment(r, p, q); r.parent = sl
# dry sand berm pushed ahead of the runners
bm_ = __import__("bmesh").new()
for s in (-1, 1):
    rr = __import__("bmesh").ops.create_uvsphere(bm_, u_segments=12, v_segments=6, radius=0.5)
    __import__("bmesh").ops.scale(bm_, vec=(0.9, 0.55, 0.32), verts=rr["verts"])
    __import__("bmesh").ops.translate(bm_, vec=(-0.28, s * 0.42, 0.0), verts=rr["verts"])
berm = L.mesh_from_bm("berm", bm_, M["drysand"], smooth=True); berm.parent = sl_dry
# wet strip ahead of / behind the wet sledge (water poured from the jar)
wet = J.box("wet_strip", (0, 0, 0), (1.0, 1.0, 1.0), M["wetsand"])
wet.data.transform(__import__("mathutils").Matrix.Translation((-0.5, 0, 0.5)))
for f in range(T.fr(l0) - 24, T.fr(l1) + 3, 2):
    t = f / T.FPS
    u = min(1.0, max(0.0, (t - l0) / (l1 - l0)))
    xf = sx0 + (sx1 - sx0) * u
    wet.location = (sx0 + 3.0, T.LANE_Y[1], 0.003); wet.scale = ((sx0 + 3.0) - (xf - 1.0), 1.5, 0.012)
    wet.keyframe_insert("location", frame=f); wet.keyframe_insert("scale", frame=f)
L.linear_keys(wet)
# jar + water stream on the wet sledge front
jbm = __import__("bmesh").new(); PR.jar_mesh(jbm, (0, 0, 0), h=0.5, r=0.17)
jar = L.mesh_from_bm("pour_jar", jbm, M["clay"], smooth=True); jar.parent = sl_wet
jar.location = (-0.30, 0.0, 1.20); jar.rotation_euler = (0, math.radians(-118), 0)
stream = L.segment("water_stream", M["water"], r=0.018); stream.parent = sl_wet
L.set_segment(stream, (-0.62, 0.0, 1.05), (-0.85, 0.0, 0.0))
L.vis_keys(stream, [(l0 - 0.8, l1 + 0.2)])

# steep approach ramp: a sledge hauled up the slope, ropes round the posts to haulers walking down the stairs
h0, h1 = T.T_HAUL
sl_up = PR.sledge("sledge_up")
YF = (-158.0, -149.0)
slope = math.atan2(T.APP_Z, T.APP_Y[1] - T.APP_Y[0])
xc = (T.APP_X[0] + T.APP_X[1]) / 2
def up_path(u):
    y = YF[0] + (YF[1] - YF[0]) * u
    return (xc, y, PY.app_z(y) + 0.02), -math.pi / 2
PR.move_linear(sl_up, [(0, 0.0), (h0, 0.0), (h1, 1.0), (T.END, 1.0)], lambda u: (up_path(u)[0], (0.0, slope, -math.pi / 2)))
L.vis_tree(sl_up, [(T.T_GROW1[1], T.T_CASE[0] + 2.0)])
POST_HAUL = [p for p in PYR["post_pts"] if abs(p[1] - (-146.5)) < 2.3]
HAUL_POSTS = {round(p[0], 1): p for p in POST_HAUL}
haul_ropes = []
for s, px in ((-1, T.APP_X[0] - 0.45), (1, T.APP_X[1] + 0.45)):
    pp = min(POST_HAUL, key=lambda p: abs(p[0] - px)) if POST_HAUL else (px, -146.5, PY.app_z(-146.5))
    r1 = L.segment(f"haul_rope{s}a", M["rope"], r=0.025); r2 = L.segment(f"haul_rope{s}b", M["rope"], r=0.025)
    haul_ropes.append((s, pp, r1, r2))

print(f"props {time.time() - t0:.0f}s", flush=True)

# ---------------------------------------------------------------- people
PEOPLE = {}
def gz(p):
    return float(W.height(np.array([p[0]]), np.array([p[1]]))[0])
if not NOPEOPLE:
    import people21 as E
    import mh_human as H
    import people as P
    # ---- frozen crowd library (static instances)
    def mk_std(name, colx, seed):
        arm, parts = E.egyptian(name, seed, collection=colx)
        H.relax_arms(arm)
        P.look(arm, yaw=random.Random(seed).uniform(-15, 15))
        return arm, parts
    def mk_basket(name, colx, seed):
        arm, parts = E.egyptian(name, seed, collection=colx)
        H.relax_arms(arm)
        bpy.context.view_layer.update()
        top = max(v.co.z for p in parts if p.name.endswith("_body") for v in p.data.vertices)
        bk = PR.basket(name + "_basket"); bk.location = (0, 0, top + 0.10)
        for c in list(bk.users_collection):
            c.objects.unlink(bk)
        colx.objects.link(bk); parts.append(bk)
        P.reach(arm, "R", (0.18, 0.0, top + 0.12))
        return arm, parts
    def mk_chisel(name, colx, seed):
        arm, parts = E.egyptian(name, seed, collection=colx)
        H.relax_arms(arm)
        P.reach(arm, "L", (0.05, -0.42, 0.55)); P.reach(arm, "R", (-0.05, -0.32, 0.85))
        P.look(arm, pitch=-30)
        ch = L.segment(name + "_chisel", M["copper"], r=0.012); L.set_segment(ch, (0.05, -0.42, 0.55), (0.05, -0.47, 0.32))
        ml = J.box(name + "_mallet", (-0.05, -0.32, 0.92), (0.09, 0.09, 0.2), M["wood"])
        for x in (ch, ml):
            for c in list(x.users_collection):
                c.objects.unlink(x)
            colx.objects.link(x); parts.append(x)
        return arm, parts
    kinds = [lambda n, c, s=s: mk_std(n, c, s) for s in (21, 22, 23, 24, 25, 26)]
    lib_std = P.crowd_lib(kinds, prefix="cs")
    lib_bsk = P.crowd_lib([lambda n, c, s=s: mk_basket(n, c, s) for s in (31, 32)], prefix="cb")
    lib_chi = P.crowd_lib([lambda n, c, s=s: mk_chisel(n, c, s) for s in (41, 42)], prefix="cc")
    rnd = random.Random(9)
    def put(lib, loc, rz, spans, parent=None):
        if parent is None and abs(loc[2]) < 1e-6:
            loc = (loc[0], loc[1], gz(loc))
        e = P.place(lib, loc, rz, rnd)
        if parent is not None:
            e.parent = parent
        L.vis_keys(e, spans)
        return e
    # sand strippers around and inside the base square (baskets on heads)
    for i in range(22):
        a = rnd.uniform(0, 6.283); r = rnd.uniform(40, 125)
        x, y = math.cos(a) * r, math.sin(a) * r
        put(lib_bsk, (x, y, 0.0), rnd.uniform(0, 6.28), [(T.T_SAND[0] - 0.2, T.T_GNOMON[0] - 0.2)])
    # surveyors at the gnomon
    gx, gy = T.GNOMON
    for (dx, dy, rz) in ((-2.6, -1.8, -0.6), (2.4, 1.2, 2.3), (1.0, -3.2, 0.2)):
        put(lib_std, (gx + dx, gy + dy, 0.0), rz, [(T.T_GNOMON[0], T.T_GNOMON[1])])
    # quarry workers cutting blocks
    qx0, qx1, qy0, qy1 = T.QUARRY_BOX
    for i in range(14):
        x = T.QUARRY[0] + 13.5 + (i % 7) * 2.2; y = T.QUARRY[1] + 3.2 + (i // 7) * 3.2
        put(lib_chi, (x, y + 0.9, T.QUARRY_Z), rnd.uniform(-0.3, 0.3), [(0, T.END)])
    for i in range(8):
        put(lib_std, (T.QUARRY[0] + 30 + rnd.uniform(0, 14), T.QUARRY[1] - 12 + rnd.uniform(0, 8), T.QUARRY_Z), rnd.uniform(0, 6.28), [(0, T.END)])
    # boat crews
    for bt in boats:
        for dx in (-6.5, 6.5, 7.6):
            put(lib_std, (dx, rnd.uniform(-1.0, 1.0), 0.6), rnd.uniform(0, 6.28), [(0, T.END)], parent=bt)
    # quay workers + the man beside the demo block
    for i in range(10):
        put(lib_std, (T.QUAY_X + rnd.uniform(-1.5, 3.5), rnd.uniform(-175, -60), T.QUAY_Z), rnd.uniform(0, 6.28), [(0, T.END)])
    put(lib_std, (T.BLOCK_DEMO[0] + 0.15, T.BLOCK_DEMO[1] - 1.05, T.QUAY_Z), 1.75, [(0, T.END)])
    # town: people at the bakery, the jars, the lanes
    vx0, vx1, vy0, vy1 = T.VILLAGE_BOX
    for i in range(18):
        put(lib_std, (bak[0] + rnd.uniform(-3, 12), bak[1] - rnd.uniform(1.5, 5.5), 0.0), rnd.uniform(0, 6.28), [(0, T.END)])
    for i in range(10):
        put(lib_std, (rnd.uniform(vx0 + 4, vx1 - 4), rnd.choice([vy0 + 8, vy0 + 22, vy0 + 36]) + rnd.uniform(-0.8, 0.8), 0.0),
            rnd.uniform(0, 6.28), [(0, T.END)])
    # the crowd at the foot at the end
    cx, cy = T.CROWD
    for i in range(70):
        x = cx + rnd.uniform(-16, 16); y = cy + rnd.uniform(-10, 10)
        if math.hypot(x - T.KH_END[0], y - T.KH_END[1]) < 3.0:
            continue
        put(lib_std if rnd.random() < 0.8 else lib_bsk, (x, y, 0.0), math.atan2(-y, -x) + math.pi / 2 + rnd.uniform(-0.4, 0.4),
            [(T.T_CASE[0], T.END)])

    # ---- Khufu + vizier (hook, gnomon, end)
    def face_to(p, q):
        return math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi / 2
    kh = []
    for tag, pk, pv, look_at, spans in (("hook", T.KH_HOOK, (T.KH_HOOK[0] + 1.4, T.KH_HOOK[1] - 0.6), (0, 0), [(0, T.T_REWIND[0] + 1.0)]),
                                        ("gn", T.KH_GN, (T.KH_GN[0] + 1.3, T.KH_GN[1] - 0.5), T.GNOMON, [(T.T_GNOMON[0], T.T_GNOMON[1])]),
                                        ("end", T.KH_END, (T.KH_END[0] + 1.3, T.KH_END[1] - 0.6), (0, 0), [(T.T_CASE[0], T.END)])):
        a1, p1 = E.khufu(f"khufu_{tag}", location=(pk[0], pk[1], gz(pk)), rot_z=face_to(pk, look_at))
        a2, p2 = E.vizier(f"vizier_{tag}", location=(pv[0], pv[1], gz(pv)), rot_z=face_to(pv, look_at))
        for p in p1 + p2:
            L.vis_keys(p, spans)
        kh.append((a1, a2))
    PEOPLE["khufu"] = kh

    # ---- haulers on the causeway (walking with the sledges)
    for sl, y, nh in ((sl_dry, T.LANE_Y[0], 4), (sl_wet, T.LANE_Y[1], 2)):
        for s in (-1, 1):
            for k in range(nh):
                d = 2.0 + 1.3 * k
                nm = f"h_{sl.name}_{s}_{k}"
                arm, parts = E.egyptian(nm, 100 + k * 7 + (s + 1) * 3 + (0 if sl is sl_dry else 50))
                H.relax_arms(arm)
                yy = y + s * (ROPE_OUT + 0.32)
                arm.location = (sx0 - d, yy, 0.0)
                E.walk3(arm, [(sx0 - d, yy, 0.0), (sx1 - d, yy, 0.0)], T.fr(l0), T.fr(l1))
                E.hold_rope(arm, rope_side=s, ahead=0.25, z=0.98, out=0.32)
                for p in parts:
                    L.vis_keys(p, [(T.T_GROW1[0] - 0.5, T.T_CASE[0])])
    # water pourer standing on the wet sledge front, holding the jar
    arm, parts = E.egyptian("pourer", 77)
    H.relax_arms(arm)
    arm.parent = sl_wet; arm.location = (0.35, 0.0, 0.30); arm.rotation_euler = (0, 0, -math.pi / 2)
    for s in "LR":
        t = P.reach(arm, s, (0, 0, 0)); t.parent = sl_wet; t.location = (-0.30, 0.10 if s == "L" else -0.10, 1.32)
    for p in parts:
        L.vis_keys(p, [(T.T_GROW1[0] - 0.5, T.T_CASE[0])])

    # ---- haulers on the stairs of the steep ramp (walking down, rope over the shoulder from the post)
    for s, pp, r1, r2 in haul_ropes:
        xs = T.APP_X[0] - 1.15 if s < 0 else T.APP_X[1] + 1.15
        hands = []
        for k in range(3):
            nm = f"stair_{s}_{k}"
            arm, parts = E.egyptian(nm, 200 + k + (s + 1) * 5)
            H.relax_arms(arm)
            ya, yb = -147.5 - 1.4 * k, -156.5 - 1.4 * k
            path = [(xs, ya, PY.app_z(ya) + 0.14), (xs, yb, PY.app_z(yb) + 0.14)]
            arm.location = path[0]
            E.walk3(arm, path, T.fr(h0), T.fr(h1), face=0.0)
            for side in "LR":
                t = P.reach(arm, side, (0, 0, 0)); t.parent = arm; t.location = (0.10 if side == "L" else -0.10, -0.22, 1.30)
            for p in parts:
                L.vis_keys(p, [(T.T_GROW1[1], T.T_CASE[0])])
            hands.append((ya, yb))
        # ropes keyed per 2 frames: nose -> post top, post -> lead hauler's hands (moving)
        for f in range(T.fr(h0) - 2, T.fr(h1) + 3, 2):
            u = min(1.0, max(0.0, (f / T.FPS - h0) / (h1 - h0)))
            (px, py, pz), _ = up_path(u)
            nose = (px + s * 0.42, py + 0.05, pz + 0.33)
            top = (pp[0], pp[1], pp[2] + 0.9)
            ya, yb = hands[0]; yy = ya + (yb - ya) * u
            hand = (xs, yy - 0.22, PY.app_z(yy) + 0.14 + 1.30)
            L.set_segment(r1, nose, top, frame=f); L.set_segment(r2, top, hand, frame=f)
        L.linear_keys(r1); L.linear_keys(r2)
        for r in (r1, r2):
            L.vis_keys(r, [(T.T_GROW1[1], T.T_CASE[0])])
print(f"built {time.time() - t0:.0f}s", flush=True)

# ---------------------------------------------------------------- camera
cam = C.camera("Cam", 30)
cam.data.clip_start, cam.data.clip_end = 0.2, 40000
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
Pc = cam21.path()
cam21.bake(cam, Pc, F0, F1)
sc.camera = cam

out = o["out"]; os.makedirs(out, exist_ok=True)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
if o.get("proj"):
    from bpy_extras.object_utils import world_to_camera_view
    ap = PY.app_z
    pts = {
        "apex": (0, 0, T.HEIGHT), "base_w": (-T.HALF, -T.HALF, 0.0), "base_e": (T.HALF, -T.HALF, 0.0), "base_c": (0, -T.HALF, 0.0),
        "khufu_hook": (T.KH_HOOK[0], T.KH_HOOK[1], 1.9), "khufu_gn": (T.KH_GN[0], T.KH_GN[1], 1.9), "gnomon": (T.GNOMON[0], T.GNOMON[1], 3.0),
        "north": (T.GNOMON[0], T.GNOMON[1] + 12.0, 0.2), "pad": (60.0, -60.0, 0.0),
        "quarry": (T.QUARRY[0] + 20, T.QUARRY[1] + 12, T.QUARRY_Z + 1.5), "chisel": (T.QUARRY[0] + 20.0, T.QUARRY[1] + 5.0, T.QUARRY_Z + 1.0),
        "boat": (T.QUAY_X + 15.5, -112.0, T.WATER_Z + 2.5), "harbour": (T.HARBOUR[0], T.HARBOUR[1], T.WATER_Z),
        "block": (T.BLOCK_DEMO[0], T.BLOCK_DEMO[1], T.QUAY_Z + 0.9), "course": (110.0, -110.0, 8.0),
        "sledge_dry": None, "sledge_wet": None, "ramp": (0.0, -T.half_w(40.0) - 3.0, 40.0), "post": (T.APP_X[0] - 0.45, -146.5, ap(-146.5) + 1.2),
        "sledge_up": None, "village": (T.VILLAGE[0], T.VILLAGE[1], 3.0), "bakery": (bak[0] + 3.0, bak[1] - 2.0, 1.2),
        "jars": (bak[0] + 6.5, bak[1] - 3.0, 0.8), "casing": (0.0, -T.half_w(110.0), 110.0), "khufu_end": (T.KH_END[0], T.KH_END[1], 1.9),
        "crowd": (T.CROWD[0], T.CROWD[1], 1.8),
    }
    res = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        row = {}
        for k, p in pts.items():
            if p is None:
                ob = {"sledge_dry": sl_dry, "sledge_wet": sl_wet, "sledge_up": sl_up}[k]
                wv = ob.matrix_world @ Vector((1.3, 0, 1.2))
            else:
                wv = Vector(p)
            v = world_to_camera_view(sc, cam, wv)
            row[k] = [round(v.x, 4), round(1 - v.y, 4), 1 if v.z > 0 else 0]
        res[f] = row
    json.dump(res, open(os.path.join(out, "proj.json"), "w"))
    print("proj written", flush=True); sys.exit(0)
if o.get("views"):
    for v in json.load(open(o["views"])):
        name, t = v[0], float(v[1])
        sc.frame_set(T.fr(t)); sc.render.filepath = os.path.join(out, f"{name}.png")
        t1 = time.time(); bpy.ops.render.render(write_still=True)
        print("rendered", name, f"{time.time() - t1:.1f}s", flush=True)
    sys.exit(0)
if o.get("still"):
    for f in [int(x) for x in o["still"].split(",")]:
        sc.frame_set(f); sc.render.filepath = os.path.join(out, f"still_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
step = int(o.get("step", 1))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 94
for f in range(F0, F1 + 1, step):
    fn = os.path.join(out, f"f_{f:04d}.jpg")
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        continue
    open(fn, "wb").close()
    sc.frame_set(f); sc.render.filepath = fn
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"Fra:{f} {time.time() - t1:.1f}s", flush=True)
