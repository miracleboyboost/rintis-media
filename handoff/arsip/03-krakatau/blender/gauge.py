"""Brass Bourdon pressure gauge (c. 1880) on a pipe, against a gasworks brick wall."""
import os, math
import numpy as np
import bpy, lib

ANG0, ANG1 = math.radians(225), math.radians(-45)   # 0 at lower-left, max at lower-right (270 deg sweep)


def dial_texture(path, size=2048):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    rs = np.random.RandomState(3)
    base = np.ones((size, size, 3)) * np.array([236, 226, 200])
    stain = np.asarray(Image.fromarray((rs.rand(64, 64) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)) / 255.0
    base *= (0.93 + 0.07 * stain)[..., None]
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    base *= (1 - 0.10 * np.clip(r - 0.75, 0, 1) / 0.25)[..., None]  # darker towards the rim
    im = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(im)
    c = size / 2
    ink = (24, 20, 16)
    fnum = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", int(size * 0.075))
    fsm = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf", int(size * 0.045))
    R1 = size * 0.44
    d.arc([c - R1, c - R1, c + R1, c + R1], start=-225 + 360 - 360, end=45, fill=ink, width=int(size * 0.004))
    for i in range(0, 101):
        a = ANG0 + (ANG1 - ANG0) * i / 100
        L = 0.075 if i % 10 == 0 else (0.05 if i % 5 == 0 else 0.03)
        w = int(size * (0.006 if i % 10 == 0 else 0.003))
        x0, y0 = c + math.cos(a) * R1, c - math.sin(a) * R1
        x1, y1 = c + math.cos(a) * (R1 - size * L), c - math.sin(a) * (R1 - size * L)
        d.line([x0, y0, x1, y1], fill=ink, width=w)
        if i % 10 == 0:
            t = str(i // 10)
            xr, yr = c + math.cos(a) * (R1 - size * 0.14), c - math.sin(a) * (R1 - size * 0.14)
            bb = d.textbbox((0, 0), t, font=fnum)
            d.text((xr - (bb[2] - bb[0]) / 2, yr - (bb[3] - bb[1]) / 2 - bb[1]), t, fill=ink, font=fnum)
    # red mark zone near the top of the scale
    for i in range(80, 101):
        a = ANG0 + (ANG1 - ANG0) * i / 100
        x0, y0 = c + math.cos(a) * (R1 + size * 0.012), c - math.sin(a) * (R1 + size * 0.012)
        x1, y1 = c + math.cos(a) * (R1 + size * 0.032), c - math.sin(a) * (R1 + size * 0.032)
        d.line([x0, y0, x1, y1], fill=(150, 30, 22), width=int(size * 0.012))
    for txt, yo, f in (("DRUK", 0.2, fsm), ("c.M. water", 0.27, fsm)):
        bb = d.textbbox((0, 0), txt, font=f)
        d.text((c - (bb[2] - bb[0]) / 2, c + size * yo), txt, fill=ink, font=f)
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(path)


def brass(name="Brass", tone=1.0, rough=0.22):
    m, n, l = lib.mat(name)
    b = n["Principled BSDF"]
    b.inputs["Metallic"].default_value = 1.0
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 10
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.45 * tone, 0.30 * tone, 0.12 * tone, 1)   # tarnish
    vr.color_ramp.elements[1].color = (0.86 * tone, 0.64 * tone, 0.32 * tone, 1)
    vr.color_ramp.elements[0].position = 0.35; vr.color_ramp.elements[1].position = 0.62
    l.new(nz.outputs["Fac"], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    rr = n.new("ShaderNodeMapRange"); rr.inputs[3].default_value = rough * 1.8; rr.inputs[4].default_value = rough * 0.7
    l.new(nz.outputs["Fac"], rr.inputs[0]); l.new(rr.outputs[0], b.inputs["Roughness"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06; bump.inputs["Distance"].default_value = 0.002
    nz2 = n.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 300; nz2.inputs["Detail"].default_value = 4
    l.new(tc.outputs["Object"], nz2.inputs["Vector"]); l.new(nz2.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    return m


def iron(name="Iron", color=(0.035, 0.033, 0.03), rough=0.6, rust=0.5):
    m, n, l = lib.mat(name)
    b = n["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0.6
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = 0.65
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (*color, 1); vr.color_ramp.elements[1].color = (0.16, 0.06, 0.025, 1)
    vr.color_ramp.elements[0].position = 1 - rust; vr.color_ramp.elements[1].position = 1 - rust + 0.15
    l.new(nz.outputs["Fac"], vr.inputs[0]); l.new(vr.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.003
    l.new(nz.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


def cyl(name, r, depth, loc, m, rot=(0, 0, 0), verts=96, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if bevel:
        bv = o.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 4; bv.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth()
    lib.link(o, m)
    return o


def build(dial_path):
    """Gauge faces +Y (toward camera at -Y). Centre at (0,0,0). Radius 0.1 m (units = metres here)."""
    if not os.path.exists(dial_path):
        dial_texture(dial_path)
    B = brass(); B2 = brass("BrassDark", 0.7, 0.35)
    parts = {}
    R = 0.1
    rot = (math.radians(90), 0, 0)
    parts["case"] = cyl("Case", R * 1.0, 0.045, (0, 0.02, 0), B2, rot, bevel=0.004)
    # bezel ring (torus profile)
    bpy.ops.mesh.primitive_torus_add(major_radius=R * 1.0, minor_radius=R * 0.075, major_segments=128, minor_segments=24,
                                     location=(0, -0.005, 0), rotation=rot)
    bz = bpy.context.object; bz.name = "Bezel"; bpy.ops.object.shade_smooth(); lib.link(bz, B)
    # dial face
    dm, n, l = lib.mat("Dial")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.45
    tex = n.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(dial_path)
    tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["UV"], tex.inputs["Vector"]); l.new(tex.outputs["Color"], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=R * 0.93, fill_type="NGON", location=(0, -0.0035, 0), rotation=rot)
    dial = bpy.context.object; dial.name = "Dial"
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.cube_project(cube_size=R * 0.93 * 2); bpy.ops.object.mode_set(mode="OBJECT")
    # proper planar UV
    me = dial.data
    for lp in me.loops:
        co = me.vertices[lp.vertex_index].co
        me.uv_layers.active.data[lp.index].uv = (co.x / (R * 0.93 * 2) + 0.5, co.y / (R * 0.93 * 2) + 0.5)
    lib.link(dial, dm)
    # needle pivot (an empty rotated around Y)
    bpy.ops.object.empty_add(location=(0, -0.0065, 0))
    piv = bpy.context.object; piv.name = "NeedlePivot"
    nm = lib.principled("BluedSteel", (0.02, 0.025, 0.04), rough=0.25, metal=1.0)
    verts = [(-0.004, 0, -0.018), (0.004, 0, -0.018), (0.0012, 0, R * 0.82), (-0.0012, 0, R * 0.82)]
    me = bpy.data.meshes.new("Needle"); me.from_pydata(verts, [], [(0, 1, 2, 3)]); me.update()
    nd = bpy.data.objects.new("Needle", me); bpy.context.scene.collection.objects.link(nd)
    sol = nd.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.0012
    lib.link(nd, nm); nd.parent = piv
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.009, fill_type="NGON", location=(0, 0, -0.022), rotation=rot)
    tail = bpy.context.object; tail.name = "NeedleTail"; s2 = tail.modifiers.new("s", "SOLIDIFY"); s2.thickness = 0.0012
    lib.link(tail, nm); tail.parent = piv
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.009, location=(0, -0.0085, 0))
    cap = bpy.context.object; cap.scale = (1, 0.45, 1); bpy.ops.object.shade_smooth(); lib.link(cap, B)
    # glass: thin-walled (transparent + fresnel gloss) so it reflects softly without refraction artefacts
    gm, gn, gl = lib.mat("Glass")
    gn.remove(gn["Principled BSDF"])
    tr = gn.new("ShaderNodeBsdfTransparent")
    gloss = gn.new("ShaderNodeBsdfGlossy"); gloss.inputs["Roughness"].default_value = 0.04
    smudge = gn.new("ShaderNodeTexNoise"); smudge.inputs["Scale"].default_value = 30; smudge.inputs["Detail"].default_value = 6
    sr = gn.new("ShaderNodeMapRange"); sr.inputs[1].default_value = 0.55; sr.inputs[2].default_value = 0.75; sr.inputs[3].default_value = 0.02; sr.inputs[4].default_value = 0.15
    gl.new(smudge.outputs["Fac"], sr.inputs[0]); gl.new(sr.outputs[0], gloss.inputs["Roughness"])
    fres = gn.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.5
    ms = gn.new("ShaderNodeMixShader")
    gl.new(fres.outputs[0], ms.inputs[0]); gl.new(tr.outputs[0], ms.inputs[1]); gl.new(gloss.outputs[0], ms.inputs[2])
    gl.new(ms.outputs[0], gn["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=R * 0.95, fill_type="NGON", location=(0, -0.016, 0), rotation=rot)
    glass = bpy.context.object; glass.name = "Glass"; lib.link(glass, gm)
    glass.visible_shadow = False
    # stem + hex nut + pipe
    I = iron()
    cyl("Stem", 0.012, 0.07, (0, 0.02, -R - 0.03), B2)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.022, depth=0.025, location=(0, 0.02, -R - 0.075))
    nut = bpy.context.object; nut.name = "Nut"; bv = nut.modifiers.new("bv", "BEVEL"); bv.width = 0.002; bv.segments = 2; lib.link(nut, B2)
    pipe = cyl("Pipe", 0.03, 1.2, (0, 0.02, -R - 0.12), I, (0, math.radians(90), 0), bevel=0.0)
    tee = cyl("Tee", 0.038, 0.09, (0, 0.02, -R - 0.12), I, (0, math.radians(90), 0), bevel=0.004)
    pipe2 = cyl("Riser", 0.03, 1.0, (0.45, 0.02, -R - 0.12 + 0.5), I, (0, 0, 0))
    return piv, parts


def set_needle(piv, frame, value):
    """value 0..1 along the scale."""
    a = ANG0 + (ANG1 - ANG0) * value
    piv.rotation_euler = (0, -(a - math.pi / 2), 0)
    piv.keyframe_insert("rotation_euler", frame=frame)


def brick_wall(name="Wall", size=(6, 4), y=0.35):
    """Old soot-stained brick wall made of real bevelled bricks (instanced), mortar behind."""
    import random
    rnd = random.Random(2)
    mm = lib.principled("Mortar", (0.06, 0.055, 0.045), rough=0.95)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y + 0.02, 0), rotation=(math.radians(90), 0, 0))
    mo = bpy.context.object; mo.scale = (size[0], size[1], 1); lib.link(mo, mm)
    bm_, n, l = lib.mat("Brick")
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    oi = n.new("ShaderNodeObjectInfo")
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.075, 0.03, 0.018, 1); vr.color_ramp.elements[1].color = (0.2, 0.085, 0.05, 1)
    l.new(oi.outputs["Random"], vr.inputs[0])
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 10
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    geo = n.new("ShaderNodeNewGeometry")
    soot = n.new("ShaderNodeTexNoise"); soot.inputs["Scale"].default_value = 2.2; soot.inputs["Detail"].default_value = 8; soot.inputs["Roughness"].default_value = 0.65
    l.new(geo.outputs["Position"], soot.inputs["Vector"])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (0.03, 0.025, 0.02, 1)
    sm = n.new("ShaderNodeMapRange"); sm.inputs[1].default_value = 0.38; sm.inputs[2].default_value = 0.68; sm.inputs[4].default_value = 0.85
    l.new(soot.outputs["Fac"], sm.inputs[0]); l.new(sm.outputs[0], mx.inputs[0]); l.new(vr.outputs[0], mx.inputs[6])
    l.new(mx.outputs[2], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.008
    l.new(nz.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    bw, bh, bd, gap = 0.215, 0.065, 0.1, 0.01
    bpy.ops.mesh.primitive_cube_add(size=1)
    proto = bpy.context.object; proto.name = "BrickProto"; proto.scale = (bw, bd, bh)
    bv = proto.modifiers.new("bv", "BEVEL"); bv.width = 0.006; bv.segments = 2
    bpy.ops.object.modifier_apply(modifier="bv"); bpy.ops.object.transform_apply(scale=True)
    lib.link(proto, bm_)
    rows = int(size[1] / (bh + gap)); cols = int(size[0] / (bw + gap)) + 2
    objs = []
    for r_ in range(rows):
        z = -size[1] / 2 + r_ * (bh + gap)
        off = (bw + gap) / 2 if r_ % 2 else 0
        for c_ in range(cols):
            x = -size[0] / 2 + c_ * (bw + gap) + off
            o = bpy.data.objects.new(f"b{r_}_{c_}", proto.data)
            o.location = (x + rnd.uniform(-0.002, 0.002), y - rnd.uniform(0, 0.008), z)
            o.rotation_euler = (rnd.uniform(-0.01, 0.01), 0, rnd.uniform(-0.01, 0.01))
            bpy.context.scene.collection.objects.link(o)
    bpy.data.objects.remove(proto)
