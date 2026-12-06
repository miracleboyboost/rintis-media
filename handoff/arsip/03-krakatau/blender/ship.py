"""1880s iron screw steamer with auxiliary rig (generic Castle-Line-style: black hull, red boot-topping,
white deckhouses, one funnel, two masts with furled sails). Units: metres. Bow points +X."""
import math, random
import numpy as np
import bpy, lib, village, gauge

L, B, D, T = 104.0, 12.6, 9.0, 4.6   # length, beam, depth to deck, draught


def half_beam(xn, z):
    """xn -1 (stern) .. 1 (bow); z 0 (keel) .. D (deck). Returns half breadth."""
    if xn > 0:
        f = 1 - xn ** 2.2
    else:
        f = 1 - (-xn) ** 3.2
    f = max(f, 0.0)
    zf = (z / D)
    sec = min(1.0, (zf + 0.02) ** 0.22) if xn > -0.85 else min(1.0, (zf + 0.02) ** 0.5)
    # bow: fine waterlines, flare above water
    if xn > 0.6:
        sec *= 0.75 + 0.25 * zf
    return B / 2 * f * sec


def hull_mesh(nx=120, nz=24):
    verts, faces = [], []
    xs = np.linspace(-1, 1, nx)
    zs = np.linspace(0, D, nz)
    sheer = lambda xn: 1.2 * xn ** 2 + (0.6 * xn if xn > 0 else 0.3 * -xn)
    for side in (-1, 1):
        base = len(verts)
        for i, xn in enumerate(xs):
            for j, z in enumerate(zs):
                zz = z + (sheer(xn) * (z / D))
                # stem rake / counter stern: shift x with height
                x = xn * L / 2 + (2.2 * (z / D) if xn > 0.97 else 0) + (-3.5 * (z / D) ** 2 if xn < -0.97 else 0)
                verts.append((x, side * half_beam(xn, z), zz))
        for i in range(nx - 1):
            for j in range(nz - 1):
                a = base + i * nz + j
                q = (a, a + nz, a + nz + 1, a + 1) if side > 0 else (a, a + 1, a + nz + 1, a + nz)
                faces.append(q)
    # deck (top edge loops of both sides)
    n0 = nx * nz
    for i in range(nx - 1):
        a = i * nz + nz - 1; b_ = (i + 1) * nz + nz - 1
        faces.append((a, b_, n0 + b_, n0 + a))
    me = bpy.data.meshes.new("Hull"); me.from_pydata(verts, [], faces); me.update()
    me.validate()
    for p in me.polygons:
        p.use_smooth = True
    return me


def hull_material():
    m, n, l = lib.mat("HullPaint")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.45
    geo = n.new("ShaderNodeNewGeometry")
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    # black topsides, thin white sheer line, red boot-topping below the waterline
    ramp = n.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.16, 0.025, 0.018, 1)      # red below the waterline
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.012, 0.012, 0.013, 1)
    e1 = cr.elements.new((T + 0.3) / 12); e1.color = (0.012, 0.012, 0.013, 1)           # black topsides
    e2 = cr.elements.new((D - 0.35) / 12); e2.color = (0.6, 0.58, 0.53, 1)               # thin white sheer line
    e3 = cr.elements.new((D - 0.15) / 12); e3.color = (0.012, 0.012, 0.013, 1)
    mr = n.new("ShaderNodeMath"); mr.operation = "DIVIDE"; mr.inputs[1].default_value = 12
    l.new(sep.outputs[2], mr.inputs[0]); l.new(mr.outputs[0], ramp.inputs[0])
    # streaks of rust and salt
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; nz.inputs["Detail"].default_value = 10
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3, 3, 0.25)
    l.new(tc.outputs["Object"], mp.inputs["Vector"]); l.new(mp.outputs[0], nz.inputs["Vector"])
    rust = n.new("ShaderNodeMix"); rust.data_type = "RGBA"; rust.blend_type = "MIX"
    fm = n.new("ShaderNodeMapRange"); fm.inputs[1].default_value = 0.62; fm.inputs[2].default_value = 0.8; fm.inputs[4].default_value = 0.5
    l.new(nz.outputs["Fac"], fm.inputs[0]); l.new(fm.outputs[0], rust.inputs[0])
    l.new(ramp.outputs[0], rust.inputs[6]); rust.inputs[7].default_value = (0.09, 0.04, 0.02, 1)
    l.new(rust.outputs[2], b.inputs["Base Color"])
    # hull plating seams (horizontal strakes)
    wv = n.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 1.5
    l.new(tc.outputs["Object"], wv.inputs["Vector"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.02
    l.new(wv.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


def rope(name, p0, p1, m, r=0.025, sag=0.0):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(2)
    mid = [(p0[i] + p1[i]) / 2 for i in range(3)]; mid[2] -= sag
    for i, p in enumerate((p0, mid, p1)):
        sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); lib.link(o, m)
    return o


def build(loc=(0, 0, 0), rot_z=0.0):
    root = bpy.data.objects.new("Ship", None); bpy.context.scene.collection.objects.link(root)
    hull = bpy.data.objects.new("Hull", hull_mesh()); bpy.context.scene.collection.objects.link(hull)
    lib.link(hull, hull_material()); hull.parent = root
    hull.location = (0, 0, -T)
    deck = village.wood_mat("Deck", (0.25, 0.2, 0.14), weather=0.8)
    white = lib.principled("ShipWhite", (0.55, 0.53, 0.48), rough=0.5)
    red = lib.principled("FunnelRed", (0.35, 0.03, 0.02), rough=0.45)
    black = lib.principled("ShipBlack", (0.012, 0.012, 0.012), rough=0.5)
    mast_m = village.wood_mat("Spar", (0.22, 0.15, 0.08))
    rig = lib.principled("Rigging", (0.03, 0.025, 0.02), rough=0.8)
    canvas = lib.principled("FurledSail", (0.42, 0.39, 0.33), rough=0.95)
    z0 = D - T
    # bulwark rail
    for side in (-1, 1):
        village.box(f"bulwark{side}", (L * 0.86, 0.15, 1.1), (0, side * (B / 2 - 0.4), z0 + 0.55), black, root)
    village.box("deckplank", (L * 0.9, B - 1.2, 0.1), (0, 0, z0 - 0.02), deck, root)
    # deckhouses
    village.box("midhouse", (26, 8.0, 2.6), (2, 0, z0 + 1.3), white, root, bevel=0.06)
    village.box("bridge", (6, 10.5, 2.2), (10, 0, z0 + 3.7), white, root, bevel=0.05)
    village.box("bridgewing", (1.2, 12.5, 0.15), (11.5, 0, z0 + 4.85), deck, root)
    village.box("afthouse", (12, 6.5, 2.3), (-30, 0, z0 + 1.15), white, root, bevel=0.06)
    # portholes on the hull (dark discs)
    port = lib.principled("Porthole", (0.02, 0.02, 0.025), rough=0.1, metal=0.5)
    for side in (-1, 1):
        for k in range(26):
            x = -40 + k * 3.2
            if abs(x) > 44:
                continue
            o = gauge.cyl(f"port{side}{k}", 0.18, 0.1, (x, side * (half_beam(x / (L / 2), D - 2.0) + 0.02), z0 - 2.0), port, (math.radians(90), 0, 0), verts=12)
            o.parent = root
    # funnel (red with black top), slightly raked
    f = gauge.cyl("funnel", 1.6, 9.0, (0, 0, z0 + 2.6 + 4.5), red, verts=48); f.parent = root; f.rotation_euler = (0, math.radians(-6), 0)
    ft = gauge.cyl("funneltop", 1.62, 1.8, (-0.48, 0, z0 + 2.6 + 8.2), black, verts=48); ft.parent = root; ft.rotation_euler = (0, math.radians(-6), 0)
    # ventilators
    for k, (x, y) in enumerate([(6, 3), (6, -3), (-14, 2.5), (-14, -2.5)]):
        v = gauge.cyl(f"vent{k}", 0.35, 2.5, (x, y, z0 + 1.25), white, verts=16); v.parent = root
        bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.3, location=(x, y, z0 + 2.6), rotation=(math.radians(90), 0, 0))
        tt = bpy.context.object; lib.link(tt, white); tt.parent = root; tt.location = (x, y, z0 + 2.6)
    # masts with yards and furled sails
    for mx, hgt in ((30, 34), (-22, 31)):
        m_ = gauge.cyl(f"mast{mx}", 0.32, hgt, (mx, 0, z0 + hgt / 2), mast_m, verts=16); m_.parent = root
        for k, (zz, wd) in enumerate([(0.42, 17), (0.62, 13), (0.8, 9)]):
            yd = gauge.cyl(f"yard{mx}{k}", 0.16, wd, (mx + 0.4, 0, z0 + hgt * zz), mast_m, (math.radians(90), 0, 0), verts=12); yd.parent = root
            s = gauge.cyl(f"sail{mx}{k}", 0.38, wd * 0.92, (mx + 0.55, 0, z0 + hgt * zz - 0.25), canvas, (math.radians(90), 0, 0), verts=12); s.parent = root
            s.scale = (1, 0.8, 1)
        # shrouds and stays
        for side in (-1, 1):
            for k in range(5):
                r_ = rope(f"shroud{mx}{side}{k}", (mx - 1.5 + k * 0.8, side * (B / 2 - 0.4), z0 + 1.0), (mx, side * 0.3, z0 + hgt * 0.72), rig, 0.03)
                r_.parent = root
        stay = rope(f"stay{mx}", (mx, 0, z0 + hgt * 0.95), (mx + (24 if mx > 0 else 26), 0, z0 + (2 if mx > 0 else hgt * 0.7)), rig, 0.04, sag=0.4)
        stay.parent = root
    rope("bowsprit_stay", (30, 0, z0 + 33), (L / 2 + 6, 0, z0 + 1.5), rig, 0.04).parent = root
    bs = gauge.cyl("bowsprit", 0.25, 9, (L / 2 + 2, 0, z0 + 1.8), mast_m, (0, math.radians(75), 0), verts=12); bs.parent = root
    # lifeboats on davits
    boat_m = lib.principled("Lifeboat", (0.5, 0.48, 0.44), rough=0.6)
    for side in (-1, 1):
        for k, x in enumerate((-8, -2, 14)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(x, side * (B / 2 - 0.9), z0 + 3.4))
            bt = bpy.context.object; bt.scale = (3.6, 0.9, 0.55); lib.link(bt, boat_m); bt.parent = root
            bt.location = (x, side * (B / 2 - 0.9), z0 + 3.4)
            for dx in (-2.6, 2.6):
                dv = gauge.cyl(f"davit{side}{k}{dx}", 0.08, 3.4, (x + dx, side * (B / 2 - 0.5), z0 + 2.2), black, verts=8); dv.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    return root
