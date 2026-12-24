"""#08 people: port workers (1996), woman at the kitchen tap; simple procedural walk cycle."""
import math, random
import bpy
import numpy as np
import mh_human as H
import people as P

TONE = (0.28, 0.16, 0.095)


def port_worker(name, seed, **kw):
    """1990s Muara Baru port/fishery worker: plain or checked short shirt, dark trousers, some with peci (going to pray)."""
    rnd = random.Random(seed)
    sh = rnd.choice([(0.42, 0.40, 0.36), (0.18, 0.24, 0.34), (0.40, 0.30, 0.20), (0.22, 0.26, 0.20), (0.45, 0.20, 0.16), (0.30, 0.30, 0.30)])
    return H.build_person(name, age=rnd.randint(22, 50), weight=rnd.uniform(0.3, 0.5), muscle=0.7,
                          tone=(TONE[0] + rnd.uniform(-0.03, 0.02), TONE[1], TONE[2]), height=rnd.uniform(1.60, 1.70),
                          outfit="checked" if rnd.random() < 0.5 else "shirt", shirt_color=sh,
                          trouser_color=rnd.choice([(0.06, 0.06, 0.06), (0.12, 0.11, 0.09), (0.08, 0.09, 0.12)]),
                          tie=False, hair="black", peci=rnd.random() < 0.6, **kw)


def woman(name="ibu", **kw):
    """Muara Baru housewife (2020s): long-sleeve top; hair covered later by a simple hijab shell built in scene."""
    return H.build_person(name, age=38, weight=0.55, gender=0.0, tone=(0.31, 0.18, 0.11), height=1.55,
                          outfit="shirt", shirt_color=(0.32, 0.18, 0.20), trouser_color=(0.10, 0.09, 0.10),
                          tie=False, hair="black", peci=False, **kw)


def _foot(arm, side):
    bpy.context.view_layer.update()
    return np.array((arm.matrix_world @ arm.pose.bones["foot." + side].head))


def _leg_axis(arm):
    """find (axis, sign) that swings upperleg01.L forward (towards the rig's -Y facing direction)."""
    if "leg_axis" in arm:
        return tuple(arm["leg_axis"])
    rest = _foot(arm, "L")
    fwd = arm.matrix_world.to_3x3() @ __import__("mathutils").Vector((0, -1, 0))
    best = None
    for ax in range(3):
        for sg in (-1, 1):
            r = [0, 0, 0]; r[ax] = sg * 25
            H.pose(arm, {"upperleg01.L": tuple(r)})
            d = _foot(arm, "L") - rest
            s = float(np.dot(d, np.array(fwd)))
            if best is None or s > best[0]:
                best = (s, ax, sg)
            H.pose(arm, {"upperleg01.L": (0, 0, 0)})
    arm["leg_axis"] = [best[1], best[2]]
    return best[1], best[2]


def walk(arm, path, f0, f1, stride=0.68, swing=24.0, knee=30.0):
    """move the rig along a polyline path [(x,y),...] from frame f0 to f1 at walking speed, swinging legs/arms."""
    ax, sg = _leg_axis(arm)
    pts = [np.array(p, float) for p in path]
    seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    n = f1 - f0
    z = arm.location.z
    for k in range(0, n + 1, 2):
        d = total * k / max(1, n)
        acc = 0
        for i, L in enumerate(seg):
            if acc + L >= d or i == len(seg) - 1:
                t = (d - acc) / L if L else 0
                p = pts[i] + (pts[i + 1] - pts[i]) * min(1, t)
                dirv = pts[i + 1] - pts[i]
                break
            acc += L
        arm.location = (p[0], p[1], z)
        arm.rotation_euler = (0, 0, math.atan2(dirv[1], dirv[0]) + math.pi / 2)
        arm.keyframe_insert("location", frame=f0 + k); arm.keyframe_insert("rotation_euler", frame=f0 + k)
        ph = 2 * math.pi * d / (2 * stride)
        rots = {}
        for side, off in (("L", 0.0), ("R", math.pi)):
            a = math.sin(ph + off)
            r = [0, 0, 0]; r[ax] = sg * swing * a
            rots["upperleg01." + side] = tuple(r)
            kr = [0, 0, 0]; kr[ax] = -sg * knee * max(0.0, math.sin(ph + off + 1.2))
            rots["lowerleg01." + side] = tuple(kr)
        H.pose(arm, rots, frame=f0 + k)
    # linear motion
    try:
        for fc in arm.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    except Exception:
        pass


def hijab_and_skirt(arm, hcol=(0.20, 0.30, 0.34), scol=(0.16, 0.12, 0.14)):
    """simple jilbab (head shell with face opening + shoulder drape) and a long skirt, parented to bones."""
    import bmesh, mathutils
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    pb = arm.pose.bones
    head = mw @ pb["head"].head
    head_t = mw @ pb["head"].tail
    neck = mw @ pb["neck01"].head
    fwd = (mw.to_3x3() @ mathutils.Vector((0, -1, 0))).normalized()
    up = (head_t - head).normalized()
    hm = bpy.data.materials.new("jilbab"); hm.use_nodes = True
    b = hm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*hcol, 1); b.inputs["Roughness"].default_value = 0.85
    try:
        b.inputs["Sheen Weight"].default_value = 0.3
    except Exception:
        pass
    c = head + up * 0.075
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.118, location=c)
    sh = bpy.context.active_object; sh.name = "jilbab_head"; sh.scale = (1.0, 1.08, 1.22)
    rot = fwd.to_track_quat("-Y", "Z").to_euler(); sh.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    # face opening
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.07, location=c + fwd * 0.105 - up * 0.01)
    cut = bpy.context.active_object; cut.scale = (0.85, 0.9, 1.25)
    cut.rotation_euler = rot
    m = sh.modifiers.new("b", "BOOLEAN"); m.object = cut; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = sh; bpy.ops.object.modifier_apply(modifier="b"); bpy.data.objects.remove(cut)
    so = sh.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.006
    sh.data.materials.append(hm); bpy.ops.object.shade_smooth()
    # drape over shoulders/chest: flared cone from the neck
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.25, radius2=0.085, depth=0.30)
    me = bpy.data.meshes.new("drape"); bm.to_mesh(me); bm.free()
    dr = bpy.data.objects.new("jilbab_drape", me); bpy.context.scene.collection.objects.link(dr)
    dr.location = neck - up * 0.10 + fwd * 0.01; dr.rotation_euler = rot; dr.scale = (1.0, 0.82, 1.0)
    dr.data.materials.append(hm)
    s2 = dr.modifiers.new("sol", "SOLIDIFY"); s2.thickness = 0.008
    sub = dr.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    # long skirt from hips to ankles
    hip = mw @ pb["pelvis.L"].head if "pelvis.L" in pb else mw @ pb["root"].head
    sm = bpy.data.materials.new("rok"); sm.use_nodes = True
    sb = sm.node_tree.nodes["Principled BSDF"]; sb.inputs["Base Color"].default_value = (*scol, 1); sb.inputs["Roughness"].default_value = 0.8
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.27, radius2=0.19, depth=0.86)
    me = bpy.data.meshes.new("rok"); bm.to_mesh(me); bm.free()
    sk = bpy.data.objects.new("rok", me); bpy.context.scene.collection.objects.link(sk)
    base = arm.location
    sk.location = (base.x, base.y, base.z + 0.47); sk.rotation_euler = (0, 0, arm.rotation_euler.z); sk.scale = (1.0, 0.8, 1.0)
    sk.data.materials.append(sm)
    s3 = sk.modifiers.new("sol", "SOLIDIFY"); s3.thickness = 0.008
    s4 = sk.modifiers.new("sub", "SUBSURF"); s4.levels = 1; s4.render_levels = 2
    for ob in (sh, dr, sk):
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.shade_smooth()
    return sh, dr, sk


def bun_and_skirt(arm, scol=(0.16, 0.12, 0.14)):
    """hair bun (konde) at the back of the head + long skirt (no tight trousers)."""
    import bmesh, mathutils
    bpy.context.view_layer.update()
    mw = arm.matrix_world; pb = arm.pose.bones
    head = mw @ pb["head"].head; head_t = mw @ pb["head"].tail
    fwd = (mw.to_3x3() @ mathutils.Vector((0, -1, 0))).normalized()
    up = (head_t - head).normalized()
    hm = bpy.data.materials.get("hair2_black")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.05, location=head + up * 0.07 - fwd * 0.10)
    bun = bpy.context.active_object; bun.name = "konde"; bun.scale = (1.15, 0.9, 0.85)
    if hm:
        bun.data.materials.append(hm)
    bpy.ops.object.shade_smooth()
    sm = bpy.data.materials.new("rok"); sm.use_nodes = True
    sb = sm.node_tree.nodes["Principled BSDF"]; sb.inputs["Base Color"].default_value = (*scol, 1); sb.inputs["Roughness"].default_value = 0.8
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.25, radius2=0.185, depth=0.84)
    me = bpy.data.meshes.new("rok"); bm.to_mesh(me); bm.free()
    sk = bpy.data.objects.new("rok", me); bpy.context.scene.collection.objects.link(sk)
    base = arm.location
    sk.location = (base.x, base.y, base.z + 0.46); sk.rotation_euler = (0, 0, arm.rotation_euler.z); sk.scale = (1.0, 0.8, 1.0)
    sk.data.materials.append(sm)
    s3 = sk.modifiers.new("sol", "SOLIDIFY"); s3.thickness = 0.008
    s4 = sk.modifiers.new("sub", "SUBSURF"); s4.levels = 1; s4.render_levels = 2
    bpy.context.view_layer.objects.active = sk; sk.select_set(True); bpy.ops.object.shade_smooth()
    return bun, sk


def sarung(arm, base=(0.22, 0.16, 0.30)):
    """checked sarong from the waist to the ankles (typical at home)."""
    import bmesh
    m = H.checked_mat("sarung", base)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.29, radius2=0.225, depth=0.9)
    me = bpy.data.meshes.new("sarung"); bm.to_mesh(me); bm.free()
    sk = bpy.data.objects.new("sarung", me); bpy.context.scene.collection.objects.link(sk)
    bpy.context.view_layer.update()
    pl = arm.matrix_world @ arm.pose.bones["upperleg01.L"].head; pr = arm.matrix_world @ arm.pose.bones["upperleg01.R"].head
    b = (pl + pr) / 2; b.z = arm.location.z
    fwd = arm.matrix_world.to_3x3() @ __import__('mathutils').Vector((0, -1, 0))
    b = b + fwd * 0.025
    sk.location = (b.x, b.y, b.z + 0.5); sk.rotation_euler = (0, 0, arm.rotation_euler.z); sk.scale = (1.0, 0.66, 1.0)
    sk.data.materials.append(m)
    s3 = sk.modifiers.new("sol", "SOLIDIFY"); s3.thickness = 0.008
    s4 = sk.modifiers.new("sub", "SUBSURF"); s4.levels = 1; s4.render_levels = 2
    bpy.context.view_layer.objects.active = sk; sk.select_set(True); bpy.ops.object.shade_smooth()
    # waist roll (gulungan sarung)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.235, radius2=0.225, depth=0.06)
    me = bpy.data.meshes.new("roll"); bm.to_mesh(me); bm.free()
    r = bpy.data.objects.new("sarung_roll", me); bpy.context.scene.collection.objects.link(r)
    r.location = (b.x, b.y, b.z + 0.95); r.scale = (1.0, 0.7, 1.0); r.rotation_euler = sk.rotation_euler
    r.data.materials.append(m); r.modifiers.new("sol", "SOLIDIFY").thickness = 0.02
    return sk
