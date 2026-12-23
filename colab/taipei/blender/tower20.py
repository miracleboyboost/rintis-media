"""#20 Taipei 101: the tower (local metres, tower centre at the origin, x east, y north, z up, ground z = 0).

Real proportions (approx.): 101 floors, ~4.34 m per floor, roof ~448 m, spire tip 508 m. Base floors 1-25 taper
inward, then 8 flared "pagoda" segments of 8 floors (walls slope out ~7 deg), floors 91-101 step in, pinnacle.
Corners notched with a double step. Structure for the construction time-lapse: 380-ish piles (shown as a grid)
into the bedrock, mat foundation, 8 steel mega columns filled with concrete, 16 core columns, outrigger trusses
every 8 floors. Tuned mass damper between floors 87 and 92: 41 stacked steel plates (5.5 m ball), 8 cables,
8 hydraulic dampers below.

Every growing part carries the GN modifier "cap" (delete above Cap / below Low, clamp the straddling faces) so
growth is smooth at any speed. The whole tower hangs from the empty T101 (pivot at the base) for the sway."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
import jkt_lib as J
import env_ph as E
import tl20 as T

FH = 4.34


def zf(n):
    """bottom of floor n (floor 1 at z = 0)."""
    return (n - 1) * FH


Z26 = zf(26)
SEGS = [(zf(27 + 8 * k), zf(35 + 8 * k)) for k in range(8)]          # 8 pagoda segments, last top = zf(91)
A_BASE = (31.0, 25.5)            # half width at z=0 and at floor 26 (base tapers inward)
A_SEG = (21.0, 25.3)             # segment bottom / top half width (7 deg flare)
Z_ROOF = 448.0
Z_TIP = 508.0
PIT = (45.0, -21.0)              # pit half size, pit floor z
Z_MAT = (-21.0, -16.3)           # mat foundation (4.7 m)
Z_ROCK = -50.0                   # top of bedrock
Z_PILE = -80.0                   # pile toes (80 m below ground)
CUT_Y = -30.0                    # section plane of the ground cutaway (front row of piles sits on it)
CUT_BOX = (-140.0, 140.0, -400.0, CUT_Y, -110.0)
BALL_Z = 380.5
BALL_R = 2.75
ANCHOR_Z = zf(92)                # cables hang from the floor-92 structure
FLOOR87 = zf(87) + 0.35


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def smooth(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------------------------------------ plan + bands
def plan(a):
    """square of half width a with each corner notched twice (CCW, 20 points)."""
    s = 0.10 * a
    q = [(a, a - 2 * s), (a - s, a - 2 * s), (a - s, a - s), (a - 2 * s, a - s), (a - 2 * s, a)]
    out = []
    for k in range(4):
        c, sn = round(math.cos(k * math.pi / 2)), round(math.sin(k * math.pi / 2))
        out += [(x * c - y * sn, x * sn + y * c) for x, y in q]
    return out


def half_width(z):
    """outer half width of the tower at height z (for slabs, columns, labels)."""
    if z < Z26:
        return A_BASE[0] + (A_BASE[1] - A_BASE[0]) * z / Z26
    if z < SEGS[0][0]:
        return 24.0
    for z0, z1 in SEGS:
        if z0 <= z < z1:
            return A_SEG[0] + (A_SEG[1] - A_SEG[0]) * (z - z0) / (z1 - z0)
    if z < zf(93):
        return 18.0
    if z < zf(102):
        return 14.5
    return 11.0


def bands():
    """(z0, z1, a0, a1) per facade floor band, bottom to top."""
    out = []
    for n in range(1, 26):
        z0, z1 = zf(n), zf(n + 1)
        out.append((z0, z1, half_width(z0), half_width(z1 - 1e-6) if n < 25 else A_BASE[1]))
    out.append((Z26, SEGS[0][0], 24.0, 24.0))
    for z0, z1 in SEGS:
        for k in range(8):
            a = z0 + k * FH
            out.append((a, a + FH, half_width(a), half_width(a + FH - 1e-6) if k < 7 else A_SEG[1]))
    for n in range(91, 93):
        out.append((zf(n), zf(n + 1), 18.0, 18.0))
    for n in range(93, 102):
        out.append((zf(n), zf(n + 1), 14.5, 14.5))
    return out


# ------------------------------------------------------------------------------------------------ GN: cap / cut
_GN = {}


def cap_group():
    """delete faces fully above Cap (or fully below Low) along Axis, clamp the faces that straddle it."""
    if "cap" in _GN:
        return _GN["cap"]
    ng = bpy.data.node_groups.new("cap", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Cap", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 1e5
    I.new_socket("Low", in_out="INPUT", socket_type="NodeSocketFloat").default_value = -1e5
    s = I.new_socket("Axis", in_out="INPUT", socket_type="NodeSocketVector"); s.default_value = (0, 0, 1)
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(pos.outputs[0], dot.inputs[0]); L.new(gi.outputs["Axis"], dot.inputs[1])
    h = dot.outputs["Value"]
    above = N.new("FunctionNodeCompare"); above.data_type = "FLOAT"; above.operation = "GREATER_THAN"
    L.new(h, above.inputs[0]); L.new(gi.outputs["Cap"], above.inputs[1])
    below = N.new("FunctionNodeCompare"); below.data_type = "FLOAT"; below.operation = "LESS_THAN"
    L.new(h, below.inputs[0]); L.new(gi.outputs["Low"], below.inputs[1])
    # face is gone when all its corners are above (or all below): capture point flags on the face domain (average)
    # simpler: evaluate the flag (float) on the face domain via Evaluate on Domain (average of corner values)
    def on_face(flag):
        m = N.new("ShaderNodeMath"); m.operation = "ADD"; m.inputs[1].default_value = 0.0
        L.new(flag, m.inputs[0])
        ev = N.new("GeometryNodeFieldOnDomain"); ev.domain = "FACE"; ev.data_type = "FLOAT"
        L.new(m.outputs[0], ev.inputs[0])
        g = N.new("FunctionNodeCompare"); g.data_type = "FLOAT"; g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.999
        L.new(ev.outputs[0], g.inputs[0])
        return g.outputs[0]
    gone = N.new("FunctionNodeBooleanMath"); gone.operation = "OR"
    L.new(on_face(above.outputs[0]), gone.inputs[0]); L.new(on_face(below.outputs[0]), gone.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "FACE"
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(gone.outputs[0], dl.inputs["Selection"])
    # clamp: p' = p - axis * (max(h - Cap, 0) - max(Low - h, 0))
    over = N.new("ShaderNodeMath"); over.operation = "SUBTRACT"; L.new(h, over.inputs[0]); L.new(gi.outputs["Cap"], over.inputs[1])
    over_c = N.new("ShaderNodeMath"); over_c.operation = "MAXIMUM"; over_c.inputs[1].default_value = 0.0; L.new(over.outputs[0], over_c.inputs[0])
    und = N.new("ShaderNodeMath"); und.operation = "SUBTRACT"; L.new(gi.outputs["Low"], und.inputs[0]); L.new(h, und.inputs[1])
    und_c = N.new("ShaderNodeMath"); und_c.operation = "MAXIMUM"; und_c.inputs[1].default_value = 0.0; L.new(und.outputs[0], und_c.inputs[0])
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"; L.new(und_c.outputs[0], d.inputs[0]); L.new(over_c.outputs[0], d.inputs[1])
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; L.new(gi.outputs["Axis"], sc.inputs[0]); L.new(d.outputs[0], sc.inputs["Scale"])
    sp = N.new("GeometryNodeSetPosition"); L.new(dl.outputs[0], sp.inputs["Geometry"]); L.new(sc.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], go.inputs[0])
    _GN["cap"] = ng
    return ng


def _sock(ng, name):
    for it in ng.interface.items_tree:
        if getattr(it, "in_out", None) == "INPUT" and it.name == name:
            return it.identifier
    raise KeyError(name)


def gn_set(m, sid, val):
    """Blender 5.2: modifier inputs live in m.properties.inputs.<Socket_n>.value"""
    getattr(m.properties.inputs, sid).value = val


def gn_key(o, m, sid, frame):
    o.keyframe_insert(f'modifiers["{m.name}"].properties.inputs.{sid}.value', frame=int(frame))


def add_cap(o, axis=(0, 0, 1)):
    ng = cap_group()
    m = o.modifiers.new("cap", "NODES"); m.node_group = ng
    gn_set(m, _sock(ng, "Axis"), axis)
    return m


def key_cap(o, frames_vals, which="Cap", interp="LINEAR"):
    """frames_vals: [(frame, value)]"""
    m = o.modifiers["cap"]; sid = _sock(m.node_group, which)
    for f, v in frames_vals:
        gn_set(m, sid, float(v)); gn_key(o, m, sid, f)
    ad = o.animation_data
    if ad and ad.action:
        for fc in J.fcurves(ad.action):
            if f'modifiers["cap"]' in fc.data_path and f".{sid}." in fc.data_path:
                for k in fc.keyframe_points:
                    k.interpolation = interp


def cut_group():
    """city pieces: delete faces whose centre is inside the cutaway box while Cut > 0.5."""
    if "cut" in _GN:
        return _GN["cut"]
    ng = bpy.data.node_groups.new("cutzone", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Cut", in_out="INPUT", socket_type="NodeSocketFloat").default_value = 0.0
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sep.inputs[0])
    x0, x1, y0, y1, _ = CUT_BOX
    def rng(sock, lo, hi):
        a = N.new("FunctionNodeCompare"); a.data_type = "FLOAT"; a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo
        b = N.new("FunctionNodeCompare"); b.data_type = "FLOAT"; b.operation = "LESS_THAN"; b.inputs[1].default_value = hi
        L.new(sock, a.inputs[0]); L.new(sock, b.inputs[0])
        c = N.new("FunctionNodeBooleanMath"); c.operation = "AND"; L.new(a.outputs[0], c.inputs[0]); L.new(b.outputs[0], c.inputs[1])
        return c.outputs[0]
    inx = rng(sep.outputs["X"], x0, x1); iny = rng(sep.outputs["Y"], y0, y1)
    box_ = N.new("FunctionNodeBooleanMath"); box_.operation = "AND"; L.new(inx, box_.inputs[0]); L.new(iny, box_.inputs[1])
    pix = rng(sep.outputs["X"], -PIT[0], PIT[0]); piy = rng(sep.outputs["Y"], y1 - 0.01, PIT[0])
    pit_ = N.new("FunctionNodeBooleanMath"); pit_.operation = "AND"; L.new(pix, pit_.inputs[0]); L.new(piy, pit_.inputs[1])
    both = N.new("FunctionNodeBooleanMath"); both.operation = "OR"; L.new(box_.outputs[0], both.inputs[0]); L.new(pit_.outputs[0], both.inputs[1])
    on = N.new("FunctionNodeCompare"); on.data_type = "FLOAT"; on.operation = "GREATER_THAN"; on.inputs[1].default_value = 0.5
    L.new(gi.outputs["Cut"], on.inputs[0])
    sel = N.new("FunctionNodeBooleanMath"); sel.operation = "AND"; L.new(both.outputs[0], sel.inputs[0]); L.new(on.outputs[0], sel.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "FACE"
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(sel.outputs[0], dl.inputs["Selection"])
    L.new(dl.outputs[0], go.inputs[0])
    _GN["cut"] = ng
    return ng


def add_cut(o, mesh_points=False):
    ng = cut_group()
    m = o.modifiers.new("cutzone", "NODES"); m.node_group = ng
    if mesh_points:
        # point clouds (tree instances): GN delete on FACE would do nothing; switch domain to POINT
        for n in ng.nodes:
            pass
    sid = _sock(ng, "Cut")
    on, off = T.fr(T.T_CUT[0]), T.fr(T.T_CUT[1])
    for f, v in ((0, 0.0), (on, 1.0), (off, 0.0)):
        gn_set(m, sid, v); gn_key(o, m, sid, f)
    for fc in J.fcurves(o.animation_data.action):
        if "cutzone" in fc.data_path:
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    return m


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


# ------------------------------------------------------------------------------------------------ materials
def glass_mat():
    """Taipei 101 curtain wall: blue-green glass, aluminium mullions every 1.5 m, a spandrel band per floor
    (UV u = metres along the perimeter, v = height in metres)."""
    m = bpy.data.materials.new("t101_glass"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], sep.inputs[0])
    def stripe(sock, period, width):
        d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = period; L.new(sock, d.inputs[0])
        f = N.new("ShaderNodeMath"); f.operation = "FRACT"; L.new(d.outputs[0], f.inputs[0])
        c = N.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = width; L.new(f.outputs[0], c.inputs[0])
        return c.outputs[0]
    mull = stripe(sep.outputs["X"], 1.5, 0.07)
    span = N.new("ShaderNodeMath"); span.operation = "SUBTRACT"
    d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = FH; L.new(sep.outputs["Y"], d.inputs[0])
    f = N.new("ShaderNodeMath"); f.operation = "FRACT"; L.new(d.outputs[0], f.inputs[0])
    sb = N.new("ShaderNodeMath"); sb.operation = "LESS_THAN"; sb.inputs[1].default_value = 0.22; L.new(f.outputs[0], sb.inputs[0])
    metal = N.new("ShaderNodeMath"); metal.operation = "MAXIMUM"; L.new(mull, metal.inputs[0]); L.new(sb.outputs[0], metal.inputs[1])
    # per-pane tint variation (real curtain walls are never one flat colour)
    cx = N.new("ShaderNodeMath"); cx.operation = "FLOOR"
    dx = N.new("ShaderNodeMath"); dx.operation = "DIVIDE"; dx.inputs[1].default_value = 1.5; L.new(sep.outputs["X"], dx.inputs[0]); L.new(dx.outputs[0], cx.inputs[0])
    cy = N.new("ShaderNodeMath"); cy.operation = "FLOOR"; L.new(d.outputs[0], cy.inputs[0])
    cv = N.new("ShaderNodeCombineXYZ"); L.new(cx.outputs[0], cv.inputs[0]); L.new(cy.outputs[0], cv.inputs[1])
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L.new(cv.outputs[0], wn.inputs["Vector"])
    gr = N.new("ShaderNodeValToRGB")
    gr.color_ramp.elements[0].color = (*lin((30, 62, 62)), 1); gr.color_ramp.elements[1].color = (*lin((48, 86, 84)), 1)
    L.new(wn.outputs["Value"], gr.inputs["Fac"])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"; L.new(metal.outputs[0], col.inputs["Factor"])
    L.new(gr.outputs["Color"], col.inputs[6]); col.inputs[7].default_value = (*lin((92, 112, 108)), 1)
    L.new(col.outputs[2], b.inputs["Base Color"])
    ro = N.new("ShaderNodeMix"); ro.data_type = "FLOAT"; L.new(metal.outputs[0], ro.inputs["Factor"])
    ro.inputs[2].default_value = 0.16; ro.inputs[3].default_value = 0.45; L.new(ro.outputs[0], b.inputs["Roughness"])
    me = N.new("ShaderNodeMix"); me.data_type = "FLOAT"; L.new(metal.outputs[0], me.inputs["Factor"])
    me.inputs[2].default_value = 0.0; me.inputs[3].default_value = 0.6; L.new(me.outputs[0], b.inputs["Metallic"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.42
    except Exception:
        pass
    return m


def steel_mat(name, rgb, rough=0.55, metal=0.3):
    m = J.flat(name, rgb, rough, metal)
    # a little grime so big members do not read as plastic
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.5; nz.inputs["Detail"].default_value = 6
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.8; mr.inputs["To Max"].default_value = 1.1
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    mx.inputs[6].default_value = (*lin(rgb), 1)
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(mr.outputs["Result"], cc.inputs[i])
    L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def glow(m, keys, rgb=(255, 120, 40)):
    """emission strength keys [(t, strength)] on a material (outrigger flash, hot dampers)."""
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*lin(rgb), 1)
    for t, s in keys:
        b.inputs["Emission Strength"].default_value = s
        b.inputs["Emission Strength"].keyframe_insert("default_value", frame=T.fr(t))


# ------------------------------------------------------------------------------------------------ mesh helpers
def mesh_from_bm(name, bm, mat=None, parent=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new(name, me))
    if mat:
        if isinstance(mat, (list, tuple)):
            for x in mat:
                o.data.materials.append(x)
        else:
            o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def bm_box(bm, c, s, uv=None):
    x, y, z = c; sx, sy, sz = (v / 2 for v in s)
    vs = [bm.verts.new((x + dx * sx, y + dy * sy, z + dz * sz)) for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in F:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass


def bm_beam(bm, p, q, w):
    """square member of width w from p to q."""
    p, q = Vector(p), Vector(q)
    d = q - p; L_ = d.length
    if L_ < 1e-6:
        return
    z = d / L_
    x = z.cross(Vector((0, 0, 1)))
    if x.length < 1e-3:
        x = z.cross(Vector((1, 0, 0)))
    x.normalize(); y = z.cross(x)
    h = w / 2
    corners = [(-h, -h), (h, -h), (h, h), (-h, h)]
    a = [bm.verts.new(p + x * u + y * v) for u, v in corners]
    b = [bm.verts.new(q + x * u + y * v) for u, v in corners]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((a[i], a[j], b[j], b[i]))


def bm_prism(bm, pts, z0, z1, uv_layer=None, u0=0.0, scale_top=None):
    """side faces of a polygon prism (pts at z0; pts scaled to scale_top at z1). Returns the faces."""
    top = scale_top or pts
    n = len(pts)
    A = [bm.verts.new((x, y, z0)) for x, y in pts]
    B = [bm.verts.new((x, y, z1)) for x, y in top]
    faces = []
    u = u0
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((A[i], A[j], B[j], B[i]))
        faces.append(f)
        if uv_layer is not None:
            w = math.dist(pts[i], pts[j])
            for lp, (uu, vv) in zip(f.loops, ((u, z0), (u + w, z0), (u + w, z1), (u, z1))):
                lp[uv_layer].uv = (uu, vv)
            u += w
    return A, B, faces


def scaled(pts, k):
    return [(x * k, y * k) for x, y in pts]


# ------------------------------------------------------------------------------------------------ the tower
class Tower:
    pass


def build(cut_y=CUT_Y):
    tw = Tower()
    root = J.link(bpy.data.objects.new("T101", None))
    tw.root = root
    glass = glass_mat()
    trim = steel_mat("t101_trim", (70, 88, 86), 0.4, 0.5)
    conc = E.pbr("t101_conc", "concrete", scale=3.0, tint=(0.9, 0.9, 0.88), macro=0.2, box=True)
    steel_red = steel_mat("steel_primer", (128, 60, 42), 0.6, 0.2)
    steel_grey = steel_mat("steel_grey", (96, 98, 102), 0.5, 0.5)
    tw.mats = dict(glass=glass, trim=trim, conc=conc, red=steel_red, grey=steel_grey)

    # ---- curtain wall: one band per floor (south-face floors 85-93 split off for the cutaway)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    bmc = bmesh.new(); uvc = bmc.loops.layers.uv.new("UVMap")
    for z0, z1, a0, a1 in bands():
        p0, p1 = plan(a0), plan(a1)
        if zf(85) - 0.1 <= z0 < zf(94) - 0.1:
            # split: faces whose outward normal points south (camera side) go to the cut object
            A = [bm.verts.new((x, y, z0)) for x, y in p0]; B = [bm.verts.new((x, y, z1)) for x, y in p1]
            Ac = [bmc.verts.new((x, y, z0)) for x, y in p0]; Bc = [bmc.verts.new((x, y, z1)) for x, y in p1]
            u = 0.0
            for i in range(len(p0)):
                j = (i + 1) % len(p0)
                (xa, ya), (xb, yb) = p0[i], p0[j]
                south = ya < -0.3 * a0 and yb < -0.3 * a0 and abs(ya - yb) < 1e-6
                if south:
                    f = bmc.faces.new((Ac[i], Ac[j], Bc[j], Bc[i])); lay = uvc
                else:
                    f = bm.faces.new((A[i], A[j], B[j], B[i])); lay = uvl
                w = math.dist(p0[i], p0[j])
                for lp, uvv in zip(f.loops, ((u, z0), (u + w, z0), (u + w, z1), (u, z1))):
                    lp[lay].uv = uvv
                u += w
        else:
            bm_prism(bm, p0, z0, z1, uvl, 0.0, p1)
    tw.facade = mesh_from_bm("facade", bm, glass, root)
    tw.facade_cut = mesh_from_bm("facade_cut", bmc, glass, root)
    for o in (tw.facade, tw.facade_cut):
        for p in o.data.polygons:
            p.use_smooth = False

    # ---- ledges at the segment tops + roofs of the setbacks (trim metal)
    bm = bmesh.new()
    def ledge(z, a_out, a_in, t=0.7):
        po, pi = plan(a_out), plan(a_in)
        A = [bm.verts.new((x, y, z)) for x, y in po]; B = [bm.verts.new((x, y, z)) for x, y in pi]
        A2 = [bm.verts.new((x, y, z - t)) for x, y in po]
        n = len(po)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[j], B[i])); bm.faces.new((A2[i], A2[j], A[j], A[i]))
    ledge(Z26, A_BASE[1] + 0.6, 23.0)
    for z0, z1 in SEGS:
        ledge(z1, A_SEG[1] + 0.8, 18.0 if z1 > zf(90) else A_SEG[0] - 0.5)
    ledge(zf(93), 18.6, 14.0)
    ledge(zf(102), 15.0, 0.0, 0.9)
    tw.trim = mesh_from_bm("trim", bm, trim, root)

    # ---- ruyi medallions on the four faces just above the base (floor 26-28)
    gold = steel_mat("ruyi", (176, 140, 70), 0.35, 0.7)
    bm = bmesh.new()
    for k in range(4):
        ang = k * math.pi / 2
        c, s = math.cos(ang), math.sin(ang)
        r0 = half_width(Z26 + 6) + 0.5
        cen = Vector((r0 * c, r0 * s, Z26 + 7.0))
        geom = bmesh.ops.create_circle(bm, cap_ends=True, segments=32, radius=4.6)
        vs = geom["verts"]
        for v in vs:
            x, y = v.co.x, v.co.y
            v.co = cen + Vector((-s * x, c * x, y))
        f = [f for f in bm.faces if all(v in vs for v in f.verts)]
        ex = bmesh.ops.extrude_face_region(bm, geom=f)
        for v in [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co += Vector((c, s, 0)) * 0.6
    tw.ruyi = mesh_from_bm("ruyi", bm, gold, root)

    # ---- roof crown + spire (pinnacle)
    bm = bmesh.new()
    _, _, _ = bm_prism(bm, plan(12.0), zf(102), Z_ROOF - 4, None, 0, plan(9.5))
    _, _, _ = bm_prism(bm, plan(9.5), Z_ROOF - 4, Z_ROOF, None, 0, plan(6.0))
    sq = [(-3.4, -3.4), (3.4, -3.4), (3.4, 3.4), (-3.4, 3.4)]
    bm_prism(bm, sq, Z_ROOF, 472.0, None, 0, scaled(sq, 0.62))
    bm_prism(bm, scaled(sq, 0.62), 472.0, 496.0, None, 0, scaled(sq, 0.25))
    for zz, rr in ((452, 4.2), (462, 3.8), (476, 2.6)):
        bm_box(bm, (0, 0, zz), (rr * 2, rr * 2, 1.2))
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.6, radius2=0.08, depth=Z_TIP - 496.0)
    for v in geom["verts"]:
        v.co.z += 496.0 + (Z_TIP - 496.0) / 2
    tw.spire = mesh_from_bm("spire", bm, steel_mat("spire", (150, 152, 150), 0.35, 0.8), root)

    # ---- interior: floor slabs (one object; floors 88-91 split off for the damper void), core + mega columns
    bm = bmesh.new(); vbm = {n: bmesh.new() for n in (88, 89, 90, 91)}
    for n in range(-4, 102):
        z = zf(n) if n >= 1 else n * FH
        if n <= 0 and z < Z_MAT[1] + 0.5:
            continue
        a = half_width(max(z, 0.0)) - 0.9
        if n <= 0:
            a = PIT[0] - 2.0
        tb = vbm.get(n, bm)
        pts = plan(a)
        top = bmesh.ops.contextual_create(tb, geom=[tb.verts.new((x, y, z)) for x, y in pts])["faces"]
        ex = bmesh.ops.extrude_face_region(tb, geom=top)
        for v in [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z -= 0.35
    tw.slabs = mesh_from_bm("slabs", bm, conc, root)
    tw.void_slabs = [mesh_from_bm(f"slab{n}", vbm[n], conc, root) for n in (88, 89, 90, 91)]
    # viewing gallery that stays on floor 89 (west side), with a steel railing
    bm = bmesh.new()
    a = half_width(zf(89)) - 0.9
    bm_box(bm, (0, (a + 8.5) / 2, zf(89) - 0.175), (2 * a - 0.4 * a, a - 8.5, 0.35))
    for xx in np.arange(-a * 0.75, a * 0.75 + 0.01, 1.6):
        bm_box(bm, (xx, 8.6, zf(89) + 0.55), (0.06, 0.06, 1.1))
    bm_box(bm, (0, 8.6, zf(89) + 1.1), (a * 1.5, 0.08, 0.08))
    tw.gallery = mesh_from_bm("gallery", bm, steel_grey, root)

    # core columns 4x4 (spacing 7.5 m) to floor 86, X bracing on the core faces
    bm = bmesh.new(); bmr = bmesh.new()
    zc0 = Z_MAT[1]
    xs = (-11.25, -3.75, 3.75, 11.25)
    zl = [zc0] + [zf(n) for n in range(1, 88)]
    for x in xs:
        for y in xs:
            for z0, z1 in zip(zl, zl[1:]):
                bm_box(bm, (x, y, (z0 + z1) / 2), (1.3, 1.3, z1 - z0))
    for z0, z1 in zip(zl[1:], zl[2:]):
        for i in range(3):
            for side in (-11.25, 11.25):
                a0, a1 = xs[i], xs[i + 1]
                bm_beam(bmr, (a0, side, z0), (a1, side, z1), 0.45); bm_beam(bmr, (a1, side, z0), (a0, side, z1), 0.45)
                bm_beam(bmr, (side, a0, z0), (side, a1, z1), 0.45); bm_beam(bmr, (side, a1, z0), (side, a0, z1), 0.45)
    tw.core = mesh_from_bm("core", bm, steel_grey, root)
    tw.brace = mesh_from_bm("brace", bmr, steel_grey, root)

    # 8 mega columns: steel tube (open top) + concrete fill (own cap, lags behind the steel)
    MC = [(-10.5, -19.0), (10.5, -19.0), (-10.5, 19.0), (10.5, 19.0), (-19.0, -10.5), (-19.0, 10.5), (19.0, -10.5), (19.0, 10.5)]
    bm = bmesh.new(); bmf = bmesh.new()
    ztop = zf(91)
    for (x, y) in MC:
        sx, sy = (3.0, 2.4) if abs(y) > abs(x) else (2.4, 3.0)
        t = 0.28
        zs = [zc0] + [zf(n) for n in range(1, 92, 2)]
        for z0, z1 in zip(zs, zs[1:]):
            hz = (z0 + z1) / 2; dz = z1 - z0
            bm_box(bm, (x, y - sy / 2 + t / 2, hz), (sx, t, dz)); bm_box(bm, (x, y + sy / 2 - t / 2, hz), (sx, t, dz))
            bm_box(bm, (x - sx / 2 + t / 2, y, hz), (t, sy - 2 * t, dz)); bm_box(bm, (x + sx / 2 - t / 2, y, hz), (t, sy - 2 * t, dz))
            bm_box(bmf, (x, y, hz), (sx - 2 * t, sy - 2 * t, dz))
    tw.mega = mesh_from_bm("mega", bm, steel_red, root)
    tw.fill = mesh_from_bm("mega_fill", bmf, conc, root)
    tw.MC = MC

    # perimeter columns (small, every ~7 m, following the flare floor by floor)
    bm = bmesh.new()
    for n in range(1, 91):
        z0, z1 = zf(n), zf(n + 1)
        a = half_width(z0 + 0.1) - 1.4
        for k in range(4):
            ang = k * math.pi / 2; c, s = math.cos(ang), math.sin(ang)
            for u in (-14.0, -7.0, 0.0, 7.0, 14.0):
                if abs(u) > a * 0.78:
                    continue
                x, y = a * c - u * s, a * s + u * c
                bm_box(bm, (x, y, (z0 + z1) / 2), (0.8, 0.8, z1 - z0))
    tw.perim = mesh_from_bm("perim", bm, steel_grey, root)

    # outrigger trusses (2 floors deep) at each segment top: core face -> mega columns, red primer, flash on appear
    tw.outriggers = []
    levels = [Z26 - FH] + [z1 - 2 * FH for _, z1 in SEGS[:-1]]
    for li, z0 in enumerate(levels):
        bm = bmesh.new()
        z1 = z0 + 2 * FH
        for (x, y) in MC:
            if abs(y) > abs(x):
                cx, cy = x, math.copysign(11.25, y)
            else:
                cx, cy = math.copysign(11.25, x), y
            bm_beam(bm, (cx, cy, z0), (x, y, z1), 0.7); bm_beam(bm, (cx, cy, z1), (x, y, z0), 0.7)
            bm_beam(bm, (cx, cy, z0), (x, y, z0), 0.6); bm_beam(bm, (cx, cy, z1), (x, y, z1), 0.6)
        m = steel_mat(f"outrig{li}", (150, 66, 38), 0.55, 0.2)
        o = mesh_from_bm(f"outrigger{li}", bm, m, root)
        o["z0"] = z0
        tw.outriggers.append(o)

    # ---- podium mall (6 floors) is built by city20 from the real footprint; foundation below
    found = J.link(bpy.data.objects.new("found", None))
    tw.found = found
    # piles: grid inside the footprint; front row exactly on the section plane
    pile_m = E.pbr("pile_conc", "brushed_concrete", scale=2.0, tint=(1.15, 1.12, 1.05), macro=0.15, box=True)
    tw.piles = []
    rnd = random.Random(4)
    for iy, y in enumerate(np.r_[[cut_y - 0.85], np.arange(cut_y + 5.0, 30.01, 5.0)]):
        for ix, x in enumerate(np.arange(-30.0, 30.01, 5.0)):
            o = J.cyl(f"pile_{ix}_{iy}", (x, y, (PIT[1] + 0.4 + Z_PILE) / 2), 0.75, PIT[1] + 0.4 - Z_PILE, pile_m, 16)
            o.parent = found
            o["order"] = iy * 0.6 + abs(x) * 0.02 + rnd.uniform(0, 0.25)
            tw.piles.append(o)
    # mat foundation
    bm = bmesh.new()
    bm_box(bm, (0, (cut_y + 40.0) / 2, (Z_MAT[0] + Z_MAT[1]) / 2), (2 * 40.0, 40.0 - cut_y, Z_MAT[1] - Z_MAT[0]))
    tw.mat = mesh_from_bm("mat", bm, conc, found)

    # ---- damper (parented to the tower; the ball group swings inside it)
    build_damper(tw)
    return tw


def build_damper(tw):
    root = tw.root
    gold = J.flat("damper_gold", (196, 156, 64), 0.32, metal=0.75)
    dark = steel_mat("damper_steel", (62, 64, 68), 0.45, 0.7)
    tw.ball = J.link(bpy.data.objects.new("ball", None)); tw.ball.parent = root; tw.ball.location = (0, 0, BALL_Z)
    tw.plates = []
    n = 41; tp = 2 * BALL_R / n
    for i in range(n):
        zc = -BALL_R + tp * (i + 0.5)
        r = max(0.55, math.sqrt(max(BALL_R ** 2 - zc ** 2, 0.0)))
        o = J.cyl(f"plate{i:02d}", (0, 0, zc), r, tp * 0.96, gold, 48)
        o.parent = tw.ball
        for p in o.data.polygons:
            p.use_smooth = True
        tw.plates.append(o)
    # cradle ring at the equator + 4 lug pairs
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=BALL_R + 0.25, radius2=BALL_R + 0.25, depth=0.7)
    tw.cradle = mesh_from_bm("cradle", bm, dark, tw.ball)
    sol = tw.cradle.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.3
    # anchor frame under floor 92 (a steel grid the cables hang from)
    bm = bmesh.new()
    for k in range(-2, 3):
        bm_box(bm, (k * 2.2, 0, ANCHOR_Z - 0.5), (0.5, 12.0, 1.0)); bm_box(bm, (0, k * 2.2, ANCHOR_Z - 0.5), (12.0, 0.5, 1.0))
    tw.anchor = mesh_from_bm("anchor", bm, dark, root)
    # 8 cables (4 pairs): top fixed to the tower, bottom hooked to the ball
    cable_m = steel_mat("cable", (40, 42, 44), 0.4, 0.8)
    tw.cables = []
    for k in range(4):
        for dpair in (-0.12, 0.12):
            ang = math.pi / 4 + k * math.pi / 2 + dpair
            top = Vector((3.6 * math.cos(ang), 3.6 * math.sin(ang), ANCHOR_Z - 1.0))
            bot = Vector(((BALL_R + 0.35) * math.cos(ang), (BALL_R + 0.35) * math.sin(ang), BALL_Z + 0.2))
            bm = bmesh.new(); bm_beam(bm, top, bot, 0.16)
            o = mesh_from_bm(f"cable{k}{dpair > 0:d}", bm, cable_m, root)
            vg = o.vertex_groups.new(name="bot")
            vg.add([v.index for v in o.data.vertices if v.co.z < BALL_Z + 1.0], 1.0, "REPLACE")
            hk = o.modifiers.new("hook", "HOOK"); hk.object = tw.ball; hk.vertex_group = "bot"
            # hook rest = the ball's rest matrix relative to the cable object
            hk.center = bot
            from mathutils import Matrix
            hk.matrix_inverse = Matrix.Translation((0.0, 0.0, BALL_Z)).inverted()
            o["top"] = tuple(top); o["bot"] = tuple(bot)
            tw.cables.append(o)
    # 8 hydraulic dampers: body on the floor tracking the ball attach point, rod on the ball tracking the floor
    tw.damp_body_m = steel_mat("damper_body", (150, 34, 30), 0.45, 0.4)
    rod_m = steel_mat("damper_rod", (170, 172, 172), 0.2, 1.0)
    tw.dampers = []
    for k in range(8):
        ang = k * math.pi / 4 + math.pi / 8
        lo = Vector((4.8 * math.cos(ang), 4.8 * math.sin(ang), FLOOR87 + 0.4))
        up = Vector((2.0 * math.cos(ang), 2.0 * math.sin(ang), -1.9))         # in ball space
        e_up = J.link(bpy.data.objects.new(f"dup{k}", None)); e_up.parent = tw.ball; e_up.location = up
        e_lo = J.link(bpy.data.objects.new(f"dlo{k}", None)); e_lo.parent = root; e_lo.location = lo
        # body 3.0 + rod 3.2 > the 5.3 m attach distance: the rod always slides inside the body (no gap at full swing)
        body = J.cyl(f"dbody{k}", (0, 0, 0), 0.24, 3.0, tw.damp_body_m, 16)
        for v in body.data.vertices:
            v.co.z += 1.5
        body.parent = root; body.location = lo
        c = body.constraints.new("DAMPED_TRACK"); c.target = e_up; c.track_axis = "TRACK_Z"
        rod = J.cyl(f"drod{k}", (0, 0, 0), 0.1, 3.2, rod_m, 12)
        for v in rod.data.vertices:
            v.co.z += 1.6
        rod.parent = tw.ball; rod.location = up
        c = rod.constraints.new("DAMPED_TRACK"); c.target = e_lo; c.track_axis = "TRACK_Z"
        foot = J.box(f"dfoot{k}", (0, 0, 0), (0.9, 0.9, 0.3), dark); foot.parent = root; foot.location = lo - Vector((0, 0, 0.25))
        tw.dampers.append((body, rod, foot, e_up, e_lo))


# ------------------------------------------------------------------------------------------------ sway model
def sway_series():
    """per-frame building top displacement ub (m at z = 400, VISUAL, exaggerated) and ball offset ud (m, real scale).
    No damper (44.6-55.6): steady swinging. With damper (79.4-92.4): 2-DOF tuned mass damper sim, wind step.
    Soudelor (99.4-112.6): gusts, the ball swings up to 1 m, the tower barely moves."""
    n = T.NF; dt = 1.0 / T.FPS
    t = np.arange(n) * dt
    ub = np.zeros(n); ud = np.zeros(n)
    # --- no damper: wind flicks the tower like a ruler
    a, b = T.T_SWAY0
    env = np.clip((t - a) / 1.2, 0, 1) * np.clip((b - t) / 1.6, 0, 1)
    env = env * env * (3 - 2 * env)
    ub += 13.0 * env * np.sin(2 * np.pi * (t - a) / 3.0)
    # --- with damper: simulate (visual period 3.0 s), mass ratio 0.05, optimal tuning
    def sim(t0, t1, force, sub=8):
        mu = 0.05; wb = 2 * np.pi / 3.0; f = 1 / (1 + mu); wd = f * wb
        zb = 0.01; zd = math.sqrt(3 * mu / (8 * (1 + mu) ** 3))
        x = v = y = w = 0.0
        X, Y = [], []
        idx = np.flatnonzero((t >= t0) & (t < t1))
        for i in idx:
            for _ in range(sub):
                tt = t[i]
                h = dt / sub
                F = force(tt)
                fd = wd * wd * y + 2 * zd * wd * w            # damper force on the building (per unit damper mass)
                acc_x = -wb * wb * x - 2 * zb * wb * v + F + mu * fd
                acc_y = -acc_x - fd
                v += acc_x * h; x += v * h; w += acc_y * h; y += w * h
            X.append(x); Y.append(y)
        return idx, np.array(X), np.array(Y)
    a, b = T.T_WIND[0], T.T_SWING[1] + 7.0
    def wind(tt):
        s = np.clip((tt - a) / 1.4, 0, 1)
        g = np.clip((T.T_SWING[0] + 2.0 - tt) / 2.5, 0, 1)
        return 60.0 * s * s * (3 - 2 * s) * g
    idx, X, Y = sim(a, b, wind)
    sx = 9.0 / np.abs(X).max(); sy = 0.85 / np.abs(Y).max()
    fade = np.clip((b - t[idx]) / 3.0, 0, 1)
    ub[idx] += X * sx * fade; ud[idx] += Y * sy * fade
    # --- Soudelor: random gusts (seeded); the ball takes the energy
    a, b = T.T_STORM
    rnd = np.random.default_rng(15)
    gusts = [(a + 0.6 + k * 1.05 + rnd.uniform(-0.2, 0.2), rnd.uniform(0.6, 1.0)) for k in range(int((b - a - 2.5) / 1.05))]
    def storm(tt):
        s = 0.0
        for g0, amp in gusts:
            s += amp * math.exp(-((tt - g0) / 0.35) ** 2)
        return 26.0 * s * min(1.0, max(0.0, (b - 2.0 - tt) / 2.0))
    idx, X, Y = sim(a, b + 4.0, storm)
    sx = 2.2 / np.abs(X).max(); sy = 1.0 / np.abs(Y).max()
    fade = np.clip((b + 4.0 - t[idx]) / 3.5, 0, 1)
    ub[idx] += X * sx * fade; ud[idx] += Y * sy * fade
    return t, ub, ud


Z_REF = 400.0


def animate(tw):
    """growth caps, cutaway, void, plates, cables, dampers, sway keys."""
    fr = T.fr
    tR0, tR1 = T.T_REWIND
    HUGE = 1e5
    # ---- growth caps
    def cap_curve(o, pts, which="Cap"):
        key_cap(o, [(fr(tt), v) for tt, v in pts], which)
    g0, g1 = T.T_GROW
    top_struct = zf(91) + 2.0
    # steel structure (core, brace, perimeter): full -> rewind to 0 -> 0 until the columns phase -> grow
    c0, c1 = T.T_COLS
    def growth(lag=0.0, start=Z_MAT[1], col_top=70.0, full=HUGE):
        pts = [(0.0, full), (tR0, full), (tR0 + 0.04, Z_TIP + 5)]
        pts += [(tR0 + (tR1 - tR0) * k / 6, top_struct * (1 - k / 6) ** 1.5 - lag) for k in range(1, 7)]
        pts += [(tR1 + 0.05, start - 1.0), (c0, start - 1.0)]
        pts += [(c0 + (c1 - c0) * k / 8, start + (col_top - start) * (k / 8) - lag) for k in range(1, 9)]
        pts += [(g0, col_top - lag)]
        for k in range(1, 15):
            u = k / 14
            pts.append((g0 + (g1 - g0) * u, col_top + (Z_ROOF + 25 - col_top) * (u ** 1.15) - lag))
        pts += [(g1 + 0.6, full)]
        return pts
    for o in (tw.core, tw.brace, tw.mega):
        add_cap(o); cap_curve(o, growth(0.0))
    add_cap(tw.fill); cap_curve(tw.fill, growth(7.0))
    # perimeter columns and slabs only in the tower growth phase (not with the mega columns)
    def growth_late(lag):
        pts = growth(lag)
        return [(tt, (Z_MAT[1] - 1.0 if c0 - 0.01 <= tt <= g0 + 0.01 else v)) for tt, v in pts]
    add_cap(tw.perim); cap_curve(tw.perim, growth_late(3.0))
    add_cap(tw.slabs); cap_curve(tw.slabs, growth_late(5.0))
    for o in tw.void_slabs:
        add_cap(o); cap_curve(o, growth_late(5.0))
    # facade trails the steel by T_FACADE_LAG; trim + ruyi follow the facade
    for o in (tw.facade, tw.facade_cut, tw.trim, tw.ruyi):
        add_cap(o); cap_curve(o, growth_late(T.T_FACADE_LAG))
    # spire/crown: only after the tower reached the roof
    add_cap(tw.spire)
    cap_curve(tw.spire, [(0, HUGE), (tR0, HUGE), (tR0 + 0.3, zf(102) - 1), (g1 - 0.3, zf(102) - 1), (g1 + 0.55, Z_TIP + 1), (g1 + 0.6, HUGE)])
    # outriggers: hidden until the steel cap passes them, then flash orange for ~1.2 s
    steel_pts = growth(0.0)
    tt_ = np.array([p[0] for p in steel_pts]); vv_ = np.array([p[1] for p in steel_pts])
    for o in tw.outriggers:
        z0 = o["z0"]
        # first time (after the rewind) the steel cap reaches z0 + 2 floors
        ts = np.linspace(tR1, g1 + 0.5, 600)
        cap = np.interp(ts, tt_, vv_)
        hit = ts[np.argmax(cap >= z0 + 2 * FH)] if (cap >= z0 + 2 * FH).any() else g1
        add_cap(o)
        cap_curve(o, [(0, HUGE), (tR0, HUGE), (tR0 + 0.04, Z_TIP + 5)] + [(tR0 + (tR1 - tR0) * k / 6, top_struct * (1 - k / 6) ** 1.5) for k in range(1, 7)]
                  + [(tR1 + 0.05, -50), (max(tR1 + 0.1, hit - 0.25), -50), (hit, z0 + 2 * FH + 1), (g1 + 0.6, HUGE)])
        m = o.data.materials[0]
        glow(m, [(0, 0.0), (hit - 0.05, 0.0), (hit + 0.15, 4.0), (hit + 1.6, 0.0)], (255, 110, 30))
    # ---- cutaway of the south facade at floors 85-93 (panels removed bottom-up) and closing again
    a, b = T.T_OPEN; c, d = T.T_CLOSE
    key_cap(tw.facade_cut, [(fr(a) - 1, -HUGE), (fr(a), zf(85) - 0.5), (fr(b), zf(94)), (fr(c), zf(94)), (fr(d), zf(85) - 0.5), (fr(d) + 1, -HUGE)], "Low")
    # facade_cut also has the growth cap keyed above (Cap); Low starts after growth
    # ---- void: slabs 88-91 slide out to the east one by one (cap along -x)
    v0, v1 = T.T_VOID
    for i, o in enumerate(tw.void_slabs):
        m = o.modifiers.new("cut2", "NODES"); m.node_group = cap_group()
        ax = _sock(m.node_group, "Axis"); cp = _sock(m.node_group, "Cap")
        gn_set(m, ax, (1.0, 0.0, 0.0))
        s0 = v0 + i * (v1 - v0) / 4.4; s1 = s0 + 0.9
        for f_, v in ((fr(s0), 40.0), (fr(s1), -40.0)):
            gn_set(m, cp, v); gn_key(o, m, cp, f_)
        # back for the end (closed tower): slabs return when the facade closes
        gn_set(m, cp, -40.0); gn_key(o, m, cp, fr(d))
        gn_set(m, cp, 40.0); gn_key(o, m, cp, fr(d) + 1)
    vis_keys(tw.gallery, [(0, T.T_REWIND[0]), (T.T_GROW[1] + 0.6, T.END + 1)])
    # ---- plates: lowered one by one into the void, bottom plate first
    p0, p1 = T.T_PLATES
    dur = 0.42
    for i, o in enumerate(tw.plates):
        s0 = p0 + i * (p1 - p0 - dur) / (len(tw.plates) - 1)
        rest = o.location.z
        vis_keys(o, [(0, T.T_REWIND[0]), (s0, T.END + 1)])
        o.location.z = rest + 9.0; o.keyframe_insert("location", index=2, frame=fr(s0))
        o.location.z = rest; o.keyframe_insert("location", index=2, frame=fr(s0 + dur))
        for fc in J.fcurves(o.animation_data.action):
            if fc.data_path == "location":
                for k in fc.keyframe_points:
                    k.interpolation = "BEZIER"; k.easing = "EASE_OUT"
    # cables + cradle + anchor: hidden until T_CABLES (cables grow down from the anchor)
    k0, k1 = T.T_CABLES
    for o in tw.cables:
        add_cap(o)
        key_cap(o, [(0, -HUGE), (fr(T.T_REWIND[0]), -HUGE), (fr(T.T_REWIND[0]) + 1, HUGE), (fr(k0) - 1, HUGE), (fr(k0), ANCHOR_Z - 0.9), (fr(k1), BALL_Z - 1.0)], "Low")
    vis_keys(tw.cradle, [(0, T.T_REWIND[0]), (k1 - 0.4, T.END + 1)])
    vis_keys(tw.anchor, [(0, T.T_REWIND[0]), (T.T_VOID[1], T.END + 1)])
    dm0, dm1 = T.T_DAMP
    for i, (body, rod, foot, _, _) in enumerate(tw.dampers):
        s0 = dm0 + i * (dm1 - dm0 - 0.4) / 7
        for o in (body, rod, foot):
            vis_keys(o, [(0, T.T_REWIND[0]), (s0, T.END + 1)])
    # the ball group exists in the finished tower at the start, then is gone during construction
    # (plates handle their own visibility); hot dampers
    h0, h1 = T.T_HEAT
    glow(tw.damp_body_m, [(0, 0.0), (h0, 0.0), (h0 + 1.2, 2.6), (h1 - 0.8, 2.6), (h1 + 0.8, 0.0)], (255, 96, 24))
    # ---- sway: root rotation about the base (y axis, +x lean) and the ball offset in tower space
    t, ub, ud = sway_series()
    tw.sway = (t, ub, ud)
    for f in range(T.NF):
        th = math.atan2(ub[f], Z_REF)
        tw.root.rotation_euler = (0.0, th, 0.0)
        tw.root.keyframe_insert("rotation_euler", index=1, frame=f)
        tw.ball.location = (ud[f], 0.0, BALL_Z + (ud[f] ** 2) / (2 * (ANCHOR_Z - BALL_Z)))
        tw.ball.keyframe_insert("location", frame=f)
    for o in (tw.root, tw.ball):
        for fc in J.fcurves(o.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def animate_found(tw):
    """piles (grow downward, staggered) and the mat (rises 4.7 m). Hidden outside the cutaway."""
    fr = T.fr
    a, b = T.T_PILES
    orders = sorted(o["order"] for o in tw.piles)
    lo, hi = orders[0], orders[-1]
    dur = 1.3
    for o in tw.piles:
        s0 = a + (o["order"] - lo) / max(hi - lo, 1e-6) * (b - a - dur)
        add_cap(o)
        # object space: the cylinder is centred on its location; Low in object z
        zc = o.location.z
        top_l, toe_l = PIT[1] + 0.4 - zc, Z_PILE - zc
        key_cap(o, [(0, top_l + 0.01), (fr(s0), top_l + 0.01), (fr(s0 + dur), toe_l - 0.1)], "Low")
        vis_keys(o, [(T.T_CUT[0], T.T_CUT[1])])
    zc = (Z_MAT[0] + Z_MAT[1]) / 2
    add_cap(tw.mat)
    m0, m1 = T.T_MAT
    key_cap(tw.mat, [(0, Z_MAT[0] - zc - 0.01), (fr(m0), Z_MAT[0] - zc - 0.01), (fr(m1), Z_MAT[1] - zc + 0.01)], "Cap")
    vis_keys(tw.mat, [(T.T_CUT[0], T.T_CUT[1])])
