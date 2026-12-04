"""Kutaraja 1948 table shots (same set as gold.py, no physics).
K1: 1940s ribbon microphone on a desk stand + small Indonesian desk flag, slow push-in.
K2: DC-3 engineering drawing on aged paper, fountain pen + a few gold coins, slow overhead drift.
usage: python kutaraja.py -- shot=K1"""
import math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
import dc3, env_ph as P

HERE = os.path.dirname(os.path.abspath(__file__))
o = C.args()
SHOT = o.get("shot", "K1")
SHOTS = {"K1": 91, "K2": 98}
N_FR = SHOTS[SHOT]
sc = C.reset(o)
sc.view_settings.exposure = float(o.get("exposure", -0.6))
P.hdri_world("hayloft", sun_az=40, light=0.6, sun=0.0, backplate=False)
for ob in [x for x in bpy.data.objects if x.type == "LIGHT"]:
    bpy.data.objects.remove(ob)
rnd = random.Random(5)
SAFE = (0.27, 0.83)   # clear of the header (top 290 px) and captions (from y=1452)

# ---- set (identical to gold.py) ----
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
tab = bpy.context.object; tab.name = "table"
tab.data.materials.append(P.pbr("table", "wood_table_worn", scale=0.8, tint=(0.75, 0.62, 0.5), macro=0.1))
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 1.1, 1.0), rotation=(math.pi / 2, 0, 0))
wall = bpy.context.object
wall.data.materials.append(P.pbr("wall", "dark_wooden_planks", scale=1.2, tint=(0.45, 0.38, 0.32), macro=0.1))

def area(name, loc, rot, size, energy, color):
    L_ = bpy.data.lights.new(name, "AREA"); L_.energy = energy; L_.size = size; L_.color = color
    ob = bpy.data.objects.new(name, L_); ob.location = loc; ob.rotation_euler = rot
    sc.collection.objects.link(ob)
    return ob
area("key", (-0.9, -0.6, 1.1), (math.radians(50), 0, math.radians(-55)), 0.9, 120, (1.0, 0.86, 0.68))
area("fill", (1.0, -0.9, 0.6), (math.radians(65), 0, math.radians(48)), 1.2, 25, (0.85, 0.9, 1.0))

def parent_all(name, obs):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for ob in obs:
        mw = ob.matrix_world.copy(); ob.parent = root; ob.matrix_world = mw
    return root

def paper_mat(name, img=None, base=(0.26, 0.21, 0.13)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; bp.inputs["Distance"].default_value = 0.0003
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    if img:
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img)
        L.new(tc.outputs["UV"], t.inputs["Vector"])
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 0.0
        mx = N.new("ShaderNodeVectorMath"); mx.operation = "SCALE"; mx.inputs["Scale"].default_value = 0.42
        L.new(t.outputs["Color"], mx.inputs[0]); L.new(mx.outputs["Vector"], b.inputs["Base Color"])
    else:
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.85; mr.inputs["To Max"].default_value = 1.0
        L.new(nz.outputs["Fac"], mr.inputs["Value"])
        mx = N.new("ShaderNodeVectorMath"); mx.operation = "SCALE"
        mx.inputs[0].default_value = base
        L.new(mr.outputs["Result"], mx.inputs["Scale"])
        L.new(mx.outputs["Vector"], b.inputs["Base Color"])
    return m

def sheet(name, size, loc, rot_z, mat, curl=0.004):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(0, 0, rot_z))
    ob = bpy.context.object; ob.name = name; ob.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=24); bpy.ops.object.mode_set(mode="OBJECT")
    for v in ob.data.vertices:   # gentle lift toward the corners, like real paper
        u, w = v.co.x / (size[0] / 2), v.co.y / (size[1] / 2)
        v.co.z += curl * (u * u * w * w) + 0.0006 * math.sin(3 * u + 2 * w)
    so = ob.modifiers.new("t", "SOLIDIFY"); so.thickness = 0.0003
    ob.data.materials.append(mat)
    return ob

def tube(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts):
        p_.co = (*q, 1)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob)
    cu.materials.append(mat)
    return ob

chrome = dc3.mat_simple("chrome", (0.55, 0.55, 0.55), 0.18, 1.0, noise=0.1)
iron = dc3.mat_simple("iron", (0.025, 0.025, 0.027), 0.45, 0.6, noise=0.2)
brass = dc3.mat_simple("brass", (0.55, 0.36, 0.14), 0.32, 1.0, noise=0.2)
gold = dc3.mat_simple("gold", (0.80, 0.52, 0.18), 0.22, 1.0, noise=0.2)
roots = []

if SHOT == "K1":
    # ---- 1940s ribbon microphone (pill-shaped grille body on a U yoke, desk stand) ----
    MX, MY, ZC = 0.04, 0.05, 0.46
    grille = bpy.data.materials.new("grille"); grille.use_nodes = True
    N, L = grille.node_tree.nodes, grille.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.30, 0.30, 0.31, 1)
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.38
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 160
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.0008
    L.new(wv.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    # darker gaps between the ribs
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.05, 0.05, 0.05, 1); cr.color_ramp.elements[1].color = (0.34, 0.34, 0.35, 1)
    L.new(wv.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1, location=(MX, MY, ZC))
    body = bpy.context.object; body.name = "mic_body"; body.scale = (0.052, 0.036, 0.115)
    bpy.ops.object.transform_apply(scale=True)
    for v in body.data.vertices:   # superellipse profile: straight sides, rounded ends (1940s ribbon mic)
        z = max(-1.0, min(1.0, (v.co.z - ZC) / 0.115))
        cur = math.sqrt(max(0.0, 1 - z * z))
        if cur > 1e-4:
            k = (1 - abs(z) ** 3.2) ** (1 / 3.2) / cur
            v.co.x = MX + (v.co.x - MX) * k; v.co.y = MY + (v.co.y - MY) * k
    body.data.materials.append(grille); bpy.ops.object.shade_smooth()
    obs = [body]
    # chrome band around the middle + front badge
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.06, major_segments=64, minor_segments=12, location=(MX, MY, ZC))
    band = bpy.context.object; band.scale = (0.058, 0.041, 0.10); bpy.ops.object.transform_apply(scale=True)
    band.data.materials.append(chrome); bpy.ops.object.shade_smooth(); obs.append(band)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=0.004, location=(MX, MY - 0.040, ZC + 0.035), rotation=(math.pi / 2, 0, 0))
    badge = bpy.context.object; badge.scale = (0.020, 0.012, 1); bpy.ops.object.transform_apply(scale=True)
    badge.data.materials.append(dc3.mat_simple("badge", (0.02, 0.02, 0.025), 0.3, 0.2))
    bv = badge.modifiers.new("bv", "BEVEL"); bv.width = 0.001; bv.segments = 2; obs.append(badge)
    # U yoke: arms at the sides from body middle down, half-circle below
    YR = 0.066
    pts = [(MX - YR, MY, ZC), (MX - YR, MY, ZC - 0.10)]
    for k in range(1, 12):
        a = math.pi + math.pi * k / 12
        pts.append((MX + YR * math.cos(a), MY, ZC - 0.10 + YR * math.sin(a)))
    pts += [(MX + YR, MY, ZC - 0.10), (MX + YR, MY, ZC)]
    obs.append(tube("yoke", pts, 0.0045, chrome))
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.009, depth=0.014, location=(MX + sx * (YR - 0.006), MY, ZC), rotation=(0, math.pi / 2, 0))
        obs.append(bpy.context.object); obs[-1].data.materials.append(chrome)
    ybot = ZC - 0.10 - YR
    obs.append(dc3.cylinder("rod", (MX, MY, 0.012), (MX, MY, ybot), 0.0065, chrome, 16))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.085, depth=0.018, location=(MX, MY, 0.009))
    base = bpy.context.object; base.data.materials.append(iron)
    bv = base.modifiers.new("bv", "BEVEL"); bv.width = 0.006; bv.segments = 3; obs.append(base)
    # cable
    cp = [(MX, MY + 0.02, 0.01), (MX + 0.03, MY + 0.10, 0.004), (MX + 0.12, MY + 0.16, 0.004), (MX + 0.25, MY + 0.15, 0.004)]
    obs.append(tube("cable", cp, 0.0035, iron))
    roots.append(parent_all("MIC", obs))

    # ---- desk flag: brass pole + red/white cloth with a soft wave ----
    FX, FY = -0.20, 0.17
    fobs = [dc3.cylinder("pole", (FX, FY, 0.01), (FX, FY, 0.40), 0.0035, brass, 12)]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.009, location=(FX, FY, 0.405)); fobs.append(bpy.context.object); fobs[-1].data.materials.append(brass)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.045, depth=0.012, location=(FX, FY, 0.006))
    fobs.append(bpy.context.object); fobs[-1].data.materials.append(dc3.mat_simple("fbase", (0.06, 0.035, 0.02), 0.4))
    FW, FH = 0.21, 0.14
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    fl = bpy.context.object; fl.name = "flag"
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=30); bpy.ops.object.mode_set(mode="OBJECT")
    for v in fl.data.vertices:
        u = v.co.x + 0.5; w = v.co.y + 0.5            # u along the flag, w up
        x = FX + 0.004 + u * FW
        y = FY + 0.012 * math.sin(u * 7.0 + 0.6) * u + 0.0035 * math.sin(u * 17.0 + w * 2.0) * u - 0.004 * u * u
        z = 0.395 - FH + w * FH - 0.018 * u * u        # droops a little at the fly end
        v.co = (x, y, z)
    fm = bpy.data.materials.new("flagcloth"); fm.use_nodes = True
    N, L = fm.node_tree.nodes, fm.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55
    b.inputs["Sheen Weight"].default_value = 0.15; b.inputs["Roughness"].default_value = 0.75
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["UV"], sep.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    cr.color_ramp.elements[0].color = (0.40, 0.39, 0.37, 1)   # white half, kept off-white (rule 42)
    cr.color_ramp.elements[1].position = 0.5
    cr.color_ramp.elements[1].color = (0.30, 0.008, 0.014, 1) # red half (top)
    L.new(sep.outputs["Y"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], b.inputs["Base Color"])
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 900; L.new(tc.outputs["UV"], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; L.new(wv.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    fl.data.materials.append(fm); bpy.ops.object.shade_smooth()
    so = fl.modifiers.new("t", "SOLIDIFY"); so.thickness = 0.0008
    fobs.append(fl)
    roots.append(parent_all("FLAG", fobs))
    # papers on the table
    pm = paper_mat("paper")
    sheet("p1", (0.21, 0.297), (0.20, -0.12, 0.001), 0.35, pm)
    sheet("p2", (0.21, 0.297), (0.23, -0.10, 0.0016), 0.22, pm)
    cam = C.camera(lens=45)
    C.key_fit(cam, roots, [(1, (-0.16, -1.00, 0.40)), (N_FR, (-0.11, -0.86, 0.38))], margin=0.07, center_box=True, safe=SAFE)
else:
    # ---- K2: DC-3 drawing on aged paper ----
    bm = paper_mat("blueprint", img=os.path.join(HERE, "tex", "blueprint.png"))
    bp_ob = sheet("drawing", (0.60, 0.42), (0.0, 0.0, 0.001), math.radians(-6), bm, curl=0.006)
    pm = paper_mat("paper")
    sheet("under", (0.297, 0.21), (-0.24, 0.19, 0.0003), math.radians(14), pm, curl=0.0)
    # fountain pen
    pen = [dc3.cylinder("pen", (0.10, -0.15, 0.0085), (0.23, -0.09, 0.0085), 0.0065, dc3.mat_simple("bakelite", (0.02, 0.018, 0.016), 0.2), 24),
           dc3.cylinder("nib", (0.23, -0.09, 0.0085), (0.245, -0.083, 0.0065), 0.0035, brass, 12),
           dc3.cylinder("clip", (0.12, -0.145, 0.0153), (0.155, -0.129, 0.0153), 0.0012, brass, 8)]
    # a few gold coins near the corner
    for k in range(5):
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0115, depth=0.002,
            location=(-0.24 + rnd.uniform(-0.03, 0.03), -0.20 + rnd.uniform(-0.03, 0.03), 0.0025 + 0.0021 * (k % 3)),
            rotation=(rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(0, 6)))
        c_ = bpy.context.object; c_.data.materials.append(gold); pen.append(c_)
        bv = c_.modifiers.new("bv", "BEVEL"); bv.width = 0.0005; bv.segments = 2
    roots += [bp_ob] + pen
    cam = C.camera(lens=40)
    C.key_fit(cam, roots, [(1, (0.0, -0.40, 0.72)), (N_FR, (0.04, -0.34, 0.66))], margin=0.04, center_box=True, safe=SAFE)

C.set_linear(cam)
C.bounds_in_view(cam, roots, [1, N_FR // 2, N_FR], margin=0.02)
C.render(o, SHOT, 1, N_FR)
