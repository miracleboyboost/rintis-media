"""F1/G2: aerial of North Jakarta (Penjaringan: Muara Baru port, Pluit, Waduk Pluit), coast to the north (+y).
Layout approximated from the real map (port pier, reservoir, Pantai Mutiara, seawall line). Units: metres.
F1: seawall lights up as a cyan line; the land behind it tints blue = lower than the sea.
G2: clean-water pipes (glowing blue) spread from the south along the roads into the neighbourhoods."""
import math, random
import bpy, bmesh
import common as C
import jkt_lib as J

COAST = [(-5200, 180), (-4300, 260), (-3900, 120), (-3000, 60), (-2400, 40), (-2300, 820), (-1300, 860), (-1250, 60),
         (-420, 30), (-420, 1250), (420, 1250), (420, 0), (1300, -60), (2000, -260), (2600, -300), (3400, -380), (5200, -420)]
SEAWALL = [(-3950, 120), (-3000, 60), (-2400, 40), (-1250, 60), (-420, 30), (-420, 1250), (420, 1250), (420, 0), (1300, -60), (2000, -260), (2600, -300)]
WADUK = [(-1650, -1250), (-1300, -1180), (-900, -1230), (-700, -1330), (-620, -1700), (-660, -2100), (-900, -2180), (-1250, -2140), (-1600, -2220), (-1700, -1800)]
RIVERS = [[(-3900, 120), (-3800, -1200), (-3700, -3800)], [(-2400, 40), (-2350, -1200), (-2300, -4000)], [(1300, -60), (1250, -2200), (1200, -4200)],
          [(2600, -300), (2700, -2000), (2650, -4200)]]
ROADS_X = [-3300, -2900, -2000, -1100, -200, 700, 1700, 2300]
ROADS_Y = [-500, -900, -1600, -2600, -3200]


def poly_obj(name, pts, z, mat):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in pts]
    bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def inside(pt, poly):
    x, y = pt; c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def coast_y(x):
    for (x0, y0), (x1, y1) in zip(COAST, COAST[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return 0.0


def line_mesh(name, pts, width, z, mat):
    verts, faces = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l * width / 2, dx / l * width / 2
        verts += [(x + nx, y + ny, z), (x - nx, y - ny, z)]
    for i in range(len(pts) - 1):
        faces.append((i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2))
    return J.mesh_obj(name, verts, faces, mat)


def curve_line(name, pts, z, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts):
        sp.points[i].co = (x, y, z, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    o = J.link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat)
    return o


def build(sc, cam, SHOT, N, proj, world):
    from env_ph import hdri_world
    hdri_world("kloofendal_48d_partly_cloudy_puresky", sun_az=200, light=0.9, sun=3.4, cam_gradient=((58, 104, 170), (128, 160, 190)), bg_gain=1.0)
    sc.view_settings.exposure = -0.6
    sea = J.sea_water(size=20000, wave=0.12, scale=0.08)
    sea.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.22
    # land: everything south of the coast polyline
    land_pts = [(-30000, 200)] + COAST + [(30000, -420), (30000, -30000), (-30000, -30000)]
    landm = J.flat("landA", (86, 84, 76), 0.95)
    poly_obj("landA", land_pts, 1.0, landm)
    water = J.flat("waduk", (44, 58, 50), 0.08)
    poly_obj("waduk", WADUK, 1.09, water)
    for i, r in enumerate(RIVERS):
        line_mesh(f"river{i}", r, 45, 1.04, water)
    road = J.flat("roadA", (58, 58, 58), 0.85)
    for x in ROADS_X:
        line_mesh(f"rx{x}", [(x, -5800), (x, coast_y(x) - 60)], 22, 1.06, road)
    for y in ROADS_Y:
        line_mesh(f"ry{y}", [(-5000, y), (5000, y)], 24 if y != -2600 else 48, 1.06, road)

    def blocked(x, y):
        if y > coast_y(x) - 40:
            return True
        if inside((x, y), WADUK):
            return True
        if -440 < x < 440 and y > -20:
            return True
        if any(abs(x - rx) < 24 for rx in ROADS_X) or any(abs(y - ry) < 26 for ry in ROADS_Y):
            return True
        for r in RIVERS:
            if abs(x - r[0][0]) < 60 and y < r[0][1]:
                return True
        return False
    # dense low-rise roofs (each box = a cluster of houses seen from 600 m)
    J.kampung((-5000, 3600, -5600, 1240), 1.0, 90000, seed=31, size=(9, 15), storeys=(1, 2), grid=(17, 19), avoid=blocked, name="kampungA")
    # port pier buildings + Pantai Mutiara villas
    r = random.Random(4)
    for i in range(60):
        x, y = r.uniform(-380, 380), r.uniform(80, 1200)
        J.box(f"pier{i}", (x, y, 6), (r.uniform(20, 60), r.uniform(15, 40), r.uniform(6, 14)), J.flat("pierb", (120, 116, 108), 0.8))
    # Pluit / Pantai Mutiara / Green Bay high-rises
    towers = [(-2050, -300), (-1980, -380), (-1900, -300), (-1820, -380), (-2150, 600), (-1700, 650), (-1500, 400),
              (-1200, -700), (-1100, -800), (-1000, -650), (-1350, -900), (-300, -1100), (-150, -1300), (600, -1500),
              (-2600, -1800), (-2500, -2000), (900, -2900), (1500, -3300), (-800, -3500), (200, -4200)]
    for i, (x, y) in enumerate(towers):
        J.flats_block((x, y, 1.0), r.uniform(28, 40), r.uniform(28, 40), r.randint(20, 48), rot=r.uniform(-0.3, 0.3),
                      col=(116, 124, 130), name=f"towerA{i}")
    for k, x in enumerate((1500, 1560, 1620)):
        J.gantry_crane((x, -140, 1.0), rot=math.radians(-6), h=40)
    # boats in the port basin and bay
    for k in range(40):
        J.boat((r.uniform(-900, 900), r.uniform(1300, 2600), 0.0), rot=r.uniform(0, 6.28), L=r.uniform(12, 25), col=r.choice([(40, 92, 120), (150, 60, 44), (52, 110, 80)]), seed=100 + k)
    # seawall: concrete band + emissive cyan top line (lights up)
    J.seawall(SEAWALL, top=4.0, bottom=-3.0, thick=9.0, name="tanggulA")
    gm = J.flat("wallglow", (10, 30, 34), 0.5, emit=(40, 230, 255), emit_str=0.0)
    glow = curve_line("wallglowline", SEAWALL, 5.5, 7.0, gm)
    e = gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    if SHOT == "F1":
        e.default_value = 0.0; e.keyframe_insert("default_value", frame=10)
        e.default_value = 9.0; e.keyframe_insert("default_value", frame=40)
        glow.data.bevel_factor_end = 0.0; glow.data.keyframe_insert("bevel_factor_end", frame=8)
        glow.data.bevel_factor_end = 1.0; glow.data.keyframe_insert("bevel_factor_end", frame=60)
    else:
        e.default_value = 6.0
    # lower-than-sea zone: tint ground + roofs blue inside the band behind the wall (keyed value)
    zone = bpy.data.materials.new("zone_val")
    for m in (bpy.data.materials["kampung"], landm):
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
        geo = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -2900; mr.inputs["From Max"].default_value = -2500
        nt.links.new(sp.outputs["Y"], mr.inputs["Value"])
        val = nt.nodes.new("ShaderNodeValue"); val.name = "zone"; val.outputs[0].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; nt.links.new(mr.outputs["Result"], mul.inputs[0]); nt.links.new(val.outputs[0], mul.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MIX"
        mx.inputs[7].default_value = (*J.lin((60, 150, 200)), 1)
        if src:
            nt.links.new(src, mx.inputs[6])
        else:
            mx.inputs[6].default_value = b.inputs["Base Color"].default_value
        nt.links.new(mul.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
        v = val.outputs[0]
        if SHOT == "F1":
            v.default_value = 0.0; v.keyframe_insert("default_value", frame=70)
            v.default_value = 0.36; v.keyframe_insert("default_value", frame=120)
        else:
            v.default_value = 0.0
    proj(tanggul=(-1250, 60, 6), muarabaru=(0, 600, 10), waduk=(-1150, -1700, 2), pluit=(-1100, -700, 60), laut=(-800, 1800, 0))
    if SHOT == "G2":
        # clean water mains from the south (treatment plant off-frame) branching along the roads
        pm = J.flat("pipeglow", (10, 30, 50), 0.5, emit=(60, 170, 255), emit_str=7.0)
        lines = []
        for x in ROADS_X:
            lines.append([(x, -5800), (x, coast_y(x) - 80)])
        for y in ROADS_Y:
            lines.append([(-5000, y), (5000, y)])
        rr = random.Random(9)
        for k in range(160):  # small branches into blocks
            x0 = rr.choice(ROADS_X); y0 = rr.uniform(-5000, -200)
            if y0 > coast_y(x0) - 100:
                continue
            dx = rr.choice((-1, 1)) * rr.uniform(150, 420)
            lines.append([(x0, y0), (x0 + dx, y0)])
        for i, pts in enumerate(lines):
            c = curve_line(f"pipe{i}", pts, 3.0, 3.5 if i < len(ROADS_X) + len(ROADS_Y) else 2.0, pm)
            # order: mains first, branches later
            f0 = 1 + (0 if i < len(ROADS_X) else (10 if i < len(ROADS_X) + len(ROADS_Y) else 20 + (i % 30)))
            c.data.bevel_factor_end = 0.0; c.data.keyframe_insert("bevel_factor_end", frame=f0)
            c.data.bevel_factor_end = 1.0; c.data.keyframe_insert("bevel_factor_end", frame=min(N, f0 + 40))
    cam.data.lens = 28
    if SHOT == "F1":
        # from above Pluit looking north over the coast: tinted city in front, glowing wall, open sea to the horizon
        C.key_cam(cam, [(1, (-1900, -3900, 1500), (-900, -200, 0)), (N, (-1300, -3600, 1300), (-700, -100, 0))])
    else:
        C.key_cam(cam, [(1, (-600, -5400, 1500), (-300, -1200, 0)), (N, (-500, -5000, 1350), (-300, -1000, 0))])
