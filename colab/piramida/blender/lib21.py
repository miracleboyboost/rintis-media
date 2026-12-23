"""#21 shared helpers: GN face filter on a stored height attribute, keyed modifier inputs, visibility keys, materials."""
import math
import bpy, bmesh
import numpy as np
import jkt_lib as J
import env_ph as EP
import tl21 as T

_GN = {}


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


# ------------------------------------------------------------------------------------------------ GN "zk" filter
def zk_group():
    """delete faces whose float face attribute 'zk' is > Hi or < Lo (whole courses / strips appear at once)."""
    if "zk" in _GN:
        return _GN["zk"]
    ng = bpy.data.node_groups.new("zkfilter", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Hi", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 1e5
    I.new_socket("Lo", in_out="INPUT", socket_type="NodeSocketFloat").default_value = -1e5
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "zk"
    ev = N.new("GeometryNodeFieldOnDomain"); ev.domain = "FACE"; ev.data_type = "FLOAT"
    L.new(na.outputs["Attribute"], ev.inputs[0])
    a = N.new("FunctionNodeCompare"); a.data_type = "FLOAT"; a.operation = "GREATER_THAN"
    L.new(ev.outputs[0], a.inputs[0]); L.new(gi.outputs["Hi"], a.inputs[1])
    b = N.new("FunctionNodeCompare"); b.data_type = "FLOAT"; b.operation = "LESS_THAN"
    L.new(ev.outputs[0], b.inputs[0]); L.new(gi.outputs["Lo"], b.inputs[1])
    o = N.new("FunctionNodeBooleanMath"); o.operation = "OR"; L.new(a.outputs[0], o.inputs[0]); L.new(b.outputs[0], o.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "FACE"
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(o.outputs[0], dl.inputs["Selection"])
    L.new(dl.outputs[0], go.inputs[0])
    _GN["zk"] = ng
    return ng


def _sock(ng, name):
    for it in ng.interface.items_tree:
        if getattr(it, "in_out", None) == "INPUT" and it.name == name:
            return it.identifier
    raise KeyError(name)


def gn_set(m, sid, val):
    """Blender 5.2: modifier inputs live in m.properties.inputs.<Socket_n>.value (older: m[sid])"""
    try:
        getattr(m.properties.inputs, sid).value = val
    except AttributeError:
        m[sid] = val


def gn_key(o, m, sid, frame):
    try:
        getattr(m.properties.inputs, sid)
        o.keyframe_insert(f'modifiers["{m.name}"].properties.inputs.{sid}.value', frame=int(frame))
    except AttributeError:
        o.keyframe_insert(f'modifiers["{m.name}"]["{sid}"]', frame=int(frame))


def add_zk(o):
    m = o.modifiers.new("zk", "NODES"); m.node_group = zk_group()
    return m


def key_zk(o, which, tv, interp="LINEAR"):
    """tv: [(t_seconds, value)]"""
    m = o.modifiers["zk"]; sid = _sock(m.node_group, which)
    for t, v in tv:
        gn_set(m, sid, float(v)); gn_key(o, m, sid, T.fr(t))
    ad = o.animation_data
    if ad and ad.action:
        for fc in J.fcurves(ad.action):
            if 'modifiers["zk"]' in fc.data_path and f".{sid}." in fc.data_path or f'["{sid}"]' in fc.data_path:
                for k in fc.keyframe_points:
                    k.interpolation = interp


def set_zk_attr(me, values):
    """values: per-face float list"""
    at = me.attributes.get("zk") or me.attributes.new("zk", "FLOAT", "FACE")
    at.data.foreach_set("value", np.asarray(values, np.float32))


def vis_tree(o, spans):
    vis_keys(o, spans)
    for c in o.children:
        vis_tree(c, spans)


def vis_keys(o, spans):
    """hide_render False only inside the given (t0, t1) spans (seconds)."""
    o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
    for t0, t1 in spans:
        o.hide_render = False; o.keyframe_insert("hide_render", frame=T.fr(t0))
        o.hide_render = True; o.keyframe_insert("hide_render", frame=T.fr(t1))
    for fc in J.fcurves(o.animation_data.action):
        if fc.data_path == "hide_render":
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def linear_keys(o, path=None):
    ad = o.animation_data
    if ad and ad.action:
        for fc in J.fcurves(ad.action):
            if path is None or fc.data_path == path:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"


def mesh_from_bm(name, bm, mat=None, smooth=False, recalc=False):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new(name, me))
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                o.data.materials.append(m)
        else:
            o.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


# ------------------------------------------------------------------------------------------------ materials
# linear mean colour of each Poly Haven Diffuse map (measured once), so a tint hits a target sRGB albedo
TEX_MEAN = {"aerial_sand": (0.357, 0.266, 0.226), "beige_wall_001": (0.347, 0.267, 0.191),
            "brown_mud_dry": (0.184, 0.11, 0.048), "brown_planks_03": (0.158, 0.135, 0.107),
            "clay_plaster": (0.171, 0.101, 0.041), "coast_sand_01": (0.228, 0.173, 0.106),
            "dry_ground_01": (0.239, 0.199, 0.146), "old_sandstone_02": (0.255, 0.141, 0.046)}


def tint_for(tex, rgb):
    m = TEX_MEAN[tex]; t = lin(rgb)
    return tuple(min(6.0, a / b) for a, b in zip(t, m))


def tinted(name, tex, rgb, scale=4.0, macro=0.2, rough_add=0.0, box=False, bump=True):
    return EP.pbr(name, tex, scale=scale, tint=tint_for(tex, rgb), rough_add=rough_add, macro=macro, box=box, bump=bump)


def _uvz(N, L, top_thr=0.7):
    """vector for block patterns: side faces -> (along-face, z), top faces -> (x, y). Object space metres."""
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    gn = N.new("ShaderNodeNewGeometry")
    ns = N.new("ShaderNodeSeparateXYZ"); L.new(gn.outputs["Normal"], ns.inputs[0])
    def ab(s):
        m = N.new("ShaderNodeMath"); m.operation = "ABSOLUTE"; L.new(s, m.inputs[0]); return m.outputs[0]
    def mul(a, b):
        m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; L.new(a, m.inputs[0]); L.new(b, m.inputs[1]); return m.outputs[0]
    def add(a, b):
        m = N.new("ShaderNodeMath"); m.operation = "ADD"; L.new(a, m.inputs[0]); L.new(b, m.inputs[1]); return m.outputs[0]
    u_side = add(mul(sep.outputs["X"], ab(ns.outputs["Y"])), mul(sep.outputs["Y"], ab(ns.outputs["X"])))
    top = N.new("ShaderNodeMath"); top.operation = "GREATER_THAN"; top.inputs[1].default_value = top_thr
    L.new(ab(ns.outputs["Z"]), top.inputs[0])
    cs = N.new("ShaderNodeCombineXYZ"); L.new(u_side, cs.inputs[0]); L.new(sep.outputs["Z"], cs.inputs[1])
    ct = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], ct.inputs[0]); L.new(sep.outputs["Y"], ct.inputs[1])
    mx = N.new("ShaderNodeMix"); mx.data_type = "VECTOR"
    L.new(top.outputs[0], mx.inputs["Factor"]); L.new(cs.outputs[0], mx.inputs[4]); L.new(ct.outputs[0], mx.inputs[5])
    return mx.outputs[1]


def block_stone(name, base=(168, 142, 106), tex="old_sandstone_02", tscale=2.5, brick_w=1.45, row_h=T.COURSE,
                var=0.16, mortar=0.025, mortar_dark=0.62, rough_add=0.15, top_thr=0.7, macro=0.18):
    """limestone laid in blocks: Poly Haven stone detail x per-block brightness (Brick texture) x mortar joints."""
    m = EP.pbr(name, tex, scale=tscale, tint=tint_for(tex, base), rough_add=rough_add, macro=macro, bump=True, box=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    v = _uvz(N, L, top_thr)
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = brick_w; br.inputs["Row Height"].default_value = row_h
    br.inputs["Mortar Size"].default_value = mortar; br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1); br.inputs["Color2"].default_value = (1 - var, 1 - var * 0.95, 1 - var * 0.85, 1)
    br.inputs["Mortar"].default_value = (mortar_dark, mortar_dark * 0.96, mortar_dark * 0.9, 1)
    br.offset = 0.5; br.squash = 1.0
    L.new(v, br.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(src, mx.inputs[6]); L.new(br.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def weathered_core(name="core_weathered", base=(182, 150, 106)):
    """golden weathered limestone of today's pyramid: stone detail (box-projected) x per-block tone (face attr blk)
    x large eroded patches."""
    m = EP.pbr(name, "old_sandstone_02", scale=2.2, tint=tint_for("old_sandstone_02", base), rough_add=0.3, macro=0.25,
               bump=True, box=True)
    N, Lk = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "blk"
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.70, 0.66, 0.60, 1); rp.color_ramp.elements[1].color = (1.12, 1.06, 0.98, 1)
    e = rp.color_ramp.elements.new(0.55); e.color = (0.95, 0.92, 0.86, 1)
    Lk.new(at.outputs["Fac"], rp.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    Lk.new(src, mx.inputs[6]); Lk.new(rp.outputs["Color"], mx.inputs[7])
    # eroded darker patches (medium scale)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 6
    Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp2 = N.new("ShaderNodeValToRGB")
    rp2.color_ramp.elements[0].position = 0.45; rp2.color_ramp.elements[0].color = (0.80, 0.76, 0.70, 1)
    rp2.color_ramp.elements[1].position = 0.62; rp2.color_ramp.elements[1].color = (1, 1, 1, 1)
    Lk.new(nz.outputs["Fac"], rp2.inputs["Fac"])
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs["Factor"].default_value = 1
    Lk.new(mx.outputs[2], mx2.inputs[6]); Lk.new(rp2.outputs["Color"], mx2.inputs[7])
    Lk.new(mx2.outputs[2], b.inputs["Base Color"])
    return m


def smooth_stone(name, base, tex="beige_wall_001", tscale=6.0, macro=0.10, rough_add=0.1):
    return EP.pbr(name, tex, scale=tscale, tint=tint_for(tex, base), rough_add=rough_add, macro=macro, bump=True, box=True)


def granite():
    m = bpy.data.materials.new("granite"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[0].color = (*lin((70, 58, 56)), 1)
    rp.color_ramp.elements[1].position = 0.62; rp.color_ramp.elements[1].color = (*lin((168, 128, 118)), 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return m


def water(rgb=(46, 66, 60)):
    m = bpy.data.materials.new("nile"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = 0.62     # lesson #14: glossy water mirrors the sky white
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def wood(name="wood", rgb=(132, 100, 68)):
    return tinted(name, "brown_planks_03", rgb, scale=1.2, macro=0.1, box=True)


def mud(name="mudbrick", rgb=(146, 112, 80), scale=3.0):
    return tinted(name, "brown_mud_dry", rgb, scale=scale, macro=0.2, box=True)


def rope_mat():
    m = bpy.data.materials.new("rope"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin((120, 96, 62)), 1); b.inputs["Roughness"].default_value = 0.9
    return m


def clay(name="clay", rgb=(150, 92, 60)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8.0; nz.inputs["Detail"].default_value = 5
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*lin(tuple(c * 0.82 for c in rgb)), 1); rp.color_ramp.elements[1].color = (*lin(rgb), 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


# ------------------------------------------------------------------------------------------------ geometry helpers
def bm_box(bm, c, s, rz=0.0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r["verts"]
    bmesh.ops.scale(bm, vec=s, verts=vs)
    if rz:
        bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(rz, 3, "Z"))
    bmesh.ops.translate(bm, vec=c, verts=vs)
    return vs


def bm_cyl(bm, c, r, h, seg=10, r2=None):
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=c, verts=res["verts"])
    return res["verts"]


def segment(name, mat, r=0.03, seg=6):
    """unit cylinder along +Z (length 1) with its origin at the base: place with set_segment()."""
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, 0.5), verts=res["verts"])
    o = mesh_from_bm(name, bm, mat, smooth=True)
    o.rotation_mode = "QUATERNION"
    return o


def set_segment(o, a, b, frame=None):
    from mathutils import Vector
    a, b = Vector(a), Vector(b)
    d = b - a
    o.location = a
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    o.scale = (1.0, 1.0, max(d.length, 1e-4))
    if frame is not None:
        o.keyframe_insert("location", frame=frame); o.keyframe_insert("rotation_quaternion", frame=frame)
        o.keyframe_insert("scale", frame=frame)
