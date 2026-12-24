"""Garuda McDonnell Douglas DC-9-32 "Woyla" (PK-GNJ, 1981 livery) + cabin interior for cut-away shots.
Built from numbers + refs (refs/gdc9.jpg Garuda DC-9-32 PK-GNR, refs/dc9side.jpg).
Axes: nose +X, left wing +Y, up +Z, wheels on z=0, metres. Origin = mid-fuselage on the ground.
DC-9-32: length 36.37, span 28.47, height 8.38, fuselage width 3.34, 2x JT8D on the rear fuselage, T-tail.
Livery (1970s-1985): white top, orange-red cheat line through the windows, light grey belly, black "indonesian airways",
tail white with an orange-red diagonal band and red "garuda" title.
"""
import math, os, random
import bpy, bmesh, mathutils
import n250 as K

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_B = os.path.join(HERE, "fonts", "LiberationSans-Bold.ttf")
rgb, link, smooth = K.rgb, K.link, K.smooth

L = 33.2            # fuselage length (nose tip .. tail cone); tail cone + fin overhang give 36.4 overall
Z0 = 2.62           # fuselage centre line above ground
R = 1.67            # half width (3.34 m)
RH = 1.78           # half height (slightly taller than wide: DC-9 double-bubble)
WHITE = rgb(214, 214, 208)          # rule 42: white paint <= #d8d8d2
ORANGE = rgb(206, 72, 34)
GREY = rgb(150, 152, 154)
BLACK = rgb(18, 18, 20)


def prof(s):
    """half width, top z, bottom z at station s (m from nose)"""
    if s < 6.0:
        f = s / 6.0
        g = f ** 0.48
        w = R * g
        zc = Z0 - 0.35 * (1 - f) ** 2
        top = zc + RH * (f ** 0.70)
        bot = zc - RH * g * 0.97
        return w, top, bot
    if s <= 26.0:
        return R, Z0 + RH, Z0 - RH
    t = (s - 26.0) / (L - 26.0)
    w = R * (1 - t) ** 0.9 + 0.10 * t
    top = Z0 + RH - 0.45 * t ** 2.0
    bot = Z0 - RH + 2.75 * t ** 1.2
    return w, top, bot


X0 = L / 2   # nose tip at x = +X0


def surf(s, h, side=1, p=2.4):
    w, top, bot = prof(s)
    z = bot + h * (top - bot)
    zm = 0.5 * (top + bot); hz = top - zm
    u = max(-0.999, min(0.999, (z - zm) / hz))
    sn = math.copysign(abs(u) ** (p / 2), u)
    cs = math.sqrt(max(0.0, 1 - sn * sn))
    y = side * w * cs ** (2 / p)
    nv = mathutils.Vector((0, side * cs / max(w, 1e-3), sn / max(hz, 1e-3))).normalized()
    return mathutils.Vector((X0 - s, y, z)), nv


def patch(name, s0, s1, h0, h1, side, mat, off=0.014, ns=6, nh=5, round_ends=False):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); grid = []
    for i in range(ns + 1):
        row = []
        for j in range(nh + 1):
            s = s0 + (s1 - s0) * i / ns; h = h0 + (h1 - h0) * j / nh
            if round_ends:
                u = 2 * i / ns - 1; v = 2 * j / nh - 1
                k = math.sqrt(max(1e-6, u * u + v * v)); m = max(abs(u), abs(v)) / k if k > 1e-6 else 1
                s = (s0 + s1) / 2 + (s - (s0 + s1) / 2) * m; h = (h0 + h1) / 2 + (h - (h0 + h1) / 2) * m
            p, nv = surf(s, h, side)
            row.append(bm.verts.new(p + nv * off))
        grid.append(row)
    for i in range(ns):
        for j in range(nh):
            f = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            bm.faces.new(f if side > 0 else tuple(reversed(f)))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat); smooth(ob)
    return ob


def merge(name, obs, parent):
    """join many small decal meshes into one object (fewer objects, one boolean modifier)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    mats = []
    for ob in obs:
        tmp = ob.data.copy(); tmp.transform(ob.matrix_basis)
        mi = 0
        if ob.data.materials:
            m = ob.data.materials[0]
            if m not in mats:
                mats.append(m)
            mi = mats.index(m)
        b2 = bmesh.new(); b2.from_mesh(tmp)
        for f in b2.faces:
            f.material_index = mi
        b2.to_mesh(tmp); b2.free()
        bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        bpy.data.objects.remove(ob)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); link(o, parent); smooth(o)
    return o


def decal_text(name, body, size, mat, s, h, side, off=0.016):
    """text wrapped on the fuselage side, readable from outside"""
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.font = bpy.data.fonts.load(FONT_B, check_existing=True)
    cu.size = size; cu.extrude = 0.002; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    tmp = bpy.data.objects.new(name + "_tmp", cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    long_e = [e for e in bm.edges if e.calc_length() > size * 0.1]
    if long_e:
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=2, use_grid_fill=False)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    p0, _ = surf(s, h, side)
    for v in me.vertices:
        u, vv, d = v.co
        x = p0.x - side * u
        z = p0.z + vv
        ss = X0 - x
        w2, t2, b2 = prof(ss)
        q, nv = surf(ss, (z - b2) / max(1e-4, t2 - b2), side)
        v.co = q + nv * (off + d)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat)
    return ob


def fin_text(name, body, size, mat, fin, side, xc, zc, off=0.006):
    """text projected onto the (vertical) fin surface along Y, readable from that side"""
    from mathutils.bvhtree import BVHTree
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.font = bpy.data.fonts.load(FONT_B, check_existing=True)
    cu.size = size; cu.extrude = 0.002; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    tmp = bpy.data.objects.new(name + "_tmp", cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    bvh = BVHTree.FromObject(fin, dg)
    for v in me.vertices:
        u, vv, dd = v.co
        x = xc - side * u
        z = zc + vv
        hit = bvh.ray_cast(mathutils.Vector((x, side * 3.0, z)), mathutils.Vector((0, -side, 0)))
        y = hit[0].y if hit[0] is not None else side * 0.2
        v.co = (x, y + side * (off + dd), z)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat)
    return ob


# ------------------------------------------------------------------ materials
def mat_livery(name="dc9_livery"):
    if name in K._M:
        return K._M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.32; b.inputs["Coat Weight"].default_value = 0.2
    ah = N.new("ShaderNodeAttribute"); ah.attribute_name = "h"
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    stops = [(0.0, GREY), (0.30, rgb(176, 178, 180)), (0.42, WHITE), (0.475, ORANGE), (0.625, WHITE), (1.0, WHITE)]
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[-1]
    for p_, c in stops[1:-1]:
        e = cr.elements.new(p_); e.color = c
    Lk.new(ah.outputs["Fac"], ramp.inputs["Fac"])
    # the cheat line sweeps down onto the nose and ends in a point under the cockpit (refs/gdc9.jpg)
    asn = N.new("ShaderNodeAttribute"); asn.attribute_name = "s"
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.012
    Lk.new(asn.outputs["Fac"], lt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    Lk.new(lt.outputs[0], mix.inputs["Factor"]); Lk.new(ramp.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = rgb(40, 40, 44)
    Lk.new(mix.outputs[2], b.inputs["Base Color"])
    K._grime(m, b, 0.10, 2.5)
    K._M[name] = m
    return m


def mat_tail(name="dc9_tail"):
    """fin: white with an orange-red diagonal band (attribute 'band' 0/1 baked per vertex)"""
    if name in K._M:
        return K._M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.32; b.inputs["Coat Weight"].default_value = 0.2
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Object"], sep.inputs[0])
    # stylised garuda stripes (refs/gdc9.jpg): two bands parallel to the leading edge, one high, one low,
    # red "garuda" title in the white between. d = 0.759 (x - fx) + 0.651 (z - z_root)
    fx, zr = X0 - 27.4, Z0 + 1.2
    def mth(op, a=None, b=None, va=None, vb=None):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        if a is not None: Lk.new(a, n_.inputs[0])
        else: n_.inputs[0].default_value = va
        if b is not None: Lk.new(b, n_.inputs[1])
        else: n_.inputs[1].default_value = vb
        return n_.outputs[0]
    dx = mth("MULTIPLY", sep.outputs["X"], vb=0.759)
    dz = mth("MULTIPLY", sep.outputs["Z"], vb=0.651)
    d = mth("ADD", mth("ADD", dx, dz), vb=-0.759 * fx - 0.651 * zr)
    inb = mth("MULTIPLY", mth("GREATER_THAN", d, vb=-2.05), mth("LESS_THAN", d, vb=-1.05))
    zhi = mth("GREATER_THAN", sep.outputs["Z"], vb=Z0 + 4.45)
    zlo = mth("LESS_THAN", sep.outputs["Z"], vb=Z0 + 2.75)
    band = mth("MULTIPLY", inb, mth("MINIMUM", mth("ADD", zhi, zlo), vb=1.0))
    class _W: pass
    mul = _W(); mul.outputs = [band]
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    Lk.new(mul.outputs[0], mix.inputs["Factor"]); mix.inputs[6].default_value = WHITE; mix.inputs[7].default_value = ORANGE
    Lk.new(mix.outputs[2], b.inputs["Base Color"])
    K._grime(m, b, 0.08, 2.0)
    K._M[name] = m
    return m


def mats():
    return dict(
        liv=mat_livery(),
        white=K.mat_paint_white("dc9_white"),
        wing=K.mat_basic("dc9_wing", rgb(146, 148, 150), 0.42, 0.35),
        metal=K.mat_basic("dc9_metal", rgb(170, 172, 176), 0.28, 0.85),
        dark=K.mat_basic("dc9_dark", rgb(22, 22, 24), 0.5),
        glass=K.mat_basic("dc9_glass", rgb(10, 12, 16), 0.06, 0.0, coat=1.0),
        win=K.mat_basic("dc9_win", rgb(14, 16, 20), 0.12, coat=0.8),
        win_in=K.mat_basic("dc9_win_in", rgb(120, 140, 160), 0.2, emit=rgb(150, 170, 190), es=0.6),
        tyre=K.mat_basic("dc9_tyre", rgb(16, 16, 16), 0.75),
        hub=K.mat_basic("dc9_hub", rgb(150, 150, 150), 0.35, 0.7),
        orange=K.mat_basic("dc9_orange", ORANGE, 0.35),
        black=K.mat_basic("dc9_black", BLACK, 0.4),
        red=K.mat_basic("dc9_red", rgb(196, 40, 30), 0.4),
        tail=mat_tail(),
        slide=K.mat_basic("dc9_slide", rgb(196, 150, 24), 0.55),
        door=mat_livery(),
    )


# ------------------------------------------------------------------ DC-9
WIN_S = [7.4 + 0.508 * i for i in range(37)]          # cabin windows (stations from nose)
OW_EXITS = (14.6, 15.6)                                 # over-wing exits (stations)
L1 = (4.05, 4.95)                                       # forward left passenger door (stations)
R1 = (4.35, 5.10)                                       # forward right service door
FLOOR_Z = Z0 - 0.95


def build(name="Woyla", reg="PK-GNJ", gear=True, cabin=True, livery=True, crew_door_open=False, acname="Woyla"):
    """returns dict with root empty + parts. Parts that the cut-away must cut are listed in P['cut']."""
    M = mats()
    root = bpy.data.objects.new(name, None); link(root)
    P = {"root": root, "cut": [], "doors": {}, "slides": {}, "M": M}

    # fuselage skin with thickness (the cut-away shows a real wall, not a ghost)
    st = []
    for i in range(0, 90):
        s = (i / 89) ** 1.0 * L
        s = min(L - 0.01, max(0.0, s))
        w, top, bot = prof(s)
        st.append((X0 - s, w, top, bot, s / L))
    fus = K.loft(name + "_fus", st, n=64, p=2.4)
    fus.data.materials.append(M["liv"]); link(fus, root)
    bm_ = bmesh.new(); bm_.from_mesh(fus.data); bmesh.ops.reverse_faces(bm_, faces=bm_.faces[:]); bm_.to_mesh(fus.data); bm_.free()
    fus.data.update()   # loft normals point inward; flip so solidify offset -1 thickens toward the cabin
    so = fus.modifiers.new("solid", "SOLIDIFY"); so.thickness = 0.09; so.offset = -1.0; so.use_rim = True
    # inner shell + cut edge get the cabin lining colour, not the livery
    fus.data.materials.append(K.mat_basic("cab_lining", rgb(176, 170, 156), 0.6))
    so.material_offset = 1; so.material_offset_rim = 1
    P["fus"] = fus; P["cut"].append(fus)

    decals = []
    for side in (1, -1):
        # cockpit windscreen: 3 panes per side + eyebrow
        decals.append(patch(f"ws{side}a", 1.55, 2.25, 0.60, 0.74, side, M["glass"], off=0.012))
        decals.append(patch(f"ws{side}b", 2.32, 2.92, 0.62, 0.75, side, M["glass"], off=0.012))
        decals.append(patch(f"ws{side}c", 3.00, 3.40, 0.64, 0.73, side, M["glass"], off=0.012, round_ends=True))
        for s in WIN_S:
            if OW_EXITS[0] - 0.2 < s < OW_EXITS[1] + 0.25:
                continue
            decals.append(patch(f"w{side}_{s:.1f}", s - 0.12, s + 0.12, 0.535, 0.600, side, M["win"], off=0.012, ns=4, nh=4, round_ends=True))
            wi = patch(f"wi{side}_{s:.1f}", s - 0.13, s + 0.13, 0.530, 0.605, side, M["win_in"], off=-0.10, ns=4, nh=4, round_ends=True)
            for p_ in wi.data.polygons:
                p_.flip()
            decals.append(wi)
        # over-wing exit outlines + their windows
        for s0 in OW_EXITS:
            decals.append(patch(f"ow{side}_{s0}", s0 - 0.28, s0 + 0.28, 0.40, 0.66, side, M["dark"], off=0.010, ns=4, nh=4))
            decals.append(patch(f"oww{side}_{s0}", s0 - 0.12, s0 + 0.12, 0.535, 0.600, side, M["win"], off=0.013, ns=4, nh=4, round_ends=True))
        # door outlines
        d = L1 if side > 0 else R1
        for (a, b_, h0, h1) in ((d[0] - 0.02, d[0] + 0.02, 0.24, 0.72), (d[1] - 0.02, d[1] + 0.02, 0.24, 0.72),
                                (d[0], d[1], 0.715, 0.735), (d[0], d[1], 0.235, 0.255)):
            decals.append(patch(f"do{side}_{a:.2f}_{h0}", a, b_, h0, h1, side, M["dark"], off=0.011, ns=2, nh=3))
    if livery:
        for side in (1, -1):
            # flag on the forward fuselage
            decals.append(patch(f"flr{side}", 6.25, 6.85, 0.665, 0.705, side, M["red"], off=0.012, ns=3, nh=2))
            decals.append(patch(f"flw{side}", 6.25, 6.85, 0.630, 0.665, side, M["white"], off=0.012, ns=3, nh=2))
            decals.append(decal_text(f"t_ia{side}", "indonesian airways", 0.56, M["black"], 12.4, 0.70, side))
            if reg:
                decals.append(decal_text(f"t_reg{side}", reg, 0.30, M["black"], 26.2, 0.66, side))
            if acname:
                decals.append(decal_text(f"t_name{side}", acname, 0.20, M["black"], 2.6, 0.40, side))
    dec = merge(name + "_decals", decals, root)
    P["decals"] = dec; P["cut"].append(dec)

    # tail cone
    cone = K.lathe(name + "_cone", [(0.0, 0.10), (-0.9, 0.0)], M["white"], X0 - L, 0, prof(L)[1] - 0.25 if False else Z0 + 0.85, 16)
    link(cone, root)

    # ---------------- wings: low wing, LE root at station 12.6, 24 deg sweep, 3 deg dihedral
    xr = X0 - 12.6
    secs = []
    for k in range(7):
        u = k / 6
        span = 1.5 + u * (14.23 - 1.5)
        le = xr - (span - 1.5) * math.tan(math.radians(24))
        ch = 6.2 * (1 - u) + 1.55 * u
        z = Z0 - 1.20 + (span - 1.5) * math.tan(math.radians(3))
        secs.append((le, span, z, ch, 0.13 - 0.03 * u))
    for side in (1, -1):
        sc_ = [(a, side * b_, c, d, e) for a, b_, c, d, e in secs]
        if side < 0:
            sc_ = sc_[::-1]
        w = K.wing_loft(f"{name}_wing{side}", sc_, M["wing"], camber=0.02, cattr=False)
        link(w, root)
        # wing-fuselage fairing
        f = K.lathe(f"{name}_fair{side}", [(0.6, 0.0), (0.0, 0.55), (-5.5, 0.55), (-6.8, 0.0)], M["liv"], xr + 0.3, side * 1.25, Z0 - 1.15, 20)
        f.scale = (1, 0.9, 0.55); link(f, root)

    # ---------------- engines: JT8D on pylons, rear fuselage
    ex = X0 - 24.6
    for side in (1, -1):
        y, z = side * 3.05, Z0 + 0.55
        nac = K.lathe(f"{name}_nac{side}", [(0.0, 0.62), (-0.15, 0.74), (-0.9, 0.78), (-3.6, 0.74), (-4.9, 0.56), (-5.6, 0.44)],
                      M["metal"], ex, y, z, 40)
        link(nac, root)
        intake = K.lathe(f"{name}_int{side}", [(0.01, 0.0), (0.01, 0.60), (-0.6, 0.58), (-0.6, 0.0)], M["dark"], ex, y, z, 32)
        link(intake, root)
        noz = K.lathe(f"{name}_noz{side}", [(-5.55, 0.0), (-5.55, 0.42), (-5.3, 0.38), (-5.3, 0.0)], M["dark"], ex, y, z, 32)
        link(noz, root)
        py = K.wing_loft(f"{name}_pyl{side}", [(ex - 1.8, side * 1.3, z, 2.6, 0.10), (ex - 1.9, side * 2.45, z, 2.3, 0.10)],
                         M["white"], camber=0.0, cattr=False)
        link(py, root)

    # ---------------- T-tail
    fx = X0 - 27.4
    fin = K.wing_loft(f"{name}_fin", [(fx, Z0 + 1.2, 0, 5.6, 0.12), (fx - 1.6, Z0 + 3.4, 0, 4.2, 0.11), (fx - 3.9, Z0 + 5.75, 0, 3.0, 0.10)],
                      M["tail"], vertical=True, camber=0.0, cattr=False)
    link(fin, root)
    for side in (1, -1):
        hs = [(fx - 3.6, 0.0, Z0 + 5.80, 3.3, 0.10), (fx - 6.2, side * 5.6, Z0 + 5.95, 1.35, 0.09)]
        if side < 0:
            hs = hs[::-1]
        stab = K.wing_loft(f"{name}_stab{side}", hs, M["white"], camber=0.0, cattr=False)
        link(stab, root)
    # bullet fairing at the fin/stab junction
    bul = K.lathe(f"{name}_bullet", [(0.8, 0.0), (0.3, 0.26), (-2.8, 0.26), (-3.6, 0.0)], M["white"], fx - 3.2, 0, Z0 + 5.86, 20)
    link(bul, root)
    for side in (1, -1):
        t = fin_text(f"{name}_tg{side}", "garuda", 0.66, M["red"], fin, side, fx - 2.55, Z0 + 3.55)
        link(t, root)

    # ---------------- gear
    if gear:
        for side in (1, -1):
            gx, gy = X0 - 19.6, side * 2.5
            K.cyl_between(f"{name}_mg{side}", (gx, gy, 0.55), (gx, gy * 0.85, Z0 - 1.25), 0.11, M["metal"], root)
            for dy in (-0.33, 0.33):
                K.wheel(f"{name}_mw{side}{dy}", 0.55, 0.34, M["tyre"], M["hub"], root, (gx, gy + dy, 0.55))
        nx = X0 - 3.3
        K.cyl_between(f"{name}_ng", (nx, 0, 0.36), (nx, 0, Z0 - 1.25), 0.08, M["metal"], root)
        for dy in (-0.16, 0.16):
            K.wheel(f"{name}_nw{dy}", 0.36, 0.22, M["tyre"], M["hub"], root, (nx, dy, 0.36))

    # ---------------- doors that open + escape slides (hidden until deployed)
    P["doors"]["L1"] = door_panel(name + "_L1", L1, 1, M, root)
    P["doors"]["R1"] = door_panel(name + "_R1", R1, -1, M, root)
    for side in (1, -1):
        for s0 in OW_EXITS:
            P["doors"][f"OW{side}_{s0}"] = door_panel(f"{name}_OW{side}_{s0}", (s0 - 0.26, s0 + 0.26), side, M, root, h=(0.41, 0.65), hinge="top")
    P["slides"]["L1"] = slide(name + "_slL1", L1, 1, M, root)
    P["slides"]["R1"] = slide(name + "_slR1", R1, -1, M, root)

    if cabin:
        P.update(build_cabin(name, M, root))
    return P


def door_panel(name, ss, side, M, root, h=(0.25, 0.72), hinge="fwd"):
    """a separate skin patch over the opening; hinge empty rotates it open. returns hinge empty"""
    ob = patch(name, ss[0] + 0.03, ss[1] - 0.03, h[0] + 0.01, h[1] - 0.01, side, M["liv"], off=0.02, ns=4, nh=6)
    # thickness
    so = ob.modifiers.new("solid", "SOLIDIFY"); so.thickness = 0.06
    a, _ = surf(ss[0], 0.5, side) if hinge == "fwd" else surf((ss[0] + ss[1]) / 2, h[1], side)
    hg = bpy.data.objects.new(name + "_hinge", None); hg.location = a; link(hg, root)
    link(ob, hg); ob.location = -a
    hg["hinge"] = hinge; hg["side"] = side
    return hg


def open_door(hg, f0, f1, amount=1.0):
    """animate a door hinge open between frames f0..f1"""
    side = hg["side"]
    if hg["hinge"] == "fwd":
        hg.rotation_euler = (0, 0, 0); hg.keyframe_insert("rotation_euler", frame=f0)
        hg.rotation_euler = (0, 0, side * math.radians(160) * amount); hg.keyframe_insert("rotation_euler", frame=f1)
    else:   # over-wing hatch: hinges outward at the top, then is pushed out of the frame (shown moving away)
        hg.rotation_euler = (0, 0, 0); hg.keyframe_insert("rotation_euler", frame=f0)
        hg.rotation_euler = (-side * math.radians(80) * amount, 0, 0); hg.keyframe_insert("rotation_euler", frame=f1)


def slide(name, ss, side, M, root):
    """inflatable escape slide from the door sill to the ground; scale 0 until deployed (anim via deploy_slide)"""
    s_mid = (ss[0] + ss[1]) / 2
    sill, _ = surf(s_mid, 0.25, side)
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    length, width = 4.6, 1.05
    drop = sill.z - 0.05
    run = math.sqrt(max(0.1, length ** 2 - drop ** 2))
    # two side tubes + bed
    for dy, r in ((-width / 2, 0.16), (width / 2, 0.16)):
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=length)
        mat = mathutils.Matrix.Translation((0, dy, 0)) @ mathutils.Matrix.Rotation(math.pi / 2, 4, "X")
        bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
    ret = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width, length, 0.08), verts=ret["verts"])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(M["slide"]); smooth(ob, 30)
    hg = bpy.data.objects.new(name + "_root", None); link(hg, root)
    hg.location = (sill.x, sill.y, sill.z - 0.05)
    link(ob, hg)
    ang = math.atan2(drop, run)
    ob.location = (0, side * run / 2, -drop / 2)
    ob.rotation_euler = (side * ang, 0, 0)
    hg.scale = (0.001, 0.001, 0.001)
    return hg


def deploy_slide(hg, f0, f1):
    hg.scale = (0.001, 0.001, 0.001); hg.keyframe_insert("scale", frame=f0)
    hg.scale = (1, 0.35, 1); hg.keyframe_insert("scale", frame=f0 + (f1 - f0) // 2)
    hg.scale = (1, 1, 1); hg.keyframe_insert("scale", frame=f1)


# ------------------------------------------------------------------ cabin
SEAT_ROWS = [7.0 + 0.80 * i for i in range(24)]      # stations of seat rows (first class not modelled, 1981 all economy)


def mat_seat(name, col):
    return K.mat_basic(name, col, 0.85)


def seat_mesh(name, M):
    """one economy seat (1981 style): cushion, back, armrests, legs"""
    bm = bmesh.new()
    def box(c, s):
        r = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=r["verts"]); bmesh.ops.translate(bm, vec=c, verts=r["verts"])
    box((0, 0, 0.42), (0.46, 0.44, 0.12))             # cushion
    box((-0.22, 0, 0.78), (0.10, 0.44, 0.66))          # back (seat faces +X)
    box((-0.17, 0, 1.08), (0.14, 0.30, 0.14))          # head cushion
    for dy in (-0.235, 0.235):
        box((-0.02, dy, 0.60), (0.42, 0.04, 0.05))     # armrests
        box((0.05, dy, 0.18), (0.05, 0.04, 0.36))       # legs
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def build_cabin(name, M, root):
    """floor, seats 2+3, hat racks, ceiling light strips, side lining. Only stations 6..26 (cut-away zone)."""
    out = {"seats": []}
    floor_m = K.mat_basic("cab_floor", rgb(70, 52, 40), 0.9)
    lining = K.mat_basic("cab_lining", rgb(176, 170, 156), 0.6)
    seat_a = mat_seat("cab_seat_a", rgb(150, 78, 40))
    seat_b = mat_seat("cab_seat_b", rgb(120, 60, 34))
    rack = K.mat_basic("cab_rack", rgb(150, 144, 132), 0.5)
    light = K.mat_basic("cab_light", rgb(200, 190, 170), 0.5, emit=rgb(255, 214, 160), es=1.6)
    x_a, x_b = X0 - 5.6, X0 - 26.6
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x_a + x_b) / 2, 0, FLOOR_Z - 0.05))
    fl = bpy.context.active_object; fl.name = name + "_floor"; fl.scale = (x_a - x_b, 2 * R - 0.25, 0.1)
    fl.data.materials.append(floor_m); fl.parent = root
    out["cut_extra"] = []
    # side lining + hat racks as long boxes
    for side in (1, -1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x_a + x_b) / 2, side * (R - 0.55), Z0 + 0.95))
        r = bpy.context.active_object; r.name = f"{name}_rack{side}"; r.scale = (x_a - x_b, 0.36, 0.24)
        r.data.materials.append(rack); r.parent = root
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x_a + x_b) / 2, side * (R - 0.62), Z0 + 0.80))
        lt = bpy.context.active_object; lt.name = f"{name}_light{side}"; lt.scale = (x_a - x_b, 0.06, 0.03)
        lt.data.materials.append(light); lt.parent = root
    # aisle carpet strip
    car = K.mat_basic("cab_carpet", rgb(96, 34, 30), 0.95)
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x_a + x_b) / 2, 0.30, FLOOR_Z + 0.006))
    c = bpy.context.active_object; c.name = name + "_carpet"; c.scale = (x_a - x_b, 0.48, 0.012); c.data.materials.append(car); c.parent = root
    sm = seat_mesh(name + "_seatmesh", M)
    sm.materials.append(seat_a)
    sm2 = sm.copy(); sm2.materials[0] = seat_b
    # 2 seats on +Y (left, door side), aisle, 3 seats on -Y
    ys = [R - 0.52, R - 1.00, -(R - 1.52), -(R - 1.04), -(R - 0.56)]
    for i, s in enumerate(SEAT_ROWS):
        for j, y in enumerate(ys):
            ob = bpy.data.objects.new(f"{name}_seat{i}_{j}", sm if (i + j) % 3 else sm2)
            ob.location = (X0 - s, y, FLOOR_Z); link(ob, root)
            out["seats"].append((ob, i, j))
    # bulkhead behind the cockpit + forward galley wall (simple)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(X0 - 5.55, -0.9, Z0))
    b = bpy.context.active_object; b.name = name + "_bulk"; b.scale = (0.08, 1.6, 3.2); b.data.materials.append(lining); b.parent = root
    return out


def seat_pos(P, row, col):
    """world-ish local position (relative to root) of a seat cushion top for placing passengers"""
    s = SEAT_ROWS[row]
    ys = [R - 0.52, R - 1.00, -(R - 1.52), -(R - 1.04), -(R - 0.56)]
    return mathutils.Vector((X0 - s, ys[col], FLOOR_Z))


def add_cutter(P, s0, s1, h0=0.18, side=1, name="cutter"):
    """box cutter removing the +Y (left) side of the fuselage between stations s0..s1 above the floor.
    returns the cutter object; animate its scale.y from 0 (closed) to 1 (open)."""
    root = P["root"]
    cut = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0.5, 0), verts=r["verts"])  # box spans y 0..1 so scaling y opens from the axis outward
    bm.to_mesh(cut.data); bm.free()
    link(cut, root)
    zlo = FLOOR_Z + 0.02
    cut.location = (X0 - (s0 + s1) / 2, side * 0.25, (zlo + Z0 + RH + 0.4) / 2)
    cut.scale = ((s1 - s0), side * 3.0, (Z0 + RH + 0.4 - zlo))
    cut.display_type = "WIRE"; cut.hide_render = True
    targets = list(P["cut"])
    for hg in P["doors"].values():          # door panels inside the cut range must open with the skin
        targets += [c for c in hg.children if c.type == "MESH"]
    for ob in targets:
        bm_ = ob.modifiers.new("cutaway", "BOOLEAN"); bm_.object = cut; bm_.operation = "DIFFERENCE"; bm_.solver = "EXACT"
    return cut


def animate_cut(cut, f0, f1, open_=True):
    """open (or close) the cut-away: the box slides in from outside so the skin peels back from the top edge"""
    side = 1 if cut.scale.y >= 0 else -1
    z_open = cut.location.z
    z_closed = z_open + 6.0
    cut.location.z = z_closed if open_ else z_open; cut.keyframe_insert("location", index=2, frame=f0)
    cut.location.z = z_open if open_ else z_closed; cut.keyframe_insert("location", index=2, frame=f1)
