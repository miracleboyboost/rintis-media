"""#22 Autograph Tower (Thamrin Nine, Jakarta): the tower and everything below it. Local metres in the TOWER FRAME
(data rotated +6 deg so the footprint is axis-aligned): origin = footprint centre, x ~east, y ~north, ground z = 0.

Massing from photos (Commons "Kompleks Thamrin Nine", CC BY-SA 4.0): a tall glass shaft (east 30 m of the 51 m
footprint) to the roof at 345 m + parapet 352 m + spire to 382.9 m, and a lower block on the west side to floor 49
(~221 m), set back 1.5 m on the north/south faces. 75 floors, ~4.6 m each. Offset concrete core (east), perimeter
columns, ONE belt truss at floors 34-36 (source: ULMA notes steel infrastructure at storeys 34-36; the press says a
belt truss instead of a damper). Below: 6 basement floors (-26 m), raft (-30..-26), bored piles to -85 m.

Every growing part carries the GN modifier "cap" (from #20) so growth is smooth at any speed. The tower above
ground hangs from the empty AGT (pivot at the base) for the sink/tilt demo and the sway."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
import jkt_lib as J
import env_ph as E
import tl22 as T

FH = 4.6
NFL = 75


def zf(n):
    """bottom of floor n (floor 1 at z = 0)."""
    return (n - 1) * FH


XA, YA = 25.5, 26.25             # footprint half sizes
X_SPLIT = -5.0                   # tall shaft x in [X_SPLIT, XA]; low block x in [-XA, X_SPLIT]
Y_LOW = 24.75                    # low block is set back 1.5 m on the north/south faces
Z_SET = zf(49)                   # low block roof (220.8)
Z_ROOF = zf(76)                  # main roof (345.0)
Z_PARA = 352.0                   # glass parapet / crown screen
Z_TIP = 382.9
SPIRE_XY = (10.25, 0.0)
CORE = (-1.0, 19.0, -9.5, 9.5)   # offset core (x0, x1, y0, y1)
BELT = (zf(34), zf(36))          # belt truss, 2 floors deep
OPEN = (zf(32), zf(39))          # curtain wall cutaway band (camera sides)
CUT_Y = -31.0                    # section plane of the ground cutaway (front row of piles on it)
CUT_BOX = (-150.0, 150.0, -420.0, CUT_Y, -120.0)
CUT_SPANS = [T.T_CUT, T.T_CUT2]
PIT = (38.0, -30.0)              # pit inner half size, pit floor (= raft bottom)
Z_RAFT = (-30.0, -26.0)
Z_PILE = -85.0
PILE_R = 0.9
PILE_XS = np.arange(-30.0, 30.01, 5.0)
PILE_YS = CUT_Y + np.arange(0.0, 61.0, 5.0)          # -31 .. 29
HERO_X = 0.0
B_LEVELS = [-21.8, -17.6, -13.4, -9.2, -5.0]          # basement slabs above the raft (B5..B1)
HUGE = 1e5


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def smooth(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)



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
        # evaluate the corner flags on the POINT domain first, then average them onto the faces
        # (without this the position is read at the face centre and tall faces pop in at half height)
        evp = N.new("GeometryNodeFieldOnDomain"); evp.domain = "POINT"; evp.data_type = "FLOAT"
        L.new(m.outputs[0], evp.inputs[0])
        ev = N.new("GeometryNodeFieldOnDomain"); ev.domain = "FACE"; ev.data_type = "FLOAT"
        L.new(evp.outputs[0], ev.inputs[0])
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
    keys = [(0, 0.0)]
    for a, b in CUT_SPANS:
        keys += [(T.fr(a), 1.0), (T.fr(b), 0.0)]
    for f, v in keys:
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




# ------------------------------------------------------------------------------------------------ materials
def agt_glass(name="agt_glass", tint=1.0):
    """Autograph curtain wall: light blue-grey reflective glass, 1.5 m panes, aluminium mullions, a lighter spandrel
    band per floor and scattered lighter panes (blinds), as in the photos. UV u = metres along the face, v = z."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], sep.inputs[0])

    def stripe(sock, period, width):
        d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = period; L.new(sock, d.inputs[0])
        f = N.new("ShaderNodeMath"); f.operation = "FRACT"; L.new(d.outputs[0], f.inputs[0])
        c = N.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = width; L.new(f.outputs[0], c.inputs[0])
        return c.outputs[0], d.outputs[0]
    mull, dx = stripe(sep.outputs["X"], 1.5, 0.05)
    spand, dy = stripe(sep.outputs["Y"], FH, 0.18)
    frame = N.new("ShaderNodeMath"); frame.operation = "MAXIMUM"; L.new(mull, frame.inputs[0]); L.new(spand, frame.inputs[1])
    cx = N.new("ShaderNodeMath"); cx.operation = "FLOOR"; L.new(dx, cx.inputs[0])
    cy = N.new("ShaderNodeMath"); cy.operation = "FLOOR"; L.new(dy, cy.inputs[0])
    cv = N.new("ShaderNodeCombineXYZ"); L.new(cx.outputs[0], cv.inputs[0]); L.new(cy.outputs[0], cv.inputs[1])
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; L.new(cv.outputs[0], wn.inputs["Vector"])
    gr = N.new("ShaderNodeValToRGB")
    el = gr.color_ramp.elements
    el[0].position, el[0].color = 0.0, (*lin(tuple(int(c * tint) for c in (60, 88, 116))), 1)
    el[1].position, el[1].color = 0.9, (*lin(tuple(int(c * tint) for c in (84, 112, 138))), 1)
    e = el.new(0.93); e.color = (*lin(tuple(int(c * tint) for c in (128, 140, 150))), 1)     # blinds
    e = el.new(1.0); e.color = (*lin(tuple(int(c * tint) for c in (132, 144, 152))), 1)
    gr.color_ramp.interpolation = "CONSTANT"
    L.new(wn.outputs["Value"], gr.inputs["Fac"])
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"; L.new(frame.outputs[0], col.inputs["Factor"])
    L.new(gr.outputs["Color"], col.inputs[6]); col.inputs[7].default_value = (*lin((126, 134, 140)), 1)
    L.new(col.outputs[2], b.inputs["Base Color"])
    ro = N.new("ShaderNodeMix"); ro.data_type = "FLOAT"; L.new(frame.outputs[0], ro.inputs["Factor"])
    ro.inputs[2].default_value = 0.14; ro.inputs[3].default_value = 0.5; L.new(ro.outputs[0], b.inputs["Roughness"])
    me = N.new("ShaderNodeMix"); me.data_type = "FLOAT"; L.new(frame.outputs[0], me.inputs["Factor"])
    me.inputs[2].default_value = 0.0; me.inputs[3].default_value = 0.6; L.new(me.outputs[0], b.inputs["Metallic"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.4
    except Exception:
        pass
    return m


def conc_mat(name, tint=(0.9, 0.9, 0.88), scale=3.0):
    return E.pbr(name, "concrete", scale=scale, tint=tint, macro=0.2, box=True)


# ------------------------------------------------------------------------------------------------ geometry helpers
def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def faces_ring(bm, uvl, pts, z0, z1, keep=None, u0=0.0):
    """side quads of a polygon (CCW) between z0 and z1; keep(i, normal) -> bool selects the sides."""
    n = len(pts)
    u = u0
    for i in range(n):
        j = (i + 1) % n
        (xa, ya), (xb, yb) = pts[i], pts[j]
        w = math.dist(pts[i], pts[j])
        nrm = (yb - ya, -(xb - xa))
        if keep is None or keep(i, nrm):
            vs = [bm.verts.new((xa, ya, z0)), bm.verts.new((xb, yb, z0)), bm.verts.new((xb, yb, z1)), bm.verts.new((xa, ya, z1))]
            f = bm.faces.new(vs)
            if uvl is not None:
                for lp, uvv in zip(f.loops, ((u, z0), (u + w, z0), (u + w, z1), (u, z1))):
                    lp[uvl].uv = uvv
        u += w


def slab(bm, pts, z, t=0.35):
    top = bmesh.ops.contextual_create(bm, geom=[bm.verts.new((x, y, z)) for x, y in pts])["faces"]
    ex = bmesh.ops.extrude_face_region(bm, geom=top)
    for v in [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z -= t


def plan_at(z):
    """list of rectangles (outer facade) at height z."""
    if z < Z_SET:
        return [rect(-XA, X_SPLIT, -Y_LOW, Y_LOW), rect(X_SPLIT, XA, -YA, YA)]
    return [rect(X_SPLIT, XA, -YA, YA)]


def inset(r, d):
    (x0, y0), (x1, _), (_, y1) = r[0], r[1], r[2]
    return rect(x0 + d, x1 - d, y0 + d, y1 - d)


# ------------------------------------------------------------------------------------------------ the tower
class Tower:
    pass


def build():
    tw = Tower()
    root = J.link(bpy.data.objects.new("AGT", None))
    tw.root = root
    glass = agt_glass()
    conc = conc_mat("agt_conc")
    core_m = conc_mat("agt_core", (0.82, 0.82, 0.8), 3.5)
    steel_red = steel_mat("belt_steel", (150, 66, 38), 0.55, 0.2)
    trim = steel_mat("agt_trim", (110, 118, 124), 0.4, 0.6)
    tw.mats = dict(glass=glass, conc=conc, core=core_m, red=steel_red, trim=trim)

    # ---- curtain wall per floor band; camera-side faces (normal -x or -y) of floors 32-38 split off for the cutaway
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    bmc = bmesh.new(); uvc = bmc.loops.layers.uv.new("UVMap")
    low = rect(-XA, X_SPLIT, -Y_LOW, Y_LOW); tall = rect(X_SPLIT, XA, -YA, YA)
    for n in range(1, 78):
        z0 = zf(n); z1 = min(zf(n + 1), Z_PARA)
        if z0 >= Z_PARA:
            break
        for r, which in ((low, "low"), (tall, "tall")):
            if which == "low" and z0 >= Z_SET + 3.0:
                continue
            zz1 = min(z1, Z_SET + 3.0) if which == "low" else z1
            # low block: no east face (inside the tall shaft); tall: no west face below the low roof
            def keep(i, nrm, which=which, z0=z0):
                if which == "low" and nrm[0] > 0.5:
                    return False
                if which == "tall" and nrm[0] < -0.5 and z0 < Z_SET + 3.0 - 0.01:
                    # the 1.5 m returns north/south of the low block stay (narrow strips, separate below)
                    return False
                return True
            cam_side = lambda i, nrm: (nrm[0] < -0.5 or nrm[1] < -0.5)
            if OPEN[0] - 0.01 <= z0 < OPEN[1] - 0.01:
                faces_ring(bm, uvl, r, z0, zz1, lambda i, nrm, k=keep: k(i, nrm) and not cam_side(i, nrm))
                faces_ring(bmc, uvc, r, z0, zz1, lambda i, nrm, k=keep: k(i, nrm) and cam_side(i, nrm))
            else:
                faces_ring(bm, uvl, r, z0, zz1, keep)
    # the 1.5 m west-facing returns of the tall shaft beside the set-back low block (ground -> low roof)
    for ya, yb in ((-YA, -Y_LOW), (Y_LOW, YA)):
        for n in range(1, 50):
            z0, z1 = zf(n), min(zf(n + 1), Z_SET + 3.0)
            pts = [(X_SPLIT, yb), (X_SPLIT, ya)]
            vs = [bm.verts.new((X_SPLIT, yb, z0)), bm.verts.new((X_SPLIT, ya, z0)), bm.verts.new((X_SPLIT, ya, z1)), bm.verts.new((X_SPLIT, yb, z1))]
            f = bm.faces.new(vs)
            for lp, uvv in zip(f.loops, ((0, z0), (1.5, z0), (1.5, z1), (0, z1))):
                lp[uvl].uv = uvv
    tw.facade = mesh_from_bm("facade", bm, glass, root)
    tw.facade_cut = mesh_from_bm("facade_cut", bmc, glass, root)

    # ---- dark recessed joint (vertical slot) where the two volumes meet, north + south faces, and roofs
    bm = bmesh.new()
    for s in (-1, 1):
        bm_box(bm, (X_SPLIT - 0.35, s * (Y_LOW + 0.2), Z_SET / 2), (0.7, 0.4, Z_SET))
    tw.slot = mesh_from_bm("slot", bm, J.flat("slot_dark", (36, 44, 52), 0.3, 0.3), root)
    bm = bmesh.new()
    slab(bm, inset(low, 0.4), Z_SET + 0.3, 0.6)
    slab(bm, inset(tall, 0.4), Z_ROOF + 0.3, 0.6)
    # rooftop plant on the low block + crown machine room
    for (x, y, sx, sy, h) in ((-18.0, -8.0, 8.0, 10.0, 4.0), (-12.0, 12.0, 6.0, 7.0, 3.2), (-20.0, 14.0, 4.0, 4.0, 2.6)):
        bm_box(bm, (x, y, Z_SET + 0.3 + h / 2), (sx, sy, h))
    bm_box(bm, (8.0, 0.0, Z_ROOF + 0.3 + 3.0), (18.0, 16.0, 6.0))
    tw.roofs = mesh_from_bm("roofs", bm, J.flat("roof_grey", (104, 104, 100), 0.85), root)
    # spire (mast) on the main roof
    bm = bmesh.new()
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=1.3, radius2=0.12, depth=Z_TIP - Z_PARA)
    for v in geom["verts"]:
        v.co += Vector((SPIRE_XY[0], SPIRE_XY[1], Z_PARA + (Z_TIP - Z_PARA) / 2))
    for zz, rr in ((Z_PARA + 2.0, 3.0), (Z_PARA + 8.0, 1.8)):
        bm_box(bm, (SPIRE_XY[0], SPIRE_XY[1], zz), (rr, rr, 0.8))
    bm_box(bm, (SPIRE_XY[0], SPIRE_XY[1], (Z_ROOF + Z_PARA) / 2 + 1.0), (3.6, 3.6, Z_PARA - Z_ROOF))
    tw.spire = mesh_from_bm("spire", bm, steel_mat("spire", (150, 152, 150), 0.35, 0.8), root)

    # ---- floor slabs (floor 2 .. roof)
    bm = bmesh.new()
    for n in range(2, NFL + 1):
        z = zf(n)
        for r in plan_at(z):
            slab(bm, inset(r, 0.9), z)
    tw.slabs = mesh_from_bm("slabs", bm, conc, root)

    # ---- offset core: hollow box + two cross walls, from the raft to above the roof
    x0, x1, y0, y1 = CORE
    t = 0.9
    zc0, zc1 = Z_RAFT[1], Z_ROOF + 6.0
    bm = bmesh.new()
    bm_box(bm, ((x0 + x1) / 2, y0 + t / 2, (zc0 + zc1) / 2), (x1 - x0, t, zc1 - zc0))
    bm_box(bm, ((x0 + x1) / 2, y1 - t / 2, (zc0 + zc1) / 2), (x1 - x0, t, zc1 - zc0))
    bm_box(bm, (x0 + t / 2, 0.0, (zc0 + zc1) / 2), (t, y1 - y0 - 2 * t, zc1 - zc0))
    bm_box(bm, (x1 - t / 2, 0.0, (zc0 + zc1) / 2), (t, y1 - y0 - 2 * t, zc1 - zc0))
    for xw in (6.0, 12.0):
        bm_box(bm, (xw, 0.0, (zc0 + zc1) / 2), (0.6, y1 - y0 - 2 * t, zc1 - zc0))
    # a few floor-height "pour joints" so the climbing steps read (thin dark lines)
    tw.core = mesh_from_bm("core", bm, core_m, root)

    # ---- perimeter columns (concrete), every ~8.5 m, per block
    bm = bmesh.new()
    def cols_on(r, ztop, d=1.4, sp=8.5):
        (xa, ya), (xb, _), (_, yb) = r[0], r[1], r[2]
        pos = set()
        for x in np.linspace(xa + d, xb - d, max(2, int(round((xb - xa) / sp)) + 1)):
            pos.add((round(x, 2), round(ya + d, 2))); pos.add((round(x, 2), round(yb - d, 2)))
        for y in np.linspace(ya + d, yb - d, max(2, int(round((yb - ya) / sp)) + 1)):
            pos.add((round(xa + d, 2), round(y, 2))); pos.add((round(xb - d, 2), round(y, 2)))
        return [(x, y, ztop) for x, y in pos]
    cols = cols_on(low, Z_SET) + cols_on(tall, Z_ROOF)
    tw.cols = cols
    for x, y, ztop in cols:
        bm_box(bm, (x, y, ztop / 2), (1.1, 1.1, ztop))
    tw.perim = mesh_from_bm("perim", bm, conc, root)

    # ---- belt truss (floors 34-36): X braces between the perimeter columns + chords, one object per face
    tw.belts = []
    zb0, zb1 = BELT
    faces = [("S_low", [(-XA + 1.4, -Y_LOW + 1.4), (X_SPLIT, -Y_LOW + 1.4)]), ("S_tall", [(X_SPLIT, -YA + 1.4), (XA - 1.4, -YA + 1.4)]),
             ("E", [(XA - 1.4, -YA + 1.4), (XA - 1.4, YA - 1.4)]), ("N_tall", [(XA - 1.4, YA - 1.4), (X_SPLIT, YA - 1.4)]),
             ("N_low", [(X_SPLIT, Y_LOW - 1.4), (-XA + 1.4, Y_LOW - 1.4)]), ("W", [(-XA + 1.4, Y_LOW - 1.4), (-XA + 1.4, -Y_LOW + 1.4)])]
    for nm, (a, b) in faces:
        bm = bmesh.new()
        a, b = np.array(a), np.array(b)
        n = max(2, int(round(np.linalg.norm(b - a) / 6.0)))
        ps = [a + (b - a) * k / n for k in range(n + 1)]
        for p, q in zip(ps, ps[1:]):
            bm_beam(bm, (*p, zb0), (*q, zb1), 0.55); bm_beam(bm, (*q, zb0), (*p, zb1), 0.55)
        bm_beam(bm, (*a, zb0), (*b, zb0), 0.7); bm_beam(bm, (*a, zb1), (*b, zb1), 0.7)
        bm_beam(bm, (*a, (zb0 + zb1) / 2), (*b, (zb0 + zb1) / 2), 0.4)
        m = steel_mat(f"belt_{nm}", (150, 66, 38), 0.55, 0.2)
        o = mesh_from_bm(f"belt_{nm}", bm, m, root)
        tw.belts.append(o)

    # ---- climbing formwork rig (around the core top) + tower crane on the core
    tw.rig = build_rig(root)
    tw.crane = build_crane(root)

    # ---- below ground (does not sway): founded on FOUND
    found = J.link(bpy.data.objects.new("FOUND", None))
    tw.found = found
    build_found(tw)
    return tw


def build_rig(root):
    """self-climbing core formwork: 3 working decks around the core, posts, mesh screens (yellow), local z = 0 at
    the rig top (the deck where concrete is placed); it hangs ~10 m down the core."""
    x0, x1, y0, y1 = CORE
    o_ = 1.6
    X0, X1, Y0, Y1 = x0 - o_, x1 + o_, y0 - o_, y1 + o_
    bm = bmesh.new()
    for dz in (0.0, -2.4, -4.8):
        for (cx, cy, sx, sy) in (((X0 + X1) / 2, Y0 + 0.8, X1 - X0, 1.6), ((X0 + X1) / 2, Y1 - 0.8, X1 - X0, 1.6),
                                  (X0 + 0.8, 0.0, 1.6, Y1 - Y0 - 3.2), (X1 - 0.8, 0.0, 1.6, Y1 - Y0 - 3.2)):
            bm_box(bm, (cx, cy, dz - 0.15), (sx, sy, 0.3))
    posts = [(X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1)] + [(x, y) for x in np.linspace(X0, X1, 5)[1:-1] for y in (Y0, Y1)] \
        + [(x, y) for y in np.linspace(Y0, Y1, 4)[1:-1] for x in (X0, X1)]
    for x, y in posts:
        bm_box(bm, (x, y, -2.2), (0.3, 0.3, 6.4))
    frame = mesh_from_bm("rig_frame", bm, J.flat("rig_steel", (70, 72, 76), 0.5, 0.5), root)
    # screens (solid sheet with dark horizontal slats, no transparency)
    sm = bpy.data.materials.new("rig_screen"); sm.use_nodes = True
    N, L = sm.node_tree.nodes, sm.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = 0.6; L.new(sep.outputs["Z"], d.inputs[0])
    f = N.new("ShaderNodeMath"); f.operation = "FRACT"; L.new(d.outputs[0], f.inputs[0])
    c = N.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = 0.22; L.new(f.outputs[0], c.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(c.outputs[0], mx.inputs["Factor"])
    mx.inputs[6].default_value = (*lin((196, 150, 36)), 1); mx.inputs[7].default_value = (*lin((120, 92, 26)), 1)
    L.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.7
    bm = bmesh.new()
    faces_ring(bm, None, rect(X0 - 0.2, X1 + 0.2, Y0 - 0.2, Y1 + 0.2), -5.4, 1.6)
    scr = mesh_from_bm("rig_screen", bm, sm, root)
    for p in scr.data.polygons:
        p.use_smooth = False
    rig = J.link(bpy.data.objects.new("RIG", None)); rig.parent = root
    frame.parent = rig; scr.parent = rig
    return rig


def build_crane(root):
    """internal climbing tower crane on the core (yellow): 36 m mast section, slewing unit, 55 m jib to the
    south-west (towards the camera side, stays inside the frame), counter jib with counterweights."""
    ym = J.flat("crane_yellow", (188, 146, 34), 0.5, 0.3)
    dk = J.flat("crane_dark", (60, 62, 66), 0.5, 0.4)
    bm = bmesh.new(); bmd = bmesh.new()
    cx, cy = 9.0, 0.0
    s = 2.0
    for k in range(18):
        z0 = -36.0 + 2.0 * k
        for dx in (-s / 2, s / 2):
            for dy in (-s / 2, s / 2):
                bm_box(bm, (cx + dx, cy + dy, z0 + 1.0), (0.22, 0.22, 2.0))
        bm_beam(bm, (cx - s / 2, cy - s / 2, z0), (cx + s / 2, cy - s / 2, z0 + 2), 0.12)
        bm_beam(bm, (cx - s / 2, cy + s / 2, z0), (cx + s / 2, cy + s / 2, z0 + 2), 0.12)
        bm_beam(bm, (cx - s / 2, cy - s / 2, z0), (cx - s / 2, cy + s / 2, z0 + 2), 0.12)
        bm_beam(bm, (cx + s / 2, cy - s / 2, z0), (cx + s / 2, cy + s / 2, z0 + 2), 0.12)
    # slewing + cab
    bm_box(bmd, (cx, cy, 1.0), (3.0, 3.0, 2.0)); bm_box(bmd, (cx - 2.2, cy - 1.6, 1.6), (1.8, 1.8, 2.2))
    # jib (triangular lattice approximated by 3 chords + diagonals) towards -x,-y
    d = np.array([-0.6, -0.8]); d /= np.linalg.norm(d)
    e = np.array([-d[1], d[0]])
    base = np.array([cx, cy])
    def chord(off, z):
        return [(*(base + d * L_ + e * off), z) for L_ in np.linspace(0, 55, 23)]
    c1, c2, c3 = chord(-0.8, 2.0), chord(0.8, 2.0), chord(0.0, 3.6)
    for ch in (c1, c2, c3):
        for p, q in zip(ch, ch[1:]):
            bm_beam(bm, p, q, 0.22)
    for i in range(len(c1) - 1):
        bm_beam(bm, c1[i], c3[i + 1], 0.1); bm_beam(bm, c2[i], c3[i + 1], 0.1); bm_beam(bm, c1[i], c2[i + 1], 0.1)
    # counter jib + weights
    for off in (-0.8, 0.8):
        bm_beam(bm, (*(base + e * off), 2.0), (*(base - d * 16 + e * off), 2.0), 0.25)
    bm_box(bmd, (*(base - d * 14.0), 1.2), (2.6, 2.6, 2.4))
    # apex + tie bars
    bm_beam(bm, (cx, cy, 2.0), (cx, cy, 9.0), 0.4)
    bm_beam(bm, (cx, cy, 9.0), (*(base + d * 35), 3.6), 0.08); bm_beam(bm, (cx, cy, 9.0), (*(base - d * 15), 2.0), 0.08)
    # hook block + cable
    hk = base + d * 30
    bm_beam(bmd, (*hk, 3.4), (*hk, -14.0), 0.06); bm_box(bmd, (*hk, -14.6), (0.8, 0.5, 1.2))
    a = mesh_from_bm("crane_y", bm, ym, root); b_ = mesh_from_bm("crane_d", bmd, dk, root)
    cr = J.link(bpy.data.objects.new("CRANE", None)); cr.parent = root
    a.parent = cr; b_.parent = cr
    return cr


def build_found(tw):
    """bored piles, the hero pile process (rig, slurry, cage, tremie, concrete), friction arrows, diaphragm walls,
    spoil in the pit (dug out), excavators, raft rebar + raft, basement floors, columns, ground slab."""
    found = tw.found
    pile_m = E.pbr("pile_conc", "concrete", scale=2.0, tint=(1.5, 1.5, 1.48), macro=0.1, box=True)
    conc = tw.mats["conc"]
    yS = CUT_Y - 0.03
    # front-row piles = section strips on the plane (flat, facing the camera), concrete -85 .. -30
    tw.strips = []
    for x in PILE_XS:
        if abs(x - HERO_X) < 0.1:
            continue
        o = J.box(f"strip_{x:+.0f}", (x, yS, (Z_PILE + PIT[1]) / 2), (2 * PILE_R, 0.04, PIT[1] - Z_PILE), pile_m)
        o.parent = found; tw.strips.append(o)
    # hero: slurry strip (0 .. -85), concrete strip (-85 .. -30)
    slur = bpy.data.materials.new("slurry"); slur.use_nodes = True
    b = slur.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin((52, 60, 66)), 1); b.inputs["Roughness"].default_value = 0.6
    nz = slur.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
    bp = slur.node_tree.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    slur.node_tree.links.new(nz.outputs["Fac"], bp.inputs["Height"]); slur.node_tree.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    tw.slurry = J.box("hero_slurry", (HERO_X, yS - 0.01, Z_PILE / 2), (2 * PILE_R, 0.04, -Z_PILE), slur); tw.slurry.parent = found
    tw.hero = J.box("hero_conc", (HERO_X, yS - 0.02, (Z_PILE + PIT[1]) / 2), (2 * PILE_R, 0.04, PIT[1] - Z_PILE), pile_m); tw.hero.parent = found
    # rebar cage (full cylinder of bars centred on the plane): local z 0 = cage bottom, 55 m long
    bm = bmesh.new()
    Lc = PIT[1] - Z_PILE
    for k in range(10):
        a = 2 * math.pi * k / 10
        bm_box(bm, (0.72 * math.cos(a), 0.72 * math.sin(a), Lc / 2), (0.07, 0.07, Lc))
    for zz in np.arange(0.5, Lc, 2.4):
        geom = bmesh.ops.create_circle(bm, cap_ends=False, segments=20, radius=0.74)
        ring = geom["verts"]
        for v in ring:
            v.co.z += zz
        ex = bmesh.ops.extrude_edge_only(bm, edges=list({e for v in ring for e in v.link_edges}))
        for v in [e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.z += 0.06
    tw.cage = mesh_from_bm("cage", bm, steel_mat("rebar", (104, 66, 46), 0.65, 0.4), found)
    tw.cage.location = (HERO_X, CUT_Y, 0.0)
    # tremie pipe + hopper (pipe local: top at 2.5, long enough to reach the bottom)
    bm = bmesh.new()
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.16, radius2=0.16, depth=90.0)
    for v in geom["verts"]:
        v.co.z += 2.5 - 45.0
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.25, radius2=0.9, depth=1.4)
    for v in geom["verts"]:
        v.co.z += 3.2
    tw.tremie = mesh_from_bm("tremie", bm, J.flat("tremie", (78, 80, 84), 0.45, 0.6), found)
    tw.tremie.location = (HERO_X + 0.25, CUT_Y - 0.35, 0.0)
    # drilling rig on the ground behind the plane: crawler body, mast, kelly bar, auger
    ym = J.flat("rig_yellow", (186, 140, 30), 0.5, 0.2)
    dk = J.flat("rig_dark", (52, 54, 58), 0.5, 0.4)
    bm = bmesh.new(); bmd = bmesh.new()
    bm_box(bmd, (HERO_X - 1.6, CUT_Y + 8.0, 0.55), (1.0, 7.0, 1.1)); bm_box(bmd, (HERO_X + 1.6, CUT_Y + 8.0, 0.55), (1.0, 7.0, 1.1))
    bm_box(bm, (HERO_X, CUT_Y + 8.2, 1.9), (3.6, 5.6, 1.8)); bm_box(bm, (HERO_X + 1.0, CUT_Y + 5.8, 3.4), (1.5, 1.8, 1.6))
    bm_box(bm, (HERO_X, CUT_Y + 1.2, 15.0), (0.9, 0.9, 28.0))                       # mast
    bm_beam(bm, (HERO_X, CUT_Y + 6.0, 2.6), (HERO_X, CUT_Y + 1.4, 12.0), 0.4)        # raking strut
    bm_box(bm, (HERO_X, CUT_Y + 0.6, 29.2), (1.2, 2.4, 0.6))                       # crown sheave
    tw.rig_body = mesh_from_bm("rig_body", bm, ym, found)
    tw.rig_dark = mesh_from_bm("rig_tracks", bmd, dk, found)
    bm = bmesh.new()
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.22, radius2=0.22, depth=120.0)
    for v in geom["verts"]:
        v.co.z += 29.0 - 60.0
    tw.kelly = mesh_from_bm("kelly", bm, dk, found); tw.kelly.location = (HERO_X, CUT_Y, 0.0)
    # auger: flights as a twisted ribbon around a core, local z 0 = tip
    bm = bmesh.new()
    geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.25, radius2=0.25, depth=3.4)
    for v in geom["verts"]:
        v.co.z += 1.7
    for k in range(36):
        a0 = k * 0.5; z0 = 0.1 + k * 0.09
        p = (0.85 * math.cos(a0), 0.85 * math.sin(a0), z0); q = (0.25 * math.cos(a0), 0.25 * math.sin(a0), z0)
        bm_beam(bm, q, p, 0.12)
    tw.auger = mesh_from_bm("auger", bm, J.flat("auger", (96, 92, 86), 0.4, 0.7), found)
    tw.auger.location = (HERO_X, CUT_Y, 0.0)
    # friction arrows (orange, pointing up) beside the front-row piles, in front of the plane
    bm = bmesh.new()
    for x in PILE_XS:
        for s in (-1, 1):
            for z in np.arange(-36.0, -84.0, -6.0):
                ax = x + s * (PILE_R + 0.55)
                bm_box(bm, (ax, CUT_Y - 0.5, z - 0.9), (0.22, 0.22, 2.2))
                geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.5, radius2=0.0, depth=1.0)
                for v in geom["verts"]:
                    v.co += Vector((ax, CUT_Y - 0.5, z + 0.7))
    am = J.flat("grip_arrow", (232, 120, 30), 0.5, emit=(255, 120, 30), emit_str=1.2)
    tw.arrows = mesh_from_bm("arrows", bm, am, found)
    # ground markers (pile collars) on the site surface, every grid point behind the front row
    bm = bmesh.new()
    tw.markers = []
    for y in PILE_YS[1:]:
        for x in PILE_XS:
            geom = bmesh.ops.create_circle(bm, cap_ends=True, segments=14, radius=1.05)
            for v in geom["verts"]:
                v.co += Vector((x, y, 0.06))
    tw.marker = mesh_from_bm("markers", bm, J.flat("collar", (88, 86, 82), 0.8), found)
    # pile heads in the pit floor (interior piles), cylinders -30 .. -29.2
    bm = bmesh.new()
    for y in PILE_YS[1:]:
        for x in PILE_XS:
            geom = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=PILE_R, radius2=PILE_R, depth=0.9)
            for v in geom["verts"]:
                v.co += Vector((x, y, PIT[1] + 0.45))
    tw.heads = mesh_from_bm("pile_heads", bm, pile_m, found)
    # diaphragm walls (1.2 m) on the pit sides and back, 0 .. -40
    dw = conc_mat("dwall", (0.74, 0.72, 0.68), 3.0)
    bm = bmesh.new()
    P0 = PIT[0]
    for s in (-1, 1):
        bm_box(bm, (s * (P0 + 0.6), (CUT_Y - 0.04 + P0 + 1.2) / 2, -20.0), (1.2, P0 + 1.2 - CUT_Y + 0.04, 40.0))
    bm_box(bm, (0.0, P0 + 0.6, -20.0), (2 * P0, 1.2, 40.0))
    tw.dwall = mesh_from_bm("dwall", bm, dw, found)
    # spoil (soil inside the pit) is made by site22 with the soil material; excavators here
    tw.excav = [build_excavator(found, (-14.0, -6.0), 0.6), build_excavator(found, (16.0, 12.0), 3.4)]
    # raft rebar (2 layers) and raft
    bm = bmesh.new()
    for zz in (-29.0, -27.0):
        for x in np.arange(-P0 + 0.6, P0, 1.2):
            bm_box(bm, (x, (CUT_Y + P0) / 2, zz), (0.07, P0 - CUT_Y - 0.4, 0.07))
        for y in np.arange(CUT_Y + 0.3, P0, 1.2):
            bm_box(bm, (0.0, y, zz + 0.08), (2 * P0 - 0.4, 0.07, 0.07))
    tw.raftbar = mesh_from_bm("raft_rebar", bm, steel_mat("rebar2", (104, 66, 46), 0.65, 0.4), found)
    bm = bmesh.new()
    bm_box(bm, (0.0, (CUT_Y + P0) / 2, (Z_RAFT[1] - Z_RAFT[0]) / 2), (2 * P0, P0 - CUT_Y, Z_RAFT[1] - Z_RAFT[0]))
    tw.raft = mesh_from_bm("raft", bm, conc_mat("raft_conc", (0.98, 0.97, 0.94), 2.5), found)
    tw.raft.location.z = Z_RAFT[0]
    # basement slabs + columns (8.5 m grid, not inside the core)
    bm = bmesh.new()
    for z in B_LEVELS:
        bm_box(bm, (0.0, (CUT_Y + P0) / 2, z - 0.2), (2 * P0, P0 - CUT_Y, 0.4))
    tw.bslabs = mesh_from_bm("b_slabs", bm, conc, found)
    bm = bmesh.new()
    x0, x1, y0, y1 = CORE
    for x in np.arange(-34.0, 34.1, 8.5):
        for y in np.arange(CUT_Y + 2.0, P0 - 1.0, 8.5):
            if x0 - 1 < x < x1 + 1 and y0 - 1 < y < y1 + 1:
                continue
            bm_box(bm, (x, y, (Z_RAFT[1] + 0.0) / 2), (0.9, 0.9, -Z_RAFT[1]))
    tw.bcols = mesh_from_bm("b_cols", bm, conc, found)
    tw.gslab = J.box("ground_slab", (0.0, (CUT_Y + P0) / 2, -0.25), (2 * P0 + 2.4, P0 - CUT_Y + 1.2, 0.5),
                     E.pbr("plaza", "large_grey_tiles", scale=2.4, tint=(0.9, 0.9, 0.88), macro=0.2))
    tw.gslab.parent = found


def build_excavator(parent, xy, rz):
    ym = J.flat("exc_yellow", (184, 138, 30), 0.5, 0.2); dk = J.flat("exc_dark", (46, 48, 52), 0.6, 0.3)
    bm = bmesh.new(); bmd = bmesh.new()
    bm_box(bmd, (0, -1.2, 0.45), (4.2, 0.7, 0.9)); bm_box(bmd, (0, 1.2, 0.45), (4.2, 0.7, 0.9))
    bm_box(bm, (-0.3, 0.0, 1.5), (3.0, 2.6, 1.1)); bm_box(bm, (0.6, 0.7, 2.6), (1.2, 1.0, 1.3))
    bm_beam(bm, (0.9, -0.2, 2.0), (3.6, -0.2, 4.0), 0.45); bm_beam(bm, (3.6, -0.2, 4.0), (5.2, -0.2, 1.2), 0.35)
    bm_box(bmd, (5.3, -0.2, 0.8), (0.9, 1.0, 0.8))
    a = mesh_from_bm("exc_y", bm, ym); b = mesh_from_bm("exc_d", bmd, dk)
    e = J.link(bpy.data.objects.new("EXC", None)); e.parent = parent
    e.location = (xy[0], xy[1], 0.0); e.rotation_euler = (0, 0, rz)
    a.parent = e; b.parent = e
    return e


# ------------------------------------------------------------------------------------------------ animation
def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def core_top(t):
    """core concrete top (tower frame z) over time."""
    r0, r1 = T.T_REWIND
    b0, b1 = T.T_BASE
    c0, c1 = T.T_CLIMB
    g0, g1 = T.T_GROW
    top = Z_ROOF + 6.0
    if t < r0:
        return HUGE
    if t < r1:
        u = (t - r0) / (r1 - r0)
        return Z_TIP * (1 - u) ** 1.5 - 1.0
    if t < b0:
        return Z_RAFT[1] - 1.0
    if t < b1:
        return Z_RAFT[1] + (FH - Z_RAFT[1]) * _ease((t - b0) / (b1 - b0))
    z_c = FH
    if t < c1:
        dc = (c1 - c0) / 5.0
        if t < c0:
            return z_c
        i = min(4, int((t - c0) / dc)); s = (t - c0) - i * dc
        zi = z_c + i * FH
        return zi + FH * _ease((s - 0.55 * dc / 1.36) / (0.6 * dc / 1.36))
    z_g = z_c + 5 * FH
    if t < g0:
        return z_g
    if t < g1:
        u = (t - g0) / (g1 - g0)
        return z_g + (top - z_g) * (u ** 1.08)
    return HUGE


def rig_top(t):
    c0, c1 = T.T_CLIMB
    if c0 <= t < c1:
        dc = (c1 - c0) / 5.0
        i = min(4, int((t - c0) / dc)); s = (t - c0) - i * dc
        zi = FH + i * FH
        return zi + 3.5 + FH * _ease(s / (0.35 * dc / 1.36))
    ct = core_top(t)
    if ct > 1e4:
        return Z_ROOF + 9.5
    return max(ct, FH) + 3.5


def lag_top(t, floors, catch=1.6):
    """slab / facade cap: core top minus `floors` floors; after the growth it catches up to the top in `catch` s."""
    g0, g1 = T.T_GROW
    r0 = T.T_REWIND[0]
    if t < r0:
        return HUGE
    ct = core_top(t)
    if ct > 1e4:
        if t < g1 + catch:
            u = (t - g1) / catch
            a = Z_ROOF + 6.0 - floors * FH
            return a + (Z_PARA + 8.0 - a) * _ease(u)
        return HUGE
    return ct - floors * FH


def key_fn(o, fn, which="Cap", step=2, t0=0.0, t1=None):
    t1 = T.END if t1 is None else t1
    pts = []
    for f in range(T.fr(t0), T.fr(t1) + 1, step):
        pts.append((f, fn(f / T.FPS)))
    key_cap(o, pts, which)


def animate(tw):
    fr = T.fr
    # ---- above ground growth
    for o in (tw.core,):
        add_cap(o); key_fn(o, core_top)
    for o in (tw.slabs, tw.perim):
        add_cap(o); key_fn(o, lambda t: lag_top(t, T.SLAB_LAG))
    for o in (tw.facade, tw.facade_cut, tw.slot, tw.roofs):
        add_cap(o); key_fn(o, lambda t: lag_top(t, T.FACADE_LAG))
    add_cap(tw.spire)
    g1 = T.T_GROW[1]
    key_cap(tw.spire, [(0, HUGE), (fr(T.T_REWIND[0]), HUGE), (fr(T.T_REWIND[0]) + 2, Z_ROOF - 1), (fr(g1 + 1.4), Z_ROOF - 1),
                       (fr(g1 + 2.2), Z_TIP + 1), (fr(g1 + 2.3), HUGE)])
    # belt truss: present in the finished tower at the start, gone during construction, appears in T_BELT (flash)
    b0, b1 = T.T_BELT
    for i, o in enumerate(tw.belts):
        s0 = b0 + i * (b1 - b0 - 0.8) / (len(tw.belts) - 1)
        vis_keys(o, [(0, T.T_REWIND[0] + 0.3), (s0, T.END + 1)])
        add_cap(o)
        key_cap(o, [(fr(s0) - 1, BELT[0] - 0.5), (fr(s0) + 6, BELT[1] + 1.0)], "Cap")
        glow(o.data.materials[0], [(0, 0.0), (s0 - 0.05, 0.0), (s0 + 0.2, 3.0), (s0 + 1.6, 0.4), (T.T_SWAY1[0], 0.4), (T.T_SWAY1[0] + 0.6, 1.4),
                                   (T.T_SWAY1[1], 1.4), (T.T_CLOSE[0], 0.0)], (255, 110, 30))
    # perimeter columns glow during the damped sway ("semua kolom melawan bareng")
    pm = tw.perim.data.materials[0].copy(); tw.perim.data.materials[0] = pm
    s0, s1 = T.T_SWAY1
    nb = pm.node_tree.nodes["Principled BSDF"]
    nb.inputs["Emission Color"].default_value = (*lin((255, 140, 50)), 1)
    for t, s in ((0, 0.0), (s0 + 0.2, 0.0), (s0 + 1.0, 0.8), (s1, 0.8), (s1 + 0.8, 0.0)):
        nb.inputs["Emission Strength"].default_value = s
        nb.inputs["Emission Strength"].keyframe_insert("default_value", frame=fr(t))
    # curtain wall cutaway band opens bottom-up and closes again
    a, b = T.T_OPEN; c, d = T.T_CLOSE
    key_cap(tw.facade_cut, [(fr(a) - 1, -HUGE), (fr(a), OPEN[0] - 0.5), (fr(b), OPEN[1] + 0.5), (fr(c), OPEN[1] + 0.5), (fr(d), OPEN[0] - 0.5),
                            (fr(d) + 1, -HUGE)], "Low")
    # rig + crane follow the core
    vis_keys_tree(tw.rig, [(T.T_BASE[1] - 0.6, T.T_GROW[1] + 0.2)])
    vis_keys_tree(tw.crane, [(T.T_BASE[1] - 0.6, T.T_GROW[1] + 0.6)])
    for f in range(fr(T.T_BASE[0]), fr(T.T_GROW[1] + 1.0) + 1):
        t = f / T.FPS
        tw.rig.location = (0, 0, rig_top(t)); tw.rig.keyframe_insert("location", index=2, frame=f)
        ct = core_top(t)
        tw.crane.location = (0, 0, (Z_ROOF + 6.0 if ct > 1e4 else max(ct, FH)) + 14.0)
        tw.crane.keyframe_insert("location", index=2, frame=f)
    # ---- sink + tilt (problem demo) and sway (wind + quake), rotation about the axis facing the camera
    ax = np.array([0.6, 0.8, 0.0])
    tilt_deg, sink = 3.2, 9.0
    s0, s1 = T.T_SINK; r0, r1 = T.T_REWIND
    sw = sway_series()
    tw.sway = sw
    for f in range(T.NF):
        t = f / T.FPS
        th, dz = 0.0, 0.0
        if s0 <= t < r1:
            u = _ease((t - s0) / (s1 - s0)) * (1 - _ease((t - r0) / (r1 - r0)))
            th = math.radians(tilt_deg) * u ** 1.4; dz = -sink * u
        th += sw[f]
        tw.root.rotation_euler = (ax[0] * th, ax[1] * th, 0.0)
        tw.root.location = (0.0, 0.0, dz)
        tw.root.keyframe_insert("rotation_euler", frame=f); tw.root.keyframe_insert("location", index=2, frame=f)
    for fc in J.fcurves(tw.root.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def sway_series():
    """lean angle per frame (rad): gusts + a quake burst; without the belt (T_SWAY0) top ~12 m (exaggerated, ILUSTRASI),
    with the belt (T_SWAY1) the same push gives ~35 %."""
    out = np.zeros(T.NF)
    for (a, b), amp in ((T.T_SWAY0, 12.0), (T.T_SWAY1, 4.2)):
        for f in range(T.fr(a), min(T.NF, T.fr(b + 2.0))):
            t = f / T.FPS - a
            env = _ease(t / 1.2) * (1 - _ease((t - (b - a)) / 2.0))
            wind = math.sin(2 * math.pi * t / 2.6) * (0.75 + 0.25 * math.sin(2 * math.pi * t / 7.0))
            quake = 0.35 * math.sin(2 * math.pi * t / 0.55) * _ease((t - 3.4) / 0.4) * (1 - _ease((t - 5.6) / 0.6))
            out[f] += math.atan2(amp * env * (wind + quake), Z_ROOF)
    return out


def vis_keys_tree(o, spans):
    for c in [o] + list(o.children_recursive):
        if c.type == "MESH":
            vis_keys(c, spans)


def animate_found(tw):
    fr = T.fr
    yS = CUT_Y
    allcut = [T.T_CUT, T.T_CUT2]
    # front-row strips: grow downward (staggered) in T_PILES, then stay for the cut spans
    a, b = T.T_PILES
    rnd = random.Random(5)
    order = sorted(tw.strips, key=lambda o: rnd.random())
    for i, o in enumerate(order):
        st = a + i * (b - a - 1.2) / max(1, len(order) - 1)
        add_cap(o)
        zc = o.location.z
        key_cap(o, [(0, PIT[1] - zc + 0.01), (fr(st), PIT[1] - zc + 0.01), (fr(st + 1.2), Z_PILE - zc - 0.1)], "Low")
        vis_keys(o, allcut)
    # hero: slurry follows the auger down, then the concrete pushes it up; above -30 backfilled after the pour
    bo0, bo1 = T.T_BORE; p0, p1 = T.T_POUR
    zc = tw.slurry.location.z
    add_cap(tw.slurry)
    key_cap(tw.slurry, [(0, -zc + 0.01), (fr(bo0), -zc + 0.01), (fr(bo1), Z_PILE - zc - 0.05)], "Low")
    key_cap(tw.slurry, [(0, HUGE), (fr(p0), -zc + 0.02), (fr(p1), -zc + 0.02)], "Cap")
    vis_keys(tw.slurry, [(bo0, p1 + 0.3)])
    zc = tw.hero.location.z
    add_cap(tw.hero)
    key_cap(tw.hero, [(0, Z_PILE - zc - 0.01), (fr(p0), Z_PILE - zc - 0.01), (fr(p1), PIT[1] - zc + 0.01)], "Cap")
    vis_keys(tw.hero, [(p0, T.T_CUT[1]), T.T_CUT2])
    # slurry: concrete "pushes" it -> the slurry Low follows the concrete level during the pour
    zs = tw.slurry.location.z
    m = tw.slurry.modifiers["cap"]; sid = _sock(m.node_group, "Low")
    for f_, v in ((fr(p0), Z_PILE - zs - 0.05), (fr(p1), PIT[1] - zs - 0.05)):
        gn_set(m, sid, v); gn_key(tw.slurry, m, sid, f_)
    # auger + kelly: down in T_BORE, up again (quickly) before the cage
    au = tw.auger
    for t, z in ((0, 0.2), (bo0, 0.2), (bo1, Z_PILE + 0.2), (bo1 + 0.6, Z_PILE + 0.2), (T.T_CAGE[0] - 0.2, 2.0)):
        au.location.z = z; au.keyframe_insert("location", index=2, frame=fr(t))
    add_cap(tw.kelly)
    for t, z in ((0, 3.6), (bo0, 3.6), (bo1, Z_PILE + 3.6), (bo1 + 0.6, Z_PILE + 3.6), (T.T_CAGE[0] - 0.2, 5.4)):
        key_cap(tw.kelly, [(fr(t), z)], "Low")
    vis_keys(au, [(T.T_RIG[0], T.T_CAGE[0] - 0.1)]); vis_keys(tw.kelly, [(T.T_RIG[0], T.T_CAGE[0] - 0.1)])
    for o in (tw.rig_body, tw.rig_dark):
        vis_keys(o, [(T.T_RIG[0], T.T_PILES[0])])
    # cage: slides down from the rig (only the part below ground shows), hidden when the pour ends
    c0, c1 = T.T_CAGE
    Lc = PIT[1] - Z_PILE
    cg = tw.cage
    add_cap(cg)
    for t, zb in ((c0, 0.0), (c1, Z_PILE)):
        cg.location.z = zb; cg.keyframe_insert("location", index=2, frame=fr(t))
        key_cap(cg, [(fr(t), 0.3 - zb)], "Cap")
    vis_keys(cg, [(c0, p1 + 0.2)])
    # tremie: in the hole during the pour, rising with the concrete
    tr = tw.tremie
    for t, z in ((p0 - 0.4, 0.0), (p1, 0.0)):
        tr.location.z = z; tr.keyframe_insert("location", index=2, frame=fr(t))
    add_cap(tr)
    key_cap(tr, [(fr(p0), Z_PILE + 1.0), (fr(p1), PIT[1] + 1.0)], "Low")
    vis_keys(tr, [(p0 - 0.4, p1 + 0.3)])
    # friction arrows top -> bottom
    g0, g1 = T.T_GRIP
    add_cap(tw.arrows)
    key_cap(tw.arrows, [(0, 0.0), (fr(g0), -31.0), (fr(g0 + 3.4), Z_PILE - 1.0)], "Low")
    vis_keys(tw.arrows, [(g0, g1 + 1.0)])
    # collars (top view) appear with the piles, vanish when digging starts
    vis_keys(tw.marker, [(T.T_PILES[0] + 0.6, T.T_DIG[0])])
    add_cap(tw.marker, axis=(1, 0, 0))
    key_cap(tw.marker, [(fr(T.T_PILES[0] + 0.6), -31.0), (fr(T.T_PILES[1]), 31.0)], "Cap")
    vis_keys(tw.heads, [(T.T_DIG[1] - 0.3, T.T_RAFT[1])])
    # diaphragm walls grow down, stay for both cut spans
    d0, d1 = T.T_DWALL
    add_cap(tw.dwall)
    key_cap(tw.dwall, [(0, 0.5), (fr(d0), -0.5), (fr(d1), -40.5)], "Low")
    vis_keys(tw.dwall, [(d0, T.T_CUT[1]), T.T_CUT2])
    # excavators ride the spoil surface down
    k0, k1 = T.T_DIG
    for e in tw.excav:
        for t, z in ((k0, 0.0), (k1, PIT[1])):
            e.location.z = z; e.keyframe_insert("location", index=2, frame=fr(t))
        vis_keys_tree(e, [(d0, k1 + 0.8)])
    # raft rebar + raft
    vis_keys(tw.raftbar, [(T.T_RAFT_BAR[0], T.T_RAFT[1])])
    add_cap(tw.raftbar, axis=(0, 1, 0))
    key_cap(tw.raftbar, [(fr(T.T_RAFT_BAR[0]), -38.5), (fr(T.T_RAFT_BAR[1]), 38.5)], "Cap")
    for t, s_ in ((0, 0.01), (T.T_RAFT[0], 0.01), (T.T_RAFT[1], 1.0)):
        tw.raft.scale.z = s_; tw.raft.keyframe_insert("scale", index=2, frame=fr(t))
    vis_keys(tw.raft, [(T.T_RAFT[0], T.T_CUT[1]), T.T_CUT2])
    # basement floors + columns rise in T_BASE (with the core), ground slab at the end
    q0, q1 = T.T_BASE
    for o in (tw.bslabs, tw.bcols):
        add_cap(o)
        key_cap(o, [(0, Z_RAFT[1] - 0.5), (fr(q0), Z_RAFT[1] - 0.5), (fr(q1 - 0.6), 0.1)], "Cap")
        vis_keys(o, [(q0, T.T_CUT[1]), T.T_CUT2])
    vis_keys(tw.gslab, [(q1 - 0.6, T.T_CUT[1]), T.T_CUT2])
    # moving parts: linear location/scale keys so they match their (linear) cap keys
    for o in [tw.auger, tw.cage, tw.tremie, tw.raft] + tw.excav:
        for fc in J.fcurves(o.animation_data.action):
            if fc.data_path in ("location", "scale"):
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
