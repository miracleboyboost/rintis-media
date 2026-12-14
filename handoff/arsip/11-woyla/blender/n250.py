"""N250 Gatotkaca (PA-1, PK-XNG) and N219 built from numbers + reference photos (refs/).
Axes: nose points +X, left wing +Y, up +Z, wheels on z=0. Real size (metres).
N250-50: length 26.30, span 28.00, height 8.78, high wing, T-tail, 2x AE2100C, 6-blade props,
main gear in fuselage sponsons, test boom on the nose (flight-test prototype).
"""
import math, os
import bpy, bmesh, mathutils

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_I = os.path.join(HERE, "fonts", "LiberationSans-BoldItalic.ttf")
FONT_B = os.path.join(HERE, "fonts", "LiberationSans-Bold.ttf")


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(r, g, b):
    return (lin(r), lin(g), lin(b), 1.0)


def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def smooth(ob, angle=40):
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        ob.data.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass


# ------------------------------------------------------------------ materials
_M = {}


def mat_basic(name, col, rough=0.4, metal=0.0, coat=0.0, emit=None, es=1.0):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col = tuple(col) + (1.0,) * (4 - len(col))
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.15
    if emit:
        emit = tuple(emit) + (1.0,) * (4 - len(emit))
        b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = es
    _M[name] = m
    return m


def _grime(m, b, amount=0.12, scale=3.0):
    """multiply base colour with soft dirt noise + panel-line bump so paint is never a flat white field"""
    N, L = m.node_tree.nodes, m.node_tree.links
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[0].color = (1 - amount, 1 - amount, 1 - amount * 1.1, 1); ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    if src is not None:
        L.new(src, mul.inputs[6])
    else:
        mul.inputs[6].default_value = b.inputs["Base Color"].default_value
    L.new(ramp.outputs["Color"], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs["Base Color"])
    # fine orange-peel / rivet noise for highlights
    bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 140; L.new(tc.outputs["Object"], bn.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.04
    L.new(bn.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])


WHITE = rgb(212, 212, 206)   # rule 42: white paint <= #d8d8d2


def mat_paint_white(name="n250_white"):
    if name in _M:
        return _M[name]
    m = mat_basic(name, WHITE, 0.32, coat=0.25)
    _M.pop(name)
    _grime(m, m.node_tree.nodes["Principled BSDF"], 0.10, 2.5)
    _M[name] = m
    return m


def mat_livery(name="n250_livery", scheme="pa1"):
    """fuselage paint from vertex attributes: h = 0 belly .. 1 crown, s = metres from the nose"""
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.25
    ah = N.new("ShaderNodeAttribute"); ah.attribute_name = "h"
    asn = N.new("ShaderNodeAttribute"); asn.attribute_name = "s"
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "LINEAR"
    if scheme == "pa1":
        # PA-1 band (museum photo): navy belly, two blue stripes, cyan top stripe, hard edges
        cr.interpolation = "CONSTANT"
        stops = [(0.0, rgb(18, 34, 96)), (0.22, rgb(22, 64, 146)), (0.32, rgb(24, 104, 180)), (0.41, rgb(30, 160, 204)),
                 (0.50, WHITE), (1.0, WHITE)]
    else:  # n219: white with a thin blue/red cheat line
        stops = [(0.0, rgb(150, 154, 158)), (0.12, WHITE), (0.40, WHITE), (0.405, rgb(28, 60, 140)), (0.44, rgb(28, 60, 140)),
                 (0.445, rgb(186, 36, 40)), (0.465, rgb(186, 36, 40)), (0.47, WHITE), (1.0, WHITE)]
    cr.elements[0].position, cr.elements[0].color = stops[0]
    cr.elements[1].position, cr.elements[1].color = stops[-1]
    for p, c in stops[1:-1]:
        e = cr.elements.new(p); e.color = c
    L.new(ah.outputs["Fac"], ramp.inputs["Fac"])
    # black radome on the nose (s < 0.95 m)
    gt = N.new("ShaderNodeMath"); gt.operation = "LESS_THAN"; gt.inputs[1].default_value = 0.95 if scheme == "pa1" else 0.0
    L.new(asn.outputs["Fac"], gt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(gt.outputs[0], mix.inputs["Factor"]); L.new(ramp.outputs["Color"], mix.inputs[6]); mix.inputs[7].default_value = rgb(18, 18, 20)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    _grime(m, b, 0.10, 2.5)
    _M[name] = m
    return m


# ------------------------------------------------------------------ fuselage
def _ring(w, top, bot, n=56, p=2.35):
    pts = []
    zm = 0.5 * (top + bot)
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        y = w * math.copysign(abs(c) ** (2 / p), c)
        z = zm + (top - zm) * math.copysign(abs(s) ** (2 / p), s)
        pts.append((y, z))
    return pts


def loft(name, stations, n=56, p=2.35, cap=True):
    """stations: list of (x, w, top, bot, s). returns mesh object with 'h' and 's' attributes"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    hs, ss = [], []
    for x, w, top, bot, s in stations:
        ring = []
        for y, z in _ring(max(w, 1e-3), top, bot, n, p):
            ring.append(bm.verts.new((x, y, z)))
            hs.append((z - bot) / max(1e-4, top - bot)); ss.append(s)
        rings.append(ring)
    for a, b2 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b2[j], b2[i]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    ah = me.attributes.new("h", "FLOAT", "POINT"); ah.data.foreach_set("value", hs)
    asn = me.attributes.new("s", "FLOAT", "POINT"); asn.data.foreach_set("value", ss)
    ob = bpy.data.objects.new(name, me)
    smooth(ob, 60)
    return ob


L250 = 26.30
Z0 = 2.50          # fuselage centre line height (belly ~1.05 m above ground)
R = 1.42


def n250_profile(s):
    """half width, top z, bottom z at station s (m from nose)"""
    if s < 4.2:
        f = (s / 4.2)
        g = f ** 0.42
        w = R * g
        zc = Z0 - 0.42 * (1 - f) ** 2
        # cockpit: crown slopes down to the nose, chin rounder
        top = zc + R * (f ** 0.62) * 1.0
        bot = zc - R * g * 0.98
        return w, top, bot
    if s <= 16.6:
        return R, Z0 + R, Z0 - R
    t = (s - 16.6) / (L250 - 16.6)
    w = R * (1 - t) ** 0.85 + 0.06 * t
    top = Z0 + R - 0.55 * t ** 2.2
    bot = Z0 - R + (2.18) * t ** 1.15
    return w, top, bot


def surf(s, h, side=1, prof=n250_profile, x0=None, n=400, p=None):
    """point + outward normal on the fuselage at station s, normalised height h (0 belly..1 crown)"""
    n219 = prof.__name__ == "n219_profile"
    if x0 is None:
        x0 = (16.5 if n219 else L250) / 2
    if p is None:
        p = 3.2 if n219 else 2.35
    w, top, bot = prof(s)
    z = bot + h * (top - bot)
    zm = 0.5 * (top + bot); hz = (top - zm)
    u = (z - zm) / hz  # -1..1
    u = max(-0.999, min(0.999, u))
    # invert superellipse: |s|^(2/p) = u -> s = |u|^(p/2)
    sn = math.copysign(abs(u) ** (p / 2), u)
    cs = math.sqrt(max(0.0, 1 - sn * sn))
    y = side * w * cs ** (2 / p)
    # normal (approx) from the ellipse gradient
    ny = side * cs / max(w, 1e-3); nz = sn / max(hz, 1e-3)
    nv = mathutils.Vector((0, ny, nz)).normalized()
    return mathutils.Vector((x0 - s, y, z)), nv


def patch(name, s0, s1, h0, h1, side, mat, prof=n250_profile, off=0.012, ns=8, nh=6, round_ends=False):
    """thin decal mesh following the fuselage (windows, windscreen, door outline)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    grid = []
    for i in range(ns + 1):
        row = []
        for j in range(nh + 1):
            s = s0 + (s1 - s0) * i / ns; h = h0 + (h1 - h0) * j / nh
            if round_ends:
                # ellipse mask: pull corners inward
                u = 2 * i / ns - 1; v = 2 * j / nh - 1
                k = math.sqrt(max(1e-6, u * u + v * v)); m = max(abs(u), abs(v)) / k if k > 1e-6 else 1
                s = (s0 + s1) / 2 + (s - (s0 + s1) / 2) * m; h = (h0 + h1) / 2 + (h - (h0 + h1) / 2) * m
            p, nv = surf(s, h, side, prof)
            row.append(bm.verts.new(p + nv * off))
        grid.append(row)
    for i in range(ns):
        for j in range(nh):
            f = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            bm.faces.new(f if side > 0 else tuple(reversed(f)))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat); smooth(ob)
    return ob


# ------------------------------------------------------------------ lifting surfaces
def airfoil(t=0.15, n=24, camber=0.03):
    """closed airfoil polygon (x along chord 0..1 from LE, z), NACA-4 style"""
    pts_u, pts_l = [], []
    for i in range(n + 1):
        x = (1 - math.cos(math.pi * i / n)) / 2
        yt = 5 * t * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
        yc = camber * (x / 0.4 ** 2 * (0.8 - x) if x < 0.4 else (1 - x) / 0.6 ** 2 * (0.2 + x - 0.4 * 0)) * 0.4 if camber else 0
        if camber:
            yc = camber / 0.16 * (2 * 0.4 * x - x * x) if x < 0.4 else camber / 0.36 * ((1 - 0.8) + 2 * 0.4 * x - x * x)
        pts_u.append((x, yc + yt)); pts_l.append((x, yc - yt))
    return pts_u[::-1] + pts_l[1:-1]


def wing_loft(name, sections, mat, cmin=0.0, cmax=1.0, vertical=False, t=0.15, camber=0.03, cattr=True):
    """sections: list of (le_x, span_pos, z, chord, t). chord fraction cmin..cmax kept (aileron split).
    horizontal: span along Y; vertical: span along Z (fin)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    rings, cs = [], []
    for le_x, sp, zz, ch, th in sections:
        af = airfoil(th, 22, camber)
        ring = []
        for (cx, cz) in af:
            if cx < cmin - 1e-6 or cx > cmax + 1e-6:
                cx = min(max(cx, cmin), cmax)
            x = le_x - cx * ch
            if vertical:
                ring.append(bm.verts.new((x, cz * ch, sp)))
            else:
                ring.append(bm.verts.new((x, sp, zz + cz * ch)))
            cs.append(cx)
        rings.append(ring)
    n = len(rings[0])
    for a, b2 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b2[j], b2[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if cattr:
        at = me.attributes.new("c", "FLOAT", "POINT"); at.data.foreach_set("value", cs)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat); smooth(ob, 50)
    # consistent outward normals
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return ob


def mat_wing(name="n250_wing"):
    """white wing with dark grey de-icing boot on the leading edge (attribute c < 0.08)"""
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.34; b.inputs["Coat Weight"].default_value = 0.2
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "c"
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.075
    L.new(a.outputs["Fac"], lt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(lt.outputs[0], mix.inputs["Factor"]); mix.inputs[6].default_value = WHITE; mix.inputs[7].default_value = rgb(52, 54, 58)
    L.new(mix.outputs[2], b.inputs["Base Color"])
    _grime(m, b, 0.10, 2.0)
    _M[name] = m
    return m


def lathe(name, profile, mat, axis_x0, y, z, n=40):
    """surface of revolution around an X-parallel axis. profile: list of (dx, r) going backwards (dx<0 = aft)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    rings = []
    for dx, r in profile:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ring.append(bm.verts.new((axis_x0 + dx, y + r * math.cos(a), z + r * math.sin(a))))
        rings.append(ring)
    for a, b2 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], b2[i], b2[j], a[j]))
    bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[-1])))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat); smooth(ob, 60)
    return ob


def propeller(name, n_blades, radius, root_chord, mat_blade, mat_spin, spin_len, spin_r, parent):
    """hub empty at the spinner base, spins about local X"""
    hub = bpy.data.objects.new(name, None); link(hub, parent)
    sp = lathe(name + "_spinner", [(spin_len, 0.0), (spin_len * 0.85, spin_r * 0.42), (spin_len * 0.55, spin_r * 0.82),
                                   (spin_len * 0.2, spin_r), (0.0, spin_r)], mat_spin, 0, 0, 0, 32)
    link(sp, hub)
    for k in range(n_blades):
        me = bpy.data.meshes.new(f"{name}_b{k}"); bm = bmesh.new()
        secs = 16
        rings = []
        af = [(-0.5, 0.0), (-0.42, 0.45), (-0.2, 0.62), (0.1, 0.5), (0.35, 0.25), (0.5, 0.0), (0.3, -0.12), (0.0, -0.2), (-0.3, -0.18), (-0.45, -0.08)]
        for i in range(secs + 1):
            u = i / secs
            r = spin_r * 0.85 + (radius - spin_r * 0.85) * u
            # slender scimitar planform: narrow neck at the root, widest ~45 %, rounded swept tip
            ch = root_chord * (0.55 + 0.75 * math.sin(math.pi * min(1.0, u * 1.1)) ** 0.7) * (1 - 0.55 * max(0.0, (u - 0.8) / 0.2) ** 1.5)
            th = root_chord * (0.22 * (1 - u) + 0.05)
            sweep = 0.18 * root_chord * (u ** 2) * 3
            tw = math.radians(50 - 34 * u)
            ring = []
            for (cx, cz) in af:
                cxx = cx * ch + sweep
                czz = cz * th
                tx = cxx * math.sin(tw) + czz * math.cos(tw)
                tt = cxx * math.cos(tw) - czz * math.sin(tw)
                ring.append(bm.verts.new((tx - 0.05, tt, r)))
            rings.append(ring)
        na = len(af)
        for a, b2 in zip(rings, rings[1:]):
            for i in range(na):
                j = (i + 1) % na
                bm.faces.new((a[i], a[j], b2[j], b2[i]))
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
        bm.normal_update(); bm.to_mesh(me); bm.free()
        bl = bpy.data.objects.new(f"{name}_b{k}", me); bl.data.materials.append(mat_blade); smooth(bl, 50)
        bl.rotation_euler = (2 * math.pi * k / n_blades, 0, 0)
        link(bl, hub)
    return hub


def spin(hub, rev_per_frame, f0=1, f1=3000):
    hub.rotation_mode = "XYZ"
    hub.rotation_euler = (0, 0, 0); hub.keyframe_insert("rotation_euler", index=0, frame=f0)
    hub.rotation_euler = (2 * math.pi * rev_per_frame * (f1 - f0), 0, 0); hub.keyframe_insert("rotation_euler", index=0, frame=f1)
    import common as C
    for fc in C.fcurves(hub.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def wheel(name, r, w, mat_tyre, mat_hub, parent, loc):
    t = lathe(name, [(w / 2, r * 0.55), (w / 2, r * 0.9), (w * 0.35, r), (-w * 0.35, r), (-w / 2, r * 0.9), (-w / 2, r * 0.55)],
              mat_tyre, 0, 0, 0, 36)
    t.rotation_euler = (0, 0, math.pi / 2); t.location = loc; link(t, parent)
    h = lathe(name + "_hub", [(w / 2 + 0.005, 0.0), (w / 2 + 0.005, r * 0.55), (-w / 2 - 0.005, r * 0.55), (-w / 2 - 0.005, 0.0)],
              mat_hub, 0, 0, 0, 24)
    h.rotation_euler = (0, 0, math.pi / 2); h.location = loc; link(h, parent)
    return t


def cyl_between(name, a, b, r, mat, parent, n=12):
    a, b = mathutils.Vector(a), mathutils.Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=d.length, location=(a + b) / 2)
    ob = bpy.context.active_object; ob.name = name
    ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.unlink(ob) if False else None
    ob.parent = parent
    return ob


def decal_text(name, body, size, font, mat, parent, s, h, side, off, shear=0.0, offset=0.0, prof=None):
    """text wrapped onto the fuselage side, readable from outside (nose on the reader's left on +Y)"""
    prof = prof or n250_profile
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size; cu.extrude = 0.003; cu.shear = shear; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.offset = offset
    tmp = bpy.data.objects.new(name + "_tmp", cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    # glyph caps are big n-gons: triangulate + subdivide so the wrapped text follows the curved skin
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    long_e = [e for e in bm.edges if e.calc_length() > size * 0.08]
    if long_e:
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=3, use_grid_fill=False)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    p0, _ = surf(s, h, side, prof)
    w, top, bot = prof(s)
    for v in me.vertices:
        u, vv, d = v.co  # u along text (reader's right = -side*X), vv up, d depth
        x = p0.x - side * u
        z = p0.z + vv
        ss = L250 / 2 - x if prof is n250_profile else L219 / 2 - x
        w2, t2, b2 = prof(ss)
        hh = (z - b2) / max(1e-4, t2 - b2)
        q, nv = surf(ss, hh, side, prof, x0=(L250 / 2 if prof is n250_profile else L219 / 2))
        v.co = q + nv * (off + d)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat)
    link(ob, parent)
    return ob


def text_obj(name, body, size, font, mat, parent, loc, rot, extrude=0.004, shear=0.0, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body
    cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.size = size; cu.extrude = extrude; cu.shear = shear; cu.align_x = align; cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat)
    ob.location = loc; ob.rotation_euler = rot
    link(ob, parent)
    return ob


# ------------------------------------------------------------------ N250
def build_n250(name="N250", gear_down=True, prop_rpf=0.21, livery=True, with_boom=True, detach_wings=False):
    """returns dict of parts. Root empty at the ground under the fuselage centre."""
    root = bpy.data.objects.new(name, None); link(root)
    P = {"root": root}
    white = mat_paint_white(); liv = mat_livery() if livery else white
    glass = mat_basic("n250_glass", rgb(14, 18, 24), 0.06, coat=0.0)
    blade = mat_basic("n250_blade", rgb(22, 22, 24), 0.55)
    spinm = mat_basic("n250_spinner", rgb(150, 152, 156), 0.28, metal=0.85)
    tyre = mat_basic("n250_tyre", rgb(24, 24, 24), 0.8)
    metal = mat_basic("n250_strut", rgb(160, 162, 166), 0.3, metal=0.9)
    grey = mat_basic("n250_grey", rgb(70, 72, 76), 0.5)
    navy = mat_basic("n250_navy", rgb(22, 40, 110), 0.35, coat=0.2)
    red = mat_basic("n250_red", rgb(196, 30, 34), 0.4)
    x0 = L250 / 2
    # fuselage
    st = []
    s_list = [0.0, 0.05, 0.15, 0.3, 0.5, 0.75, 1.0, 1.4, 1.9, 2.5, 3.1, 3.7, 4.2, 5, 7, 9, 11, 13, 15, 16.6,
              17.6, 18.6, 19.6, 20.6, 21.6, 22.6, 23.6, 24.6, 25.4, 26.0, 26.3]
    for s in s_list:
        w, top, bot = n250_profile(s)
        st.append((x0 - s, w, top, bot, s))
    fus = loft(name + "_fuselage", st); fus.data.materials.append(liv); link(fus, root); P["fuselage"] = fus
    # windscreen (4 panes) + cabin windows + door outline
    for side in (1, -1):
        # windscreen: front pane, side pane, small aft pane (museum photo)
        for (a0, a1, h0, h1) in [(1.25, 2.0, 0.66, 0.88), (2.08, 2.78, 0.68, 0.90), (2.86, 3.3, 0.70, 0.88)]:
            link(patch(f"{name}_ws{side}{a0}", a0, a1, h0, h1, side, glass, off=0.01), root)
        for k in range(16):
            s = 10.0 + k * 0.72
            link(patch(f"{name}_win{side}_{k}", s - 0.15, s + 0.15, 0.61, 0.73, side, glass, off=0.008, ns=6, nh=6, round_ends=True), root)
        # forward door outline (red) on the left side; small aft service door
        if side == 1:
            for (a0, a1, h0, h1) in [(4.45, 4.52, 0.40, 0.90), (5.55, 5.62, 0.40, 0.90), (4.45, 5.62, 0.89, 0.91), (4.45, 5.62, 0.40, 0.42),
                                     (15.6, 15.64, 0.44, 0.74), (16.28, 16.32, 0.44, 0.74), (15.6, 16.32, 0.73, 0.745), (15.6, 16.32, 0.44, 0.455)]:
                link(patch(f"{name}_door{a0}{h0}", a0, a1, h0, h1, side, red, off=0.009, ns=3, nh=4), root)
    # sponsons (main gear pods)
    for side in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(x0 - 14.6, side * 0.92, 1.42))
        sp = bpy.context.active_object; sp.name = f"{name}_sponson{side}"; sp.scale = (3.9, 0.46, 0.46)
        sp.data.materials.append(liv)
        # sponson takes the livery colour of the lower band: give it attributes like the fuselage belly
        ah = sp.data.attributes.new("h", "FLOAT", "POINT"); ah.data.foreach_set("value", [(1.42 + 0.46 * v.co.z - (Z0 - R)) / (2 * R) for v in sp.data.vertices])
        asn = sp.data.attributes.new("s", "FLOAT", "POINT"); asn.data.foreach_set("value", [14.0] * len(sp.data.vertices))
        smooth(sp, 80); bpy.context.scene.collection.objects.unlink(sp); link(sp, root)
    # wing (high, on top of the fuselage). root LE at s=9.9
    zw = Z0 + R + 0.18
    le_root = x0 - 10.7
    dih = math.tan(math.radians(1.5))
    secs = []
    for y, ch, th in [(0.0, 2.95, 0.17), (2.0, 2.85, 0.165), (4.3, 2.7, 0.16), (8.4, 2.15, 0.145), (13.6, 1.35, 0.12), (14.0, 1.2, 0.11)]:
        le = le_root - (2.95 - ch) * 0.3
        secs.append((le, y, zw + y * dih, ch, th))
    wings = []
    for side in (1, -1):
        inner = [(le, side * y, z, ch, th) for (le, y, z, ch, th) in secs if y <= 8.4]
        outer = [(le, side * y, z, ch, th) for (le, y, z, ch, th) in secs if y >= 8.4]
        wi = wing_loft(f"{name}_wing_in{side}", inner if side > 0 else inner[::-1], mat_wing())
        wo = wing_loft(f"{name}_wing_out{side}", outer if side > 0 else outer[::-1], mat_wing(), 0.0, 0.74)
        wg = bpy.data.objects.new(f"{name}_wingset{side}", None); link(wg, root)
        link(wi, wg); link(wo, wg)
        # aileron hinged at 74 % chord
        ail = wing_loft(f"{name}_aileron{side}", outer if side > 0 else outer[::-1], mat_wing(), 0.74, 1.0, cattr=False)
        hinge = bpy.data.objects.new(f"{name}_ail_hinge{side}", None); link(hinge, wg)
        le8 = secs[3][0]; ch8 = secs[3][3]
        hinge.location = (le8 - 0.74 * ch8, side * 8.4, secs[3][2])
        # hinge axis along the span (approximately Y)
        for v in ail.data.vertices:
            v.co -= mathutils.Vector(hinge.location)
        link(ail, hinge)
        P[f"aileron{side}"] = hinge
        # flap fairings (3 small canoe fairings under the inner wing)
        for fy in (5.2, 7.3):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(le_root - 2.4, side * fy, zw - 0.12 + fy * dih))
            ff = bpy.context.active_object; ff.scale = (0.9, 0.09, 0.14); ff.data.materials.append(white)
            bpy.context.scene.collection.objects.unlink(ff); link(ff, wg); smooth(ff, 80)
        wings.append(wg)
        # nacelle
        # nacelle: bulky, top flush with the wing upper surface, belly hangs ~1 m under the wing, long aft fairing
        ny = side * 4.1
        nz = zw - 0.28 + 4.1 * dih
        nx = le_root + 2.7
        nac = lathe(f"{name}_nacelle{side}", [(0.0, 0.42), (-0.15, 0.58), (-0.6, 0.70), (-1.8, 0.74), (-3.2, 0.72), (-4.6, 0.6),
                                              (-5.9, 0.36), (-6.6, 0.1)], white, 0, 0, 0, 40)
        nac.location = (nx, ny, nz); nac.scale = (1, 0.92, 1.28); link(nac, wg)
        # chin intake under the spinner + exhaust stub
        link(lathe(f"{name}_intake{side}", [(0.02, 0.2), (-0.12, 0.25), (-0.3, 0.22)], grey, nx - 0.45, ny, nz - 0.72, 16), wg)
        link(lathe(f"{name}_exh{side}", [(0.0, 0.16), (-0.35, 0.15)], grey, nx - 3.3, ny + side * 0.6, nz + 0.15, 16), wg)
        prop = propeller(f"{name}_prop{side}", 6, 1.95, 0.30, blade, spinm, 0.95, 0.42, wg)
        prop.location = (nx + 0.02, ny, nz)
        spin(prop, prop_rpf * (1 if side > 0 else -1))
        P[f"prop{side}"] = prop
    P["wings"] = wings
    # wing-fuselage fairing
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(le_root - 1.6, 0, Z0 + R - 0.12))
    wf = bpy.context.active_object; wf.name = name + "_wingfair"; wf.scale = (3.6, 1.0, 0.36); wf.data.materials.append(white)
    smooth(wf, 80); bpy.context.scene.collection.objects.unlink(wf); link(wf, root)
    # fin + T-tail
    fin_root_s, fin_root_c = 19.2, 6.6
    fin_top = Z0 + R - 0.2 + 4.85
    s_top = 23.4
    fin = wing_loft(name + "_fin", [(x0 - fin_root_s, Z0 + R - 0.35, 0, fin_root_c, 0.11), (x0 - 21.4, Z0 + R + 2.0, 0, 4.55, 0.11),
                                     (x0 - s_top, fin_top, 0, 2.55, 0.11)], white, vertical=True, camber=0.0)
    fin.data.materials.clear(); fin.data.materials.append(white); link(fin, root)
    for side in (1, -1):
        hs = [(x0 - s_top + 0.25, 0.0, fin_top - 0.05, 2.35, 0.11), (x0 - s_top - 0.55, side * 4.8, fin_top + 0.08, 1.25, 0.1)]
        stab = wing_loft(f"{name}_stab{side}", hs if side > 0 else hs[::-1], mat_wing(), 0.0, 0.7, camber=0.0)
        link(stab, root)
        elv = wing_loft(f"{name}_elev{side}", hs if side > 0 else hs[::-1], mat_wing(), 0.7, 1.0, camber=0.0, cattr=False)
        eh = bpy.data.objects.new(f"{name}_elev_hinge{side}", None); link(eh, root)
        eh.location = (x0 - s_top + 0.25 - 0.7 * 2.35, 0, fin_top - 0.05)
        for v in elv.data.vertices:
            v.co -= mathutils.Vector(eh.location)
        link(elv, eh); P[f"elev{side}"] = eh
    # small Indonesian flag on the fin + registration + N250 titles
    for side in (1, -1):
        y = side * 0.24
        fl = bpy.data.objects.new(f"{name}_flagr{side}", None)
        for k, col in ((0, red), (1, white)):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(x0 - 23.2, side * 0.155, fin_top - 0.55 - k * 0.15))
            pl = bpy.context.active_object; pl.scale = (0.45, 1, 0.15); pl.rotation_euler = (math.pi / 2, 0, 0)
            pl.data.materials.append(col); bpy.context.scene.collection.objects.unlink(pl); link(pl, root)
    if livery:
        for side in (1, -1):
            decal_text(f"{name}_title{side}", "N250", 1.5, FONT_I, navy, root, 7.9, 0.33, side, 0.035, 0.30)
            decal_text(f"{name}_title_ol{side}", "N250", 1.5, FONT_I, white, root, 7.9, 0.33, side, 0.026, 0.30, offset=0.045)
            decal_text(f"{name}_reg{side}", "PK-XNG", 0.24, FONT_B, mat_basic("n250_reg", rgb(60, 62, 66), 0.4), root, 21.4, 0.60, side, 0.02)
            decal_text(f"{name}_name{side}", "Gatotkaca", 0.22, FONT_I, red, root, 3.4, 0.40, side, 0.02, 0.2)
    # test boom on the nose (red/white)
    if with_boom:
        nose = mathutils.Vector((x0 + 0.02, 0, n250_profile(0.0)[1] * 0.5 + n250_profile(0.0)[2] * 0.5))
        for k in range(8):
            a = nose + mathutils.Vector((0.3 * k, 0, 0)); b = a + mathutils.Vector((0.3, 0, 0))
            cyl_between(f"{name}_boom{k}", a, b, 0.035 - 0.002 * k, red if k % 2 == 0 else white, root)
    # landing gear
    gear = bpy.data.objects.new(name + "_gear", None); link(gear, root)
    for side in (1, -1):
        for dx in (-0.25, 0.25):
            wheel(f"{name}_mw{side}{dx}", 0.44, 0.28, tyre, metal, gear, (x0 - 14.4, side * (1.0 + (0.0 if dx < 0 else 0.32)), 0.44))
        cyl_between(f"{name}_mstrut{side}", (x0 - 14.4, side * 1.16, 0.44), (x0 - 14.3, side * 1.1, 1.2), 0.09, metal, gear)
    for dy in (-0.17, 0.17):
        wheel(f"{name}_nw{dy}", 0.34, 0.2, tyre, metal, gear, (x0 - 2.3, dy, 0.34))
    cyl_between(name + "_nstrut", (x0 - 2.3, 0, 0.34), (x0 - 2.15, 0, 1.55), 0.07, metal, gear)
    P["gear"] = gear
    if not gear_down:
        gear.hide_render = True
        for c in gear.children_recursive:
            c.hide_render = True
    return P


def set_gear(P, visible, frame):
    for ob in [P["gear"]] + list(P["gear"].children_recursive):
        ob.hide_render = not visible
        ob.keyframe_insert("hide_render", frame=frame)


# ------------------------------------------------------------------ N219 (19 seats, strut-braced high wing, fixed gear)
L219 = 16.5


def n219_profile(s):
    Rw, Rh, Zc = 0.95, 0.98, 1.95
    if s < 3.0:
        f = s / 3.0
        g = f ** 0.5
        zc = Zc - 0.35 * (1 - f) ** 2
        return Rw * g, zc + Rh * f ** 0.7, zc - Rh * g
    if s < 11.0:
        return Rw, Zc + Rh, Zc - Rh
    t = (s - 11.0) / (L219 - 11.0)
    return Rw * (1 - t) ** 0.8 + 0.05, Zc + Rh - 0.3 * t ** 2, Zc - Rh + 1.6 * t ** 1.1


def build_n219(name="N219", prop_rpf=0.2):
    root = bpy.data.objects.new(name, None); link(root)
    P = {"root": root}
    white = mat_paint_white(); liv = mat_livery("n219_livery", "n219")
    glass = mat_basic("n250_glass", rgb(14, 18, 24), 0.06)
    blade = mat_basic("n250_blade", rgb(22, 22, 24), 0.55)
    spinm = mat_basic("n250_spinner", rgb(150, 152, 156), 0.28, metal=0.85)
    tyre = mat_basic("n250_tyre", rgb(24, 24, 24), 0.8)
    metal = mat_basic("n250_strut", rgb(160, 162, 166), 0.3, metal=0.9)
    x0 = L219 / 2
    st = [(x0 - s, *n219_profile(s), s) for s in [0, 0.1, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0, 5, 8, 11, 12, 13, 14, 15, 16, 16.5]]
    fus = loft(name + "_fuselage", st, p=3.2); fus.data.materials.append(liv); link(fus, root)
    for side in (1, -1):
        link(patch(f"{name}_ws{side}", 1.05, 1.9, 0.66, 0.86, side, glass, prof=n219_profile, off=0.01), root)
        for k in range(7):
            s = 3.6 + k * 0.95
            link(patch(f"{name}_win{side}{k}", s - 0.18, s + 0.18, 0.55, 0.7, side, glass, prof=n219_profile, off=0.008), root)
    zw = 1.95 + 0.98 + 0.12
    le = x0 - 5.6
    for side in (1, -1):
        secs = [(le, side * 0.0, zw, 1.85, 0.15), (le, side * 9.75, zw + 0.1, 1.65, 0.13)]
        w = wing_loft(f"{name}_wing{side}", secs if side > 0 else secs[::-1], mat_wing()); link(w, root)
        # strut
        cyl_between(f"{name}_strut{side}", (le - 0.9, side * 1.0, 0.95), (le - 0.9, side * 5.2, zw - 0.05), 0.06, white, root)
        ny = side * 2.9
        link(lathe(f"{name}_nac{side}", [(0.0, 0.3), (-0.2, 0.42), (-1.5, 0.45), (-2.8, 0.3), (-3.3, 0.05)], white, le + 1.6, ny, zw - 0.25, 28), root)
        pr = propeller(f"{name}_prop{side}", 4, 1.3, 0.24, blade, spinm, 0.6, 0.26, root)
        pr.location = (le + 1.62, ny, zw - 0.25); spin(pr, prop_rpf)
        P[f"prop{side}"] = pr
        # fixed main gear with fairing
        cyl_between(f"{name}_mg{side}", (x0 - 7.2, side * 0.9, 1.1), (x0 - 7.4, side * 1.6, 0.4), 0.07, metal, root)
        wheel(f"{name}_mw{side}", 0.38, 0.22, tyre, metal, root, (x0 - 7.4, side * 1.65, 0.38))
    wheel(name + "_nw", 0.3, 0.16, tyre, metal, root, (x0 - 1.6, 0, 0.3))
    cyl_between(name + "_ns", (x0 - 1.6, 0, 0.3), (x0 - 1.5, 0, 1.25), 0.05, metal, root)
    fin = wing_loft(name + "_fin", [(x0 - 12.6, 2.6, 0, 3.6, 0.11), (x0 - 15.0, 5.3, 0, 1.5, 0.11)], white, vertical=True, camber=0.0)
    fin.data.materials.clear(); fin.data.materials.append(white); link(fin, root)
    for side in (1, -1):
        hs = [(x0 - 14.4, 0.0, 2.75, 1.6, 0.1), (x0 - 14.8, side * 3.4, 2.8, 1.0, 0.1)]
        link(wing_loft(f"{name}_stab{side}", hs if side > 0 else hs[::-1], mat_wing(), camber=0.0), root)
    text_obj(name + "_t", "N219", 0.55, FONT_I, mat_basic("n219_navy", rgb(28, 60, 140), 0.35), root,
             (x0 - 13.8, 0.09, 4.1), (math.pi / 2, 0, 0), 0.004, 0.25)
    return P
