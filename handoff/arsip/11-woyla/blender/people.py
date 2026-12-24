"""Character presets (period dress from refs) + simple posing helpers (IK reach, head turn, static crowd copies)."""
import bpy, math, random
from mathutils import Vector
import mh_human as H

TONE = (0.30, 0.175, 0.105)


def soekarno(name="soekarno", **kw):
    """1955-61: peci hitam, light khaki/cream suit, tie (Soekarno's usual civilian dress)."""
    return H.build_person(name, age=55, weight=0.55, tone=TONE, height=1.72, peci=True, outfit="suit",
                          suit_color=(0.34, 0.31, 0.24), shirt_color=(0.58, 0.57, 0.54), tie=True, **kw)


def soeharto(name="soeharto", **kw):
    """1978 (refs/soeharto78.jpg): black peci, dark suit, light shirt, striped tie."""
    return H.build_person(name, age=57, weight=0.6, tone=(0.30, 0.18, 0.11), height=1.70, peci=True, outfit="suit",
                          suit_color=(0.03, 0.03, 0.035), shirt_color=(0.58, 0.58, 0.56), tie=True, **kw)


def silaban(name="silaban", age=43, **kw):
    """refs/silaban.jpg: glasses, checked shirt; black hair in 1955, grey later."""
    return H.build_person(name, age=age, weight=0.5, tone=(0.28, 0.165, 0.10), height=1.68,
                          hair="black" if age < 55 else "salt", glasses=True, outfit="checked",
                          shirt_color=(0.25, 0.23, 0.19), trouser_color=(0.05, 0.05, 0.055), tie=False, **kw)


def official(name, seed, suit=None, peci=True, **kw):
    rnd = random.Random(seed)
    suit = suit or rnd.choice([(0.04, 0.04, 0.045), (0.30, 0.28, 0.22), (0.10, 0.10, 0.11), (0.25, 0.24, 0.20)])
    return H.build_person(name, age=rnd.randint(35, 62), weight=rnd.uniform(0.4, 0.7),
                          tone=(0.30 + rnd.uniform(-0.03, 0.02), 0.175, 0.105), height=rnd.uniform(1.62, 1.74),
                          peci=peci, outfit="suit", suit_color=suit, shirt_color=(0.56, 0.55, 0.52), tie=rnd.random() < 0.7, **kw)


def worker(name, seed, **kw):
    """1960s labourer: light shirt, dark trousers, no peci (some with caps would need a hat model)."""
    rnd = random.Random(seed)
    sh = rnd.choice([(0.45, 0.43, 0.38), (0.30, 0.32, 0.36), (0.40, 0.33, 0.24), (0.22, 0.24, 0.20)])
    return H.build_person(name, age=rnd.randint(20, 45), weight=rnd.uniform(0.3, 0.5), muscle=0.7,
                          tone=(0.27 + rnd.uniform(-0.03, 0.02), 0.15, 0.085), height=rnd.uniform(1.60, 1.70),
                          outfit="checked", shirt_color=sh, trouser_color=(0.08, 0.08, 0.08), tie=False, hair="black",
                          peci=rnd.random() < 0.4, **kw)


def reach(arm, side, target, pole=None, chain=4):
    """IK: put the hand of side 'L'/'R' on target (world xyz)."""
    t = bpy.data.objects.new(f"{arm.name}_ik{side}", None); t.location = target
    bpy.context.scene.collection.objects.link(t)
    pb = arm.pose.bones[f"lowerarm02.{side}"]
    c = pb.constraints.new("IK"); c.target = t; c.chain_count = chain
    if pole is not None:
        p = bpy.data.objects.new(f"{arm.name}_pole{side}", None); p.location = pole
        bpy.context.scene.collection.objects.link(p)
        c.pole_target = p; c.pole_angle = math.radians(-90)
    return t


def look(arm, yaw=0.0, pitch=0.0):
    """turn the head/neck (degrees). MakeHuman head bones point up (+Y local), so yaw is local Y, pitch local X."""
    H.pose(arm, {"neck02": (pitch * 0.4, yaw * 0.4, 0), "head": (pitch * 0.6, yaw * 0.6, 0)})


def freeze(srcs, name, col=None, decimate=None):
    """evaluate posed people into static meshes inside an excluded collection (for instancing in crowds)."""
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    c2 = bpy.data.collections.new(name); sc.collection.children.link(c2)
    for p in srcs:
        me = bpy.data.meshes.new_from_object(p.evaluated_get(dg))
        me.transform(p.matrix_world)
        ob = bpy.data.objects.new(p.name + "_s", me); c2.objects.link(ob)
        if decimate:
            d = ob.modifiers.new("dec", "DECIMATE"); d.ratio = decimate
    bpy.context.view_layer.layer_collection.children[c2.name].exclude = True
    return c2


def crowd_lib(kinds, prefix="cl"):
    """kinds: list of callables (name, collection) -> (arm, parts). Returns list of frozen collections."""
    sc = bpy.context.scene
    tmp = bpy.data.collections.new(prefix + "_src"); sc.collection.children.link(tmp)
    lib = []
    for i, k in enumerate(kinds):
        arm, parts = k(f"{prefix}{i}", tmp)
        H.relax_arms(arm)
        lib.append(freeze(parts, f"{prefix}{i}_static"))
    bpy.context.view_layer.layer_collection.children[tmp.name].exclude = True
    return lib


def place(lib, loc, rot_z, rnd=None, col=None):
    e = bpy.data.objects.new("p", None); e.instance_type = "COLLECTION"
    e.instance_collection = lib if not isinstance(lib, list) else (rnd or random).choice(lib)
    e.location = loc; e.rotation_euler = (0, 0, rot_z)
    (col or bpy.context.scene.collection).objects.link(e)
    return e
