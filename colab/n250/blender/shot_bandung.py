"""#09 shots on the Bandung set.
shot=A  frames 0..559   Habibie + N250 at the IPTN apron -> crane up (hangar, mountains) -> takeoff 10 Aug 1995
shot=B  frames 560..925 air-to-air: along the wing to the aileron (fly-by-wire pulses) -> pull back, sky darkens (krismon) -> whip
(A and B are one continuous camera; split only for rendering.)
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
from mathutils import Vector, Matrix, Euler
import common as C, env_ph as E, n250 as A, bandung as B, mh_human as H, people as PP, people09 as Q, jkt_lib as J

o = C.args()
SHOT = o.get("shot", "A")
RANGES = {"A": (0, 559), "B": (560, 925)}
F0, F1 = RANGES[SHOT]
sc = C.reset(o)
o.setdefault("exposure", "-0.35")

# ------------------------------------------------------------------ world: clear morning -> overcast (crisis)
def world_mix(f_a, f_b):
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new("ShaderNodeTexCoord")
    def env(name, rot):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        h = N.new("ShaderNodeTexEnvironment"); h.image = bpy.data.images.load(os.path.join(E.PH, "hdri", f"{name}_2k.hdr"), check_existing=True)
        j = N.new("ShaderNodeTexEnvironment"); j.image = bpy.data.images.load(os.path.join(E.PH, "hdri", f"{name}_bg.jpg"), check_existing=True)
        L.new(mp.outputs["Vector"], h.inputs["Vector"]); L.new(mp.outputs["Vector"], j.inputs["Vector"])
        return h, j
    h1, j1 = env("qwantani_mid_morning_puresky", 0)
    h2, j2 = env("kloofendal_overcast_puresky", 0)
    fac = N.new("ShaderNodeValue"); fac.outputs[0].default_value = 0.0
    fac.outputs[0].keyframe_insert("default_value", frame=f_a)
    fac.outputs[0].default_value = 1.0; fac.outputs[0].keyframe_insert("default_value", frame=f_b)
    mh = N.new("ShaderNodeMix"); mh.data_type = "RGBA"; L.new(fac.outputs[0], mh.inputs["Factor"])
    L.new(h1.outputs["Color"], mh.inputs[6]); L.new(h2.outputs["Color"], mh.inputs[7])
    mj = N.new("ShaderNodeMix"); mj.data_type = "RGBA"; L.new(fac.outputs[0], mj.inputs["Factor"])
    L.new(j1.outputs["Color"], mj.inputs[6]); L.new(j2.outputs["Color"], mj.inputs[7])
    # overcast crisis sky is darker than the photo: scale it down as it comes in
    dim = N.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"; L.new(fac.outputs[0], dim.inputs["Factor"])
    L.new(mj.outputs[2], dim.inputs[6]); dim.inputs[7].default_value = (0.42, 0.43, 0.46, 1)
    dimh = N.new("ShaderNodeMix"); dimh.data_type = "RGBA"; dimh.blend_type = "MULTIPLY"; L.new(fac.outputs[0], dimh.inputs["Factor"])
    L.new(mh.outputs[2], dimh.inputs[6]); dimh.inputs[7].default_value = (0.5, 0.5, 0.52, 1)
    bg = N["Background"]; L.new(dimh.outputs[2], bg.inputs["Color"])
    bg2 = N.new("ShaderNodeBackground"); L.new(dim.outputs[2], bg2.inputs["Color"])
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["World Output"].inputs["Surface"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.angle = math.radians(1.0); sun.data.color = (1, 0.96, 0.9)
    sun.rotation_euler = (math.radians(42), 0, math.radians(-35))   # morning sun from the east-north-east, behind-right of camera A
    sun.data.energy = 3.2; sun.data.keyframe_insert("energy", frame=f_a)
    sun.data.energy = 0.25; sun.data.keyframe_insert("energy", frame=f_b)
    return sun


world_mix(780, 900)

# ------------------------------------------------------------------ set + aircraft + people
Hm = B.build(o, year=1995, city=True, trees=True)
P = A.build_n250(prop_rpf=0.21)
root = P["root"]
for side in (1, -1):
    hub = P[f"prop{side}"]
    hub.animation_data_clear()
    A.spin(hub, 0.21 * (1 if side > 0 else -1), f0=330, f1=1000)

PARK = Vector((0, 215, 0)); PARK_YAW = -math.pi / 2


def flight_states():
    """integrate the take-off, climb and a gentle left turn toward the city and the mountains.
    returns {frame: (loc, yaw, pitch, roll)}"""
    st = {}
    x, y, z, v, yaw = -250.0, 0.0, 0.0, 30.0, 0.0
    for f in range(330, 1001):
        dt = 1 / 24
        if f <= 420:
            a = (52 - 30) / (90 / 24)
        else:
            a = 1.2 if v < 74 else 0.0
        gam = 0.0
        if f > 420:
            gam = math.radians(11.0) * min(1, (f - 420) / 40) - math.radians(7.0) * max(0, min(1, (f - 720) / 90))
        pitch = 0.0
        if 405 <= f <= 425:
            pitch = math.radians(6.0) * (f - 405) / 20
        elif f > 425:
            pitch = gam + math.radians(1.5)
        turn = max(0.0, min(1.0, (f - 575) / 45))
        yaw_rate = math.radians(2.4) * turn
        roll = -math.radians(15.0) * turn
        st[f] = (Vector((x, y, z)), yaw, pitch, roll)
        v += a * dt
        yaw += yaw_rate * dt
        x += v * math.cos(gam) * math.cos(yaw) * dt
        y += v * math.cos(gam) * math.sin(yaw) * dt
        z += v * math.sin(gam) * dt
    return st


FS = flight_states()


def plane_matrix(f):
    if f < 330:
        return Matrix.Translation(PARK) @ Matrix.Rotation(PARK_YAW, 4, "Z")
    loc, yaw, pitch, roll = FS[min(f, 1000)]
    return Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y") @ Matrix.Rotation(roll, 4, "X")


def key_plane():
    root.rotation_mode = "XYZ"
    for f in range(F0 - 2, F1 + 3):
        M = plane_matrix(f)
        root.location = M.to_translation(); root.rotation_euler = M.to_euler("XYZ")
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    for fc in C.fcurves(root.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


key_plane()

# gear folds up into the sponsons after lift-off
for ob in P["gear"].children:
    ob.keyframe_insert("scale", frame=455); ob.keyframe_insert("location", frame=455)
    ob.scale = (0.02, 0.02, 0.02); ob.location.z += 0.9
    ob.keyframe_insert("scale", frame=478); ob.keyframe_insert("location", frame=478)

# aileron / elevator inputs during the fly-by-wire beat
for side in (1, -1):
    hg = P[f"aileron{side}"]; hg.rotation_mode = "XYZ"
    for f, d in ((640, 0), (668, 14), (692, -10), (716, 12), (740, -6), (760, 0)):
        hg.rotation_euler = (0, math.radians(d * side), 0); hg.keyframe_insert("rotation_euler", frame=f)

# fly-by-wire signal lines (cyan pulses) from the cockpit to the left aileron, on the skin
x0 = A.L250 / 2
zw = A.Z0 + A.R + 0.18


def fbw_line(name, pts, phase_keys):
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    pts = [Vector(p) for p in pts]
    # resample
    L_ = [0.0]
    for a_, b_ in zip(pts, pts[1:]):
        L_.append(L_[-1] + (b_ - a_).length)
    tot = L_[-1]
    n = 160; ring = 6; r = 0.035
    rings = []; ts = []
    for i in range(n + 1):
        d = tot * i / n
        k = max(j for j in range(len(L_)) if L_[j] <= d + 1e-9); k = min(k, len(pts) - 2)
        u = (d - L_[k]) / max(1e-6, L_[k + 1] - L_[k])
        p = pts[k].lerp(pts[k + 1], u); tg = (pts[k + 1] - pts[k]).normalized()
        nrm = tg.orthogonal().normalized(); bn = tg.cross(nrm)
        rr = []
        for j in range(ring):
            a = 2 * math.pi * j / ring
            rr.append(bm.verts.new(p + (nrm * math.cos(a) + bn * math.sin(a)) * r)); ts.append(i / n)
        rings.append(rr)
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(ring):
            bm.faces.new((a_[j], a_[(j + 1) % ring], b_[(j + 1) % ring], b_[j]))
    bm.to_mesh(me); bm.free()
    at = me.attributes.new("t", "FLOAT", "POINT"); at.data.foreach_set("value", ts)
    ob = bpy.data.objects.new(name, me); ob.parent = root; sc.collection.objects.link(ob)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.15, 0.25, 1)
    b.inputs["Emission Color"].default_value = (0.15, 0.75, 1.0, 1)
    ta = N.new("ShaderNodeAttribute"); ta.attribute_name = "t"
    ph = N.new("ShaderNodeValue"); ph.name = "phase"
    for f, v in phase_keys:
        ph.outputs[0].default_value = v; ph.outputs[0].keyframe_insert("default_value", frame=f)
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; Lk.new(ta.outputs["Fac"], sub.inputs[0]); Lk.new(ph.outputs[0], sub.inputs[1])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; Lk.new(sub.outputs[0], fr.inputs[0])
    pulse = N.new("ShaderNodeMapRange"); pulse.inputs["From Min"].default_value = 0.82; pulse.inputs["From Max"].default_value = 1.0
    pulse.inputs["To Min"].default_value = 0.0; pulse.inputs["To Max"].default_value = 1.0
    Lk.new(fr.outputs[0], pulse.inputs["Value"])
    es = N.new("ShaderNodeMath"); es.operation = "MULTIPLY_ADD"; es.inputs[1].default_value = 22.0; es.inputs[2].default_value = 1.2
    Lk.new(pulse.outputs["Result"], es.inputs[0])
    # fade the whole line in/out with a keyed gain
    gain = N.new("ShaderNodeValue"); gain.name = "gain"
    for f, v in ((600, 0.0), (630, 1.0), (790, 1.0), (830, 0.0)):
        gain.outputs[0].default_value = v; gain.outputs[0].keyframe_insert("default_value", frame=f)
    gm = N.new("ShaderNodeMath"); gm.operation = "MULTIPLY"; Lk.new(es.outputs[0], gm.inputs[0]); Lk.new(gain.outputs[0], gm.inputs[1])
    Lk.new(gm.outputs[0], b.inputs["Emission Strength"])
    # line invisible when gain = 0: mix to the paint colour underneath
    ob.data.materials.append(m)
    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=599)
    ob.hide_render = False; ob.keyframe_insert("hide_render", frame=601)
    ob.keyframe_insert("hide_render", frame=829)
    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=831)
    for fc in C.fcurves(m.node_tree):
        if "phase" in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    return ob


def on_top(s, h=0.985, side=1):
    p, nv = A.surf(s, h, side)
    return tuple(p + nv * 0.04)


phase = [(600, 0.0), (830, 9.0)]
crown = [on_top(2.6, 0.93), on_top(5.0, 0.99), on_top(9.5, 0.995)]
le_root = x0 - 10.7
wing_top = lambda y, c: (le_root - (2.95 - (2.95 - 0.06 * y)) * 0.3 - c, y, zw + y * math.tan(math.radians(1.5)) + 0.17 * 2.9 * 0.45)
DH = math.tan(math.radians(1.5))
fbw_line("fbw_main", crown + [(le_root - 0.9, 0.6, zw + 0.31), (le_root - 1.2, 3.0, zw + 0.31 + 3.0 * DH), (le_root - 1.2, 6.0, zw + 0.29 + 6.0 * DH),
                              (le_root - 1.3, 8.6, zw + 0.27 + 8.6 * DH), (le_root - 1.55, 10.5, zw + 0.25 + 10.5 * DH), (le_root - 1.7, 12.5, zw + 0.23 + 12.5 * DH)], phase)
fbw_line("fbw_tail", crown + [on_top(14.0, 0.995), on_top(19.0, 0.99), (x0 - 21.5, 0.0, A.Z0 + A.R + 2.2), (x0 - 23.0, 0.0, A.Z0 + A.R + 4.2),
                              (x0 - 23.4, 1.5, A.Z0 + A.R + 4.85), (x0 - 23.7, 3.6, A.Z0 + A.R + 4.85)], phase)

# people on the apron (1995): Habibie in front of the nose, engineers to the side
hab, _ = Q.habibie(); hab.location = (6.2, 196.2, 0); hab.rotation_euler = (0, 0, math.radians(32)); H.relax_arms(hab)
PP.look(hab, yaw=-12)
eng_pos = [(11.5, 203.5, 150), (13.0, 205.5, 160), (10.0, 207.0, 120), (14.5, 201.0, 175), (3.0, 192.0, 215)]
for i, (x, y, r) in enumerate(eng_pos):
    a_, _ = Q.engineer(f"eng{i}", 30 + i); a_.location = (x, y, 0); a_.rotation_euler = (0, 0, math.radians(r)); H.relax_arms(a_)
# people disappear with the parked aircraft once the camera has turned to the runway (no pop on screen)

# ------------------------------------------------------------------ camera
cam = C.camera("Cam", 32)


def cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def spline(keys, f):
    """Catmull-Rom through (frame, Vector) keys; clamped ends"""
    fs = [k[0] for k in keys]
    if f <= fs[0]:
        return keys[0][1].copy()
    if f >= fs[-1]:
        return keys[-1][1].copy()
    i = max(j for j in range(len(fs)) if fs[j] <= f)
    i = min(i, len(fs) - 2)
    t = (f - fs[i]) / (fs[i + 1] - fs[i])
    t = t * t * (3 - 2 * t) * 0.35 + t * 0.65   # mild easing at each key, still continuous velocity-ish
    p0 = keys[max(0, i - 1)][1]; p1 = keys[i][1]; p2 = keys[i + 1][1]; p3 = keys[min(len(keys) - 1, i + 2)][1]
    return cr(p0, p1, p2, p3, t)


V = Vector
# A0/A1: hand-placed (world)
POS = [(0, V((9.6, 190.2, 1.62))), (150, V((16.5, 185.0, 2.6))), (300, V((42.0, 150.0, 28.0))), (380, V((62.0, 118.0, 44.0)))]
LOOK = [(0, V((5.4, 197.4, 1.45))), (150, V((2.0, 205.0, 3.2))), (300, V((0.0, 240.0, 7.0)))]
LENS = [(0, 34.0), (150, 28.0), (300, 24.0), (380, 26.0), (560, 30.0), (700, 20.0), (776, 22.0), (900, 30.0)]


def lens_at(f):
    for (fa, la), (fb, lb) in zip(LENS, LENS[1:]):
        if fa <= f <= fb:
            t = (f - fa) / (fb - fa); t = t * t * (3 - 2 * t)
            return la + (lb - la) * t
    return LENS[-1][1]


def ss(a, b, f):
    t = max(0.0, min(1.0, (f - a) / (b - a)))
    return t * t * (3 - 2 * t)


# plane-relative camera keys (plane local frame) for the air-to-air part
REL_POS = [(560, V((-30.0, 25.0, 8.0))), (630, V((-13.0, 9.0, 8.4))), (700, V((-7.0, 3.0, 8.2))), (776, V((-8.5, 5.5, 8.8))),
           (850, V((-60.0, 80.0, 30.0))), (914, V((-125.0, 150.0, 68.0))), (926, V((-128.0, 152.0, 70.0)))]
REL_LOOK = [(560, V((0.0, 0.0, 3.0))), (630, V((-0.5, 5.0, 4.2))), (700, V((0.5, 10.5, 4.3))), (776, V((0.5, 11.5, 4.3))),
            (850, V((0.0, 2.0, 3.5))), (914, V((0.0, 0.0, 3.0)))]


def cam_state(f):
    M = plane_matrix(f)
    if f <= 300:
        return spline(POS, f), spline(LOOK, f)
    if f <= 380:
        p = spline(POS, f)
        # pan from the hangar to the runway where the aircraft now rolls
        lk = V((0.0, 240.0, 7.0)).lerp(M @ V((0, 0, 2.5)), ss(300, 372, f))
        return p, lk
    if f < 560:
        w = ss(430, 560, f)
        p_fixed = POS[-1][1]
        p_rel = M @ REL_POS[0][1]
        return p_fixed.lerp(p_rel, w), M @ V((0, 0, 2.5)).lerp(REL_LOOK[0][1], w)
    p = M @ spline(REL_POS, f)
    lk = M @ spline(REL_LOOK, f)
    if f > 914:   # whip down toward the ground (place change -> Jakarta 1998)
        w = ss(914, 926, f) ** 1.5
        d = (lk - p).normalized()
        down = V((d.x * 0.3, d.y * 0.3, -1.0)).normalized()
        lk = p + d.lerp(down, w) * 50
    return p, lk


cam.rotation_mode = "QUATERNION"
for f in range(F0 - 2, F1 + 3):
    p, lk = cam_state(f)
    cam.location = p
    cam.rotation_quaternion = (lk - p).to_track_quat("-Z", "Y")
    cam.data.lens = lens_at(f)
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
for idb in (cam, cam.data):
    for fc in C.fcurves(idb.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"

# ------------------------------------------------------------------ anchors for Remotion pills
ANCH = {
    "habibie": lambda f: V((6.2, 196.2, 1.78)),
    "plane": lambda f: plane_matrix(f) @ V((-2.0, 0.0, A.Z0 + A.R + 0.8)),
    "nose": lambda f: plane_matrix(f) @ V((x0 - 2.0, 0.0, A.Z0 + A.R)),
    "iptn": lambda f: V((0.0, B.HANGAR["y0"] - 0.8, B.HANGAR["door_h"] + 4.6)),
    "aileron": lambda f: plane_matrix(f) @ V((0.3, 11.5, 4.5)),
}


def project(out, f0, f1):
    import json
    from bpy_extras.object_utils import world_to_camera_view
    res = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        row = {}
        for k, fn in ANCH.items():
            v = world_to_camera_view(sc, sc.camera, fn(f))
            row[k] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), v.z > 0]
        res[f] = row
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "proj.json"), "w"))
    print("proj written")


if o.get("proj"):
    project(os.path.join(o["out"], f"shot_{SHOT}"), F0, F1)
else:
    C.render(o, f"shot_{SHOT}", F0, F1)
