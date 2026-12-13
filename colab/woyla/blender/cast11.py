"""#11 people (period dress, 1981) + poses. MakeHuman rigs face -Y.
Named figures (rule: everyone named in the narration appears):
  Benny Moerdani (48): stocky, short black hair, olive army field uniform.
  Letkol Sintong Panjaitan (41): olive uniform, injured leg, two underarm crutches.
  Kapten Untung Suroso: assault team, dark clothes, MP5.
  Capt. Herman Rante (pilot, 42): white uniform shirt with epaulettes, dark trousers.
  Achmad Kirang (Kopassandha): dark assault clothes.
Hijackers: civilian shirts and trousers, pistols/grenades, faces never framed close (no portraits of real criminals)."""
import math, random
import numpy as np
import bpy, mathutils
import mh_human as H
import people as P
import people08 as P8
import people09 as Q
import props11 as PR

V = mathutils.Vector
OLIVE = (0.105, 0.115, 0.055)
OLIVE_TH = (0.085, 0.10, 0.05)
DARK = (0.022, 0.024, 0.03)
TONE = (0.30, 0.175, 0.105)


def _finish(name, arm):
    for ob in list(bpy.data.objects):
        if ob.parent is None and ob.name.startswith(name + "_") and ob is not arm and ob.type == "MESH":
            ob.parent = arm
    H.relax_arms(arm)
    for ob in arm.children:
        for md in ob.modifiers:
            if md.type == "SUBSURF" and md.render_levels > 1:
                md.render_levels = 1
    return arm


def make(kind, name, seed=0):
    rnd = random.Random(seed)
    kw = {}
    if kind == "benny":
        arm, parts = H.build_person(name, age=48, weight=0.68, muscle=0.6, tone=(0.31, 0.18, 0.11), height=1.70, hair="black",
                                    outfit="shirt", shirt_color=OLIVE, trouser_color=OLIVE, tie=False)
    elif kind == "sintong":
        arm, parts = H.build_person(name, age=41, weight=0.45, muscle=0.62, tone=(0.29, 0.17, 0.10), height=1.70, hair="black",
                                    outfit="shirt", shirt_color=OLIVE, trouser_color=OLIVE, tie=False)
    elif kind == "untung":
        arm, parts = H.build_person(name, age=33, weight=0.42, muscle=0.7, tone=(0.28, 0.16, 0.095), height=1.68, hair="black",
                                    outfit="shirt", shirt_color=DARK, trouser_color=(0.03, 0.035, 0.05), tie=False)
    elif kind == "rante":
        arm, parts = H.build_person(name, age=42, weight=0.5, tone=(0.30, 0.18, 0.11), height=1.70, hair="black",
                                    outfit="shirt", shirt_color=(0.58, 0.58, 0.56), trouser_color=(0.02, 0.025, 0.04), tie=True)
    elif kind in ("kopassus", "kirang"):        # assault team in dark sweaters / trousers, some with dark caps
        arm, parts = H.build_person(name, age=rnd.randint(22, 34), weight=rnd.uniform(0.35, 0.5), muscle=0.72,
                                    tone=(0.27 + rnd.uniform(-0.03, 0.02), 0.155, 0.09), height=rnd.uniform(1.64, 1.74), hair="black",
                                    outfit="shirt", shirt_color=rnd.choice([DARK, (0.03, 0.035, 0.03), (0.035, 0.03, 0.028)]),
                                    trouser_color=(0.03, 0.035, 0.05), tie=False,
                                    cap=(0.02, 0.02, 0.022) if (kind == "kopassus" and rnd.random() < 0.6) else None)
    elif kind == "troop":                         # Kopassandha in olive field uniform (Jakarta briefing)
        arm, parts = H.build_person(name, age=rnd.randint(22, 34), weight=rnd.uniform(0.35, 0.5), muscle=0.72,
                                    tone=(0.27 + rnd.uniform(-0.03, 0.02), 0.155, 0.09), height=rnd.uniform(1.64, 1.74), hair="black",
                                    outfit="shirt", shirt_color=OLIVE, trouser_color=OLIVE, tie=False)
    elif kind == "thai":                          # Royal Thai Army, olive green with cap
        arm, parts = H.build_person(name, age=rnd.randint(20, 40), weight=rnd.uniform(0.35, 0.55), muscle=0.6,
                                    tone=(0.36 + rnd.uniform(-0.03, 0.03), 0.22, 0.14), height=rnd.uniform(1.62, 1.72), hair="black",
                                    outfit="shirt", shirt_color=OLIVE_TH, trouser_color=OLIVE_TH, tie=False, cap=(0.07, 0.085, 0.045))
    elif kind == "thai_officer":
        arm, parts = H.build_person(name, age=52, weight=0.55, tone=(0.36, 0.22, 0.14), height=1.68, hair="salt",
                                    outfit="shirt", shirt_color=OLIVE_TH, trouser_color=OLIVE_TH, tie=False, cap=(0.07, 0.085, 0.045))
    elif kind == "hijacker":
        sh = rnd.choice([(0.42, 0.40, 0.34), (0.30, 0.32, 0.36), (0.40, 0.33, 0.24), (0.36, 0.30, 0.26), (0.24, 0.28, 0.24)])
        arm, parts = H.build_person(name, age=rnd.randint(22, 35), weight=rnd.uniform(0.35, 0.5), tone=(0.29, 0.17, 0.10),
                                    height=rnd.uniform(1.62, 1.72), hair="black", outfit="shirt", shirt_color=sh,
                                    trouser_color=(0.05, 0.05, 0.06), tie=False)
    elif kind == "western":
        arm, parts = H.build_person(name, age=rnd.randint(30, 50), weight=rnd.uniform(0.45, 0.65), race={"caucasian": 1.0},
                                    tone=(0.60, 0.42, 0.33), height=rnd.uniform(1.75, 1.85), hair=rnd.choice(["black", "salt"]),
                                    outfit="shirt", shirt_color=rnd.choice([(0.34, 0.40, 0.48), (0.48, 0.44, 0.36), (0.42, 0.42, 0.40)]),
                                    trouser_color=(0.10, 0.09, 0.07), tie=False)
    elif kind == "stewardess":
        arm, parts = P8.woman(name)
        P8.bun_and_skirt(arm, scol=(0.30, 0.16, 0.08))
    else:                                         # Indonesian passenger 1981
        if rnd.random() < 0.3:
            arm, parts = P8.woman(name)
            if rnd.random() < 0.5:
                P8.hijab_and_skirt(arm, hcol=rnd.choice([(0.20, 0.30, 0.34), (0.30, 0.12, 0.14), (0.10, 0.10, 0.12)]))
            else:
                P8.bun_and_skirt(arm, scol=rnd.choice([(0.16, 0.12, 0.14), (0.25, 0.16, 0.10)]))
        else:
            sh = rnd.choice([(0.42, 0.40, 0.34), (0.10, 0.18, 0.30), (0.38, 0.36, 0.30), (0.30, 0.10, 0.08), (0.30, 0.22, 0.08),
                             (0.48, 0.47, 0.44)])
            arm, parts = H.build_person(name, age=rnd.randint(20, 62), weight=rnd.uniform(0.35, 0.65),
                                        tone=(0.29 + rnd.uniform(-0.03, 0.03), 0.17, 0.10), height=rnd.uniform(1.58, 1.72),
                                        hair=rnd.choice(["black", "black", "salt"]), outfit=rnd.choice(["shirt", "shirt", "checked", "suit"]),
                                        shirt_color=sh, suit_color=(0.10, 0.10, 0.11), trouser_color=(0.06, 0.06, 0.07),
                                        tie=False, peci=rnd.random() < 0.25, glasses=rnd.random() < 0.2)
    _finish(name, arm)
    return arm, parts


# ---------------------------------------------------------------- poses
def bone_world(arm, bone, head=True):
    bpy.context.view_layer.update()
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ (pb.head if head else pb.tail)


def forward(arm):
    return (arm.matrix_world.to_3x3() @ V((0, -1, 0))).normalized()


def right(arm):
    return (arm.matrix_world.to_3x3() @ V((-1, 0, 0))).normalized()


def hands_up(arm):
    hd = bone_world(arm, "head")
    f, r = forward(arm), right(arm)
    P.reach(arm, "L", hd - r * 0.22 + f * 0.05 + V((0, 0, 0.30)))
    P.reach(arm, "R", hd + r * 0.22 + f * 0.05 + V((0, 0, 0.30)))


def hold_rifle(arm, gun, aim=False, pitch=0.0):
    """put gun (root empty, +X barrel) in front of the chest and IK both hands onto grip + handguard"""
    ch = bone_world(arm, "spine02")
    f, r = forward(arm), right(arm)
    if aim:
        grip = ch + f * 0.30 + r * 0.10 + V((0, 0, 0.30))
    else:
        grip = ch + f * 0.28 + r * 0.12 + V((0, 0, 0.02))
    d = (f.copy() if aim else (f + V((0, 0, -0.55 + pitch))).normalized())
    if not aim:
        d = (f * 0.7 - r * 0.45 + V((0, 0, -0.35))).normalized()
    gun.location = grip
    gun.rotation_mode = "QUATERNION"
    gun.rotation_quaternion = d.to_track_quat("X", "Z")
    P.reach(arm, "R", grip + V((0, 0, -0.02)))
    P.reach(arm, "L", grip + d * 0.30 + V((0, 0, -0.03)))
    return gun


def hold_pistol(arm, gun, raise_=0.25):
    sh = bone_world(arm, "upperarm01.R")
    f, r = forward(arm), right(arm)
    tip = sh + f * 0.55 + V((0, 0, raise_ - 0.1))
    gun.location = tip; gun.rotation_mode = "QUATERNION"
    gun.rotation_quaternion = (f + V((0, 0, 0.1))).normalized().to_track_quat("X", "Z")
    P.reach(arm, "R", tip)
    return gun


def crutches(arm, name):
    """Sintong: underarm crutches under both arms, tips a little forward/out; right knee bent (foot off the floor)"""
    f, r = forward(arm), right(arm)
    out = []
    for s, side in ((-1, "L"), (1, "R")):
        ax = bone_world(arm, f"upperarm01.{side}")
        tip = V((ax.x, ax.y, 0.0)) + r * s * 0.18 + f * 0.22
        top = ax + V((0, 0, -0.06)) + r * s * 0.04
        c = PR.crutch(f"{name}_crutch{side}", length=(top - tip).length)
        c.location = tip; c.rotation_mode = "QUATERNION"
        c.rotation_quaternion = (top - tip).normalized().to_track_quat("Z", "Y")
        grip = tip + (top - tip) * 0.66
        P.reach(arm, side, grip + r * s * -0.02)
        out.append(c)
    ax, sg = P8._leg_axis(arm)
    k = [0, 0, 0]; k[ax] = -sg * 40; H.pose(arm, {"lowerleg01.R": tuple(k)})
    u = [0, 0, 0]; u[ax] = sg * 10; H.pose(arm, {"upperleg01.R": tuple(u)})
    # white-ish bandage on the injured lower leg (#d0d0ca max)
    lg = bone_world(arm, "lowerleg01.R"); lt = bone_world(arm, "lowerleg01.R", head=False)
    import n250 as K
    b = K.cyl_between(f"{name}_bandage", tuple(lg + (lt - lg) * 0.25), tuple(lg + (lt - lg) * 0.9), 0.062,
                      K.mat_basic("bandage", K.rgb(196, 192, 182), 0.9), None)
    b.parent = arm; b.parent_type = "BONE"; b.parent_bone = "lowerleg01.R"
    b.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones["lowerleg01.R"].matrix).inverted()
    return out


def handshake(a, b):
    pa, pb = bone_world(a, "spine02"), bone_world(b, "spine02")
    m = (pa + pb) / 2 + V((0, 0, -0.15))
    P.reach(a, "R", m); P.reach(b, "R", m + V((0, 0, 0.01)))


def crouch_walk(arm, path, f0, f1, depth=0.55, stride=0.45, swing=18.0):
    """bent-over creeping walk (the assault teams approached from the tail, the DC-9's blind spot)"""
    ax, sg = P8._leg_axis(arm)
    pts = [np.array(p, float) for p in path]
    seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    total = sum(seg); n = f1 - f0
    H.pose(arm, {"spine03": (0, 0, 0)})
    # lean the torso forward: find the spine axis that tips the head forward
    best = None
    for a_ in range(3):
        for s_ in (-1, 1):
            r = [0, 0, 0]; r[a_] = s_ * 20; H.pose(arm, {"spine04": tuple(r)})
            hd = bone_world(arm, "head"); score = float(hd.dot(forward(arm)))
            if best is None or score > best[0]:
                best = (score, a_, s_)
            H.pose(arm, {"spine04": (0, 0, 0)})
    _, sa, ss = best
    z0 = arm.location.z - depth * 0.5
    for k in range(0, n + 1, 2):
        d = total * k / max(1, n); acc = 0
        for i, L in enumerate(seg):
            if acc + L >= d or i == len(seg) - 1:
                t = (d - acc) / L if L else 0
                p = pts[i] + (pts[i + 1] - pts[i]) * min(1, t); dirv = pts[i + 1] - pts[i]; break
            acc += L
        arm.location = (p[0], p[1], z0)
        arm.rotation_euler = (0, 0, math.atan2(dirv[1], dirv[0]) + math.pi / 2)
        arm.keyframe_insert("location", frame=f0 + k); arm.keyframe_insert("rotation_euler", frame=f0 + k)
        ph = 2 * math.pi * d / (2 * stride)
        rots = {}
        for side, off in (("L", 0.0), ("R", math.pi)):
            a = math.sin(ph + off)
            r = [0, 0, 0]; r[ax] = sg * (48 + swing * a); rots["upperleg01." + side] = tuple(r)
            kr = [0, 0, 0]; kr[ax] = -sg * (80 + 20 * max(0.0, math.sin(ph + off + 1.2))); rots["lowerleg01." + side] = tuple(kr)
        r = [0, 0, 0]; r[sa] = ss * 32; rots["spine04"] = tuple(r)
        r = [0, 0, 0]; r[sa] = -ss * 18; rots["neck02"] = tuple(r)
        H.pose(arm, rots, frame=f0 + k)
    for fc in __import__("common").fcurves(arm):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def stand_up(arm, seat_h, f0, f1):
    """seated at f0 -> standing at f1 (the hijackers rise from their seats)"""
    ax, sg = P8._leg_axis(arm)
    z_st = arm.location.z
    Q.sit(arm, seat_h)
    z_sit = arm.location.z
    for side in "LR":
        r = [0, 0, 0]; r[ax] = sg * 86; H.pose(arm, {"upperleg01." + side: tuple(r)}, frame=f0)
        k = [0, 0, 0]; k[ax] = -sg * 88; H.pose(arm, {"lowerleg01." + side: tuple(k)}, frame=f0)
        H.pose(arm, {"upperleg01." + side: (0, 0, 0)}, frame=f1)
        H.pose(arm, {"lowerleg01." + side: (0, 0, 0)}, frame=f1)
    arm.location.z = z_sit; arm.keyframe_insert("location", index=2, frame=f0)
    arm.location.z = z_st; arm.keyframe_insert("location", index=2, frame=f1)


def freeze_one(arm, name, extra=()):
    """evaluate a posed person (+ props) into one static mesh (fast to render, no rig)"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    srcs = [c for c in arm.children_recursive if c.type == "MESH"] + [e for e in extra if e.type == "MESH"]
    bm = bmesh.new(); mats = []
    for ob in srcs:
        if ob.hide_render:
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.transform(ob.matrix_world)
        base = len(mats)
        for m in me.materials:
            mats.append(m)
        for p in me.polygons:
            p.material_index += base
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def delete_rig(arm):
    for c in list(arm.children_recursive):
        bpy.data.objects.remove(c, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith(arm.name + "_ik") or o.name.startswith(arm.name + "_pole"):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(arm, do_unlink=True)


def static(kind, name, seed=0, pose=None, loc=(0, 0, 0), rz=0.0, extra_fn=None):
    """build -> pose -> freeze -> delete rig. pose(arm) may return extra objects (props) to bake in."""
    arm, _ = make(kind, name, seed)
    arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    extra = pose(arm) if pose else []
    extra = list(extra or [])
    props = []
    for e in extra:
        props += [e] + list(e.children_recursive)
    o = freeze_one(arm, name + "_s", props)
    for e in extra:
        for c in list(e.children_recursive):
            bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(e, do_unlink=True)
    delete_rig(arm)
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o
