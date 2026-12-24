"""#18 Panama: shared helpers (materials, keyframes, node builder)."""
import math, random
import bpy, bmesh
from mathutils import Vector
import jkt_lib as J
from env_ph import PH
import os
import tl18 as T

fr = T.fr
_M = {}


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def rgba(c):
    return (*lin(c), 1.0)


def flat(name, rgb, rough=0.75, metal=0.0, emit=None, emit_str=0.0):
    if name not in _M:
        _M[name] = J.flat(name, rgb, rough, metal, emit, emit_str)
    return _M[name]


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def to_col(objs, col):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)


# ------------------------------------------------------------------ keyframe helpers
def key_series(idb, path, keys, index=-1, interp="LINEAR"):
    for t, v in keys:
        if index >= 0:
            getattr(idb, path)[index] = v
        else:
            setattr(idb, path, v)
        idb.keyframe_insert(path, index=index, frame=fr(t))
    ad = getattr(idb, "animation_data", None) or idb.id_data.animation_data
    if ad and ad.action:
        for fc in J.fcurves(ad.action):
            if fc.data_path.endswith(path) and (index < 0 or fc.array_index == index):
                for k in fc.keyframe_points:
                    k.interpolation = interp


def vis_keys(obj, ranges):
    """obj rendered only inside [(t0, t1), ...] (seconds)."""
    obj.hide_render = True; obj.keyframe_insert("hide_render", frame=0)
    for a, b in ranges:
        obj.hide_render = False; obj.keyframe_insert("hide_render", frame=max(0, fr(a)))
        obj.hide_render = True; obj.keyframe_insert("hide_render", frame=fr(b))
    for fc in J.fcurves(obj.animation_data.action):
        if fc.data_path == "hide_render":
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def socket_keys(sock, keys, interp="LINEAR"):
    for t, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=fr(t))
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        for fc in J.fcurves(nt.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = interp


def _attach(o, parent):
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()


# ------------------------------------------------------------------ tiny node builder
class NB:
    def __init__(s, m):
        s.m = m; s.N, s.L = m.node_tree.nodes, m.node_tree.links

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(s, op, a, b=None, clamp=False):
        n = s.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        s.set(n.inputs[0], a)
        if b is not None:
            s.set(n.inputs[1], b)
        return n.outputs[0]

    def mr(s, v, a, b, c=0.0, d=1.0, clamp=True):
        n = s.N.new("ShaderNodeMapRange"); n.clamp = clamp
        s.set(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    def mix(s, f, a, b, blend="MIX"):
        n = s.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
        s.set(n.inputs["Factor"], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b)
        return n.outputs[2]

    def mixf(s, f, a, b):
        n = s.N.new("ShaderNodeMix"); n.data_type = "FLOAT"
        s.set(n.inputs["Factor"], f); s.set(n.inputs[2], a); s.set(n.inputs[3], b)
        return n.outputs[0]

    def pos(s):
        g = s.N.new("ShaderNodeNewGeometry")
        sp = s.N.new("ShaderNodeSeparateXYZ"); s.L.new(g.outputs["Position"], sp.inputs[0])
        return g.outputs["Position"], sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]

    def vec(s, x, y, z):
        n = s.N.new("ShaderNodeCombineXYZ"); s.set(n.inputs[0], x); s.set(n.inputs[1], y); s.set(n.inputs[2], z)
        return n.outputs[0]

    def scale(s, v, k):
        n = s.N.new("ShaderNodeVectorMath"); n.operation = "SCALE"; s.set(n.inputs[0], v); n.inputs["Scale"].default_value = k
        return n.outputs[0]

    def noise(s, v, scale, detail=4.0, rough=0.5, w=None):
        n = s.N.new("ShaderNodeTexNoise")
        if w is not None:
            n.noise_dimensions = "4D"; s.set(n.inputs["W"], w)
        s.set(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]

    def vor(s, v, scale, w=None, feat="F1"):
        n = s.N.new("ShaderNodeTexVoronoi"); n.feature = feat
        if w is not None:
            n.voronoi_dimensions = "4D"; s.set(n.inputs["W"], w)
        s.set(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale
        return n.outputs["Distance"]

    def value(s, name, keys, interp="LINEAR"):
        n = s.N.new("ShaderNodeValue"); n.name = name
        socket_keys(n.outputs[0], keys, interp)
        return n.outputs[0]

    def img(s, tex_id, mapn, vec, noncolor=False):
        p = None
        for ext in ("jpg", "png"):
            q = os.path.join(PH, "tex", tex_id, f"{mapn}.{ext}")
            if os.path.exists(q):
                p = q
        if not p:
            return None
        t = s.N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p, check_existing=True)
        if noncolor:
            t.image.colorspace_settings.name = "Non-Color"
        s.set(t.inputs["Vector"], vec)
        return t.outputs["Color"]

    def bsdf(s):
        return s.N["Principled BSDF"]

    def out(s):
        return [n for n in s.N if n.type == "OUTPUT_MATERIAL"][0]


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    try:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.3
    except Exception:
        pass
    return m, NB(m)
