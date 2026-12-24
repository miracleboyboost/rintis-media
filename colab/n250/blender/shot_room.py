"""#09 shot D (frames 926..1213): 15 Jan 1998, Jl. Cendana Jakarta. Soeharto signs the IMF Letter of Intent, Michel
Camdessus stands behind with arms crossed. Camera: whip settles on the pen -> pull back to reveal both -> push to the
clause (highlighted line) -> whip out (place change to the IPTN hangar)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import common as C, env_ph as E, jkt_lib as J, mh_human as H, people as PP, people09 as Q
import bandung as B

o = C.args()
F0, F1 = 926, 1213
sc = C.reset(o)
V = Vector


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


# ------------------------------------------------------------------ room (x: left/right, y: depth, back wall at y=2.7)
W_, D_, H_ = 7.0, 6.0, 3.3
wallm = bpy.data.materials.new("wall"); wallm.use_nodes = True
b = wallm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*lin((168, 156, 132)), 1); b.inputs["Roughness"].default_value = 0.85
wall = wallm
panel = E.pbr("wainscot", "dark_paneled_wood", 1.6, tint=(0.85, 0.8, 0.75), macro=0.1, box=True)
floor = E.pbr("carpet", "dark_wood", 1.5, tint=(0.75, 0.6, 0.5), macro=0.1)
J.box("floor", (0, 0, -0.05), (W_, D_ + 4, 0.1), floor)
J.box("back", (0, 2.7, H_ / 2), (W_, 0.12, H_), wall)
J.box("left", (-W_ / 2, 0, H_ / 2), (0.12, D_ + 4, H_), wall)
J.box("right", (W_ / 2, 0, H_ / 2), (0.12, D_ + 4, H_), wall)
J.box("ceil", (0, 0, H_ + 0.05), (W_, D_ + 4, 0.1), J.flat("ceil", (200, 196, 186), 0.9))
J.box("wains_b", (0, 2.62, 0.5), (W_, 0.06, 1.0), panel)
J.box("wains_l", (-W_ / 2 + 0.08, 0, 0.5), (0.06, D_ + 4, 1.0), panel)
J.box("wains_r", (W_ / 2 - 0.08, 0, 0.5), (0.06, D_ + 4, 1.0), panel)
J.box("rail_b", (0, 2.6, 1.02), (W_, 0.08, 0.05), panel)
# curtains (heavy gold drapes) behind, framing a window
cur = bpy.data.materials.new("curtain"); cur.use_nodes = True
cb = cur.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (*lin((150, 118, 62)), 1); cb.inputs["Roughness"].default_value = 0.9
cb.inputs["Sheen Weight"].default_value = 0.5
for sx in (-2.6, 2.4):
    verts, faces = [], []
    n = 40
    for i in range(n + 1):
        x = sx - 0.45 + 0.9 * i / n
        y = 2.5 + 0.07 * math.sin(i * 1.1)
        verts += [(x, y, 0.0), (x, y, H_ - 0.15)]
    for i in range(n):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    ob = J.mesh_obj(f"curtain{sx}", verts, faces, cur)
    for p in ob.data.polygons:
        p.use_smooth = True
# framed painting (landscape) on the back wall
J.box("frame", (0.25, 2.6, 1.95), (1.86, 0.06, 1.1), J.flat("gilt", (96, 72, 36), 0.4, 0.7))
paint = bpy.data.materials.new("painting"); paint.use_nodes = True
N_, L_ = paint.node_tree.nodes, paint.node_tree.links
ti = N_.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(os.path.join(E.PH, "hdri", "qwantani_late_afternoon_puresky_bg.jpg"), check_existing=True)
tcp = N_.new("ShaderNodeTexCoord"); spp = N_.new("ShaderNodeSeparateXYZ"); L_.new(tcp.outputs["Generated"], spp.inputs[0])
ux = N_.new("ShaderNodeMath"); ux.operation = "MULTIPLY_ADD"; ux.inputs[1].default_value = 0.22; ux.inputs[2].default_value = 0.30
vz = N_.new("ShaderNodeMath"); vz.operation = "MULTIPLY_ADD"; vz.inputs[1].default_value = 0.16; vz.inputs[2].default_value = 0.42
L_.new(spp.outputs["X"], ux.inputs[0]); L_.new(spp.outputs["Z"], vz.inputs[0])
cmb = N_.new("ShaderNodeCombineXYZ"); L_.new(ux.outputs[0], cmb.inputs[0]); L_.new(vz.outputs[0], cmb.inputs[1])
L_.new(cmb.outputs[0], ti.inputs["Vector"])
dk = N_.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs["Factor"].default_value = 1; dk.inputs[7].default_value = (0.55, 0.5, 0.42, 1)
L_.new(ti.outputs["Color"], dk.inputs[6]); L_.new(dk.outputs[2], N_["Principled BSDF"].inputs["Base Color"])
N_["Principled BSDF"].inputs["Roughness"].default_value = 0.7
J.box("canvas", (0.25, 2.565, 1.95), (1.7, 0.02, 0.95), paint)
# Indonesian flag on a pole (left of the painting)
pole = J.cyl("pole", (-1.6, 2.2, 1.2), 0.025, 2.4, J.flat("brass", (170, 140, 70), 0.3, 0.9), 12)
red = J.flat("flag_red", (170, 22, 28), 0.8); wht = J.flat("flag_white", (206, 204, 198), 0.8)
for k, (m, zc) in enumerate(((red, 2.05), (wht, 1.65))):
    verts, faces = [], []
    n = 24
    for i in range(n + 1):
        x = -1.57 + 0.002 + 0.0 * i
        y = 2.2 - 0.05 * math.sin(i * 0.5)
        zt = zc + 0.2 - 0.55 * i / n * 0.0
        verts += [(-1.58 + 0.1 * math.sin(i * 0.45) * 0.3, 2.2 - 0.03 * i, zc - 0.2 - i * 0.03), (-1.58 + 0.1 * math.sin(i * 0.45) * 0.3, 2.2 - 0.03 * i, zc + 0.2 - i * 0.03)]
    for i in range(n):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    fl = J.mesh_obj(f"flag{k}", verts, faces, m)
    fl.modifiers.new("s", "SOLIDIFY").thickness = 0.004

# ------------------------------------------------------------------ table, chair, documents
wood = E.pbr("table_wood", "dark_wood", 1.2, tint=(0.7, 0.55, 0.45), macro=0.1, box=True)
TZ = 0.76
J.box("tabletop", (0.1, 0.1, TZ - 0.025), (2.6, 1.05, 0.05), wood)
J.box("table_front", (0.1, -0.38, TZ / 2), (2.5, 0.04, TZ - 0.05), wood)
for sx in (-1.1, 1.3):
    J.box(f"tleg{sx}", (sx, 0.1, TZ / 2), (0.06, 0.95, TZ - 0.05), wood)
cloth = J.flat("felt", (30, 50, 38), 0.95)
J.box("felt", (0.1, 0.12, TZ + 0.002), (2.3, 0.85, 0.004), cloth)
# chair behind Soeharto
J.box("chair_seat", (0.35, 0.78, 0.45), (0.55, 0.5, 0.08), wood)
J.box("chair_back", (0.35, 1.05, 0.85), (0.5, 0.06, 0.75), J.flat("leather", (58, 30, 22), 0.5))

# document: typed lines (procedural) + one clause that lights up yellow (info inside the scene)
paper = bpy.data.materials.new("paper"); paper.use_nodes = True
N_, L_ = paper.node_tree.nodes, paper.node_tree.links
pb = N_["Principled BSDF"]; pb.inputs["Roughness"].default_value = 0.85
tc = N_.new("ShaderNodeTexCoord"); sep = N_.new("ShaderNodeSeparateXYZ"); L_.new(tc.outputs["Generated"], sep.inputs[0])
# lines: fract(y*38) < 0.35 within margins
mul = N_.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 38.0; L_.new(sep.outputs["Y"], mul.inputs[0])
fr = N_.new("ShaderNodeMath"); fr.operation = "FRACT"; L_.new(mul.outputs[0], fr.inputs[0])
ln = N_.new("ShaderNodeMath"); ln.operation = "LESS_THAN"; ln.inputs[1].default_value = 0.32; L_.new(fr.outputs[0], ln.inputs[0])
# word gaps
wx = N_.new("ShaderNodeTexNoise"); wx.inputs["Scale"].default_value = 40.0; L_.new(tc.outputs["Generated"], wx.inputs["Vector"])
wg = N_.new("ShaderNodeMath"); wg.operation = "GREATER_THAN"; wg.inputs[1].default_value = 0.38; L_.new(wx.outputs["Fac"], wg.inputs[0])
m1 = N_.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L_.new(ln.outputs[0], m1.inputs[0]); L_.new(wg.outputs[0], m1.inputs[1])
def band(sock, lo, hi):
    a = N_.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo; L_.new(sock, a.inputs[0])
    c = N_.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = hi; L_.new(sock, c.inputs[0])
    m = N_.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L_.new(a.outputs[0], m.inputs[0]); L_.new(c.outputs[0], m.inputs[1])
    return m.outputs[0]
mx_ = band(sep.outputs["X"], 0.1, 0.9); my_ = band(sep.outputs["Y"], 0.12, 0.86)
m2 = N_.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L_.new(m1.outputs[0], m2.inputs[0]); L_.new(mx_, m2.inputs[1])
m3 = N_.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; L_.new(m2.outputs[0], m3.inputs[0]); L_.new(my_, m3.inputs[1])
ink = N_.new("ShaderNodeMix"); ink.data_type = "RGBA"; ink.inputs[6].default_value = (*lin((206, 202, 190)), 1); ink.inputs[7].default_value = (*lin((40, 40, 44)), 1)
L_.new(m3.outputs[0], ink.inputs["Factor"])
# highlighted clause: y band 0.52..0.60
hb = band(sep.outputs["Y"], 0.515, 0.595); hx = band(sep.outputs["X"], 0.08, 0.92)
hm = N_.new("ShaderNodeMath"); hm.operation = "MULTIPLY"; L_.new(hb, hm.inputs[0]); L_.new(hx, hm.inputs[1])
hv = N_.new("ShaderNodeValue"); hv.name = "hl"
for f, v in ((926, 0.0), (1090, 0.0), (1112, 1.0), (1213, 1.0)):
    hv.outputs[0].default_value = v; hv.outputs[0].keyframe_insert("default_value", frame=f)
hk = N_.new("ShaderNodeMath"); hk.operation = "MULTIPLY"; L_.new(hm.outputs[0], hk.inputs[0]); L_.new(hv.outputs[0], hk.inputs[1])
hl = N_.new("ShaderNodeMix"); hl.data_type = "RGBA"; hl.blend_type = "MULTIPLY"; hl.inputs[7].default_value = (*lin((250, 210, 40)), 1)
L_.new(hk.outputs[0], hl.inputs["Factor"]); L_.new(ink.outputs[2], hl.inputs[6])
L_.new(hl.outputs[2], pb.inputs["Base Color"])
pb.inputs["Emission Color"].default_value = (1.0, 0.75, 0.1, 1)
es = N_.new("ShaderNodeMath"); es.operation = "MULTIPLY"; es.inputs[1].default_value = 0.6; L_.new(hk.outputs[0], es.inputs[0])
L_.new(es.outputs[0], pb.inputs["Emission Strength"])
DOC = V((0.16, 0.20, TZ + 0.006))
doc = J.box("document", DOC, (0.21, 0.297, 0.002), paper, rot_z=math.radians(-8))
# under-page stack + folder
J.box("doc2", DOC + V((0.01, 0.01, -0.002)), (0.215, 0.30, 0.003), J.flat("paper2", (196, 192, 182), 0.9), rot_z=math.radians(-6))
J.box("folder", (-0.45, 0.2, TZ + 0.008), (0.26, 0.34, 0.012), J.flat("folder", (24, 40, 80), 0.6), rot_z=math.radians(5))
# pen (black/gold) in Soeharto's right hand, tip on the signature line
PEN_TIP = DOC + V((0.03, -0.06, 0.004))
pen = J.cyl("pen", PEN_TIP + V((-0.02, 0.045, 0.05)), 0.0055, 0.14, J.flat("pen", (14, 14, 16), 0.3, 0.2), 12)
d = (PEN_TIP - pen.location).normalized()
pen.rotation_mode = "QUATERNION"; pen.rotation_quaternion = (-d).to_track_quat("Z", "Y")
# microphones / nameplate
J.box("nameplate", (-0.9, -0.2, TZ + 0.04), (0.3, 0.02, 0.07), J.flat("nameplate", (150, 120, 60), 0.3, 0.8))

# ------------------------------------------------------------------ people
soe, _ = Q.soeharto98(); soe.location = (0.35, 0.72, 0); soe.rotation_euler = (0, 0, 0); H.relax_arms(soe)
Q.sit(soe, 0.49)
PP.reach(soe, "R", PEN_TIP + V((-0.03, 0.12, 0.05)))
PP.reach(soe, "L", (0.62, 0.30, TZ + 0.04))
PP.look(soe, pitch=26)
cam_, _ = Q.camdessus(); cam_.location = (-0.75, 1.25, 0); cam_.rotation_euler = (0, 0, math.radians(-18)); H.relax_arms(cam_)
Q.arms_crossed(cam_, (-0.70, 0.98, 1.22))
PP.look(cam_, yaw=-12, pitch=20)
# officials at the back right
for i, (x, y, r) in enumerate(((1.6, 2.1, -10), (2.2, 1.9, -25), (2.75, 2.15, -30))):
    a_, _ = PP.official(f"off{i}", 40 + i, peci=(i != 1)); a_.location = (x, y, 0); a_.rotation_euler = (0, 0, math.radians(r)); H.relax_arms(a_)

# ------------------------------------------------------------------ light: soft ceiling + window + photographers' flash bounce
for i, (x, e) in enumerate(((-1.5, 190), (0.6, 240), (2.4, 160))):
    l = bpy.data.objects.new(f"ceil{i}", bpy.data.lights.new(f"ceil{i}", "AREA")); l.data.size = 1.6; l.data.energy = e
    l.data.color = (1.0, 0.9, 0.78); l.location = (x, 0.6, H_ - 0.1); sc.collection.objects.link(l)
key = bpy.data.objects.new("key", bpy.data.lights.new("key", "AREA")); key.data.size = 2.0; key.data.energy = 420
key.data.color = (1.0, 0.97, 0.92); key.location = (-1.6, -2.2, 2.4); sc.collection.objects.link(key)
C.look_at(key, (0.0, 0.8, 1.0))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.05, 1)

# ------------------------------------------------------------------ camera
cam = C.camera("Cam", 30)
cam.rotation_mode = "QUATERNION"
KEYS = [  # frame, pos, look, lens
    (926, V((0.24, -0.30, 1.55)), V((0.17, 0.18, TZ)), 34),
    (950, V((0.26, -0.35, 1.50)), V((0.17, 0.18, TZ)), 34),
    (1050, V((-0.2, -2.7, 2.05)), V((-0.15, 0.8, 1.05)), 30),
    (1085, V((-0.1, -2.45, 1.98)), V((-0.05, 0.7, 1.0)), 32),
    (1160, V((0.12, -0.70, 1.36)), V((0.16, 0.20, TZ)), 40),
    (1213, V((0.10, -0.66, 1.34)), V((0.16, 0.20, TZ)), 40),
]


def ss(t):
    return t * t * (3 - 2 * t)


def state(f):
    for a, b_ in zip(KEYS, KEYS[1:]):
        if a[0] <= f <= b_[0]:
            t = ss((f - a[0]) / (b_[0] - a[0]))
            return a[1].lerp(b_[1], t), a[2].lerp(b_[2], t), a[3] + (b_[3] - a[3]) * t
    k = KEYS[-1] if f > KEYS[-1][0] else KEYS[0]
    return k[1], k[2], k[3]


for f in range(F0 - 2, F1 + 3):
    p, lk, lens = state(f)
    d = (lk - p).normalized()
    if f < 940:   # whip settles: arriving from a fast downward swing
        w_ = (1 - ss(max(0.0, (f - F0) / 14))) ** 1.3
        d = d.lerp(V((0.6, 0.4, -0.2)).normalized(), w_).normalized()
    if f > 1201:  # whip out to the right (place change)
        w_ = ss(min(1.0, (f - 1201) / 12)) ** 1.5
        d = d.lerp(V((1.0, 0.3, 0.1)).normalized(), w_).normalized()
    cam.location = p; cam.rotation_quaternion = d.to_track_quat("-Z", "Y"); cam.data.lens = lens
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
C.set_linear(cam, cam.data)

ANCH = {"soeharto": lambda f: V((0.35, 0.62, 1.42)), "camdessus": lambda f: V((-0.75, 1.2, 1.82)), "doc": lambda f: DOC + V((0, 0.03, 0))}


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
    project(os.path.join(o["out"], "shot_D"))
else:
    C.render(o, "shot_D", F0, F1)
