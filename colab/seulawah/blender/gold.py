"""Gold donations: G1 macro of the pile, G2 balance scale, G3 jewellery dropping onto the pile, G4 wide table.
Rigid-body simulation makes the pile.  usage: python gold.py -- shot=G1"""
import math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import common as C
import dc3, env_ph as P

o = C.args()
SHOT = o.get("shot", "G1")
SHOTS = {"G1": 60, "G2": 70, "G3": 84, "G4": 98}
N_FR = SHOTS[SHOT]
sc = C.reset(o)
sc.view_settings.exposure = float(o.get("exposure", 0))
lite = o["res"] < 0.6 and o["engine"].upper() == "EEVEE"
P.hdri_world("hayloft", sun_az=40, light=0.6, sun=0.0, backplate=False)
for ob in [x for x in bpy.data.objects if x.type == "LIGHT"]:
    bpy.data.objects.remove(ob)

# table + cloth + wall
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
tab = bpy.context.object; tab.name = "table"
tab.data.materials.append(P.pbr("table", "wood_table_worn", scale=0.8, tint=(0.75, 0.62, 0.5), macro=0.1))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0.05, 0, 0.0015))
cl = bpy.context.object; cl.name = "cloth"; cl.scale = (1.5, 1.1, 1)
bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=60); bpy.ops.object.mode_set(mode="OBJECT")
_r = random.Random(3)
_waves = [(_r.uniform(4, 14), _r.uniform(0, 6.28), _r.uniform(0, 6.28), _r.uniform(0.0006, 0.0016)) for _ in range(7)]
for v in cl.data.vertices:   # soft fabric wrinkles (a few mm), flat in the middle where the gold sits
    x, y = v.co.x + 0.05, v.co.y
    rr = math.hypot(x - 0.05, y)
    amp = min(1.0, max(0.0, (rr - 0.12) / 0.25))
    v.co.z += amp * sum(a * max(0.0, math.sin(k * (x * math.cos(t) + y * math.sin(t)) + ph)) ** 3 for k, t, ph, a in _waves) * 3
bpy.ops.object.shade_smooth()
clm = P.pbr("cloth", "crepe_satin", scale=0.25, tint=(1, 1, 1), macro=0.0)
clm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.018, 0.0015, 0.0025, 1)
for l in list(clm.node_tree.links):
    if l.to_socket.name == "Base Color": clm.node_tree.links.remove(l)
cl.data.materials.append(clm)   # dark maroon cloth
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 1.1, 1.0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wall.data.materials.append(P.pbr("wall", "dark_wooden_planks", scale=1.2, tint=(0.45, 0.38, 0.32), macro=0.1))

# warm window key light + soft fill (lamps, so gold highlights stay warm, not white)
def area(name, loc, rot, size, energy, color):
    L_ = bpy.data.lights.new(name, "AREA"); L_.energy = energy; L_.size = size; L_.color = color
    ob = bpy.data.objects.new(name, L_); ob.location = loc; ob.rotation_euler = rot
    sc.collection.objects.link(ob)
    return ob
area("key", (-0.9, -0.6, 1.1), (math.radians(50), 0, math.radians(-55)), 0.9, 120, (1.0, 0.86, 0.68))
area("fill", (1.0, -0.9, 0.6), (math.radians(65), 0, math.radians(48)), 1.2, 25, (0.85, 0.9, 1.0))

# gold
gold = bpy.data.materials.new("gold"); gold.use_nodes = True
Nd, Lk = gold.node_tree.nodes, gold.node_tree.links
b = Nd["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.80, 0.52, 0.18, 1)   # 22-24k yellow gold, kept below white in highlights
b.inputs["Metallic"].default_value = 1.0
tc = Nd.new("ShaderNodeTexCoord"); nz = Nd.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 300
Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
rr = Nd.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.16; rr.inputs["To Max"].default_value = 0.34
Lk.new(nz.outputs["Fac"], rr.inputs["Value"]); Lk.new(rr.outputs["Result"], b.inputs["Roughness"])
# engraved bands (wave texture around the ring) + fine grain
wv = Nd.new("ShaderNodeTexWave"); wv.wave_type = "RINGS"; wv.inputs["Scale"].default_value = 18; wv.inputs["Distortion"].default_value = 2.5
Lk.new(tc.outputs["Object"], wv.inputs["Vector"])
mx = Nd.new("ShaderNodeMath"); mx.operation = "ADD"; Lk.new(wv.outputs["Fac"], mx.inputs[0]); Lk.new(nz.outputs["Fac"], mx.inputs[1])
bp = Nd.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.0004
Lk.new(mx.outputs[0], bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])

rnd = random.Random(11)
items = []
def bangle(loc, rot, R=0.032, r=0.0042):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=12, location=loc, rotation=rot)
    ob = bpy.context.object; ob.data.materials.append(gold); bpy.ops.object.shade_smooth(); return ob
def ring(loc, rot):
    return bangle(loc, rot, R=0.0095, r=0.0022)
def coin(loc, rot):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0115, depth=0.002, location=loc, rotation=rot)
    ob = bpy.context.object; ob.data.materials.append(gold)
    bv = ob.modifiers.new("bv", "BEVEL"); bv.width = 0.0005; bv.segments = 2
    return ob

N_ITEMS = 70 if lite else 160
for i in range(N_ITEMS):
    kind = rnd.random()
    loc = (rnd.gauss(0, 0.045), rnd.gauss(0, 0.04), 0.02 + i * 0.0035)
    rot = (rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4), rnd.uniform(0, 6.28))
    if kind < 0.4:
        ob = bangle(loc, rot, R=rnd.uniform(0.029, 0.036), r=rnd.uniform(0.0022, 0.0034))
    elif kind < 0.62:
        ob = ring(loc, rot)
    else:
        ob = coin(loc, rot)
    items.append(ob)

# rigid body: table/cloth passive, items active
bpy.ops.rigidbody.world_add()
rw = sc.rigidbody_world
rw.substeps_per_frame = 20; rw.solver_iterations = 20
for ob, typ, shape in [(cl, "PASSIVE", "MESH")] + [(it, "ACTIVE", "MESH" if it.data.polygons and len(it.data.polygons) > 200 else "CONVEX_HULL") for it in items]:
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.rigidbody.object_add(type=typ)
    ob.rigid_body.collision_shape = shape
    ob.rigid_body.friction = 0.6; ob.rigid_body.restitution = 0.05
    ob.rigid_body.collision_margin = 0.0005
    if typ == "ACTIVE":
        ob.rigid_body.mass = 0.02
        ob.rigid_body.linear_damping = 0.3; ob.rigid_body.angular_damping = 0.4
    ob.select_set(False)
SETTLE = 160
rw.point_cache.frame_start = 1; rw.point_cache.frame_end = SETTLE + 120
sc.frame_start, sc.frame_end = 1, SETTLE + 120
# bake by stepping frames, then freeze the settled pile; G3 keeps the last 24 items falling
print("simulating pile ...", flush=True)
mats_by_frame = {}
keep_fall = items[-24:] if SHOT == "G3" else []
for f in range(1, SETTLE + 1):
    sc.frame_set(f)
    if SHOT == "G3" and f >= SETTLE - 84:
        for it in keep_fall:
            mats_by_frame.setdefault(it.name, {})[f] = it.matrix_world.copy()
final = {it.name: it.matrix_world.copy() for it in items}
bpy.ops.rigidbody.world_remove()
for it in items:
    if it.rigid_body:
        pass
    it.matrix_world = final[it.name]
if SHOT == "G3":
    # replay: falling items keyed from the simulation (their last 84 frames), the rest already settled
    # (the late items were spawned highest, so they land last on top of the pile)
    for it in keep_fall:
        tr = mats_by_frame[it.name]
        fs = sorted(tr)
        for k, f in enumerate(fs):
            it.matrix_world = tr[f]
            it.keyframe_insert("location", frame=k + 1); it.keyframe_insert("rotation_euler", frame=k + 1)
sc.frame_start, sc.frame_end = 1, N_FR

# balance scale (dacing emas): brass post, beam, two pans on cords
brass = dc3.mat_simple("brass", (0.55, 0.36, 0.14), 0.35, 1.0, noise=0.2)
dark = dc3.mat_simple("cord", (0.03, 0.025, 0.02), 0.8)
SX, SY = 0.36, -0.05
def build_scale(tilt):
    obs = []
    obs.append(dc3.cylinder("post", (SX, SY, 0), (SX, SY, 0.42), 0.008, brass, 16))
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.06, depth=0.012, location=(SX, SY, 0.006)); obs.append(bpy.context.object); obs[-1].data.materials.append(brass)
    ca, sa = math.cos(tilt), math.sin(tilt)
    L_ = 0.17
    pL = (SX - L_ * ca, SY, 0.42 - L_ * sa); pR = (SX + L_ * ca, SY, 0.42 + L_ * sa)
    obs.append(dc3.cylinder("beam", pL, pR, 0.005, brass, 12))
    pans = []
    for p in (pL, pR):
        pz = p[2] - 0.24
        for k in range(3):
            a = 2 * math.pi * k / 3
            obs.append(dc3.cylinder("cord", p, (p[0] + 0.071 * math.cos(a), p[1] + 0.071 * math.sin(a), pz + 0.055), 0.0010, dark, 6))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.075, location=(p[0], p[1], pz + 0.055))
        pan = bpy.context.object; pan.scale = (1, 1, 0.35)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for v in pan.data.vertices:
            v.select = v.co.z > 0
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT")
        so = pan.modifiers.new("t", "SOLIDIFY"); so.thickness = 0.002
        pan.data.materials.append(brass); bpy.ops.object.shade_smooth()
        obs.append(pan); pans.append((p[0], p[1], pz))
    return obs, pans
if SHOT == "G2":   # the scale is the subject: the heap on the cloth would only be cut by the frame edge
    for it in items:
        it.hide_render = True; it.hide_viewport = True
if SHOT in ("G2", "G4"):
    sobs, pans = build_scale(math.radians(-9))
    scale_root = bpy.data.objects.new("SCALE", None); sc.collection.objects.link(scale_root)
    for ob_ in sobs:
        mw = ob_.matrix_world.copy(); ob_.parent = scale_root; ob_.matrix_world = mw
    # a few bangles + coins resting in the left pan
    px, py, pz = pans[1]   # the lower pan (beam tilts toward the gold)
    pan_items = []
    for k in range(7):
        a = 2 * math.pi * k / 7
        pan_items.append((bangle if k % 2 else coin)((px + 0.022 * math.cos(a), py + 0.022 * math.sin(a), pz + 0.038 + 0.003 * k), (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), a)))

cam = C.camera(lens=50)
if SHOT == "G1":
    C.key_cam(cam, [(1, (-0.30, -0.42, 0.16), (0.0, 0.0, 0.02), 50), (N_FR, (-0.18, -0.48, 0.15), (0.02, 0.0, 0.02), 50)])
elif SHOT == "G2":
    C.key_fit(cam, [scale_root], [(1, (SX - 0.10, SY - 0.95, 0.36)), (N_FR, (SX - 0.02, SY - 0.85, 0.34))], margin=0.07, center_box=True, safe=(0.27, 0.83))
elif SHOT == "G3":
    pile = bpy.data.objects.new("PILE", None); sc.collection.objects.link(pile)
    for it in items:   # framing uses the main heap only (a stray bangle that rolled away must not widen the shot)
        if final[it.name].translation.length < 0.30:   # includes the falling ones (they land on the heap)
            mw = it.matrix_world.copy(); it.parent = pile; it.matrix_world = mw
    C.key_fit(cam, [pile], [(1, (0.06, -0.62, 0.30)), (N_FR, (0.02, -0.56, 0.28))], margin=0.06, center_box=True, safe=(0.27, 0.83))
elif SHOT == "G4":
    pile = bpy.data.objects.new("PILE", None); sc.collection.objects.link(pile)
    for it in items:
        if it.matrix_world.translation.length < 0.16:
            mw = it.matrix_world.copy(); it.parent = pile; it.matrix_world = mw
    C.key_fit(cam, [pile, scale_root], [(1, (0.10, -1.10, 0.55)), (N_FR, (0.16, -1.00, 0.52))], margin=0.05, center_box=True, safe=(0.27, 0.83))
C.set_linear(cam)
far = [it.name for it in items if it.matrix_world.translation.length >= 0.16]
print("stray items:", len(far))
if SHOT in ("G2", "G4"):
    C.bounds_in_view(cam, [scale_root] + ([pile] if SHOT == "G4" else []), [1, N_FR // 2, N_FR], margin=0.02)
C.render(o, SHOT, 1, N_FR)
