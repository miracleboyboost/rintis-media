"""1883 coastal village props (metres): stilt houses with thatched roofs, coconut palms, masonry lighthouse."""
import math, random
import numpy as np
import bpy, lib


def wood_mat(name="Wood", color=(0.16, 0.1, 0.055), weather=0.4, world=False):
    m, n, l = lib.mat(name)
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
    tc = n.new("ShaderNodeTexCoord")
    wv = n.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 2.0; wv.inputs["Distortion"].default_value = 8; wv.inputs["Detail"].default_value = 6
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6, 6, 0.4) if not world else (0.6, 9, 0.6)
    if world:  # static props built from scaled unit cubes: use world position so the grain is not stretched
        gpos = n.new("ShaderNodeNewGeometry"); l.new(gpos.outputs["Position"], mp.inputs["Vector"])
    else:
        l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs[0], wv.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 8
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (color[0] * 0.55, color[1] * 0.55, color[2] * 0.55, 1)
    vr.color_ramp.elements[1].color = (color[0] * 1.3 + weather * 0.06, color[1] * 1.3 + weather * 0.06, color[2] * 1.3 + weather * 0.06, 1)
    mx = n.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; l.new(wv.outputs["Fac"], mx.inputs[0]); l.new(nz.outputs["Fac"], mx.inputs[1])
    l.new(mx.outputs[0], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.inputs["Distance"].default_value = 0.01
    l.new(wv.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


def thatch_mat():
    m, n, l = lib.mat("Thatch")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    tc = n.new("ShaderNodeTexCoord")
    wv = n.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 60; wv.inputs["Distortion"].default_value = 3; wv.inputs["Detail"].default_value = 10; wv.inputs["Detail Scale"].default_value = 3
    l.new(tc.outputs["UV"], wv.inputs["Vector"])
    rows = n.new("ShaderNodeTexWave"); rows.wave_type = "BANDS"; rows.bands_direction = "Y"; rows.wave_profile = "SAW"
    rows.inputs["Scale"].default_value = 9; rows.inputs["Distortion"].default_value = 1.5
    l.new(tc.outputs["UV"], rows.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5; nz.inputs["Detail"].default_value = 6
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.06, 0.045, 0.025, 1); vr.color_ramp.elements[1].color = (0.24, 0.18, 0.1, 1)
    ad = n.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.5
    l.new(wv.outputs["Fac"], ad.inputs[0]); l.new(nz.outputs["Fac"], ad.inputs[2])
    l.new(ad.outputs[0], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    h = n.new("ShaderNodeMath"); h.operation = "ADD"; l.new(wv.outputs["Fac"], h.inputs[0]); l.new(rows.outputs["Fac"], h.inputs[1])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9; bump.inputs["Distance"].default_value = 0.04
    l.new(h.outputs[0], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


def _unit_cube():
    me = bpy.data.meshes.get("UnitCube")
    if me is None:
        import bmesh
        me = bpy.data.meshes.new("UnitCube")
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    return me


def box(name, size, loc, m, parent=None, rot=(0, 0, 0), bevel=0.0):
    """Fast box: shared unit-cube mesh scaled per object (no bpy.ops, no scene re-evaluation)."""
    o = bpy.data.objects.new(name, _unit_cube())
    bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.scale = size
    if bevel:
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 2
    # per-object material (mesh is shared): link material to the object slot
    if len(o.material_slots) == 0:
        o.data.materials.append(None)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = m
    if parent:
        o.parent = parent   # loc is local to the parent (same as before)
    return o


def stilt_house(name, loc, rot_z, mats, rnd, w=4.0, d=5.5, post_h=1.7, wall_h=2.1):
    """Returns the root empty (origin at ground centre)."""
    W, T, P = mats["wall"], mats["thatch"], mats["post"]
    bpy.ops.object.empty_add(location=loc, rotation=(0, 0, rot_z))
    root = bpy.context.object; root.name = name
    for ix in (-1, 0, 1):
        for iy in (-1, 0, 1):
            x, y = ix * (w / 2 - 0.15), iy * (d / 2 - 0.15)
            bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.09 + rnd.uniform(-0.015, 0.015), depth=post_h + 0.6, location=(x, y, (post_h + 0.6) / 2 - 0.6))
            o = bpy.context.object; o.rotation_euler = (rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0)
            lib.link(o, P); o.parent = root
    box(name + "_floor", (w + 0.3, d + 0.3, 0.12), (0, 0, post_h), W, root)
    # walls made of vertical planks (separate boards for real edges)
    nb = int(w / 0.22)
    for side in (-1, 1):
        for i in range(nb):
            x = -w / 2 + (i + 0.5) * w / nb
            box(f"{name}_pf{side}_{i}", (w / nb - 0.012, 0.035, wall_h + rnd.uniform(-0.03, 0.03)),
                (x, side * d / 2, post_h + wall_h / 2 + 0.06), W, root)
    nb = int(d / 0.22)
    for side in (-1, 1):
        for i in range(nb):
            y = -d / 2 + (i + 0.5) * d / nb
            if side == -1 and abs(y) < 0.45:  # door opening
                continue
            box(f"{name}_ps{side}_{i}", (0.035, d / nb - 0.012, wall_h + rnd.uniform(-0.03, 0.03)),
                (side * w / 2, y, post_h + wall_h / 2 + 0.06), W, root)
    # gable ends (triangles) and roof
    top = post_h + wall_h + 0.06
    rh = 1.7
    for side in (-1, 1):
        me = bpy.data.meshes.new("gable")
        me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0, rh)], [], [(0, 1, 2)]); me.update()
        g = bpy.data.objects.new(f"{name}_gable{side}", me); bpy.context.scene.collection.objects.link(g)
        g.location = (0, side * d / 2, top); g.parent = root
        s = g.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.04
        lib.link(g, W)
    ov = 0.7
    for side in (-1, 1):
        L = math.hypot(w / 2 + ov, rh + ov * rh / (w / 2))
        me = bpy.data.meshes.new("roof")
        x0, z0 = side * (w / 2 + ov), top - ov * rh / (w / 2)
        verts = [(x0, -d / 2 - ov, z0), (0, -d / 2 - ov, top + rh), (0, d / 2 + ov, top + rh), (x0, d / 2 + ov, z0)]
        me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
        uv = me.uv_layers.new()
        for li, (u, v) in enumerate([(0, 0), (0, 1), (1, 1), (1, 0)]):
            uv.data[li].uv = (u * (d + 2 * ov) / 3, v * L / 3)
        r = bpy.data.objects.new(f"{name}_roof{side}", me); bpy.context.scene.collection.objects.link(r)
        r.parent = root
        s = r.modifiers.new("s", "SOLIDIFY"); s.thickness = 0.22; s.offset = 1
        lib.link(r, T)
    # ladder
    for k in range(4):
        box(f"{name}_step{k}", (0.8, 0.05, 0.05), (0, -d / 2 - 0.4 - k * 0.12, post_h - 0.4 * k), P, root)
    return root


def frond_mesh(length=4.5, n=36, droop=0.35, seed=0):
    rnd = random.Random(seed)
    verts, faces = [], []
    # rachis as a thin strip
    pts = []
    for i in range(n + 1):
        t = i / n
        x = t * length
        z = math.sin(t * math.pi * 0.9) * length * 0.25 - (t ** 2) * length * droop
        pts.append((x, 0.0, z))
    for i, (x, y, z) in enumerate(pts):
        verts += [(x, -0.025 * (1 - i / n) - 0.005, z), (x, 0.025 * (1 - i / n) + 0.005, z)]
    for i in range(n):
        a = i * 2
        faces.append((a, a + 2, a + 3, a + 1))
    # leaflets
    for i in range(2, n):
        t = i / n
        x, y, z = pts[i]
        ln = (0.25 + 0.75 * math.sin(t * math.pi) ** 0.6) * length * 0.22
        for side in (-1, 1):
            ang = side * (math.radians(55) + rnd.uniform(-0.15, 0.15))
            dz = -ln * (0.35 + 0.4 * t) + rnd.uniform(-0.05, 0.05)
            tip = (x + ln * 0.45, y + math.sin(ang) * ln, z + dz)
            mid = (x + ln * 0.2, y + math.sin(ang) * ln * 0.5, z + dz * 0.35 + 0.03)
            wd = 0.035
            b0 = len(verts)
            verts += [(x - wd, y, z), (x + wd, y, z), (mid[0] + wd, mid[1], mid[2]), (mid[0] - wd, mid[1], mid[2]), tip]
            faces += [(b0, b0 + 1, b0 + 2, b0 + 3), (b0 + 3, b0 + 2, b0 + 4)]
    me = bpy.data.meshes.new("frond"); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons:
        p.use_smooth = True
    return me


def palm(name, loc, height, lean, lean_dir, mats, rnd):
    bpy.ops.object.empty_add(location=loc)
    root = bpy.context.object; root.name = name
    cu = bpy.data.curves.new(name + "_trunk", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.17; cu.bevel_resolution = 4
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    dx, dy = math.cos(lean_dir), math.sin(lean_dir)
    P = [(0, 0, 0), (dx * lean * 0.35, dy * lean * 0.35, height * 0.5), (dx * lean, dy * lean, height)]
    for i, p in enumerate(P):
        bp = sp.bezier_points[i]; bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = 1.15 - 0.45 * i / 2
    tr = bpy.data.objects.new(name + "_trunk", cu); bpy.context.scene.collection.objects.link(tr); tr.parent = root
    lib.link(tr, mats["trunk"])
    top = P[-1]
    for k in range(15):
        me = frond_mesh(length=rnd.uniform(3.8, 5.0), droop=rnd.uniform(0.25, 0.5), seed=rnd.randint(0, 9999))
        f = bpy.data.objects.new(f"{name}_f{k}", me); bpy.context.scene.collection.objects.link(f)
        f.location = top
        f.rotation_euler = (rnd.uniform(-0.15, 0.15), -rnd.uniform(-0.1, 0.5), k / 15 * math.tau + rnd.uniform(-0.2, 0.2))
        f.parent = root
        lib.link(f, mats["frond"])
    # coconuts
    for k in range(5):
        a = rnd.uniform(0, math.tau)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.13, location=(top[0] + math.cos(a) * 0.25, top[1] + math.sin(a) * 0.25, top[2] - 0.35))
        c = bpy.context.object; c.parent = root; c.location = (top[0] + math.cos(a) * 0.25, top[1] + math.sin(a) * 0.25, top[2] - 0.35)
        lib.link(c, mats["nut"])
    return root


def palm_mats():
    fm, n, l = lib.mat("Frond")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    b.inputs["Subsurface Weight"].default_value = 0.0
    oi = n.new("ShaderNodeObjectInfo")
    vr = n.new("ShaderNodeValToRGB"); vr.color_ramp.elements[0].color = (0.03, 0.065, 0.015, 1); vr.color_ramp.elements[1].color = (0.09, 0.11, 0.03, 1)
    l.new(oi.outputs["Random"], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    # thin leaves: let light through a bit
    tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.05, 0.09, 0.015, 1)
    mix = n.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.25
    l.new(b.outputs[0], mix.inputs[1]); l.new(tr.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], n["Material Output"].inputs["Surface"])
    tm, n, l = lib.mat("Trunk")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    tc = n.new("ShaderNodeTexCoord")
    wv = n.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 6; wv.inputs["Distortion"].default_value = 2; wv.inputs["Detail"].default_value = 4
    l.new(tc.outputs["Object"], wv.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB"); vr.color_ramp.elements[0].color = (0.05, 0.045, 0.038, 1); vr.color_ramp.elements[1].color = (0.17, 0.15, 0.12, 1)
    l.new(wv.outputs["Fac"], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.03
    l.new(wv.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    nut = lib.principled("Coconut", (0.08, 0.07, 0.02), rough=0.5)
    return {"frond": fm, "trunk": tm, "nut": nut}


def lighthouse(loc, mats, height=24.0):
    """White-washed octagonal masonry tower with gallery and lantern (generic Dutch East Indies, 19th c.)."""
    bpy.ops.object.empty_add(location=loc)
    root = bpy.context.object; root.name = "Lighthouse"
    wm, n, l = lib.mat("Whitewash")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 10
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB"); vr.color_ramp.elements[0].color = (0.42, 0.40, 0.36, 1); vr.color_ramp.elements[1].color = (0.68, 0.66, 0.61, 1)
    l.new(nz.outputs["Fac"], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=3.2, radius2=1.9, depth=height, location=(0, 0, height / 2))
    t = bpy.context.object; t.parent = root; t.location = (0, 0, height / 2); lib.link(t, wm)
    bv = t.modifiers.new("bv", "BEVEL"); bv.width = 0.05; bv.segments = 2
    dark = lib.principled("LHDark", (0.02, 0.02, 0.02), rough=0.4, metal=0.6)
    for k in range(5):  # windows
        z = 4 + k * 4
        r = 3.2 - (3.2 - 1.9) * z / height
        box(f"lhwin{k}", (0.45, 0.1, 0.8), (0, -r * 0.93, z), dark, root)
    gal = lib.principled("Gallery", (0.03, 0.03, 0.03), rough=0.35, metal=0.8)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=2.5, depth=0.25, location=(0, 0, height + 0.1))
    g = bpy.context.object; g.parent = root; g.location = (0, 0, height + 0.1); lib.link(g, gal)
    for k in range(24):
        a = k / 24 * math.tau
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.03, depth=1.0, location=(math.cos(a) * 2.4, math.sin(a) * 2.4, height + 0.7))
        p = bpy.context.object; p.parent = root; p.location = (math.cos(a) * 2.4, math.sin(a) * 2.4, height + 0.7); lib.link(p, gal)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.4, minor_radius=0.04, location=(0, 0, height + 1.2))
    rl = bpy.context.object; rl.parent = root; rl.location = (0, 0, height + 1.2); lib.link(rl, gal)
    glass = lib.principled("LanternGlass", (0.6, 0.65, 0.6), rough=0.05)
    glass.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.7
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.3, depth=2.2, location=(0, 0, height + 1.35))
    lg = bpy.context.object; lg.parent = root; lg.location = (0, 0, height + 1.35); lib.link(lg, glass)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=1.5, radius2=0.1, depth=1.2, location=(0, 0, height + 3.05))
    cp = bpy.context.object; cp.parent = root; cp.location = (0, 0, height + 3.05); lib.link(cp, gal)
    return root
