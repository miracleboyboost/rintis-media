"""#08 Jakarta tenggelam: shared builders (sea water, ruined mosque, seawall, kampung, flats, cranes)."""
import math, random
import bpy, bmesh, mathutils
import numpy as np
from env_ph import pbr


def lin(rgb):
    return tuple((c / 255.0) ** 2.2 for c in rgb)


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh_obj(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat:
        o.data.materials.append(mat)
    return o


def box(name, c, s, mat=None, rot_z=0.0):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")          # UVs give the normal maps a tangent space (flat tops rendered black without)
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.scale(bm, vec=s, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = c; o.rotation_euler = (0, 0, rot_z)
    if mat:
        o.data.materials.append(mat)
    return o


def cyl(name, c, r, h, mat=None, verts=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h, calc_uvs=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = c; o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return o


def boolean_diff(target, cutters):
    for c in cutters:
        m = target.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = c; m.solver = "EXACT"
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(c, do_unlink=True)


def flat(name, rgb, rough=0.8, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


# ---------------------------------------------------------------- water
def sea_water(size=3000, rgb=(58, 70, 60), wave=0.22, scale=0.55):
    """murky Jakarta Bay water: opaque (no ghost see-through), low roughness, layered wave normals."""
    m = bpy.data.materials.new("sea"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    # colour: slight large-scale variation (silt patches)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.012; nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*lin(tuple(c * 0.85 for c in rgb)), 1)
    rp.color_ramp.elements[1].color = (*lin((rgb[0] + 8, rgb[1] + 6, rgb[2] - 2)), 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.07
    try:
        b.inputs["Specular IOR Level"].default_value = 0.5
        b.inputs["IOR"].default_value = 1.33
    except Exception:
        pass
    # waves: two noise layers -> bump
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale * 1.6, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    w1 = N.new("ShaderNodeTexNoise"); w1.inputs["Scale"].default_value = 1.0; w1.inputs["Detail"].default_value = 6; w1.inputs["Roughness"].default_value = 0.55
    L.new(mp.outputs["Vector"], w1.inputs["Vector"])
    w2 = N.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = 0.6; w2.inputs["Distortion"].default_value = 6; w2.inputs["Detail"].default_value = 3
    L.new(mp.outputs["Vector"], w2.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"
    L.new(w1.outputs["Fac"], ad.inputs[0]); L.new(w2.outputs["Fac"], ad.inputs[1])
    bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = wave; bu.inputs["Distance"].default_value = 0.05
    L.new(ad.outputs[0], bu.inputs["Height"]); L.new(bu.outputs["Normal"], b.inputs["Normal"])
    o = mesh_obj("Sea", [(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [(0, 1, 2, 3)], m)
    return o


# ---------------------------------------------------------------- materials
def stained_plaster(name="plaster", base=(196, 192, 178), waterline=0.0, tid="damaged_plaster", clean=0.0):
    """faded mosque paint (max ~#d8d8d2) with algae/silt band below + above waterline and vertical rain streaks."""
    m = pbr(name, tid, scale=2.5, tint=(1, 1, 1), macro=0.25, box=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    # desaturate texture + push toward base colour
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.35; hsv.inputs["Value"].default_value = 1.0
    if clean:
        cm = N.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.inputs["Factor"].default_value = clean
        cm.inputs[7].default_value = (0.8, 0.8, 0.8, 1); L.new(src, cm.inputs[6]); src = cm.outputs[2]
    L.new(src, hsv.inputs["Color"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    L.new(hsv.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (*lin(tuple(min(255, c * 1.25) for c in base)), 1)
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    # wobbly waterline
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 5
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    off = N.new("ShaderNodeMath"); off.operation = "MULTIPLY_ADD"; off.inputs[1].default_value = 0.6; off.inputs[2].default_value = -0.3
    L.new(nz.outputs["Fac"], off.inputs[0])
    zz = N.new("ShaderNodeMath"); zz.operation = "ADD"; L.new(sep.outputs["Z"], zz.inputs[0]); L.new(off.outputs[0], zz.inputs[1])
    band = N.new("ShaderNodeMapRange"); band.inputs["From Min"].default_value = waterline + 0.15; band.inputs["From Max"].default_value = waterline + 1.25
    L.new(zz.outputs[0], band.inputs["Value"])
    dirt = N.new("ShaderNodeMix"); dirt.data_type = "RGBA"; dirt.inputs[7].default_value = (*lin((112, 108, 84)), 1)
    dirt.inputs[6].default_value = (*lin((58, 62, 44)), 1)
    L.new(band.outputs["Result"], dirt.inputs["Factor"])
    # dirt colour gets the texture detail too
    dmul = N.new("ShaderNodeMix"); dmul.data_type = "RGBA"; dmul.blend_type = "MULTIPLY"; dmul.inputs["Factor"].default_value = 0.8
    L.new(dirt.outputs[2], dmul.inputs[6]); L.new(hsv.outputs["Color"], dmul.inputs[7])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(band.outputs["Result"], inv.inputs[1])
    # rain streaks: noise stretched in Z
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4.0, 4.0, 0.25)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    st = N.new("ShaderNodeTexNoise"); st.inputs["Scale"].default_value = 3.0; st.inputs["Detail"].default_value = 3
    L.new(mp.outputs["Vector"], st.inputs["Vector"])
    sr = N.new("ShaderNodeMapRange"); sr.inputs["From Min"].default_value = 0.5; sr.inputs["From Max"].default_value = 0.72
    sr.inputs["To Min"].default_value = 0.0; sr.inputs["To Max"].default_value = 0.55
    L.new(st.outputs["Fac"], sr.inputs["Value"])
    streak = N.new("ShaderNodeMix"); streak.data_type = "RGBA"; streak.inputs[7].default_value = (*lin((92, 88, 74)), 1)
    L.new(sr.outputs["Result"], streak.inputs["Factor"]); L.new(mul.outputs[2], streak.inputs[6])
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"
    L.new(inv.outputs[0], fin.inputs["Factor"]); L.new(streak.outputs[2], fin.inputs[6]); L.new(dmul.outputs[2], fin.inputs[7])
    L.new(fin.outputs[2], b.inputs["Base Color"])
    return m


def rust_metal(name="rust"):
    m = pbr(name, "corrugated_iron_02", scale=3.0, macro=0.3, tint=(0.95, 0.85, 0.75), box=True)
    return m


# ---------------------------------------------------------------- mosque ruin
def arch_cutter(name, x, y, w, sill, top, depth, axis):
    """box + round top; axis 'x' -> wall along x (cut through y)."""
    h = top - w / 2 - sill
    if axis == "x":
        b = box(name, (x, y, sill + h / 2), (w, depth, h))
        c = cyl(name + "c", (x, y, sill + h), w / 2, depth, verts=20, rot=(math.pi / 2, 0, 0))
    else:
        b = box(name, (x, y, sill + h / 2), (depth, w, h))
        c = cyl(name + "c", (x, y, sill + h), w / 2, depth, verts=20, rot=(0, math.pi / 2, 0))
    return [b, c]


LAST = {}


def mosque_ruin(cx=0.0, cy=0.0, W=13.0, D=13.0, z0=-1.6, top=3.4, t=0.3, waterline=0.0, rot=0.0, seed=3, intact=False, both=False):
    """Wal Adhuna-like ruin: square hall, roof gone, doors/windows gone (arched holes), ring beam, column stubs with rebar."""
    rnd = random.Random(seed)
    pl = stained_plaster("plaster", waterline=waterline)
    conc = stained_plaster("beam", base=(170, 168, 156), waterline=waterline, tid="dirty_concrete")
    if intact:  # 1996: fresh cream paint, green trim, no algae band
        pl = stained_plaster("plaster_new", base=(200, 194, 172), waterline=-50, clean=0.8)
        conc = stained_plaster("beam_new", base=(96, 140, 110), waterline=-50, clean=0.8)
    roof_parts, win_parts, ruin_only = [], [], []
    rebar = flat("rebar", (70, 42, 28), rough=0.7, metal=0.6)
    parts = []
    H = top - z0
    walls = [
        ("N", (cx, cy + D / 2, z0 + H / 2), (W + t, t, H), "x"),
        ("S", (cx, cy - D / 2, z0 + H / 2), (W + t, t, H), "x"),
        ("E", (cx + W / 2, cy, z0 + H / 2), (t, D, H), "y"),
        ("W", (cx - W / 2, cy, z0 + H / 2), (t, D, H), "y"),
    ]
    for nm, c, s, ax in walls:
        w = box("wall" + nm, c, s, pl)
        cut = []
        n = 4
        span = (W if ax == "x" else D)
        for i in range(n):
            f = (i + 0.5) / n - 0.5
            if nm == "W" and i in (1, 2):
                continue  # qibla wall: mihrab instead
            big = nm == "E" and i in (1, 2)
            ww = 1.9 if big else 1.5
            sill = z0 + 0.2 if big else z0 + 1.2
            tp = top - 0.95
            if ax == "x":
                cut += arch_cutter("cut", cx + f * span, c[1], ww, sill, tp, t * 3, "x")
            else:
                cut += arch_cutter("cut", c[0], cy + f * span, ww, sill, tp, t * 3, "y")
        if intact:
            # wooden window frames / doors (dark green) in every opening
            for c_ in cut:
                if c_.name.startswith("cut") and len(c_.data.vertices) > 0:
                    pass
            for i in range(n):
                f = (i + 0.5) / n - 0.5
                if nm == "W" and i in (1, 2):
                    continue
                big = nm == "E" and i in (1, 2)
                ww = 1.9 if big else 1.5
                sill = z0 + 0.2 if big else z0 + 1.2
                if ax == "x":
                    pp = arch_cutter("win", cx + f * span, c[1], ww * 0.98, sill, top - 0.95, t * 0.35, "x")
                else:
                    pp = arch_cutter("win", c[0], cy + f * span, ww * 0.98, sill, top - 0.95, t * 0.35, "y")
                gm = flat("shutter", (38, 74, 58), 0.6)
                for q in pp:
                    q.data.materials.append(gm); win_parts.append(q)
        # broken top edge: a few irregular bites
        for k in range(rnd.randint(1, 3) if not intact else 0):
            f = rnd.uniform(-0.45, 0.45) * span
            bw, bh = rnd.uniform(0.6, 1.6), rnd.uniform(0.25, 0.6)
            p = (cx + f, c[1], top) if ax == "x" else (c[0], cy + f, top)
            sz = (bw, t * 3, bh * 2) if ax == "x" else (t * 3, bw, bh * 2)
            cb = box("bite", p, sz); cb.rotation_euler = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0)
            cut.append(cb)
        boolean_diff(w, cut)
        bev = w.modifiers.new("bev", "BEVEL"); bev.width = 0.02; bev.segments = 1
        parts.append(w)
    # ring beam (the roof slab is gone; beam remains, broken in one place)
    for nm, c, s in [("N", (cx, cy + D / 2, top - 0.2), (W + 0.6, 0.42, 0.4)), ("S", (cx, cy - D / 2, top - 0.2), (W + 0.6, 0.42, 0.4)),
                     ("E", (cx + W / 2, cy, top - 0.2), (0.42, D + 0.6, 0.4)), ("W", (cx - W / 2, cy, top - 0.2), (0.42, D + 0.6, 0.4))]:
        bm_ = box("beam" + nm, c, s, conc)
        bm_.location.z += 0.06
        if nm == "S" and not intact:
            boolean_diff(bm_, [box("gap", (cx + 2.4, cy - D / 2, top - 0.2), (1.4, 1, 1))])
        parts.append(bm_)
    # mihrab bump on west wall
    parts.append(box("mihrab", (cx - W / 2 - 0.7, cy, z0 + (top - 0.6 - z0) / 2), (1.4, 2.6, top - 0.6 - z0), pl))
    # interior column stubs + rebar
    for sx in (-1, 1):
        for sy in (-1, 1):
            hh = (rnd.uniform(top - 0.9, top + 0.1) if not intact else top) - z0
            col = box("col", (cx + sx * W / 6, cy + sy * D / 6, z0 + hh / 2), (0.4, 0.4, hh), conc)
            parts.append(col)
            for k in range(4 if not intact else 0):
                ox, oy = (k % 2 - 0.5) * 0.24, (k // 2 - 0.5) * 0.24
                L_ = rnd.uniform(0.3, 0.8)
                r = cyl("rb", (cx + sx * W / 6 + ox, cy + sy * D / 6 + oy, z0 + hh + L_ / 2 - 0.05), 0.011, L_, rebar, 6,
                        rot=(rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0))
                parts.append(r)
    # rebar along the broken ring-beam gap
    for k in range(6 if not intact else 0):
        x = cx + 1.75 + k * 0.25
        L_ = rnd.uniform(0.25, 0.7)
        parts.append(cyl("rb", (x, cy - D / 2, top - 0.1 + L_ / 2 * 0.0), 0.011, L_, rebar, 6, rot=(0, math.pi / 2 + rnd.uniform(-0.6, 0.6), 0)))
    # small corner minaret stub (common in kampung mosques)
    mn = box("minaret", (cx + W / 2 - 0.2, cy + D / 2 - 0.2, z0 + (top + 2.6 - z0) / 2), (1.5, 1.5, top + 2.6 - z0), pl)
    boolean_diff(mn, arch_cutter("mc", cx + W / 2 - 0.2, cy + D / 2 - 0.95, 0.7, top + 0.6, top + 2.1, 0.6, "x") +
                 arch_cutter("mc", cx + W / 2 + 0.55, cy + D / 2 - 0.2, 0.7, top + 0.6, top + 2.1, 0.6, "y"))
    parts.append(mn)
    parts.append(box("mincap", (cx + W / 2 - 0.2, cy + D / 2 - 0.2, top + 2.68), (1.8, 1.8, 0.16), conc))
    dome_m = flat("dome_new" if intact else "dome_old", (46, 112, 84) if intact else (52, 80, 66), 0.45 if intact else 0.8, metal=0.2 if intact else 0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.75, location=(cx + W / 2 - 0.2, cy + D / 2 - 0.2, top + 2.76))
    md = bpy.context.active_object; md.scale = (1, 1, 1.25); md.data.materials.append(dome_m); md.name = "mindome"
    bpy.ops.object.shade_smooth(); parts.append(md)
    gold = flat("finial", (150, 120, 60), 0.35, metal=0.9)
    parts.append(cyl("finial", (cx + W / 2 - 0.2, cy + D / 2 - 0.2, top + 3.85), 0.03, 0.5, gold, 8))
    if intact:
        # roof slab + main dome (the part that is gone today)
        rs = box("roofslab", (cx, cy, top + 0.12), (W + 0.9, D + 0.9, 0.24), flat("roofslab", (120, 116, 108), 0.8))
        roof_parts.append(rs)
        drum = cyl("drum", (cx, cy, top + 0.65), 2.9, 0.9, conc, 32); roof_parts.append(drum)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=3.0, location=(cx, cy, top + 1.1))
        dm = bpy.context.active_object; dm.scale = (1, 1, 0.9); dm.data.materials.append(dome_m); dm.name = "maindome"
        bpy.ops.object.shade_smooth(); roof_parts.append(dm)
        roof_parts.append(cyl("finial2", (cx, cy, top + 4.0), 0.05, 0.9, gold, 8))
    # floating debris near walls
    deb = flat("debris", (64, 56, 44), 0.9)
    for k in range(18 if not intact else 0):
        a = rnd.uniform(0, 6.283); r = rnd.uniform(W * 0.55, W * 0.9)
        d = box("deb", (cx + math.cos(a) * r, cy + math.sin(a) * r, 0.01), (rnd.uniform(0.2, 0.9), rnd.uniform(0.05, 0.25), 0.04), deb, rnd.uniform(0, 3.14))
        parts.append(d)
    root = bpy.data.objects.new("Mosque", None); link(root)
    for p in parts + roof_parts + win_parts:
        p.parent = root
    root.rotation_euler = (0, 0, rot)
    LAST.clear(); LAST.update(roof=roof_parts, win=win_parts, parts=parts, plaster=pl)
    return root


def fcurves(action):
    """all fcurves of an action (Blender 4.4+ slotted actions and legacy)."""
    out = []
    try:
        for ly in action.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    out += list(cb.fcurves)
    except Exception:
        pass
    if not out:
        try:
            out = list(action.fcurves)
        except Exception:
            pass
    return out


def interp(obj, kind="LINEAR"):
    for a in (getattr(obj.animation_data, "action", None),):
        if a:
            for fc in fcurves(a):
                for k in fc.keyframe_points:
                    k.interpolation = kind


# ---------------------------------------------------------------- seawall
def seawall(points, top=2.6, bottom=-3.0, thick=1.6, name="tanggul", glow=None):
    """polyline concrete seawall (NCICD style): sloped sea face, flat top, parapet. glow: rgb for an emissive top strip."""
    mat = stained_plaster("tanggul", base=(150, 150, 144), waterline=0.3, tid="concrete_wall_008")
    verts, faces = [], []
    for i, (x, y) in enumerate(points):
        if i == 0:
            dx, dy = points[1][0] - x, points[1][1] - y
        elif i == len(points) - 1:
            dx, dy = x - points[i - 1][0], y - points[i - 1][1]
        else:
            dx, dy = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1]
        l = math.hypot(dx, dy); nx, ny = -dy / l, dx / l  # left normal = land side
        sea = (x - nx * thick * 0.9, y - ny * thick * 0.9)
        verts += [(sea[0], sea[1], bottom), (x - nx * thick * 0.5, y - ny * thick * 0.5, top), (x + nx * thick * 0.5, y + ny * thick * 0.5, top),
                  (x + nx * thick * 0.5, y + ny * thick * 0.5, bottom)]
    n = len(points)
    for i in range(n - 1):
        a, b = i * 4, (i + 1) * 4
        for k in range(3):
            faces.append((a + k, b + k, b + k + 1, a + k + 1))
    faces.append((0, 1, 2, 3)[::-1]); faces.append(((n - 1) * 4, (n - 1) * 4 + 1, (n - 1) * 4 + 2, (n - 1) * 4 + 3))
    o = mesh_obj(name, verts, faces, mat)
    o.data.shade_flat() if hasattr(o.data, "shade_flat") else None
    if glow:
        gm = flat("tanggul_glow", (20, 30, 30), 0.5, emit=glow, emit_str=6.0)
        gv, gf = [], []
        for i, (x, y) in enumerate(points):
            gv += [(verts[i * 4 + 1][0], verts[i * 4 + 1][1], top + 0.06), (verts[i * 4 + 2][0], verts[i * 4 + 2][1], top + 0.06)]
        for i in range(n - 1):
            gf.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1))
        mesh_obj(name + "_glow", gv, gf, gm)
    return o


# ---------------------------------------------------------------- kampung roofs (one mesh, per-house colour attribute)
ROOF_COLS = [(120, 58, 38), (104, 50, 34), (132, 66, 42), (110, 62, 44), (96, 70, 56), (124, 72, 50), (86, 80, 76), (140, 76, 50), (78, 60, 50), (116, 54, 40), (70, 74, 78), (128, 92, 66)]  # #16: clay tiles + rusty zinc
WALL_COLS = [(98, 92, 82), (90, 84, 74), (80, 92, 84), (110, 92, 70), (76, 86, 98), (104, 80, 66), (112, 100, 80), (74, 80, 70), (108, 80, 78), (88, 88, 84), (84, 82, 78), (96, 92, 88)]


def kampung(area, z_ground, n, seed=1, size=(4.5, 9.0), storeys=(1, 3), avoid=None, rot=0.0, name="kampung", grid=None):
    """dense houses: box body + gable/flat roof, one mesh with colour attributes; area=(x0,x1,y0,y1)."""
    rnd = random.Random(seed)
    verts, faces, wc, rc = [], [], [], []
    def add_box(x, y, z, w, d, h, ang, col):
        c, s = math.cos(ang), math.sin(ang)
        base = len(verts)
        for dz in (0, h):
            for (px, py) in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
                verts.append((x + px * c - py * s, y + px * s + py * c, z + dz))
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            faces.append(tuple(base + i for i in f)); wc.append(col); rc.append(0)
    def add_gable(x, y, z, w, d, rh, ang, col):
        c, s = math.cos(ang), math.sin(ang)
        base = len(verts)
        pts = [(-w / 2 - 0.3, -d / 2 - 0.3, 0), (w / 2 + 0.3, -d / 2 - 0.3, 0), (w / 2 + 0.3, d / 2 + 0.3, 0), (-w / 2 - 0.3, d / 2 + 0.3, 0),
               (-w / 2 - 0.3, 0, rh), (w / 2 + 0.3, 0, rh)]
        for (px, py, pz) in pts:
            verts.append((x + px * c - py * s, y + px * s + py * c, z + pz))
        for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)):
            faces.append(tuple(base + i for i in f)); wc.append(col); rc.append(1)
    placed = 0; tries = 0
    if grid:
        cells = [(x, y) for x in np.arange(area[0], area[1], grid[0]) for y in np.arange(area[2], area[3], grid[1])]
        rnd.shuffle(cells)
    while placed < n and tries < (n * 6 if not grid else len(cells) + n * 6):
        tries += 1
        if grid:
            if not cells: break
            x, y = cells.pop()
            x += rnd.uniform(-0.6, 0.6); y += rnd.uniform(-0.6, 0.6)
        else:
            x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        if avoid and avoid(x, y):
            continue
        w, d = rnd.uniform(*size), rnd.uniform(size[0] * 1.2, size[1] * 1.3)
        h = rnd.randint(*storeys) * 3.0 + rnd.uniform(-0.3, 0.4)
        ang = rot + rnd.choice((0, 0, 0, math.pi / 2)) + rnd.uniform(-0.04, 0.04)
        col = rnd.choice(WALL_COLS)
        add_box(x, y, z_ground, w, d, h, ang, col)
        rcol = rnd.choice(ROOF_COLS)
        if rnd.random() < 0.86:
            add_gable(x, y, z_ground + h, w, d, rnd.uniform(1.0, 1.8), ang, rcol)
        else:
            add_box(x, y, z_ground + h, w + 0.2, d + 0.2, 0.25, ang, (104, 102, 96)); rc[-6:] = [1] * 6
            if rnd.random() < 0.7:  # blue/orange water tank (toren) on flat roofs
                tc_ = rnd.choice([(40, 80, 140), (40, 80, 140), (170, 100, 40), (150, 150, 150)])
                add_box(x + rnd.uniform(-0.8, 0.8), y + rnd.uniform(-1, 1), z_ground + h + 0.25, 1.0, 1.0, 1.1, ang, tc_)
        placed += 1
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    ca = me.color_attributes.new("col", "BYTE_COLOR", "CORNER")
    ra = me.attributes.new("isroof", "FLOAT", "FACE")
    for i, p in enumerate(me.polygons):
        ra.data[i].value = rc[i]
    for i, p in enumerate(me.polygons):
        col = wc[i]
        for li in p.loop_indices:
            ca.data[li].color = (*(c / 255.0 for c in col), 1)
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(kampung_mat())
    print(name, "houses", placed)
    return o


_KM = {}


def kampung_mat():
    if "m" in _KM:
        return _KM["m"]
    m = bpy.data.materials.new("kampung"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    at = N.new("ShaderNodeVertexColor"); at.layer_name = "col"
    # roof faces get corrugated texture multiplied
    roofm = pbr("_tmp_roof", "corrugated_iron_02", scale=2.0, macro=0.0)
    rimg = [n for n in roofm.node_tree.nodes if n.type == "TEX_IMAGE" and "Diffuse" in n.image.filepath][0]
    ti = N.new("ShaderNodeTexImage"); ti.image = rimg.image
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.5, 0.5, 0.5)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], ti.inputs["Vector"])
    bw = N.new("ShaderNodeRGBToBW"); L.new(ti.outputs["Color"], bw.inputs["Color"])
    gain = N.new("ShaderNodeMath"); gain.operation = "MULTIPLY_ADD"; gain.inputs[1].default_value = 1.6; gain.inputs[2].default_value = 0.25
    L.new(bw.outputs[0], gain.inputs[0])
    ra = N.new("ShaderNodeAttribute"); ra.attribute_type = "GEOMETRY"; ra.attribute_name = "isroof"
    fac = N.new("ShaderNodeMix"); fac.data_type = "FLOAT"
    L.new(ra.outputs["Fac"], fac.inputs["Factor"]); fac.inputs[2].default_value = 1.0; L.new(gain.outputs[0], fac.inputs[3])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    L.new(at.outputs["Color"], mul.inputs[6])
    cv = N.new("ShaderNodeCombineColor"); L.new(fac.outputs[0], cv.inputs[0]); L.new(fac.outputs[0], cv.inputs[1]); L.new(fac.outputs[0], cv.inputs[2])
    L.new(cv.outputs[0], mul.inputs[7])
    # walls: window/door openings (dark), grime near ground, per-house noise
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    def fr(sock, div, lo, hi):
        d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = div; L.new(sock, d.inputs[0])
        f = N.new("ShaderNodeMath"); f.operation = "FRACT"; L.new(d.outputs[0], f.inputs[0])
        a = N.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo; L.new(f.outputs[0], a.inputs[0])
        b_ = N.new("ShaderNodeMath"); b_.operation = "LESS_THAN"; b_.inputs[1].default_value = hi; L.new(f.outputs[0], b_.inputs[0])
        m_ = N.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; L.new(a.outputs[0], m_.inputs[0]); L.new(b_.outputs[0], m_.inputs[1])
        return m_.outputs[0]
    hz = N.new("ShaderNodeMath"); hz.operation = "ADD"; hz.inputs[1].default_value = 1.3; L.new(sp.outputs["Z"], hz.inputs[0])
    wz = fr(hz.outputs[0], 3.0, 0.35, 0.75)
    hxy = N.new("ShaderNodeMath"); hxy.operation = "ADD"; L.new(sp.outputs["X"], hxy.inputs[0]); L.new(sp.outputs["Y"], hxy.inputs[1])
    wx = fr(hxy.outputs[0], 2.3, 0.15, 0.6)
    win = N.new("ShaderNodeMath"); win.operation = "MULTIPLY"; L.new(wz, win.inputs[0]); L.new(wx, win.inputs[1])
    nr = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], nr.inputs[0])
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(nr.outputs["Z"], ab.inputs[0])
    vt = N.new("ShaderNodeMath"); vt.operation = "LESS_THAN"; vt.inputs[1].default_value = 0.3; L.new(ab.outputs[0], vt.inputs[0])
    nroof = N.new("ShaderNodeMath"); nroof.operation = "SUBTRACT"; nroof.inputs[0].default_value = 1.0; L.new(ra.outputs["Fac"], nroof.inputs[1])
    w1 = N.new("ShaderNodeMath"); w1.operation = "MULTIPLY"; L.new(win.outputs[0], w1.inputs[0]); L.new(vt.outputs[0], w1.inputs[1])
    w2 = N.new("ShaderNodeMath"); w2.operation = "MULTIPLY"; L.new(w1.outputs[0], w2.inputs[0]); L.new(nroof.outputs[0], w2.inputs[1])
    # grime noise
    gn = N.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.35; gn.inputs["Detail"].default_value = 6
    L.new(geo.outputs["Position"], gn.inputs["Vector"])
    gr = N.new("ShaderNodeMapRange"); gr.inputs["To Min"].default_value = 0.62; gr.inputs["To Max"].default_value = 1.08
    L.new(gn.outputs["Fac"], gr.inputs["Value"])
    gm = N.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"; gm.inputs["Factor"].default_value = 1
    L.new(mul.outputs[2], gm.inputs[6])
    gc = N.new("ShaderNodeCombineColor"); L.new(gr.outputs["Result"], gc.inputs[0]); L.new(gr.outputs["Result"], gc.inputs[1]); L.new(gr.outputs["Result"], gc.inputs[2])
    L.new(gc.outputs[0], gm.inputs[7])
    wm = N.new("ShaderNodeMix"); wm.data_type = "RGBA"; wm.inputs[7].default_value = (0.018, 0.02, 0.022, 1)
    L.new(w2.outputs[0], wm.inputs["Factor"]); L.new(gm.outputs[2], wm.inputs[6])
    L.new(wm.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    _KM["m"] = m
    return m


def flats_block(c, w, d, floors, rot=0.0, col=(150, 142, 126), name="rusun"):
    """5-storey public-housing block (rusunawa): body + dark window/balcony bands."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"
    sc = N.new("ShaderNodeMath"); sc.operation = "DIVIDE"; sc.inputs[1].default_value = 2.9
    L.new(sep.outputs["Z"], sc.inputs[0]); L.new(sc.outputs[0], fr.inputs[0])
    band = N.new("ShaderNodeMath"); band.operation = "GREATER_THAN"; band.inputs[1].default_value = 0.42
    L.new(fr.outputs[0], band.inputs[0])
    # horizontal sections too (windows between columns)
    hx = N.new("ShaderNodeMath"); hx.operation = "ADD"; L.new(sep.outputs["X"], hx.inputs[0]); L.new(sep.outputs["Y"], hx.inputs[1])
    hs = N.new("ShaderNodeMath"); hs.operation = "DIVIDE"; hs.inputs[1].default_value = 3.4; L.new(hx.outputs[0], hs.inputs[0])
    hf = N.new("ShaderNodeMath"); hf.operation = "FRACT"; L.new(hs.outputs[0], hf.inputs[0])
    hb = N.new("ShaderNodeMath"); hb.operation = "LESS_THAN"; hb.inputs[1].default_value = 0.8; L.new(hf.outputs[0], hb.inputs[0])
    win = N.new("ShaderNodeMath"); win.operation = "MULTIPLY"; L.new(band.outputs[0], win.inputs[0]); L.new(hb.outputs[0], win.inputs[1])
    # only on vertical faces
    nz = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], nz.inputs[0])
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L.new(nz.outputs["Z"], ab.inputs[0])
    vert = N.new("ShaderNodeMath"); vert.operation = "LESS_THAN"; vert.inputs[1].default_value = 0.5; L.new(ab.outputs[0], vert.inputs[0])
    w2 = N.new("ShaderNodeMath"); w2.operation = "MULTIPLY"; L.new(win.outputs[0], w2.inputs[0]); L.new(vert.outputs[0], w2.inputs[1])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*lin(col), 1); mx.inputs[7].default_value = (*lin((46, 50, 52)), 1)
    L.new(w2.outputs[0], mx.inputs["Factor"]); L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    h = floors * 2.9
    o = box(name, (c[0], c[1], c[2] + h / 2), (w, d, h), m, rot)
    box(name + "roof", (c[0], c[1], c[2] + h + 0.4), (w + 0.4, d + 0.4, 0.8), flat("rusunroof", (120, 70, 56), 0.8), rot)
    return o


def gantry_crane(c, rot=0.0, h=38.0, col=(176, 62, 44)):
    """port container crane silhouette (STS)."""
    m = flat("crane", col, 0.6, 0.3)
    parts = []
    for sx in (-7, 7):
        for sy in (-6, 6):
            parts.append(box("leg", (sx, sy, h * 0.42), (0.9, 0.9, h * 0.84), m))
    parts.append(box("girder", (0, 0, h * 0.84), (16, 13.5, 1.4), m))
    parts.append(box("boom", (0, -18, h * 0.86), (2.2, 60, 1.6), m))
    parts.append(box("apex", (0, 6, h), (2.0, 2.0, h * 0.32), m))
    parts.append(box("mach", (0, 9, h * 0.9), (6, 6, 3), flat("cranemach", (170, 168, 160), 0.6)))
    root = bpy.data.objects.new("crane", None); link(root)
    for p in parts:
        p.parent = root
    root.location = c; root.rotation_euler = (0, 0, rot)
    return root


def boat(c, rot=0.0, L=11.0, col=(40, 92, 120), seed=0):
    """small wooden fishing boat (kapal motor) with a cabin."""
    rnd = random.Random(seed)
    hull = flat("hull%d" % seed, col, 0.6)
    bm = bmesh.new()
    pts = [(-L / 2, 0), (-L * 0.35, 1.4), (L * 0.3, 1.5), (L / 2, 0.3), (L / 2, -0.3), (L * 0.3, -1.5), (-L * 0.35, -1.4)]
    top = [bm.verts.new((x, y, 1.0)) for x, y in pts]
    bot = [bm.verts.new((x * 0.85, y * 0.4, -0.5)) for x, y in pts]
    bm.faces.new(top[::-1]); bm.faces.new(bot)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((top[i], top[j], bot[j], bot[i]))
    me = bpy.data.meshes.new("hull"); bm.to_mesh(me); bm.free()
    h = link(bpy.data.objects.new("boat", me)); h.data.materials.append(hull)
    cab = box("cab", (-L * 0.1, 0, 1.9), (L * 0.28, 2.0, 1.8), flat("cab%d" % seed, (196, 186, 160), 0.7))
    cab.parent = h
    rf = box("cabroof", (-L * 0.1, 0, 2.85), (L * 0.34, 2.4, 0.12), flat("cabroof", (60, 110, 140), 0.6)); rf.parent = h
    h.location = c; h.rotation_euler = (rnd.uniform(-0.02, 0.02), rnd.uniform(-0.03, 0.03), rot)
    return h
