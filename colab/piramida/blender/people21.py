"""#21 people: Old Kingdom Egyptians (MakeHuman CC0 data files only, no MPFB code).
Workers: bare torso, white/cream linen shendyt kilt to above the knee, barefoot, short black hair.
Khufu: pleated kilt with a gold-banded belt, striped nemes headcloth, false beard, broad collar (wesekh).
Vizier/officials: long white kilt, collar. Walk cycle on a 3D path (stairs, slopes)."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
import mh_human as H
import people as P
import people08 as P8

TONE = (0.18, 0.095, 0.052)
LINEN = (0.34, 0.315, 0.255)       # linear-ish base colours (rendered ~ (220,212,195) max; checked by QC)
LINEN_W = (0.38, 0.355, 0.29)


def _mat(name, col, rough=0.85):
    """linen with fine vertical pleats (wave bands along object X) and a little shading variation."""
    m = H._mat(name, col, rough=rough, spec=0.2, bump=(600.0, 0.25, 0.0008))
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "X"; w.inputs["Scale"].default_value = 1.0
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (95.0, 95.0, 1.0)
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], w.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.002
    Lk.new(w.outputs["Fac"], bp.inputs["Height"]); Lk.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _cone_skirt(name, arm, waist_z, hem_z, r_waist, r_hem, col, front=0.02):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=36, radius1=r_hem, radius2=r_waist, depth=waist_z - hem_z)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    sk = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(sk)
    sk.data.materials.append(col)
    sk.parent = arm
    sk.location = (0.0, -front, (waist_z + hem_z) / 2)
    sk.scale = (1.0, 0.70, 1.0)
    s3 = sk.modifiers.new("sol", "SOLIDIFY"); s3.thickness = 0.008
    s4 = sk.modifiers.new("sub", "SUBSURF"); s4.levels = 1; s4.render_levels = 1
    for p in sk.data.polygons:
        p.use_smooth = True
    return sk


def _trim_below(ob, zcut):
    """delete vertices of a rigged clothing part below zcut (rest pose, armature space)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    kill = [v for v in bm.verts if v.co.z < zcut]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def egyptian(name, seed, location=(0, 0, 0), rot_z=0.0, kilt=None, long_kilt=False, height=None, hair=True, age=None,
             weight=None, collection=None):
    rnd = random.Random(seed)
    kc = kilt or (LINEN if rnd.random() < 0.7 else (0.30, 0.26, 0.19))
    hgt = height or rnd.uniform(1.60, 1.72)
    arm, parts = H.build_person(name, age=age or rnd.randint(19, 45), weight=weight if weight is not None else rnd.uniform(0.3, 0.5),
                                muscle=0.85, tone=(TONE[0] + rnd.uniform(-0.04, 0.03), TONE[1] + rnd.uniform(-0.02, 0.01), TONE[2]),
                                height=hgt, outfit="shirt", shirt_color=kc, trouser_color=kc, tie=False,
                                hair="black" if hair else None, location=location, rot_z=rot_z, collection=collection)
    B = arm.data.bones
    knee = B["lowerleg01.L"].head_local.z
    hip = B["upperleg01.L"].head_local.z
    keep = []
    for p in parts:
        if p.name.endswith(("_top", "_shoes")):
            bpy.data.objects.remove(p, do_unlink=True); continue
        if p.name.endswith("_bottom"):
            _trim_below(p, (knee + 0.10) if not long_kilt else (knee - 0.25))
        keep.append(p)
    parts = keep
    waist = hip + 0.075
    km = _mat(name + "_kilt", kc)
    hem = knee + 0.06 if not long_kilt else knee - 0.30
    sk = _cone_skirt(name + "_kilt", arm, waist, hem, 0.152 * hgt / 1.68, (0.212 if not long_kilt else 0.222) * hgt / 1.68, km)
    if collection is not None:
        for c in list(sk.users_collection):
            c.objects.unlink(sk)
        collection.objects.link(sk)
    parts.append(sk)
    # belt (linen sash)
    return arm, parts


def landmarks(arm, parts):
    """head/neck landmarks (world) from the evaluated body (after posing)."""
    bpy.context.view_layer.update()
    body = [p for p in parts if p.name.endswith("_body")][0]
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
    me.transform(body.matrix_world)
    co = np.array([v.co[:] for v in me.vertices]); bpy.data.meshes.remove(me)
    pb = arm.pose.bones
    neck = arm.matrix_world @ pb["neck01"].head
    hv = co[co[:, 2] > neck.z + 0.05]
    # local frame of the person: forward = -Y of the rig
    R = arm.matrix_world.to_3x3()
    fwd = np.array(R @ Vector((0, -1, 0))); side = np.array(R @ Vector((1, 0, 0)))
    c = hv.mean(0)
    rel = hv - c
    L = {"neck": np.array(neck), "c": c, "fwd": fwd, "side": side,
         "face": float((rel @ fwd).max()), "back": float(-(rel @ fwd).min()), "hw": float(np.abs(rel @ side).max()),
         "top": float(hv[:, 2].max()), "chin": None}
    fr = hv[(np.abs(rel @ side) < 0.025) & ((rel @ fwd) > L["face"] - 0.05)]
    L["chin"] = float(fr[:, 2].min()) if len(fr) else float(neck.z + 0.08)
    sh = [np.array(arm.matrix_world @ pb["upperarm01." + s].head) for s in "LR"]
    L["sh"] = sh
    return L


def _ring(L, z, rx, f, b, n=32, p=2.0):
    """super-ellipse ring around the head axis: rx across, f forward, b back (metres), at world height z."""
    c, fw, sd = L["c"], L["fwd"], L["side"]
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        x = math.copysign(abs(ca) ** (2 / p), ca) * rx
        yy = math.copysign(abs(sa) ** (2 / p), sa)
        y = yy * f if yy > 0 else yy * b
        q = c + sd * x + fw * y
        out.append((q[0], q[1], z))
    return out


def _loft(name, rings, mat, col=None):
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def nemes_mat():
    m = bpy.data.materials.new("nemes"); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(tc.outputs["Object"], sep.inputs[0])
    w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
    w.inputs["Scale"].default_value = 1.0
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 28.0)
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], w.inputs["Vector"])
    st = N.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5
    Lk.new(w.outputs["Fac"], st.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.42, 0.30, 0.08, 1)   # gold-yellow linen stripe
    mx.inputs[7].default_value = (0.03, 0.06, 0.16, 1)   # dark blue stripe
    Lk.new(st.outputs[0], mx.inputs["Factor"]); Lk.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    return m


def collar_mat():
    m = bpy.data.materials.new("wesekh"); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    gr = N.new("ShaderNodeVectorMath"); gr.operation = "LENGTH"
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0)
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], gr.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    els = rp.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.45, 0.30, 0.06, 1)
    els[1].position = 0.62; els[1].color = (0.03, 0.12, 0.20, 1)
    for pos, c in ((0.72, (0.40, 0.08, 0.05, 1)), (0.82, (0.45, 0.30, 0.06, 1)), (0.90, (0.05, 0.20, 0.14, 1))):
        e = els.new(pos); e.color = c
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.08; mr.inputs["From Max"].default_value = 0.22
    Lk.new(gr.outputs["Value"], mr.inputs["Value"]); Lk.new(mr.outputs["Result"], rp.inputs["Fac"])
    Lk.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45; b.inputs["Metallic"].default_value = 0.3
    return m


def regalia(arm, parts, king=True, col=None):
    """nemes + beard (king) and a broad collar; static objects in world space (call after posing)."""
    L = landmarks(arm, parts)
    obs = []
    fw, sd = L["fwd"], L["side"]
    nz, cz, tz, hw = L["neck"][2], L["chin"], L["top"], L["hw"]
    f, b = L["face"], L["back"]
    if king:
        brow = cz + 0.63 * (tz - cz)
        rings = [_ring(L, nz - 0.09, hw + 0.11, f - 0.03, b + 0.04, p=3.2),
                 _ring(L, cz - 0.02, hw + 0.075, f - 0.035, b + 0.03, p=3.0),
                 _ring(L, cz + 0.45 * (brow - cz), hw + 0.03, f - 0.04, b + 0.02, p=2.4),
                 _ring(L, brow - 0.005, hw + 0.02, f + 0.005, b + 0.018, p=2.2),
                 _ring(L, brow + 0.012, hw + 0.02, f + 0.012, b + 0.018, p=2.2),
                 _ring(L, tz - 0.02, hw - 0.005, f - 0.02, b - 0.005, p=2.0),
                 _ring(L, tz + 0.012, hw * 0.45, f - 0.06, b - 0.04, p=2.0)]
        nm = nemes_mat()
        nem = _loft(arm.name + "_nemes", rings, nm, col)
        # the face must stay open: push the front of the lower rings back behind the cheeks (done by f - 0.03..)
        obs.append(nem)
        # lappets in front of the shoulders
        for sx in (-1, 1):
            rr = []
            for z, w in ((cz + 0.02, 0.022), (nz - 0.09, 0.028), (nz - 0.22, 0.032)):
                q = L["c"] + sd * sx * (hw + 0.045) + fw * (f - 0.05)
                q2 = q - fw * 0.035
                rr.append([(q[0] - sd[0] * w, q[1] - sd[1] * w, z), (q[0] + sd[0] * w, q[1] + sd[1] * w, z),
                           (q2[0] + sd[0] * w, q2[1] + sd[1] * w, z), (q2[0] - sd[0] * w, q2[1] - sd[1] * w, z)])
            obs.append(_loft(f"{arm.name}_lappet{sx}", rr, nm, col))
        # false beard
        bm_ = H._mat("beard", (0.02, 0.018, 0.016), rough=0.8)
        q = L["c"] + fw * (f - 0.025)
        rr = []
        for z, w, d in ((cz + 0.012, 0.018, 0.0), (cz - 0.07, 0.016, 0.01)):
            q1 = q + fw * d; q2 = q1 - fw * 0.03
            rr.append([(q1[0] - sd[0] * w, q1[1] - sd[1] * w, z), (q1[0] + sd[0] * w, q1[1] + sd[1] * w, z),
                       (q2[0] + sd[0] * w, q2[1] + sd[1] * w, z), (q2[0] - sd[0] * w, q2[1] - sd[1] * w, z)])
        obs.append(_loft(arm.name + "_beard", rr, bm_, col))
    # broad collar (wesekh): a shell copied from the chest/shoulder skin around the neck, offset outwards
    obs.append(_collar(arm, parts, L, col))
    return obs


def _collar(arm, parts, L, col=None):
    body = [p for p in parts if p.name.endswith("_body")][0]
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); me.transform(body.matrix_world)
    nk = Vector(L["neck"])
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    fw, sd = Vector(L["fwd"]), Vector(L["side"])
    def inside(v):
        d = v.co - nk
        z = d.z; x = d.dot(sd); y = d.dot(fw)
        if z > -0.015 or z < -0.26:
            return False
        rx, ry = 0.235, (0.215 if y > 0 else 0.13)
        return (x / rx) ** 2 + (y / ry) ** 2 + ((z + 0.02) / 0.24) ** 2 < 1.0 and abs(x) < 0.215
    keep = [f for f in bm.faces if all(inside(v) for v in f.verts)]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in set(keep)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.007
    me2 = bpy.data.meshes.new(arm.name + "_collar"); bm.to_mesh(me2); bm.free()
    o = bpy.data.objects.new(arm.name + "_collar", me2); (col or bpy.context.scene.collection).objects.link(o)
    o.data.materials.append(collar_mat_world(L))
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = 0.006
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def collar_mat_world(L):
    """bands by distance from the neck point (world space)."""
    m = bpy.data.materials.new("wesekh"); m.use_nodes = True
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = tuple(L["neck"])
    Lk.new(tc.outputs["Object"], sub.inputs[0])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; Lk.new(sub.outputs[0], ln.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    els = rp.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.40, 0.26, 0.05, 1)
    els[1].position = 0.30; els[1].color = (0.02, 0.10, 0.18, 1)
    for pos, c in ((0.45, (0.38, 0.06, 0.04, 1)), (0.60, (0.40, 0.26, 0.05, 1)), (0.75, (0.04, 0.18, 0.12, 1)), (0.9, (0.40, 0.26, 0.05, 1))):
        e = els.new(pos); e.color = c
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.06; mr.inputs["From Max"].default_value = 0.22
    Lk.new(ln.outputs["Value"], mr.inputs["Value"]); Lk.new(mr.outputs["Result"], rp.inputs["Fac"])
    Lk.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45; b.inputs["Metallic"].default_value = 0.25
    return m


def khufu(name="khufu", location=(0, 0, 0), rot_z=0.0, collection=None):
    arm, parts = egyptian(name, 4, location=location, rot_z=rot_z, kilt=LINEN_W, height=1.70, hair=False, age=40,
                          weight=0.5, collection=collection)
    H.relax_arms(arm, down=62.0, elbow=14.0)
    parts += regalia(arm, parts, king=True, col=collection)
    return arm, parts


def vizier(name="vizier", location=(0, 0, 0), rot_z=0.0, collection=None):
    arm, parts = egyptian(name, 9, location=location, rot_z=rot_z, kilt=LINEN_W, long_kilt=True, height=1.68, age=52,
                          weight=0.62, collection=collection)
    H.relax_arms(arm)
    parts += regalia(arm, parts, king=False, col=collection)
    return arm, parts


# ------------------------------------------------------------------------------------------------ walking (3D path)
def walk3(arm, path, f0, f1, stride=0.62, swing=17.0, knee=26.0, face=None):
    """move the rig along a 3D polyline [(x,y,z),...] from frame f0 to f1; legs swing with the distance walked.
    face: optional fixed heading (radians) e.g. haulers walking down stairs keep facing downhill."""
    ax, sg = P8._leg_axis(arm)
    pts = [np.array(p, float) for p in path]
    seg = [np.linalg.norm((b - a)[:2]) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    n = max(1, f1 - f0)
    for k in range(0, n + 1, 2):
        d = total * k / n
        acc = 0.0
        for i, Ls in enumerate(seg):
            if acc + Ls >= d or i == len(seg) - 1:
                t = (d - acc) / Ls if Ls else 0.0
                p = pts[i] + (pts[i + 1] - pts[i]) * min(1.0, t)
                dirv = pts[i + 1] - pts[i]
                break
            acc += Ls
        arm.location = tuple(p)
        hd = face if face is not None else math.atan2(dirv[1], dirv[0]) + math.pi / 2
        arm.rotation_euler = (0, 0, hd)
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
    ad = arm.animation_data
    if ad and ad.action:
        import jkt_lib as J
        for fc in J.fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def hold_rope(arm, rope_side, ahead=0.30, z=0.98, out=0.30):
    """both hands on a rope beside the body (rope on the rig's left (-1) or right (+1)); IK targets ride with the rig."""
    tg = []
    for s, a in (("L", ahead + 0.25), ("R", ahead)):
        t = P.reach(arm, s, (0, 0, 0))
        t.parent = arm
        # rig local: forward = -Y, side = +X
        t.location = (rope_side * out, -a, z)
        tg.append(t)
    return tg
