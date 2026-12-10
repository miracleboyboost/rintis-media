"""#09 set: Husein Sastranegara / IPTN Bandung (runway along X, apron + hangars at +Y, mountains all round, city).
Used by shots A (1995 hangar -> first flight), B (flight, fly-by-wire, crisis sky), E (hangar dark, layoffs), G (2017 N219).
"""
import math, random, os
import bpy, bmesh, mathutils
import numpy as np
import common as C
import env_ph as E
import jkt_lib as J
import n250 as A

RW_L, RW_W = 2250.0, 45.0
HANGAR = dict(cx=0.0, y0=255.0, w=84.0, d=72.0, h=20.0, door_w=70.0, door_h=14.0)
APRON = (-170.0, 210.0, 120.0, 255.0)


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def mat_flat(name, rgb, rough=0.8, metal=0.0, emit=None, es=0.0):
    return J.flat(name, rgb, rough, metal, emit, es)


def plane(name, x0, x1, y0, y1, z, mat):
    o = J.mesh_obj(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat)
    return o


def mat_paint_line():
    m = bpy.data.materials.new("rw_paint"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*lin((120, 120, 116)), 1); rp.color_ramp.elements[1].color = (*lin((196, 196, 190)), 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    return m


def ground_mats():
    grass = E.pbr("airfield_grass", "aerial_grass_rock", 14.0, tint=(0.62, 0.86, 0.48), macro=0.4)
    asphalt = E.pbr("runway_asphalt", "asphalt_02", 5.0, tint=(0.62, 0.62, 0.6), macro=0.3)
    apron = desat(E.pbr("apron_conc", "concrete_floor_02", 6.0, macro=0.3), (150, 150, 146))
    return grass, asphalt, apron


def mat_city_ground():
    """far ground seen from the air: mix of roofs (terracotta/grey), trees, streets"""
    m = bpy.data.materials.new("city_ground"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 0.09
    L.new(tc.outputs["Object"], v.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); cr = rp.color_ramp
    cols = [(0.0, (92, 52, 38)), (0.25, (120, 68, 46)), (0.45, (88, 86, 80)), (0.62, (52, 70, 34)), (0.8, (40, 58, 28)), (1.0, (110, 104, 92))]
    cr.elements[0].position, cr.elements[0].color = cols[0][0], (*lin(cols[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = cols[-1][0], (*lin(cols[-1][1]), 1)
    for p, c in cols[1:-1]:
        e = cr.elements.new(p); e.color = (*lin(c), 1)
    cr.interpolation = "CONSTANT"
    L.new(v.outputs["Color"], rp.inputs["Fac"]) if False else L.new(v.outputs["Distance"], rp.inputs["Fac"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    green = N.new("ShaderNodeMix"); green.data_type = "RGBA"; green.inputs[7].default_value = (*lin((44, 62, 30)), 1)
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.62
    L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs["Result"], green.inputs["Factor"])
    L.new(rp.outputs["Color"], green.inputs[6])
    L.new(green.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    return m


def mountains():
    """Bandung basin rim: Tangkuban Perahu (north, +Y) highest, ~1.4 km above the city; ring 5-19 km away"""
    rnd = random.Random(9)
    n = 720
    ph = [rnd.uniform(0, 6.28) for _ in range(10)]
    radii = [5200, 5800, 6600, 7600, 8800, 10000, 11500, 13000, 15000, 17000, 19000]
    prof = [0.0, 0.08, 0.3, 0.55, 0.8, 0.95, 1.0, 0.85, 0.55, 0.25, 0.0]
    rings = []
    for k, (r, zf) in enumerate(zip(radii, prof)):
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            north = 0.5 + 0.5 * max(0.0, math.sin(a)) ** 1.5   # a=90deg is +Y
            h = 0.6 + sum(math.sin(a * (3 + i * 5) + ph[i] + k * 0.45) / (1.5 + i * 0.8) for i in range(10)) * 0.4
            ridge = 0.12 * math.sin(a * 61 + k * 1.7) * zf     # small gullies
            ring.append((r * math.cos(a), r * math.sin(a) + 1500, -0.4 + zf * 1500 * north * max(0.15, h + ridge)))
        rings.append(ring)
    me = bpy.data.meshes.new("mountains"); bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a_, b_ in zip(vs, vs[1:]):
        for j in range(n):
            bm.faces.new((a_[j], a_[(j + 1) % n], b_[(j + 1) % n], b_[j]))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new("mountains", me))
    for p in me.polygons:
        p.use_smooth = True
    s = o.modifiers.new("sub", "SUBSURF"); s.levels = s.render_levels = 2
    m = desat(E.pbr("mtn", "aerial_grass_rock", 380.0, macro=0.5), (64, 92, 62))
    o.data.materials.append(m)
    return o


def desat(m, rgb, amount=1.0):
    """grey-out a photo texture (keep its detail) and re-colour it: BW(diffuse) * 2 * rgb"""
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    bw = N.new("ShaderNodeRGBToBW"); L.new(src, bw.inputs["Color"])
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 2.0; L.new(bw.outputs[0], k.inputs[0])
    cc = N.new("ShaderNodeCombineColor"); [L.new(k.outputs[0], cc.inputs[i]) for i in range(3)]
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(cc.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*lin(rgb), 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def corrugated(name, rgb, scale=3.0):
    return desat(E.pbr(name, "box_profile_metal_sheet", scale, macro=0.2, box=True), rgb)


def sign_text(name, body, size, mat, loc, rot, font=None):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.font = bpy.data.fonts.load(font or A.FONT_B, check_existing=True)
    cu.size = size; cu.extrude = 0.12; cu.align_x = "CENTER"; cu.align_y = "BOTTOM"
    o = J.link(bpy.data.objects.new(name, cu)); o.data.materials.append(mat)
    o.location = loc; o.rotation_euler = rot
    return o


def hangar(cx, y0, w, d, h, door_w, door_h, name="hangarA", sign=("IPTN", "PTDI"), interior=True, door_open=1.0):
    """big assembly hangar, door wall at y=y0 facing -Y. returns dict incl. light rows (for switching off)."""
    H = {}
    wall = corrugated(name + "_wall", (212, 216, 220), 2.5)
    wall_in = corrugated(name + "_wall_in", (150, 154, 158), 2.5)
    roofm = corrugated(name + "_roof", (130, 132, 134), 3.0)
    blue = mat_flat("iptn_blue", (24, 60, 140), 0.5)
    steel = mat_flat("steel_truss", (120, 124, 128), 0.5, 0.6)
    y1 = y0 + d
    t = 0.4
    # side and back walls
    J.box(name + "_wl", (cx - w / 2, y0 + d / 2, h / 2), (t, d, h), wall)
    J.box(name + "_wr", (cx + w / 2, y0 + d / 2, h / 2), (t, d, h), wall)
    J.box(name + "_wb", (cx, y1, h / 2), (w, t, h), wall)
    # front: header above the door + pillars beside it
    J.box(name + "_hdr", (cx, y0, door_h + (h - door_h) / 2), (w, t * 2, h - door_h), wall)
    side = (w - door_w) / 2
    for s in (-1, 1):
        J.box(name + f"_pil{s}", (cx + s * (door_w / 2 + side / 2), y0, door_h / 2), (side, t * 2, door_h), wall)
    # blue band along the eave + door frame
    J.box(name + "_band", (cx, y0 - 0.45, h - 0.9), (w + 0.2, 0.3, 0.9), blue)
    J.box(name + "_lintel", (cx, y0 - 0.35, door_h + 0.5), (door_w, 0.6, 1.0), mat_flat("door_frame", (70, 74, 80), 0.6, 0.3))
    # roof: shallow gable
    rh = 3.0
    rv = [(cx - w / 2 - 0.5, y0 - 0.6, h), (cx + w / 2 + 0.5, y0 - 0.6, h), (cx + w / 2 + 0.5, y1 + 0.5, h), (cx - w / 2 - 0.5, y1 + 0.5, h),
          (cx, y0 - 0.6, h + rh), (cx, y1 + 0.5, h + rh)]
    J.mesh_obj(name + "_roof", rv, [(0, 4, 5, 3), (4, 1, 2, 5), (0, 1, 4)], roofm)
    J.mesh_obj(name + "_ceil", [(cx - w / 2, y0, h - 0.05), (cx + w / 2, y0, h - 0.05), (cx + w / 2, y1, h - 0.05), (cx - w / 2, y1, h - 0.05)],
               [(3, 2, 1, 0)], wall_in)
    # sliding door leaves, stacked at the sides when open
    leaf = corrugated(name + "_door", (168, 174, 180), 2.0)
    n_leaf = 4
    lw = door_w / 2 / n_leaf
    for s in (-1, 1):
        for k in range(n_leaf):
            closed_x = cx + s * (lw / 2 + k * lw)
            open_x = cx + s * (door_w / 2 - lw / 2 - k * 0.0)
            x = closed_x + (open_x - closed_x) * door_open
            J.box(f"{name}_leaf{s}{k}", (x, y0 - 0.9 - k * 0.35, door_h / 2), (lw, 0.25, door_h), leaf)
    # signage on the header
    signs = []
    for i, txt in enumerate(sign):
        o = sign_text(f"{name}_sign{i}", txt, 3.6, blue, (cx, y0 - 0.75, door_h + 1.3), (math.pi / 2, 0, 0))
        signs.append(o)
    H["signs"] = signs
    if interior:
        floor = desat(E.pbr(name + "_floor", "concrete_floor_02", 5.0, macro=0.25), (150, 152, 150))
        plane(name + "_floor", cx - w / 2, cx + w / 2, y0, y1, 0.03, floor)
        J.box(name + "_win", (cx, y1 - 0.25, h * 0.55), (w, 0.1, h * 0.9), wall_in)
        # roof trusses every 9 m
        for k in range(int(w // 9) + 1):
            x = cx - w / 2 + 4 + k * 9
            if x > cx + w / 2 - 2:
                break
            J.box(f"{name}_truss{k}", (x, y0 + d / 2, h - 1.2), (0.5, d, 0.4), steel)
            J.box(f"{name}_trussb{k}", (x, y0 + d / 2, h - 2.4), (0.3, d, 0.3), steel)
        # high-bay light rows (emission keyable)
        rows = []
        for r_ in range(5):
            y = y0 + 12 + r_ * (d - 20) / 4
            lm = bpy.data.materials.new(f"{name}_lamp{r_}"); lm.use_nodes = True
            bb = lm.node_tree.nodes["Principled BSDF"]
            bb.inputs["Base Color"].default_value = (0.8, 0.8, 0.78, 1)
            bb.inputs["Emission Color"].default_value = (1.0, 0.93, 0.82, 1)
            bb.inputs["Emission Strength"].default_value = 18.0
            objs = []
            for k in range(7):
                x = cx - w / 2 + 10 + k * (w - 20) / 6
                o = J.box(f"{name}_lamp{r_}_{k}", (x, y, h - 3.0), (1.2, 1.2, 0.25), lm)
                objs.append(o)
            # a real area light per row so the floor is lit
            L_ = bpy.data.objects.new(f"{name}_arealight{r_}", bpy.data.lights.new(f"{name}_al{r_}", "AREA"))
            L_.data.shape = "RECTANGLE"; L_.data.size = w - 16; L_.data.size_y = 3.0; L_.data.energy = 7000.0
            L_.data.color = (1.0, 0.93, 0.84)
            L_.location = (cx, y, h - 3.4); J.link(L_)
            rows.append((lm, L_))
        H["rows"] = rows
    return H


def rows_off(rows, f_start, step=8, base_es=18.0, base_e=7000.0):
    """switch the light rows off one by one (back to front), with a short flicker"""
    for i, (lm, L_) in enumerate(reversed(rows)):
        f = f_start + i * step
        s = lm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for fr, k in ((f - 1, 1.0), (f, 0.15), (f + 1, 0.8), (f + 2, 0.0)):
            s.default_value = base_es * k; s.keyframe_insert("default_value", frame=fr)
            L_.data.energy = base_e * k; L_.data.keyframe_insert("energy", frame=fr)
        for fc in C.fcurves(lm.node_tree) + C.fcurves(L_.data):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def runway_markings(paint):
    obs = []
    # centre line dashes 30 m every 50 m
    for x in np.arange(-RW_L / 2 + 120, RW_L / 2 - 120, 50):
        obs.append(plane("cl", x, x + 30, -0.45, 0.45, 0.06, paint))
    # edge lines
    for s in (-1, 1):
        obs.append(plane("edge", -RW_L / 2, RW_L / 2, s * (RW_W / 2 - 1.2) - 0.45, s * (RW_W / 2 - 1.2) + 0.45, 0.06, paint))
    # threshold piano keys at both ends
    for end in (-1, 1):
        x0 = end * (RW_L / 2 - 6)
        for k in range(12):
            y = -RW_W / 2 + 3 + k * 3.6 + (1.2 if k >= 6 else 0)
            if abs(y) < 2:
                continue
            obs.append(plane("thr", min(x0, x0 - end * 30), max(x0, x0 - end * 30), y, y + 1.8, 0.06, paint))
        # touchdown/aiming point blocks
        xa = end * (RW_L / 2 - 400)
        for s in (-1, 1):
            obs.append(plane("aim", min(xa, xa - end * 60), max(xa, xa - end * 60), s * 5 - 2.5 * (s < 0) - 0 , s * 5 + 2.5 * (s > 0), 0.06, paint))
    return obs


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    j = bpy.context.active_object; j.name = name
    return j


def build(opts, year=1995, hangar_door=1.0, trees=True, city=True):
    sc = bpy.context.scene
    grass, asphalt, apron = ground_mats()
    plane("ground_near", -1400, 1400, -400, 600, 0.0, grass)
    g2 = J.mesh_obj("ground_far", [(-30000, -30000, -0.5), (30000, -30000, -0.5), (30000, 30000, -0.5), (-30000, 30000, -0.5)], [(0, 1, 2, 3)], mat_city_ground())
    plane("runway", -RW_L / 2, RW_L / 2, -RW_W / 2, RW_W / 2, 0.03, asphalt)
    plane("shoulders", -RW_L / 2 - 60, RW_L / 2 + 60, -RW_W / 2 - 7.5, RW_W / 2 + 7.5, 0.015, E.pbr("shoulder", "asphalt_02", 5.0, tint=(0.75, 0.74, 0.7), macro=0.4))
    plane("taxiway", -950, 950, 98, 121, 0.03, asphalt)
    for x in (-700, -280, 120, 600):
        plane("conn", x - 11, x + 11, 0, 121, 0.028, asphalt)
    plane("apron", APRON[0], APRON[1], APRON[2], APRON[3], 0.035, apron)
    paint = mat_paint_line()
    join(runway_markings(paint), "rw_marks")
    yel = mat_flat("taxi_yellow", (190, 150, 40), 0.7)
    plane("taxi_cl", -950, 950, 109.3, 109.7, 0.045, yel)
    # hangars + buildings
    Hm = hangar(HANGAR["cx"], HANGAR["y0"], HANGAR["w"], HANGAR["d"], HANGAR["h"], HANGAR["door_w"], HANGAR["door_h"], door_open=hangar_door)
    hangar(175.0, 270.0, 70.0, 70.0, 20.0, 56.0, 15.0, name="hangarB", sign=("IPTN", "PTDI"), interior=False, door_open=0.0)
    office = J.flats_block((-160, 300, 0), 50, 18, 3, 0.0, (178, 176, 168), "office")
    J.flats_block((-330, 170, 0), 22, 16, 2, 0.0, (170, 168, 160), "terminal")
    # control tower
    J.cyl("tower_shaft", (-420, 160, 14), 2.6, 28, mat_flat("tower", (176, 172, 164), 0.7), 16)
    J.cyl("tower_cab", (-420, 160, 30.5), 4.0, 4.5, mat_flat("tower_glass", (30, 40, 44), 0.1), 16)
    J.cyl("tower_roof", (-420, 160, 33.2), 4.4, 0.8, mat_flat("tower_roof", (120, 118, 112), 0.7), 16)
    # fence + perimeter road
    plane("road_s", -1400, 1400, -330, -322, 0.02, asphalt)
    plane("road_n", -1400, 1400, 470, 478, 0.02, asphalt)
    if city:
        def avoid(x, y):
            return (-1350 < x < 1350 and -320 < y < 480)
        # Bandung: clay-tile (genteng) roofs dominate, walls plastered/painted
        J.ROOF_COLS[:] = [(128, 62, 40), (112, 54, 36), (140, 74, 48), (100, 56, 40), (120, 66, 46), (90, 50, 38), (84, 80, 74), (150, 84, 56)]
        J.kampung((-2800, 2800, -2200, 3000), 0.0, 70000, seed=5, avoid=avoid, name="city", size=(5.0, 10.0))
        # a few taller buildings (Bandung centre lies NE of the airport)
        rnd = random.Random(3)
        for i in range(40):
            x, y = rnd.uniform(800, 3000), rnd.uniform(700, 3000)
            J.flats_block((x, y, 0), rnd.uniform(18, 40), rnd.uniform(14, 30), rnd.randint(4, 12), rnd.uniform(0, 1.5),
                          rnd.choice([(170, 166, 156), (150, 154, 158), (182, 176, 160)]), f"bld{i}")
    mountains()
    if trees:
        tcols = [E.gltf_collection(t) for t in ("island_tree_01", "island_tree_02", "island_tree_03")]
        rnd = random.Random(11)
        def avoid_t(x, y):
            if -1200 < x < 1200 and -120 < y < 140:
                return True
            if APRON[0] - 30 < x < 260 and 100 < y < 380:
                return True
            return False
        for i in range(520):
            x, y = rnd.uniform(-1350, 1350), rnd.uniform(-330, 480)
            if avoid_t(x, y) or (-130 < y < 150):
                continue
            if not (y < -150 or y > 380 or x < -480 or x > 300):
                continue
            E.instance(rnd.choice(tcols), (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(2.2, 3.4))
    # signs per year
    for i, s_ in enumerate(Hm["signs"]):
        s_.hide_render = (year >= 2000) if i == 0 else (year < 2000)
    return Hm
