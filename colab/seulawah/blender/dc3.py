"""Procedural Douglas DC-3 'RI-001 Seulawah' for Blender (bpy). x forward, y left, z up (level-flight frame)."""
import math, os
import bpy, bmesh
import numpy as np
import dc3_profile as D

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")


def mesh_from_rings(name, rings, closed=True, cap0=False, cap1=False, smooth=True, subsurf=1):
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    m = n if closed else n - 1
    for a, b in zip(vs, vs[1:]):
        for j in range(m):
            j2 = (j + 1) % n
            try:
                bm.faces.new((a[j], a[j2], b[j2], b[j]))
            except ValueError:
                pass
    for cap, ring, flip in ((cap0, vs[0], True), (cap1, vs[-1], False)):
        if cap:
            c = bm.verts.new(tuple(np.mean([v.co for v in ring], axis=0)))
            for j in range(n):
                tri = (ring[j], ring[(j + 1) % n], c)
                try:
                    bm.faces.new(tri[::-1] if flip else tri)
                except ValueError:
                    pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if subsurf:
        md = ob.modifiers.new("sub", "SUBSURF")
        md.levels, md.render_levels = 1, subsurf
    return ob


# ---------------------------------------------------------------- materials
def _img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def mat_livery(name, col_s, col_p, rm_s, rm_p, u_expr, v_expr, bump=0.25):
    """u_expr/v_expr: (scale, offset) applied to object x and z; side chosen by sign of y."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, Lk = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    Lk.new(tc.outputs["Object"], sep.inputs[0])
    def lin(inp, sc, off):
        a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"
        Lk.new(inp, a.inputs[0]); a.inputs[1].default_value = sc; a.inputs[2].default_value = off
        return a.outputs[0]
    u = lin(sep.outputs["X"], *u_expr)
    v = lin(sep.outputs[v_expr[2]], v_expr[0], v_expr[1])
    comb = N.new("ShaderNodeCombineXYZ")
    Lk.new(u, comb.inputs[0]); Lk.new(v, comb.inputs[1])
    side = N.new("ShaderNodeMath"); side.operation = "LESS_THAN"
    Lk.new(sep.outputs["Y"], side.inputs[0]); side.inputs[1].default_value = 0.0
    def pair(a, b, noncolor):
        ta = N.new("ShaderNodeTexImage"); ta.image = _img(a, noncolor); ta.extension = "EXTEND"; ta.interpolation = "Cubic"
        tb = N.new("ShaderNodeTexImage"); tb.image = _img(b, noncolor); tb.extension = "EXTEND"; tb.interpolation = "Cubic"
        Lk.new(comb.outputs[0], ta.inputs[0]); Lk.new(comb.outputs[0], tb.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        Lk.new(side.outputs[0], mx.inputs["Factor"])
        Lk.new(tb.outputs["Color"], mx.inputs[6]); Lk.new(ta.outputs["Color"], mx.inputs[7])
        return mx.outputs[2]
    col = pair(col_s, col_p, False)
    rm = pair(rm_s, rm_p, True)
    Lk.new(col, bsdf.inputs["Base Color"])
    sp = N.new("ShaderNodeSeparateColor")
    Lk.new(rm, sp.inputs[0])
    # subtle large-scale roughness variation (weathering)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6
    Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"
    Lk.new(nz.outputs["Fac"], ad.inputs[0]); ad.inputs[1].default_value = 0.16
    Lk.new(sp.outputs["Red"], ad.inputs[2])
    ad2 = N.new("ShaderNodeMath"); ad2.operation = "SUBTRACT"; Lk.new(ad.outputs[0], ad2.inputs[0]); ad2.inputs[1].default_value = 0.08
    Lk.new(ad2.outputs[0], bsdf.inputs["Roughness"])
    Lk.new(sp.outputs["Green"], bsdf.inputs["Metallic"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.004
    Lk.new(sp.outputs["Blue"], bp.inputs["Height"])
    Lk.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_simple(name, rgb, rough=0.5, metal=0.0, noise=0.0, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if noise:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
        Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
        r = N.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (rgb[0] * (1 - noise), rgb[1] * (1 - noise), rgb[2] * (1 - noise), 1)
        r.color_ramp.elements[1].color = (*rgb, 1)
        Lk.new(nz.outputs["Fac"], r.inputs["Fac"]); Lk.new(r.outputs["Color"], b.inputs["Base Color"])
    if bump:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40
        Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        Lk.new(nz.outputs["Fac"], bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- shapes
def superellipse(hw, hh, zc, x, n=48, p=2.25):
    pts = []
    for j in range(n):
        th = 2 * math.pi * j / n
        s, c = math.sin(th), math.cos(th)
        y = hw * math.copysign(abs(s) ** (2 / p), s)
        z = zc + hh * math.copysign(abs(c) ** (2 / p), c)
        pts.append((x, y, z))
    return pts


def airfoil(t, m=0.02, pp=0.4, n=36):
    """NACA 4-digit, closed TE. returns list of (xc, zc) from TE over the top to LE and back under to TE."""
    xs = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    def yt(x): return 5 * t * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    def yc(x): return (m / pp ** 2 * (2 * pp * x - x * x)) if x < pp else (m / (1 - pp) ** 2 * ((1 - 2 * pp) + 2 * pp * x - x * x))
    up = [(x, yc(x) + yt(x)) for x in xs]
    lo = [(x, yc(x) - yt(x)) for x in xs]
    pts = up[::-1] + lo[1:-1]
    return pts


def lifting_surface(name, sections, t_fn, vertical=False, m=0.02):
    """sections: list of (span, le_x, chord, z, t). Builds rings; span axis = y (or z if vertical)."""
    rings = []
    for sp, le, c, z, t in sections:
        ring = []
        for xc, zc in airfoil(t, m=m):
            x = le - xc * c
            if vertical:
                ring.append((x, zc * c, sp))       # thickness along y
            else:
                ring.append((x, sp, z + zc * c))
        rings.append(ring)
    return mesh_from_rings(name, rings, cap0=True, cap1=True, subsurf=1)


def wing_sections():
    le_root = D.NOSE_X - D.WING_LE_S
    te_root = le_root - D.ROOT_CHORD
    secs = []
    def outer(ay):
        f = (ay - D.CENTRE_HALF) / (D.TIP_Y - D.CENTRE_HALF)
        c = D.ROOT_CHORD + (D.TIP_CHORD - D.ROOT_CHORD) * f
        te = te_root + 0.30 * f
        z = D.WING_Z + (ay - D.CENTRE_HALF) * math.tan(D.DIHEDRAL)
        t = 0.15 - 0.06 * f
        return te + c, c, z, t
    ys = []
    # tip rounding: shrink chord in last 0.55 m
    tip = [D.TIP_Y - 0.55 * (1 - math.sin(math.pi / 2 * k / 6)) for k in range(7)]
    span = sorted(set([round(v, 3) for v in list(np.linspace(D.CENTRE_HALF, D.TIP_Y - 0.6, 10)) + tip]))
    half = []
    for ay in span:
        le, c, z, t = outer(ay)
        if ay > D.TIP_Y - 0.56:
            k = (ay - (D.TIP_Y - 0.56)) / 0.56
            sh = math.sqrt(max(1 - k * k, 0.0)) if k < 1 else 0.06
            sh = max(sh, 0.06)
            mid = le - c * 0.42
            c2 = c * sh
            le = mid + c2 * 0.42
            c = c2
            t = t * max(sh, 0.3)
        half.append((ay, le, c, z, t))
    centre = [(y, le_root, D.ROOT_CHORD, D.WING_Z, 0.15) for y in (D.CENTRE_HALF * 0.0,)]
    left = half
    right = [(-a, le, c, z, t) for a, le, c, z, t in half[::-1]]
    return right + [(-1.0, le_root, D.ROOT_CHORD, D.WING_Z, 0.15), (1.0, le_root, D.ROOT_CHORD, D.WING_Z, 0.15)] + left


def revolve(name, prof, y0, z0, x0, n=36, subsurf=1):
    """prof: list of (dx_back, r, dz). body of revolution along -x starting at x0."""
    rings = []
    for dx, r, dz in prof:
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            ring.append((x0 - dx, y0 + r * math.sin(a), z0 + dz + r * math.cos(a)))
        rings.append(ring)
    return mesh_from_rings(name, rings, cap0=prof[0][1] < 1e-3, cap1=prof[-1][1] < 1e-3, subsurf=subsurf)


def cylinder(name, p0, p1, r, mat, n=16):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=L, location=tuple((p0 + p1) / 2))
    ob = bpy.context.object
    ob.name = name
    z = np.array([0, 0, 1.0]); dn = d / L
    ax = np.cross(z, dn)
    ang = math.acos(max(-1, min(1, float(np.dot(z, dn)))))
    if np.linalg.norm(ax) > 1e-6:
        ob.rotation_mode = "AXIS_ANGLE"
        ob.rotation_axis_angle = (ang, *(ax / np.linalg.norm(ax)))
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def wheel(name, c, r_out, width, mats):
    tire_mat, hub_mat = mats
    bpy.ops.mesh.primitive_torus_add(major_radius=r_out - width / 2, minor_radius=width / 2, major_segments=48, minor_segments=16,
                                     location=c, rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.name = name + "_tire"; t.data.materials.append(tire_mat); bpy.ops.object.shade_smooth()
    t.scale = (1, 1, 1.25)
    h = cylinder(name + "_hub", (c[0], c[1] - width * 0.42, c[2]), (c[0], c[1] + width * 0.42, c[2]), r_out - width * 0.95, hub_mat, 32)
    return [t, h]


def propeller(name, hub, mats, pitch=2.6):
    """3-blade Hamilton Standard style prop at hub=(x,y,z), spinning about x. Returns parent empty."""
    blade_mat, hub_mat = mats
    emp = bpy.data.objects.new(name, None)
    emp.location = hub
    bpy.context.scene.collection.objects.link(emp)
    parts = []
    for k in range(3):
        rings = []
        rs = list(np.linspace(0.22, D.PROP_R - 0.12, 12)) + [D.PROP_R - 0.12 + 0.12 * math.sin(math.pi / 2 * i / 4) for i in range(1, 5)]
        for r in rs:
            f = (r - 0.22) / (D.PROP_R - 0.22)
            c = 0.17 + 0.14 * math.sin(math.pi * min(f, 0.85) / 0.85 * 0.5) if f < 0.92 else 0.0
            if r > D.PROP_R - 0.12:
                kk = (r - (D.PROP_R - 0.12)) / 0.12
                c = 0.29 * math.sqrt(max(1 - kk * kk, 0.02))
            c = max(c, 0.12 if r < 0.4 else c)
            t = 0.28 if r < 0.35 else (0.12 - 0.06 * f)
            beta = math.atan2(pitch, 2 * math.pi * r)
            ring = []
            for xc, zc in airfoil(t, m=0.0, n=14):
                # chord direction rotated by beta in the plane (tangential, axial)
                u = (xc - 0.35) * c
                w = zc * c
                tang = u * math.cos(beta) - w * math.sin(beta)
                axial = -u * math.sin(beta) - w * math.cos(beta)
                a = 2 * math.pi * k / 3
                # radial direction in y-z plane
                ry, rz = math.cos(a), math.sin(a)
                ty, tz = -math.sin(a), math.cos(a)
                ring.append((axial, r * ry + tang * ty, r * rz + tang * tz))
            rings.append(ring)
        b = mesh_from_rings(f"{name}_b{k}", rings, cap0=True, cap1=True, subsurf=1)
        b.data.materials.append(blade_mat)
        b.parent = emp
        parts.append(b)
    sp = revolve(f"{name}_spinner", [(-0.32, 0.0, 0), (-0.28, 0.10, 0), (-0.18, 0.18, 0), (-0.02, 0.22, 0), (0.12, 0.22, 0), (0.14, 0.0, 0)], 0, 0, 0, n=32)
    sp.data.materials.append(hub_mat)
    sp.parent = emp
    return emp


def build(gear_down=True, prop_pitch=2.6):
    """Returns root empty 'DC3'. Origin = fuselage reference (level frame)."""
    mats = {
        "fus": mat_livery("fuselage", f"{TEX}/col_S.png", f"{TEX}/col_P.png", f"{TEX}/rm_S.png", f"{TEX}/rm_P.png",
                          (1 / D.L, -D.TAIL_X / D.L), (1 / 3.3, 1.6 / 3.3, "Z")),
        "fin": mat_livery("fin", f"{TEX}/fin_col_S.png", f"{TEX}/fin_col_P.png", f"{TEX}/fin_rm_S.png", f"{TEX}/fin_rm_P.png",
                          (1 / 5.0, 11.9 / 5.0), (1 / 3.6, -0.5 / 3.6, "Z")),
        "alu": mat_simple("alu", (0.40, 0.405, 0.41), 0.58, 1.0, noise=0.12, bump=0.02),
        "dark": mat_simple("engine", (0.035, 0.035, 0.035), 0.55, 0.6, noise=0.3),
        "tire": mat_simple("tire", (0.025, 0.025, 0.025), 0.85, 0.0, noise=0.2, bump=0.05),
        "hub": mat_simple("hub", (0.22, 0.22, 0.22), 0.45, 0.8),
        "blade": mat_simple("blade", (0.20, 0.205, 0.21), 0.45, 1.0, noise=0.1),
        "strut": mat_simple("strut", (0.10, 0.10, 0.10), 0.5, 0.7),
        "exhaust": mat_simple("exhaust", (0.05, 0.04, 0.035), 0.8, 0.2, noise=0.4),
    }
    # wing material: top projection
    wm = mat_livery("wing", f"{TEX}/wing_col.png", f"{TEX}/wing_col.png", f"{TEX}/wing_rm.png", f"{TEX}/wing_rm.png",
                    (1 / 30.0, 0.5), (1 / 5.2, 0.0, "Y"), bump=0.15)
    # rewire: wing uses u = y, v = x  -> swap via node values (u from Y, v from X)
    nt = wm.node_tree
    for nd in nt.nodes:
        if nd.bl_idname == "ShaderNodeSeparateXYZ":
            sep = nd
    madd = [nd for nd in nt.nodes if nd.bl_idname == "ShaderNodeMath" and nd.operation == "MULTIPLY_ADD"][:2]
    nt.links.new(sep.outputs["Y"], madd[0].inputs[0]); madd[0].inputs[1].default_value = 1 / 30.0; madd[0].inputs[2].default_value = 0.5
    le_root = D.NOSE_X - D.WING_LE_S
    nt.links.new(sep.outputs["X"], madd[1].inputs[0]); madd[1].inputs[1].default_value = 1 / 5.2; madd[1].inputs[2].default_value = 1 - (le_root + 0.3) / 5.2
    mats["wing"] = wm

    root = bpy.data.objects.new("DC3", None)
    bpy.context.scene.collection.objects.link(root)
    obs = []

    # fuselage
    ss = sorted(set([0.0, 0.03, 0.08, 0.15, 0.25, 0.4, 0.6, 0.9, 1.25, 1.6, 2.1, 2.6, 3.1, 3.6, 4.5] + list(np.arange(5.0, 19.0, 0.7)) + [19.0, 19.3, 19.5, 19.6, 19.66]))
    rings = []
    for s in ss:
        hw, hh, zc = D.section(s)
        rings.append(superellipse(max(hw, 0.001), max(hh, 0.001), zc, D.NOSE_X - s))
    fus = mesh_from_rings("fuselage", rings[1:-1], cap0=True, cap1=True, subsurf=2)
    fus.data.materials.append(mats["fus"]); obs.append(fus)

    # wing
    w = lifting_surface("wing", wing_sections(), None)
    w.data.materials.append(mats["wing"]); obs.append(w)

    # horizontal stabiliser (span 8.7)
    le0 = D.NOSE_X - 16.3
    hs = []
    for y in list(np.linspace(-4.35, 4.35, 15)):
        f = abs(y) / 4.35
        c = 2.75 - 1.35 * f
        le = le0 - 0.9 * f
        if f > 0.9:
            k = (f - 0.9) / 0.1
            sh = max(math.sqrt(max(1 - k * k, 0)), 0.08)
            mid = le - c * 0.4; c *= sh; le = mid + c * 0.4
        hs.append((y, le, c, 0.55, 0.10 if f < 0.9 else 0.10 * max(0.4, 1 - f)))
    h = lifting_surface("hstab", hs, None, m=0.0)
    h.data.materials.append(mats["alu"]); obs.append(h)

    # vertical fin (dorsal fillet + fin + rudder), sections along z
    vs = []
    for z in list(np.linspace(0.70, 4.15, 15)):
        f = (z - 0.70) / 3.45
        le = D.NOSE_X - 13.6 - 3.3 * f ** 0.45 - 1.0 * f
        te = D.NOSE_X - 19.6 + 0.25 * f
        c = le - te
        if f > 0.9:
            k = (f - 0.9) / 0.1
            sh = max(math.sqrt(max(1 - k * k, 0)), 0.1)
            mid = le - c * 0.5; c *= sh; le = mid + c * 0.5
        vs.append((z, le, c, 0, 0.11))
    v = lifting_surface("fin", vs, None, vertical=True, m=0.0)
    v.data.materials.append(mats["fin"]); obs.append(v)

    # nacelles, engines, props, exhaust, gear
    le_root = D.NOSE_X - D.WING_LE_S
    for side in (1, -1):
        y0 = side * D.NACELLE_Y
        x0 = le_root + 1.95
        prof = [(0.0, 0.64, -0.62), (0.05, 0.72, -0.62), (0.25, 0.75, -0.63), (1.0, 0.76, -0.66), (1.95, 0.74, -0.70),
                (3.0, 0.66, -0.76), (4.3, 0.50, -0.80), (5.4, 0.28, -0.82), (6.0, 0.08, -0.82), (6.1, 0.0, -0.82)]
        nac = revolve(f"nacelle{side}", prof, y0, 0, x0)
        nac.data.materials.append(mats["alu"]); obs.append(nac)
        # engine face: dark disc + 14 cylinder heads (two rows)
        ef = cylinder(f"engface{side}", (x0 - 0.10, y0, -0.62), (x0 + 0.02, y0, -0.62), 0.63, mats["dark"], 48); obs.append(ef)
        for row, (rr, ph, dx) in enumerate(((0.47, 0.0, 0.06), (0.47, math.pi / 7, -0.02))):
            for k in range(7):
                a = ph + 2 * math.pi * k / 7
                p0 = (x0 + dx, y0 + 0.16 * math.sin(a), -0.62 + 0.16 * math.cos(a))
                p1 = (x0 + dx, y0 + rr * math.sin(a), -0.62 + rr * math.cos(a))
                obs.append(cylinder(f"cyl{side}_{row}_{k}", p0, p1, 0.085, mats["hub"], 12))
        cr = revolve(f"crank{side}", [(-0.10, 0.0, 0), (-0.08, 0.17, 0), (0.0, 0.17, 0)], y0, -0.62, x0, n=24, subsurf=0)
        cr.data.materials.append(mats["hub"]); obs.append(cr)
        # exhaust stub under the nacelle (outboard side)
        obs.append(cylinder(f"exh{side}", (x0 - 1.4, y0 + side * 0.45, -1.25), (x0 - 2.7, y0 + side * 0.48, -1.27), 0.07, mats["exhaust"], 12))
        p = propeller(f"prop{'L' if side > 0 else 'R'}", (x0 + 0.40, y0, -0.62), (mats["blade"], mats["hub"]), pitch=prop_pitch)
        obs.append(p)
        # main gear
        wx = le_root - 0.55
        wz = -2.0 if gear_down else -1.30
        wy = y0
        ws = wheel(f"wheel{side}", (wx, wy, wz), 0.58, 0.34, (mats["tire"], mats["hub"]))
        obs += ws
        if gear_down:
            for dy in (-0.26, 0.26):
                obs.append(cylinder(f"oleo{side}{dy}", (wx + 0.05, wy + dy, wz + 0.05), (wx + 0.12, wy + dy * 0.9, -1.05), 0.065, mats["strut"], 12))
            obs.append(cylinder(f"drag{side}", (wx, wy, wz + 0.1), (wx - 1.1, wy, -1.15), 0.05, mats["strut"], 12))
            obs.append(cylinder(f"axle{side}", (wx, wy - 0.3, wz), (wx, wy + 0.3, wz), 0.06, mats["strut"], 12))
    # tail wheel (fixed)
    tx = D.NOSE_X - 17.1
    obs += wheel("tailwheel", (tx, 0, -0.10), 0.24, 0.15, (mats["tire"], mats["hub"]))
    obs.append(cylinder("tailfork", (tx, 0, -0.10), (tx + 0.25, 0, 0.30), 0.05, mats["strut"], 12))
    # antenna mast + pitot
    obs.append(cylinder("mast", (D.NOSE_X - 4.2, 0, 1.30), (D.NOSE_X - 4.0, 0, 1.75), 0.025, mats["strut"], 8))
    for o in obs:
        if o.parent is None:
            o.parent = root
    root["props"] = [o.name for o in obs if o.name.startswith("prop")]
    return root


def ground_pose(root, x=0.0, y=0.0, ground_z=0.0, heading=0.0):
    """Place the aircraft on its three wheels: main wheel bottom at ground_z, tail down 11.5 deg."""
    ang = math.radians(11.5)
    le_root = D.NOSE_X - D.WING_LE_S
    wx, wz = le_root - 0.55, -2.0 - 0.58
    root.rotation_mode = "XYZ"
    root.rotation_euler = (0, -ang, heading)
    # pitch-up about y (nose up = negative rotation about +y for x-forward)
    c, s = math.cos(ang), math.sin(ang)
    # position of the main-wheel contact point after rotation
    px, pz = wx * c - wz * s, wx * s + wz * c
    ch, sh = math.cos(heading), math.sin(heading)
    root.location = (x - (px * ch), y - (px * sh), ground_z - pz)
    return root
