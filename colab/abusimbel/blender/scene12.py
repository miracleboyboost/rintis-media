"""#12 Abu Simbel: per-shot scene setup (which sets, states, camera, sun, animation).
Old site temple at the origin; new site at world12.NEW (65 m higher, 200 m back). Morning sun from the east (-Y)."""
import math
import bpy
from mathutils import Vector
import common as C
import world12 as W
import props12 as P
from world12 import POD, NEW, FW, WATER0

LAKE = NEW.z - 6.0          # Lake Nasser level in front of the new site


def _sun(elev=20.0, rot=-65.0, energy=4.5):
    sun = C.sky(sun_elev=elev, sun_rot=rot, sun_energy=energy)
    # reflections (water) see the photo-matched camera sky too, not the bright Nishita horizon (no white glare)
    nt = bpy.context.scene.world.node_tree
    lp = [n for n in nt.nodes if n.type == "LIGHT_PATH"][0]
    mix = [n for n in nt.nodes if n.type == "MIX_SHADER"][0]
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])
    return sun


def _cam(pos, tgt, lens):
    cam = C.camera(lens=lens)
    cam.location = pos; C.look_at(cam, tgt)
    return cam


def face_point(loc_x, site=Vector((0, 0, 0))):
    """world centre of a colossus face (after colossi were built)."""
    m = W.COLMETA
    back = m["back_y"]
    return site + Vector((loc_x + m["hx"] * 1.16, -back + 0.6 + m["face_y"] + 0.4, POD + m["chin_z"] + 1.5))


def colossus_top(loc_x, site=Vector((0, 0, 0))):
    return site + Vector((loc_x, -W.COLMETA["back_y"] + 0.6 + 3.0, POD + 20.0))


def _old(col, interior=False, terrain=True):
    c, root = W.temple("old", (0, 0, 0), col, interior=interior)
    t = W.terrain("terrain_old", col) if terrain else None
    return c, t


def _new(col, mode="full", interior=False):
    """new-site temple. mode: full | partial (lower half rebuilt) | noface (all but the face block of colossus 3)."""
    c, root = W.temple("new", NEW, col, interior=interior)
    if mode == "partial":
        _partial(c, POD + 9.0)
    return c


def _partial(c, level):
    """rebuild in progress: everything above `level` not yet placed (colossi sawn flat, facade stepped)."""
    import colossus as K
    bpy.context.view_layer.update()
    for o in list(c.objects):
        if o.type != "MESH" or o.hide_render:
            continue
        pz = o.parent.location.z if o.parent else 0.0
        top = max((o.matrix_world @ Vector(b)).z for b in o.bound_box) - pz
        bot = min((o.matrix_world @ Vector(b)).z for b in o.bound_box) - pz
        if bot > level - 0.2:
            o.hide_render = True; o.hide_viewport = True
        elif top > level and (o.name.startswith(("colossus", "facade", "torus", "fam", "rahor"))):
            o.data = K.split(o.data, (0, 0, (level - o.location.z) / max(o.scale.z, 1e-6)), (0, 0, 1), keep_above=False, rough=False)


def _flatten_cap(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    zmax = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        if v.co.z > zmax - 0.6:
            v.co.z = min(v.co.z, zmax - 0.0)
    bm.to_mesh(o.data); bm.free()


def build(name, spec, opts):
    sc = bpy.context.scene
    col = sc.collection
    f0, f1 = spec["f"]
    g = globals().get("shot_" + name)
    cam = g(col, f0, f1, spec)
    sc.camera = cam
    return cam


# ------------------------------------------------------------------ MASALAH
def shot_A(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    return _cam((0, -58, 3.5), (0, 0, 13.5), 26)


def shot_B(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    return _cam((-24, -96, -2.6), (0, 0, 12.0), 40)


def shot_C(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    fp = face_point(W.COL_X[3])
    return _cam(fp + Vector((-3.0, -17.0, 0.4)), fp + Vector((0, 0, 0.9)), 50)


def shot_D(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    return _cam((-78, -64, 14), (-4, -4, 14), 30)


def shot_E(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    x = W.COL_X[3] + 5.4; y = -W.COLMETA["back_y"] + 0.6 - 1.0
    P.strip("measure", (x, y, POD), (x, y, POD + 20.0), 0.32, col, up=(0, -1, 0))
    for z in (POD, POD + 20.0):
        P.strip(f"tick{z}", (x - 0.9, y, z), (x + 0.9, y, z), 0.26, col, up=(0, -1, 0))
    P.crowd(col, [(11.5, -14.0, 0, 0.3), (13.2, -15.5, 0, -0.4), (16.8, -13.6, 0, 0.1), (18.0, -16.2, 0, 2.6)])
    spec["proj"] = {"measure": f"{x},{y},{POD + 10.0}"}
    return _cam((32, -52, 6), (9, -6, 11), 30)


def shot_F(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    return _cam((40, -420, 22), (0, 0, 17), 50)


def shot_G(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    P.strip("lake_line", (-420, -40, 60.0), (420, -40, 60.0), 2.6, col, color=P.BLUE, up=(0, -1, 0))
    spec["proj"] = {"lake": "-40,-40,60"}
    return _cam((-120, -380, 40), (0, 0, 30), 32)


def shot_H(col, f0, f1, spec):
    _sun(); _old(col); W.far_bank(col)
    w = W.water("water", col)
    w.location.z = WATER0; w.keyframe_insert("location", index=2, frame=f0)
    w.location.z = POD + 5.0; w.keyframe_insert("location", index=2, frame=f1)
    return _cam((18, -70, 15), (0, 0, 10), 30)


def shot_I(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    return _cam((-40, -62, 32), (0, 0, 16), 32)


def shot_J(col, f0, f1, spec):
    """cross-section along the axis: the temple carved into the mountain."""
    _sun(elev=32, rot=-135)
    c, root = W.temple("old", (0, 0, 0), col, interior=False)
    W.interior(c, W.mats()["stone"], cut_x=0.0)
    for ob in c.objects:
        if ob.type == "MESH" and ob.name.startswith(("rockcore",)):
            ob.hide_render = True                            # the hill solid carries the rooms in this shot
    P.cut_half([ob for ob in c.objects if ob.name.startswith(("facade", "forecourt", "podium", "band", "ledge", "lintel", "torus", "step"))], col)
    for ob in c.objects:
        if ob.type == "MESH" and ob.location.x < -0.3 and not ob.name.startswith(("facade", "forecourt", "podium", "band", "ledge", "lintel", "torus", "step")):
            ob.hide_render = True
    P.section_old(col)
    t = W.terrain("terrain_old", col)
    P.trim_terrain(t, lambda x, y: x > 0.5 and not (x < 139 and -25 < y < 199))
    W.far_bank(col)
    spec["proj"] = {"hall": "0,17,6", "sanct": "0,45,4.5"}
    return _cam((-150, 4, 14), (0, 20, 9), 34)


# ------------------------------------------------------------------ PENANGANAN
def shot_K(col, f0, f1, spec):
    _sun(); _old(col); W.water("water", col); W.far_bank(col)
    spots = []
    import random
    rnd = random.Random(11)
    for i in range(26):
        spots.append((rnd.uniform(-16, 16), rnd.uniform(-24, -11.5), 0, rnd.uniform(-math.pi, math.pi)))
    P.crowd(col, spots)
    return _cam((7, -33, 1.7), (0, -4, 8.5), 24)


def _cofferdam_set(col):
    P.cofferdam(col)
    P.ring_water(col)


def shot_L(col, f0, f1, spec):
    _sun(); _old(col); W.far_bank(col); _cofferdam_set(col)
    spec["proj"] = {"cofferdam": f"0,{P.CD_C.y - P.CD_R},10"}
    return _cam((110, -265, 72), (0, -40, 0), 30)


def shot_M(col, f0, f1, spec):
    _sun(); c, t = _old(col); W.far_bank(col); _cofferdam_set(col)
    P.dig_keys(t); P.anim_dig(t, f0 + 6, f1 - 6)
    return _cam((-72, -62, 62), (0, 22, 14), 28)


def _dug_old(col):
    c, t = _old(col); W.far_bank(col); _cofferdam_set(col)
    P.dig_keys(t); P.set_dig(t, 4)
    return c, t


def _saw_set(col, f0, f1, anim=True):
    c, t = _dug_old(col)
    for ob in c.objects:
        if ob.name.startswith("fam3_3.1"):
            ob.hide_render = True
    bpy.context.view_layer.update()
    x = W.COL_X[3] + 3.1
    dg = bpy.context.evaluated_depsgraph_get()
    # the crew stands on the statue's plinth and saws the throne front 1 m above it
    top = bpy.context.scene.ray_cast(dg, Vector((x, -W.COLMETA["back_y"] + 3.0, POD + 6.0)), Vector((0, 0, -1)))
    fz = top[1].z if top[0] else POD + 0.95
    hit = bpy.context.scene.ray_cast(dg, Vector((x, -30, fz + 1.0)), Vector((0, 1, 0)))
    s = Vector((x, hit[1].y if hit[0] else -6.0, fz + 1.0))
    root = bpy.data.objects.new("crew_root", None); col.objects.link(root); root.location = s
    root.rotation_euler.z = math.radians(90)
    P.saw_crew(col, root, f0 if anim else None, f1, floor=-1.0)
    return s


def shot_N(col, f0, f1, spec):
    _sun(); s = _saw_set(col, f0, f1)
    spec["proj"] = {"saw": f"{s.x},{s.y - 0.1},{s.z}"}
    return _cam(s + Vector((-1.2, -7.6, 0.75)), s + Vector((0.0, 0, 0.05)), 26)


def shot_O(col, f0, f1, spec):
    _sun(); s = _saw_set(col, f0, f1, anim=False)
    spec["proj"] = {"seam": f"{s.x + 0.6},{s.y},{s.z}"}
    return _cam(s + Vector((-1.2, -1.3, 0.95)), s + Vector((-0.5, 0.05, 0.0)), 32)


def _grid(on_frames):
    m = W.mats()["stone"]
    v = W.grid_overlay(m)
    for f, val in on_frames:
        v.outputs[0].default_value = val; v.outputs[0].keyframe_insert("default_value", frame=f)
    return v


def shot_P(col, f0, f1, spec):
    _sun(); _dug_old(col)
    _grid([(f0, 0.0), (f1, 1.0)])
    return _cam((0, -54, 11), (0, 0, 13), 28)


def shot_Q(col, f0, f1, spec):
    _sun(); _dug_old(col)
    _grid([(f0, 1.0)])
    fp = face_point(W.COL_X[3])
    return _cam(fp + Vector((-8.0, -14.0, 1.0)), fp + Vector((0, 0, 0.3)), 55)


def _crane_lift(col, site, f0, f1, up=True):
    c3 = [ob for ob in bpy.data.objects if ob.name.startswith("colossus3") and ob.parent and (ob.parent.location - site).length < 1][0]
    bpy.context.view_layer.update()
    blk = P.face_block(col, c3)
    fp = face_point(W.COL_X[3], site)
    tip = fp + Vector((0, 0, 11.5))
    P.crane(col, site + Vector((24, -36, 0)), tip, 4.0)
    st = P.flat("steel", (0.32, 0.32, 0.33), 0.35, 1.0)
    cab = P.flat("cable", (0.05, 0.05, 0.05), 0.4, 1.0)
    yel = P.flat("crane_paint", (0.55, 0.36, 0.05), 0.55)
    rig = bpy.data.objects.new("lift", None); col.objects.link(rig); rig.location = fp + Vector((0, 0, 2.3))
    bpy.context.view_layer.update()
    for dx in (-1.2, 1.2):
        P.box(f"bar{dx}", dx - 0.08, dx + 0.08, -2.0, 2.4, -0.08, 0.08, col, st).parent = rig
    hk_z = 4.2                                  # hook block above the bars
    me = bpy.data.meshes.new("sling")
    me.from_pydata([(-1.2, -1.8, 0), (1.2, -1.8, 0), (-1.2, 2.2, 0), (1.2, 2.2, 0), (0, 0, hk_z)], [(0, 4), (1, 4), (2, 4), (3, 4)], [])
    sl = bpy.data.objects.new("sling", me); col.objects.link(sl); sl.parent = rig; sl.data.materials.append(cab)
    sk = sl.modifiers.new("skin", "SKIN")
    for sv in sl.data.skin_vertices[0].data: sv.radius = (0.03, 0.03)
    P.box("hookblock", -0.35, 0.35, -0.3, 0.3, hk_z, hk_z + 1.0, col, yel).parent = rig
    inv = rig.matrix_world.inverted()
    blk.parent = rig; blk.matrix_parent_inverse = inv
    num = P.numbered(col, "214", fp + Vector((1.95 * 1.16 + 0.02, 0.6, -0.4)), (math.radians(90), 0, math.radians(90)), size=0.8)
    bpy.context.view_layer.update()
    num.parent = blk; num.matrix_parent_inverse = blk.matrix_world.inverted()
    # hoist rope from the boom tip down to the hook block (scaled to follow the lift)
    rme = bpy.data.meshes.new("hoist"); rme.from_pydata([(0, 0, 0), (0, 0, -1)], [(0, 1)], [])
    rope = bpy.data.objects.new("hoist", rme); col.objects.link(rope); rope.location = tip; rope.data.materials.append(cab)
    sk = rope.modifiers.new("skin", "SKIN")
    for sv in rope.data.skin_vertices[0].data: sv.radius = (0.035, 0.035)
    lo = rig.location.copy(); hi = lo + Vector((0, 0, 4.0))
    a, b = (lo, hi) if up else (hi, lo)
    for f, p in ((f0, a), (f1, b)):
        rig.location = p; rig.keyframe_insert("location", frame=f)
        rope.scale.z = (tip.z - (p.z + hk_z + 1.0)); rope.keyframe_insert("scale", index=2, frame=f)
    return fp


def shot_R(col, f0, f1, spec):
    _sun(); _dug_old(col)
    fp = _crane_lift(col, Vector((0, 0, 0)), f0 + 4, f1 - 2, up=True)
    spec["proj"] = {"block": f"{fp.x},{fp.y},{fp.z + 2.0}"}
    return _cam(fp + Vector((19.0, -30.0, -4.0)), fp + Vector((-1.5, 0, 0.6)), 28)


# ------------------------------------------------------------------ KLIMAKS
def _plateau_new(col, mode, interior=False):
    c = _new(col, mode, interior)
    t = W.terrain("terrain_new", col, new_site=True)
    return c, t


def shot_S(col, f0, f1, spec):
    _sun()
    c, t = _old(col); P.dig_keys(t); P.set_dig(t, 4)
    _new(col, "partial")
    P.cofferdam(col); P.ring_water(col)
    W.far_bank(col)
    cp = Vector((-170, -250, 150))
    a0, a1 = Vector((0, -6, POD + 24.0)), NEW + Vector((0, -12, POD + 24.0))
    P.arrow("move", a0, a1, 5.0, col, up=tuple((cp - (a0 + a1) / 2).normalized()))
    spec["proj"] = {"old": f"0,0,{POD + 6}", "new": f"0,{NEW.y},{NEW.z + POD + 6}", "mid": f"0,{NEW.y / 2},{NEW.z / 2 + POD + 30}"}
    return _cam(cp, (0, 100, 34), 30)


def shot_T(col, f0, f1, spec):
    _sun()
    c = _new(col, "full")
    W.terrain("terrain_new", col, new_site=True)
    W.water("lake", col, LAKE); W.far_bank(col)
    fp = _crane_lift(col, NEW, f0 + 2, f1 - 2, up=False)
    return _cam(fp + Vector((19.0, -30.0, -4.0)), fp + Vector((-1.5, 0, 0.6)), 28)


def shot_U(col, f0, f1, spec):
    _sun()
    _new(col, "partial"); W.terrain("terrain_plateau", col)
    W.water("lake", col, LAKE - 20); W.far_bank(col)
    P.crowd(col, [(NEW.x + x, NEW.y + y, NEW.z, r) for x, y, r in ((-6, -14, 0.2), (4, -16, 2.0), (9, -12, -0.5), (-12, -18, 1.1))])
    return _cam(NEW + Vector((26, -74, 22)), NEW + Vector((0, 0, 10)), 30)


def shot_V(col, f0, f1, spec):
    _sun(elev=32, rot=-135)
    c, root = W.temple("new", NEW, col, interior=False)
    P.cut_half([ob for ob in c.objects if ob.name.startswith(("facade", "forecourt", "podium", "band", "ledge", "lintel", "torus", "step"))], col)
    for ob in c.objects:
        if ob.type == "MESH" and (ob.matrix_world.translation.x < -0.3) and not ob.name.startswith(("facade", "forecourt", "podium", "band", "ledge", "lintel", "torus", "step")):
            ob.hide_render = True
    sec = bpy.data.collections.new("dome_sec"); col.children.link(sec)
    objs = P.dome_section(sec)
    root2 = bpy.data.objects.new("sec_root", None); sec.objects.link(root2); root2.location = NEW
    for ob in sec.objects:
        if ob is not root2 and ob.parent is None:
            ob.parent = root2
    P.cut_half([ob for ob in objs if ob.name in ("dome", "core_new")], col)
    W.water("lake", col, LAKE, ymax=NEW.y - 100); W.far_bank(col)
    t = W.terrain("terrain_new", col, new_site=True)
    P.trim_terrain(t, lambda x, y: x > 0.5 and not (x < 94 and NEW.y - 39 < y < NEW.y + 129))
    spec["proj"] = {"dome": f"0,{NEW.y + 36},{NEW.z + 29}", "hill": f"0,{NEW.y + 60},{NEW.z + 33}"}
    return _cam(NEW + Vector((-130, 40, 40)), NEW + Vector((0, 38, 16)), 30)


def shot_W(col, f0, f1, spec):
    _sun()
    _plateau_new(col, "full"); W.water("lake", col, LAKE); W.far_bank(col)
    return _cam(NEW + Vector((-120, -150, 95)), NEW + Vector((0, 40, 18)), 30)


def shot_X(col, f0, f1, spec):
    _sun()
    _plateau_new(col, "full"); W.water("lake", col, LAKE); W.far_bank(col)
    import random
    rnd = random.Random(4)
    P.crowd(col, [(NEW.x + rnd.uniform(-14, 14), NEW.y + rnd.uniform(-24, -13), NEW.z, rnd.uniform(-0.5, 0.5) + math.pi) for _ in range(30)])
    return _cam(NEW + Vector((0, -58, 3.5)), NEW + Vector((0, 0, 13.5)), 26)


def shot_Y(col, f0, f1, spec):
    _sun()
    t = W.terrain("terrain_new", col, new_site=True)
    P.dig_keys(t); P.set_dig(t, 4)
    _empty_old_site(col)
    _new(col, "full")
    P.cofferdam(col)
    W.far_bank(col)
    w = W.water("lake", col, 5.0)
    w.keyframe_insert("location", index=2, frame=f0 + 4)
    w.location.z = LAKE - 2.0; w.keyframe_insert("location", index=2, frame=f1 - 2)
    return _cam((150, -330, 75), (0, 70, 30), 30)


def _empty_old_site(col):
    """the old site after the temple was removed: a cut bench in the rock where the facade stood."""
    M = W.mats()
    W.box("old_bench", -FW - 3, FW + 3, -26, 60, -2.0, POD, col, W.terrain_mat())


# ------------------------------------------------------------------ TWIST (interior)
def _inside(col, elev, rot):
    _sun(elev=elev, rot=rot, energy=5.0)
    _old(col, interior=True); W.water("water", col); W.far_bank(col)


def shot_Z(col, f0, f1, spec):
    _inside(col, 14.0, -62.0)
    return _cam((0, 30, POD + 1.7), (0, 0, POD + 3.4), 24)


def shot_AA(col, f0, f1, spec):
    _inside(col, 2.6, -76.0)
    sun = bpy.data.objects["Sun"]
    for f, rot in ((f0 + 4, -76.0), (f1 - 10, -90.92)):
        sun.rotation_euler.z = math.radians(rot) + math.pi / 2; sun.keyframe_insert("rotation_euler", index=2, frame=f)
    spec["proj"] = {"sanct": f"0,47,{POD + 1.6}"}
    return _cam((0, 9, POD + 2.0), (0, 48, POD + 1.8), 28)


def shot_AB(col, f0, f1, spec):
    _inside(col, 2.6, -90.92)
    spec["proj"] = {"ptah": f"-1.55,47,{POD + 2.0}", "lit": f"0.5,47,{POD + 2.6}"}
    return _cam((0, 38.5, POD + 1.8), (0, 48, POD + 1.6), 30)


# ------------------------------------------------------------------ PENUTUP
def shot_AC(col, f0, f1, spec):
    _sun()
    _plateau_new(col, "full"); W.water("lake", col, LAKE); W.far_bank(col)
    return _cam(NEW + Vector((-22, -150, LAKE - NEW.z + 2.6)), NEW + Vector((0, 0, 12)), 45)


def shot_AD(col, f0, f1, spec):
    _sun()
    _plateau_new(col, "full"); W.water("lake", col, LAKE); W.far_bank(col)
    return _cam(NEW + Vector((30, -50, 8)), NEW + Vector((5, -5, 12)), 30)


def shot_AE(col, f0, f1, spec):
    _sun()
    _plateau_new(col, "full"); W.water("lake", col, LAKE); W.far_bank(col)
    cam = C.camera(lens=28)
    tgt = NEW + Vector((0, 0, 13.5))
    C.key_cam(cam, [(f0, tuple(NEW + Vector((0, -42, 6.5))), tuple(tgt)), (f1, tuple(NEW + Vector((0, -78, 10.0))), tuple(tgt))])
    for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, "fcurves") else []):
        for k in fc.keyframe_points:
            k.interpolation = "SINE"; k.easing = "EASE_OUT"
    return cam
