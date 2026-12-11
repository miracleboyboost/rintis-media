"""#10 preview stills. run: python prev.py -- shot=P1 engine=CYCLES res=0.5 samples=32
 P1 aerial: real Jakarta (Overture/OSM) from the south over Monas toward the bay, red flood points (2012)
 P2 Ciliwung cross-section (Kampung Pulo before normalisation)
 P3 culvert in front of Balai Kota (Jl. Medan Merdeka Selatan): pasukan oranye pull cable skins"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import numpy as np
import common as C
from env_ph import hdri_world, pbr
import jkt_lib as J

o = C.args()
SHOT = o.get("shot", "P1")
sc = C.reset(o)
sc.frame_start = sc.frame_end = 1
sc.cycles.max_bounces = 4
try:
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
except Exception:
    pass
sc.render.use_motion_blur = False
DAY = "kloofendal_48d_partly_cloudy_puresky"


def sample_tris(v, f, n, rnd, weight=None):
    a = v[f[:, 1]] - v[f[:, 0]]; b = v[f[:, 2]] - v[f[:, 0]]
    area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    w = area if weight is None else area * weight
    idx = rnd.choice(len(f), size=n, p=w / w.sum())
    r1 = rnd.random(n); r2 = rnd.random(n); s = np.sqrt(r1)
    p = v[f[idx, 0]] * (1 - s)[:, None] + v[f[idx, 1]] * (s * (1 - r2))[:, None] + v[f[idx, 2]] * (s * r2)[:, None]
    return p


if SHOT == "P1":
    import city
    d = np.load(os.path.join(city.DATA, "jkt_north.npz"))
    hdri_world(DAY, sun_az=130, light=0.9, sun=3.6, backplate=True, bg_gain=0.6)
    sc.view_settings.exposure = float(o.get("exposure", -0.55))
    rnd = np.random.default_rng(4)
    # base ground (everything between buildings/roads): packed earth + concrete yards
    gm = pbr("ground", "dirty_concrete", scale=30.0, tint=(0.62, 0.58, 0.52), macro=0.35)
    J.mesh_obj("ground", [(-40000, -30000, -0.2), (40000, -30000, -0.2), (40000, 60000, -0.2), (-40000, 60000, -0.2)], [(0, 1, 2, 3)], gm)
    asph = pbr("asphalt", "asphalt_02", scale=12.0, tint=(0.55, 0.55, 0.55), macro=0.2)
    city.tri_mesh("road_minor", d["road_minor_v"], d["road_minor_f"], 0.05, asph)
    city.tri_mesh("road_major", d["road_major_v"], d["road_major_f"], 0.1, asph)
    grass = pbr("grass", "aerial_grass_rock", scale=25.0, tint=(0.58, 0.82, 0.46), macro=0.3)
    city.tri_mesh("green", d["green_v"], d["green_f"], 0.15, grass)
    city.tri_mesh("water", d["water_v"], d["water_f"], 0.2, city.water_mat((66, 60, 42), 0.04, 1.5, "river"))
    sea = city.water_mat((34, 50, 56), 0.05, 0.6, "sea")
    sea.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32
    city.tri_mesh("sea", d["sea_v"], d["sea_f"], 0.0, sea)
    # open sea beyond the data box (Teluk Jakarta to the horizon)
    J.mesh_obj("sea_far", [(-40000, 10990, -0.05), (40000, 10990, -0.05), (40000, 60000, -0.05), (-40000, 60000, -0.05)], [(0, 1, 2, 3)], sea)
    # buildings (drop the Overture footprint of Monas itself; the model replaces it)
    city.buildings(d, keep=lambda x, y: x * x + y * y > 70 ** 2)
    city.monas()
    # Monas plaza: paved square + radial paths (no trees on it)
    plaza = pbr("plaza", "concrete_floor_02", scale=8.0, tint=(0.72, 0.70, 0.66), macro=0.15)
    J.box("plaza", (0, 0, 0.18), (150, 150, 0.1), plaza)
    for ang in (0, math.pi / 2):
        J.box("path", (0, 0, 0.17), (12, 820, 0.08), plaza, ang)
    # trees: parks (Medan Merdeka is full of trees) + street trees along minor roads
    can = city.tree_lib()
    tp = sample_tris(d["green_v"], d["green_f"], 38000, rnd)
    rp = sample_tris(d["road_minor_v"], d["road_minor_f"], 90000, rnd)
    rp += rnd.normal(0, 5.0, rp.shape)
    pts = np.r_[tp, rp]
    pts = pts[(np.maximum(np.abs(pts[:, 0]), np.abs(pts[:, 1])) > 80) & ((np.abs(pts[:, 0]) > 9) | (np.abs(pts[:, 1]) > 420)) & ((np.abs(pts[:, 1]) > 9) | (np.abs(pts[:, 0]) > 420))]
    city.scatter_trees(can, np.c_[pts, np.full(len(pts), 2.5)], (3.0, 6.5))
    # flood points (2012: ~2.200 across the city; ~700 in this box). They sit on streets, more in the low north
    # and along rivers. Illustrative positions, not a map of the real list.
    fv = d["road_minor_v"]; ff = d["road_minor_f"]
    cy = fv[ff].mean(1)[:, 1]
    wgt = np.clip(0.35 + (cy + 4500) / 9000.0, 0.2, 2.0)
    fp = sample_tris(fv, ff, 700, rnd, wgt)
    red = J.flat("flood_red", (20, 2, 2), 0.5, emit=(255, 40, 30), emit_str=7.0)
    pud = city.water_mat((48, 44, 34), 0.05, 0.3, "puddle")
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
    me = bpy.data.meshes.new("dome"); bm.to_mesh(me); bm.free(); me.materials.append(red)
    dome = bpy.data.objects.new("dome", me); bpy.data.collections["treelib"].objects.link(dome)
    discm = bpy.data.meshes.new("disc")
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=20, radius=1.0); bm.to_mesh(discm); bm.free()
    discm.materials.append(pud)
    disc = bpy.data.objects.new("disc", discm); bpy.data.collections["treelib"].objects.link(disc)
    city.scatter_trees(dome, np.c_[fp, np.full(len(fp), 0.3)], (14.0, 18.0), seed=3).name = "flood_dome"
    city.scatter_trees(disc, np.c_[fp, np.full(len(fp), 0.25)], (35.0, 60.0), seed=4).name = "flood_pud"
    bpy.data.collections["treelib"].hide_render = True
    cam = C.camera("Cam", lens=float(o.get("lens", 24)))
    cam.location = (-150, -950, 640)
    C.look_at(cam, (40, 760, 0))

def extrude_xz(name, poly, y0, y1, mat):
    """polygon in the xz plane extruded along y (section prism)."""
    import bmesh
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in poly]
    b = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new(name, me)); ob.data.materials.append(mat)
    return ob


def cable_curves(name, paths, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 2
    for pts in paths:
        sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1)
        sp.use_endpoint_u = True; sp.order_u = 3
    ob = J.link(bpy.data.objects.new(name, cu)); ob.data.materials.append(mat)
    return ob


if SHOT == "P2":
    # Ciliwung at Kampung Pulo before normalisation: narrow brown river, houses to the water's edge, mud on the bed
    hdri_world(DAY, sun_az=215, light=0.9, sun=3.4, backplate=True, bg_gain=0.6)
    sc.view_settings.exposure = float(o.get("exposure", -0.5))
    rnd = random.Random(2)
    L_ = 160.0
    def xl(z):  # left bank line of the narrowed channel (16 m at the top, ~11 m at the bed)
        return -8.0 + (-z) * 0.5
    ZB = -24.0
    layers = [("topsoil", 0.0, -1.8, "excavated_soil_wall", (0.80, 0.66, 0.50)), ("clay", -1.8, -9.0, "brown_mud_dry", (0.62, 0.56, 0.48)),
              ("sand", -9.0, -15.0, "excavated_soil_wall", (0.92, 0.80, 0.60)), ("clay2", -15.0, ZB, "brown_mud_dry", (0.55, 0.50, 0.44))]
    for nm, zt, zb, tex, tint in layers:
        m = pbr("L_" + nm, tex, scale=4.0, tint=tint, macro=0.25, box=True)
        if zb >= -5.0:
            extrude_xz(nm + "_l", [(-80, zt), (xl(zt), zt), (xl(zb), zb), (-80, zb)][::-1], 0, L_, m)
            extrude_xz(nm + "_r", [(-xl(zt), zt), (80, zt), (80, zb), (-xl(zb), zb)][::-1], 0, L_, m)
        elif zt > -5.0:
            extrude_xz(nm + "_l", [(-80, zt), (xl(zt), zt), (xl(-5), -5), (-80, -5)][::-1], 0, L_, m)
            extrude_xz(nm + "_r", [(-xl(zt), zt), (80, zt), (80, -5), (-xl(-5), -5)][::-1], 0, L_, m)
            extrude_xz(nm + "_b", [(-80, -5), (80, -5), (80, zb), (-80, zb)], 0, L_, m)
        else:
            extrude_xz(nm, [(-80, zt), (80, zt), (80, zb), (-80, zb)], 0, L_, m)
    seam = J.flat("seam", (36, 30, 26), 0.9)
    for z in (-1.8, -9.0, -15.0):
        if z > -5:
            for sgn in (-1, 1):
                x0, x1 = (-80, xl(z)) if sgn < 0 else (-xl(z), 80)
                J.box("seam", ((x0 + x1) / 2, -0.01, z), (x1 - x0, 0.02, 0.06), seam)
        else:
            J.box("seam", (0, -0.01, z), (160, 0.02, 0.06), seam)
    # thick mud on the bed with trash in it, murky brown water above
    mud = pbr("mud", "brown_mud_dry", scale=2.0, tint=(0.40, 0.34, 0.28), rough_add=-0.35, macro=0.3, box=True)
    extrude_xz("mud", [(xl(-3.0), -3.0), (-xl(-3.0), -3.0), (-xl(-5), -5), (xl(-5), -5)][::-1], 0, L_, mud)
    wat = bpy.data.materials.new("riverwater"); wat.use_nodes = True
    N, Ln = wat.node_tree.nodes, wat.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.3
    try:
        b.inputs["Specular IOR Level"].default_value = 0.08
    except Exception:
        pass
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 8
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; Ln.new(nz.outputs["Fac"], bp.inputs["Height"]); Ln.new(bp.outputs["Normal"], b.inputs["Normal"])
    gr = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); Ln.new(gr.outputs["Object"], sp.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -3.0; mr.inputs["From Max"].default_value = -1.2
    Ln.new(sp.outputs["Z"], mr.inputs["Value"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*J.lin((58, 48, 32), ), 1); rp.color_ramp.elements[1].color = (*J.lin((104, 88, 58)), 1)
    Ln.new(mr.outputs["Result"], rp.inputs["Fac"])
    wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 0.25; Ln.new(gr.outputs["Object"], wn.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
    Ln.new(rp.outputs["Color"], mx.inputs[6]); Ln.new(wn.outputs["Color"], mx.inputs[7]); Ln.new(mx.outputs[2], b.inputs["Base Color"])
    extrude_xz("water", [(xl(-1.2), -1.2), (-xl(-1.2), -1.2), (-xl(-3.0), -3.0), (xl(-3.0), -3.0)][::-1], 0, L_, wat)
    # trash: floating plastic + styrofoam + embedded in the mud face
    # trash like the real photos: clumps of plastic bags / styrofoam / bottles, mostly muted, gathered along the banks
    tcols = [(120, 116, 106), (150, 146, 136), (60, 60, 58), (36, 36, 38), (110, 50, 44), (50, 70, 100), (130, 120, 80), (90, 100, 70)]
    tmats = [J.flat("tr%d" % i, c, 0.55) for i, c in enumerate(tcols)]
    import bmesh
    def blob(name, loc, size, mat):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= size[0] * rnd.uniform(0.7, 1.3); v.co.y *= size[1] * rnd.uniform(0.7, 1.3); v.co.z *= size[2]
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = J.link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_euler = (0, 0, rnd.uniform(0, 3)); me.materials.append(mat)
        return ob
    clumps = [(rnd.choice((-1, 1)) * rnd.uniform(4.0, 6.3), rnd.uniform(0.5, 110)) for _ in range(40)] + [(rnd.uniform(-3, 3), rnd.uniform(5, 110)) for _ in range(8)]
    for cx, cy in clumps:
        for k in range(rnd.randint(6, 18)):
            x = cx + rnd.gauss(0, 0.6); y = cy + rnd.gauss(0, 1.2)
            if abs(x) > -xl(-1.2) - 0.2: continue
            sz = rnd.uniform(0.12, 0.35)
            blob("trash", (x, y, -1.2), (sz, sz * rnd.uniform(0.6, 1.4), 0.05), rnd.choice(tmats))
    for i in range(60):
        z = rnd.uniform(-4.85, -3.1); x = rnd.uniform(xl(z) + 0.3, -xl(z) - 0.3)
        blob("trash_m", (x, 0.0, z), (rnd.uniform(0.08, 0.25), 0.08, rnd.uniform(0.03, 0.08)), rnd.choice(tmats))
    # bank tops: concrete alleys
    yard = pbr("yard", "dirty_concrete", scale=5.0, tint=(0.62, 0.58, 0.52), macro=0.3)
    for sgn in (-1, 1):
        J.box("bank_top", (sgn * 44, L_ / 2, 0.02), (72, L_, 0.04), yard)
    import kampung2 as K
    K.row(-8.0, +1, 0.6, L_ - 2, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6)
    K.row(8.0, -1, 0.6, L_ - 2, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6)
    # trees between houses, far kampung of Kampung Melayu beyond the bend (no towers: low-rise like the real photos)
    import city
    can = city.tree_lib()
    tp = [(rnd.choice((-1, 1)) * rnd.uniform(14, 60), rnd.uniform(8, L_), rnd.uniform(7, 10)) for _ in range(50)]
    city.scatter_trees(can, tp, (2.5, 4.0))
    J.kampung((-260, 260, L_ - 2, L_ + 400), 0.0, 2600, seed=9, size=(4, 7), storeys=(1, 3), name="far")
    J.mesh_obj("far_ground", [(-600, L_ - 2, -0.05), (600, L_ - 2, -0.05), (600, 1200, -0.05), (-600, 1200, -0.05)], [(0, 1, 2, 3)], yard)
    tp2 = [(rnd.uniform(-250, 250), rnd.uniform(L_, L_ + 380), 6.0) for _ in range(400)]
    city.scatter_trees(can, tp2, (3.0, 5.5), seed=7)
    for x, y, f in ((-150, 700, 9), (120, 820, 12), (260, 760, 7)):
        J.flats_block((x, y, 0), 40, 18, f, col=(146, 140, 130), name="midrise")
    bpy.data.collections["treelib"].hide_render = True
    cam = C.camera("Cam", lens=float(o.get("lens", 22)))
    cam.location = (1.0, -30, 10.0)
    C.look_at(cam, (0, 28, -2.5))

elif SHOT == "P3":
    # Jl. Medan Merdeka Selatan, in front of Balai Kota (2016): culvert under the pavement choked with cable skins;
    # pasukan oranye (PPSU) pull them out through an opened inspection hole and pile them on the pavement.
    hdri_world(DAY, sun_az=200, light=0.9, sun=3.4, backplate=True, bg_gain=0.6)
    sc.view_settings.exposure = float(o.get("exposure", -0.5))
    rnd = random.Random(5)
    soil = pbr("soil", "excavated_soil_wall", scale=2.0, tint=(0.78, 0.66, 0.52), macro=0.25, box=True)
    conc = pbr("culvert", "concrete_wall_008", scale=1.5, tint=(0.62, 0.62, 0.6), macro=0.2, box=True)
    pave = pbr("pave", "concrete_floor_02", scale=1.5, tint=(0.66, 0.64, 0.6), macro=0.25)
    asph = pbr("asph", "asphalt_02", scale=3.0, tint=(0.5, 0.5, 0.5), macro=0.2)
    X = 14.0
    # culvert box (inner 1.2 x 1.2) under the pavement, along x; section plane y=0 cuts its front wall away
    ci_y0, ci_y1, ci_z0, ci_z1 = 0.0, 1.2, -1.75, -0.55
    extrude_xz("soil_l", [(-X, 0), (X, 0), (X, -2.6), (-X, -2.6)], 0, 0.001, soil).hide_render = True
    # soil around the culvert: below, behind, above
    J.box("soil_below", (0, 2.0, -4.2), (2 * X, 4.0, 4.8), soil)
    J.box("seam_cv", (0, -0.005, -1.95), (2 * X, 0.01, 0.04), J.flat("seam", (36, 30, 26), 0.9))
    J.box("soil_behind", (0, 2.75, -1.15), (2 * X, 2.5, 1.3), soil)
    J.box("soil_top", (0, 2.0, -0.33), (2 * X, 4.0, 0.44), soil)
    J.box("cv_floor", (0, 0.7, ci_z0 - 0.1), (2 * X, 1.4, 0.2), conc)
    J.box("cv_back", (0, ci_y1 + 0.1, (ci_z0 + ci_z1) / 2), (2 * X, 0.2, ci_z1 - ci_z0), conc)
    J.box("cv_top", (0, 0.7, ci_z1 + 0.1), (2 * X, 1.4, 0.2), conc)
    J.box("pavement", (0, 2.0, -0.05), (2 * X, 4.0, 0.1), pave)
    J.box("curb", (0, 4.05, -0.02), (2 * X, 0.2, 0.2), J.flat("curbc", (120, 118, 112), 0.7))
    J.box("road", (0, 9.0, -0.15), (60, 10, 0.1), asph)
    # opened inspection hole in the pavement at x=-1.0
    for b_ in list(bpy.data.objects):
        pass
    hole = J.box("hole_cut", (-1.0, 0.6, -0.3), (1.0, 0.8, 1.0))
    for nm in ("pavement", "soil_top", "cv_top"):
        J.boolean_diff(bpy.data.objects[nm], [J.box("hc", (-1.0, 0.6, -0.3), (1.0, 0.8, 1.0))])
    bpy.data.objects.remove(hole, do_unlink=True)
    lid = J.box("lid", (0.4, 2.6, 0.02), (1.0, 0.8, 0.08), conc, 0.3)
    # cable skins: black/grey sheaths packed in the culvert
    cab = J.flat("cable", (22, 22, 24), 0.45)
    cab2 = J.flat("cable2", (48, 48, 50), 0.5)
    paths = []
    for i in range(320):
        y = rnd.uniform(0.08, 1.12); z = ci_z0 + 0.05 + 1.08 * rnd.random() ** 0.45
        pts = []; x = -X + rnd.uniform(-1, 1)
        while x < X:
            pts.append((x, min(1.15, max(0.05, y + rnd.uniform(-0.25, 0.25))), min(ci_z1 - 0.04, max(ci_z0 + 0.03, z + rnd.uniform(-0.22, 0.22)))))
            x += rnd.uniform(0.6, 1.6)
        paths.append(pts)
    cable_curves("cables_a", paths[:160], 0.014, cab)
    cable_curves("cables_b", paths[160:250], 0.022, cab2)
    cable_curves("cables_c", paths[250:], 0.03, cab)
    # bundle being pulled up out of the hole to the worker's hands
    pull = []
    for i in range(22):
        pull.append([(-1.0 + rnd.uniform(-0.3, 0.3), 0.6 + rnd.uniform(-0.25, 0.25), -1.2), (-1.0 + rnd.uniform(-0.15, 0.15), 0.55, -0.2),
                     (-0.95, 0.6, 0.35), (-0.78 + rnd.uniform(-0.04, 0.04), 0.72 + rnd.uniform(-0.04, 0.04), 0.78 + rnd.uniform(-0.03, 0.03))])
    cable_curves("cables_pull", pull, 0.016, cab)
    # pile of pulled cable on the pavement
    heap = []
    for i in range(140):
        cx, cy = 2.8 + rnd.uniform(-0.9, 0.9), 2.2 + rnd.uniform(-0.6, 0.6)
        pts = [(cx + rnd.uniform(-0.8, 0.8), cy + rnd.uniform(-0.6, 0.6), rnd.uniform(0.02, 0.5) * (1 - abs(cx - 2.8) / 1.2)) for _ in range(5)]
        heap.append(pts)
    cable_curves("cables_heap", heap, 0.018, cab)
    # pasukan oranye
    import people as P, mh_human as H
    orange = (0.62, 0.16, 0.02)
    crew = []
    for i, (loc, rz, hands) in enumerate([((-0.3, 1.15, 0), math.radians(-55), [(-0.76, 0.66, 0.8), (-0.8, 0.8, 0.76)]),
                                           ((1.5, 1.6, 0), math.radians(37), [(1.72, 1.2, 0.95), (1.95, 1.38, 0.95)]),
                                           ((3.2, 2.9, 0), math.radians(-25), [(3.05, 2.5, 0.78), (3.32, 2.46, 0.76)])]):
        arm, parts = H.build_person("ppsu%d" % i, age=rnd.randint(24, 48), weight=rnd.uniform(0.35, 0.55), muscle=0.65,
                                    tone=(0.27 + rnd.uniform(-0.03, 0.02), 0.15, 0.085), height=rnd.uniform(1.6, 1.7), outfit="shirt",
                                    shirt_color=orange, trouser_color=orange, tie=False, hair="black", cap=orange, location=loc, rot_z=rz)
        P.reach(arm, "L", hands[0]); P.reach(arm, "R", hands[1])
        crew.append(arm)
    # Balai Kota (old building): two-storey colonial front with a columned porch, red-tile hipped roof, behind a fence
    wall = J.flat("bk_wall", (178, 174, 164), 0.7)
    win = J.flat("bk_win", (34, 40, 44), 0.2)
    roof = pbr("bk_roof", "box_profile_metal_sheet", scale=1.0, tint=(0.55, 0.22, 0.14), macro=0.2)
    by = 22.0
    J.box("bk_body", (0, by + 6, 5.0), (44, 12, 10), wall)
    for k in range(-10, 11):
        if abs(k) < 3: continue
        for zz in (2.2, 6.6):
            J.box("bk_w", (k * 2.0, by - 0.02, zz), (1.0, 0.06, 2.0), win)
    # open portico: steps, six columns, entablature + roof; dark doorway and windows behind
    J.box("bk_steps", (0, by - 3.0, 0.3), (12.5, 6, 0.6), J.flat("bk_step", (140, 136, 128), 0.8))
    for k in range(6):
        J.cyl("bk_col", (-5.0 + 2.0 * k, by - 5.4, 4.0), 0.36, 6.8, wall, 24)
        J.box("bk_colcap", (-5.0 + 2.0 * k, by - 5.4, 7.5), (0.9, 0.9, 0.3), wall)
    J.box("bk_ent", (0, by - 3.0, 8.15), (12.6, 6.4, 1.0), wall)
    J.box("bk_door", (0, by - 0.03, 2.4), (2.4, 0.08, 3.6), J.flat("bk_doorm", (60, 40, 26), 0.5))
    for xx in (-3.2, 3.2):
        J.box("bk_pw", (xx, by - 0.03, 2.6), (1.2, 0.08, 2.4), win)
        J.box("bk_pw", (xx, by - 0.03, 6.4), (1.2, 0.08, 1.8), win)
    # hipped roofs
    import bmesh
    def hip(name, cx, cy, w, d, z, h, mat):
        bm = bmesh.new()
        a = [bm.verts.new((cx + sx * w / 2, cy + sy * d / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t0 = bm.verts.new((cx - w / 2 + d / 2, cy, z + h)); t1 = bm.verts.new((cx + w / 2 - d / 2, cy, z + h))
        bm.faces.new((a[0], a[1], t1, t0)); bm.faces.new((a[2], a[3], t0, t1)); bm.faces.new((a[3], a[0], t0)); bm.faces.new((a[1], a[2], t1))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = J.link(bpy.data.objects.new(name, me)); ob.data.materials.append(mat); return ob
    hip("bk_roof", 0, by + 6, 45, 13, 10, 4.0, roof)
    hip("bk_proof", 0, by - 3.0, 13, 7, 9.2, 2.6, roof)
    # Gedung Balai Kota tower behind (blok G) + fence + trees
    J.flats_block((-8, by + 40, 0), 30, 22, 24, col=(150, 150, 146), name="blokG")
    fence = J.flat("fence", (26, 28, 26), 0.4, metal=0.6)
    J.box("fence_base", (0, 4.7, 0.25), (60, 0.35, 0.5), wall)
    for k in range(-120, 121):
        J.box("bar", (k * 0.25, 4.7, 1.1), (0.03, 0.03, 1.4), fence)
    J.box("fence_top", (0, 4.7, 1.8), (60, 0.05, 0.05), fence)
    lawn = pbr("lawn", "grass_path_2", scale=4.0, tint=(0.8, 0.9, 0.7), macro=0.2)
    J.box("lawn", (0, 12, -0.04), (80, 16, 0.05), lawn)
    J.box("yard_road", (0, by - 9, -0.02), (10, 4, 0.05), asph)
    import city
    from env_ph import gltf_collection, instance
    for k, (x, y, sc_) in enumerate([(-15, 11, 1.6), (15, 10, 1.7), (-25, 16, 1.9), (24, 15, 1.8), (-36, 20, 2.0), (35, 19, 2.0)]):
        instance(gltf_collection("island_tree_0%d" % (1 + k % 3)), (x, y, 0), k * 1.3, sc_)
    # coil of cable carried by worker 2, strand from the heap to worker 3
    drape = []
    for i in range(14):
        sag = rnd.uniform(0.25, 0.55)
        drape.append([(1.62 + rnd.uniform(-0.15, 0.1), 1.12, 0.96), (1.75, 1.15 + rnd.uniform(-0.05, 0.05), 0.95 - sag), (1.9, 1.3, 0.95 - sag * 0.9),
                      (2.02 + rnd.uniform(-0.05, 0.1), 1.42, 0.96)])
        drape.append([(1.62, 1.12, 0.96), (1.55 + rnd.uniform(-0.1, 0.1), 1.0, 0.95 - sag * 1.2), (1.6, 0.95, 0.4 - sag * 0.4)])
    cable_curves("cables_drape", drape, 0.016, cab)
    cable_curves("cables_strand", [[(2.6, 2.3, 0.1), (2.9, 2.4, 0.4), (3.1, 2.48, 0.74), (3.35, 2.45, 0.74)] for _ in range(1)], 0.02, cab)
    J.mesh_obj("bg_ground", [(-300, 3.9, -0.2), (300, 3.9, -0.2), (300, 600, -0.2), (-300, 600, -0.2)], [(0, 1, 2, 3)], lawn)
    cam = C.camera("Cam", lens=float(o.get("lens", 20)))
    cam.location = (1.0, -8.0, 1.9)
    C.look_at(cam, (1.0, 6.0, 0.6))

C.render(o, SHOT, 1, 1, stills=["1"])
