"""#18 Panama: Gatun Locks (1914): walls, floors, miter gates, chamber water, mules + rails, lamp posts, control
house + flag pole, cutaway of the east wall of the east lane chamber 0 (culvert, valve, flowing water). Agua Clara
locks (2016) with water-saving basins. Everything grows out of the excavation in T_LOCKS (Geometry Nodes cap)."""
import math, random
import bpy, bmesh
import numpy as np
import jkt_lib as J
import tl18 as T
from util18 import NB, new_mat, lin, rgba, flat, coll, to_col, key_series, vis_keys, socket_keys, fr

LX = T.LANE_X
HW = T.W_CH / 2


# ------------------------------------------------------------------ geometry-nodes cap (z = min(z, cap + noise))
def add_cap_mod(o, keys, noise=0.0, interp="BEZIER", floor_attr=None):
    ng = bpy.data.node_groups.new(f"cap_{o.name}", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    cv = N.new("ShaderNodeValue"); cv.name = "capval"
    pos = N.new("GeometryNodeInputPosition")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sp.inputs[0])
    lim = cv.outputs[0]
    if noise:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.04; nz.inputs["Detail"].default_value = 3
        L.new(pos.outputs[0], nz.inputs["Vector"])
        ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = noise * 2
        L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(cv.outputs[0], ad.inputs[2])
        sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = noise
        L.new(ad.outputs[0], sub.inputs[0]); lim = sub.outputs[0]
    mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"
    L.new(sp.outputs["Z"], mn.inputs[0]); L.new(lim, mn.inputs[1])
    zout = mn.outputs[0]
    if floor_attr:
        na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = floor_attr
        mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
        L.new(zout, mx.inputs[0]); L.new(na.outputs[0], mx.inputs[1]); zout = mx.outputs[0]
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(sp.outputs["X"], cb.inputs[0]); L.new(sp.outputs["Y"], cb.inputs[1]); L.new(zout, cb.inputs[2])
    st = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs["Geometry"], st.inputs["Geometry"]); L.new(cb.outputs[0], st.inputs["Position"])
    L.new(st.outputs["Geometry"], go.inputs["Geometry"])
    # world-space: the modifier works in object space, so objects using it keep identity transforms
    socket_keys(cv.outputs[0], keys, interp)
    m = o.modifiers.new("cap", "NODES"); m.node_group = ng
    return ng


def grow_keys(extra=()):
    k = [(0, 80.0), (T.T_PAST - 0.05, 80.0), (T.T_PAST, -30.0), (T.T_LOCKS[0], -30.0), (T.T_LOCKS[1], 80.0)]
    return k + list(extra)


# ------------------------------------------------------------------ materials
_MAT = {}


def concrete(name, stain_z=None, tint=(0.66, 0.64, 0.60)):
    """old poured concrete (box-mapped photo texture), darker + greenish below the high-water line."""
    if name in _MAT:
        return _MAT[name]
    from env_ph import pbr
    m = pbr(name, "concrete_wall_008", scale=6.0, tint=tint, macro=0.3, box=True)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    if stain_z is not None:
        lk = [l for l in L if l.to_socket == b.inputs["Base Color"]][0]
        src = lk.from_socket; L.remove(lk)
        g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], sp.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = stain_z + 0.4; mr.inputs["From Max"].default_value = stain_z - 0.6
        L.new(sp.outputs["Z"], mr.inputs["Value"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; L.new(g.outputs["Position"], nz.inputs["Vector"])
        mx0 = N.new("ShaderNodeMix"); mx0.data_type = "RGBA"; mx0.inputs[6].default_value = rgba((70, 74, 58)); mx0.inputs[7].default_value = rgba((96, 96, 80))
        L.new(nz.outputs["Fac"], mx0.inputs["Factor"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        L.new(mr.outputs["Result"], mx.inputs["Factor"]); L.new(src, mx.inputs[6]); L.new(mx0.outputs[2], mx.inputs[7])
        mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.inputs["Factor"].default_value = 1.0; mx2.blend_type = "MULTIPLY"
        L.new(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = (2.2, 2.2, 2.2, 1)
        # keep the dry part as is, the wet part darker/greener
        sw = N.new("ShaderNodeMix"); sw.data_type = "RGBA"
        L.new(mr.outputs["Result"], sw.inputs["Factor"]); L.new(src, sw.inputs[6]); L.new(mx2.outputs[2], sw.inputs[7])
        L.new(sw.outputs[2], b.inputs["Base Color"])
    _MAT[name] = m
    return m


def steel(name="gate_steel"):
    if name in _MAT:
        return _MAT[name]
    from env_ph import pbr
    m = pbr(name, "rusty_metal_02", scale=4.0, tint=(0.42, 0.42, 0.42), macro=0.2, box=True)
    _MAT[name] = m
    return m


# ------------------------------------------------------------------ helpers
def bx(name, x0, x1, y0, y1, z0, z1, mat=None):
    return J.box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat)


def apply_transform(o):
    me = o.data
    me.transform(o.matrix_basis.copy())  # matrix_basis follows loc/rot/scale at once (matrix_world waits for a depsgraph update)
    o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1)


def merge(objs, name):
    """join boxes into one mesh object (identity transform) so one cap modifier serves them all."""
    for o in objs:
        apply_transform(o)
    ctx = bpy.context
    for o in ctx.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = ctx.view_layer.objects.active
    o.name = name
    return o


# ------------------------------------------------------------------ old locks
def walls(col):
    out = []
    bot = -16.0
    for k in range(3):
        n, s, c = T.ch_y(k)
        top = T.wall_top(k)
        cm = concrete(f"conc{k}", stain_z=T.LEV[k + 1])
        fz = T.floor_z(k)
        # west outer, centre, east outer (chamber 0 east: built in the cutaway)
        parts = [bx(f"wW{k}", -T.X_OUT, -T.X_OUT + T.SW, s, n, bot, top, cm),
                 bx(f"wC{k}", -T.CW / 2, T.CW / 2, s, n, bot, top, cm)]
        if k == 0:
            parts += [bx("wE0a", T.X_OUT - T.SW, T.X_OUT, s, 200.0, bot, top, cm),
                      bx("wE0b", T.X_OUT - T.SW, T.X_OUT, 440.0, n, bot, top, cm)]
        else:
            parts += [bx(f"wE{k}", T.X_OUT - T.SW, T.X_OUT, s, n, bot, top, cm)]
        # floors
        for ln in ("W", "E"):
            cx = LX[ln]
            parts.append(bx(f"fl{ln}{k}", cx - HW - 0.2, cx + HW + 0.2, s, n, bot, fz, cm))
        out += parts
    # gate sills / gate blocks: walls a bit higher + wider at each gate line
    for j in range(4):
        y = T.gate_y(j)
        top = T.wall_top(min(j, 2)) + 0.4
        cm = concrete(f"conc{min(j, 2)}", stain_z=T.LEV[min(j, 2) + 1])
        for (x0, x1) in ((-T.X_OUT - 2, -T.X_OUT + T.SW), (-T.CW / 2 - 0.0, T.CW / 2 + 0.0), (T.X_OUT - T.SW, T.X_OUT + 2)):
            out.append(bx(f"gb{j}_{x0:.0f}", x0, x1, y - 9, y + 9, bot, top, cm))
    # approach walls: sea side centre guide wall + flared side walls; lake side long guide wall
    ca = concrete("conc_app", stain_z=1.2)
    out.append(bx("guideN", -3.0, 3.0, T.Y0, T.Y0 + 330, -14, 3.2, ca))
    out.append(bx("guideNW", -T.X_OUT, -T.X_OUT + 6, T.Y0, T.Y0 + 90, -14, 3.2, ca))
    out.append(bx("guideNE", T.X_OUT - 6, T.X_OUT, T.Y0, T.Y0 + 90, -14, 3.2, ca))
    cl = concrete("conc_lake", stain_z=26.0)
    out.append(bx("guideS", -3.0, 3.0, -T.Y0 - 520, -T.Y0, 6, 28.4, cl))
    out.append(bx("guideSW", -T.X_OUT, -T.X_OUT + 6, -T.Y0 - 80, -T.Y0, 6, 28.4, cl))
    out.append(bx("guideSE", T.X_OUT - 6, T.X_OUT, -T.Y0 - 80, -T.Y0, 6, 28.4, cl))
    o = merge(out, "locks_walls")
    add_cap_mod(o, grow_keys())
    to_col([o], col)
    return o


def cutaway(col):
    """east wall of the east lane, chamber 0, y 200..440: inner half (with a half-pipe groove = the culvert) stays,
    the outer half + the earth fill beside it sink in T_REVEAL and come back in T_CLOSE."""
    cm = concrete("conc0", stain_z=T.LEV[1])
    x_in, x_out = T.X_OUT - T.SW, T.X_OUT
    xc = (x_in + x_out) / 2                       # culvert centre line
    zc, r = T.floor_z(0) + 3.6, 2.75
    y0, y1 = 200.0, 440.0
    inner = bx("cw_inner", x_in, xc, y0, y1, -16.0, T.wall_top(0), cm)
    c1 = J.cyl("cw_cut1", (xc, (y0 + y1) / 2, zc), r, (y1 - y0) + 2, verts=32, rot=(math.pi / 2, 0, 0))
    J.boolean_diff(inner, [c1])
    outer = bx("cw_outer", xc, x_out, y0, y1, -16.0, T.wall_top(0), cm)
    c2 = J.cyl("cw_cut2", (xc, (y0 + y1) / 2, zc), r, (y1 - y0) + 2, verts=32, rot=(math.pi / 2, 0, 0))
    J.boolean_diff(outer, [c2])
    fill = bx("cw_fill", x_out, 95.0, y0, y1, -14.0, T.PAD[0], bpy.data.materials.get("ground"))
    for o in (inner, outer, fill):
        apply_transform(o)
    a, b = T.T_REVEAL; c, d = T.T_CLOSE
    add_cap_mod(inner, grow_keys())
    add_cap_mod(outer, grow_keys([(a, 80.0), (b, -16.0), (c, -16.0), (d, 80.0)]))
    add_cap_mod(fill, grow_keys([(a, 80.0), (b, -14.0), (c, -14.0), (d, 80.0)]))
    # culvert water (full tube, its outer half shows when the wall is opened) with streaks moving north
    wm, nb = new_mat("culvert_water"); bs = nb.bsdf()
    P, X, Y, Z = nb.pos()
    off = nb.value("flowoff", [(0, 0.0), (T.T_FLOW[0], 0.0), (T.T_FLOW[0] + 1.0, 4.0), (T.T_FLOW[1] - 1.0, 150.0), (T.T_FLOW[1], 154.0)])
    q = nb.vec(nb.math("MULTIPLY", X, 1.0), nb.math("MULTIPLY", nb.math("SUBTRACT", Y, off), 0.12), nb.math("MULTIPLY", Z, 1.0))
    st = nb.noise(q, 0.9, 4)
    col_ = nb.mix(nb.mr(st, 0.45, 0.7), rgba((34, 62, 66)), rgba((96, 128, 124)))
    nb.set(bs.inputs["Base Color"], col_); nb.set(bs.inputs["Roughness"], 0.35)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; nb.set(bp.inputs["Height"], st)
    nb.set(bs.inputs["Normal"], bp.outputs["Normal"])
    wt = J.cyl("culvert_water", (xc, (y0 + y1) / 2 - 20, zc), r - 0.12, (y1 - y0) + 40, wm, verts=32, rot=(math.pi / 2, 0, 0))
    apply_transform(wt)
    add_cap_mod(wt, grow_keys())
    # valve: a steel gate in the culvert at the south end of the opening, rises in T_VALVE
    vm = steel()
    valve = bx("valve", xc - r - 0.3, xc + r + 0.3, y0 + 6, y0 + 7.4, zc - r - 0.3, zc + r + 0.3, vm)
    key_series(valve, "location", [(0, 0.0), (T.T_VALVE[0], 0.0), (T.T_VALVE[1], 2 * r + 0.4)], index=2, interp="BEZIER")
    stem = J.cyl("valve_stem", (xc, y0 + 6.7, zc + 8), 0.35, 16, vm, verts=10)
    key_series(stem, "location", [(0, zc + 8), (T.T_VALVE[0], zc + 8), (T.T_VALVE[1], zc + 8 + 2 * r + 0.4)], index=2, interp="BEZIER")
    for o in (valve, stem):
        vis_keys(o, [(T.T_REVEAL[0], T.T_CLOSE[1])])
    to_col([inner, outer, fill, wt, valve, stem], col)
    return {"culvert": (xc, (y0 + y1) / 2, zc), "valve": (xc, y0 + 6.7, zc)}


# ------------------------------------------------------------------ miter gates
GATE_OPEN = {("E", 0): [(0, 0.0), (T.T_LOCKS[1], 0.0), (T.T_LOCKS[1] + 0.1, 1.0), (T.T_GATE0[0], 1.0), (T.T_GATE0[1], 0.0)],
             ("E", 3): [(0, 0.0), (T.T_OPEN[0], 0.0), (T.T_OPEN[1], 1.0)]}


def gates(col):
    sm = steel()
    walk = flat("gate_walk", (60, 62, 60), 0.7)
    out = []
    ang = math.atan2(5.6, HW)
    Lf = math.hypot(HW, 5.6) + 0.5
    for ln, cx in LX.items():
        for j in range(4):
            y = T.gate_y(j)
            top = (T.LEV[j + 1] if j < 3 else T.LEV[3]) + 1.2
            botz = -13.0 if j == 0 else T.floor_z(j - 1)
            for side in (-1, 1):
                hx = cx + side * (HW + 1.2)                 # hinge in the wall recess: an open leaf sits in the wall
                me_o = bx(f"gate{ln}{j}{side}", 0.0, Lf + 1.2, -1.05, 1.05, botz, top, sm)
                # walkway + rail on top
                w = bx(f"gwalk{ln}{j}{side}", 0.0, Lf + 1.2, -0.9, 0.9, top, top + 0.15, walk)
                r1 = bx(f"grail{ln}{j}{side}", 0.0, Lf + 1.2, 0.8, 0.88, top + 0.15, top + 1.2, walk)
                for o in (me_o, w, r1):
                    apply_transform(o)                       # mesh in hinge-local coords, origin at the hinge, z = world z
                for o in (w, r1):
                    o.parent = me_o
                me_o.location = (hx, y, 0.0)
                # closed: tip points to the lane centre and upstream (south, -y); open: swung upstream along the wall
                closed = -ang if side < 0 else math.pi + ang
                opened = -math.pi / 2 if side < 0 else 1.5 * math.pi
                me_o.rotation_euler = (0, 0, closed)
                keys = GATE_OPEN.get((ln, j))
                if keys:
                    key_series(me_o, "rotation_euler", [(t, closed + (opened - closed) * v) for t, v in keys], index=2, interp="BEZIER")
                for o in (me_o, w, r1):
                    vis_keys(o, [(0, T.T_PAST), (T.T_LOCKS[0], T.END + 1)])
                    add_cap_mod(o, grow_keys())
                out += [me_o, w, r1]
    to_col(out, col)
    return out


# ------------------------------------------------------------------ chamber water
def level_keys(ln, k):
    """water level of a chamber over time (after the initial fill)."""
    lo, hi = T.LEV[k], T.LEV[k + 1]
    if (ln, k) == ("W", 1):        # hook: ship D rises; later it goes down again
        return [(0, lo), (0.6, lo), (8.6, hi), (T.T_DOWN[0], hi), (T.T_DOWN[1], lo)]
    if (ln, k) == ("E", 0):
        return [(0, lo), (T.T_RISE[0], lo), (T.T_RISE[1], hi)]
    if k == 2:
        return [(0, hi)]
    if (ln, k) == ("E", 1):
        return [(0, hi)]
    return [(0, lo)]


def chamber_level(ln, k, t):
    return T.interp(level_keys(ln, k), t)


def chamber_water(col):
    import terrain18 as TR
    wm = TR.water_mat("lockwater", (44, 64, 60), 0.6)
    bm_ = TR.water_mat("lockwater_E0", (44, 64, 60), 0.6, boil_keys=[(0, 0.0), (T.T_RISE[0] - 0.8, 0.0), (T.T_RISE[0] + 0.6, 1.0),
                                                                  (T.T_RISE[1] - 1.0, 0.7), (T.T_RISE[1] + 0.8, 0.0)])
    out = []
    for ln, cx in LX.items():
        for k in range(3):
            n, s, c = T.ch_y(k)
            m = bm_ if (ln, k) == ("E", 0) else wm
            o = bx(f"cw{ln}{k}", cx - HW, cx + HW, s + 1.2, n - 1.2, -0.05, 0.0, m)
            keys = level_keys(ln, k)
            fl = T.floor_z(k)
            a, b = T.T_FILL0
            v_end = T.interp(keys, b)
            z = [(t, v) for t, v in keys if t < T.T_PAST] + [(T.T_PAST, fl), (a, fl), (b, v_end)] + [(t, v) for t, v in keys if t > b]
            z.sort()
            key_series(o, "location", z, index=2, interp="LINEAR")
            vis_keys(o, [(0, T.T_PAST), (a, T.END + 1)])
            out.append(o)
    to_col(out, col)
    return out


# ------------------------------------------------------------------ mules, rails, lamps, control house
def mule_parts(name):
    body = flat("mule_body", (150, 152, 148), 0.45, 0.4)
    dark = flat("mule_dark", (26, 28, 30), 0.5)
    glass = flat("mule_glass", (30, 40, 46), 0.15)
    yel = flat("mule_yellow", (170, 140, 40), 0.5)
    ps = [bx(f"{name}_b", -1.6, 1.6, -6.5, 6.5, 0.9, 3.6, body),
          bx(f"{name}_cabF", -1.5, 1.5, 4.6, 6.6, 3.6, 4.8, body), bx(f"{name}_cabR", -1.5, 1.5, -6.6, -4.6, 3.6, 4.8, body),
          bx(f"{name}_wF", -1.52, 1.52, 4.9, 6.62, 3.9, 4.6, glass), bx(f"{name}_wR", -1.52, 1.52, -6.62, -4.9, 3.9, 4.6, glass),
          bx(f"{name}_ch", -1.4, 1.4, -6.0, 6.0, 0.25, 0.9, dark), bx(f"{name}_st", -1.62, 1.62, -6.52, 6.52, 1.6, 1.8, yel),
          J.cyl(f"{name}_dr", (0, 0, 4.0), 0.9, 0.8, dark, verts=16)]
    o = merge(ps, name)
    return o


def mule_lib():
    c = bpy.data.collections.new("lib_mule"); bpy.context.scene.collection.children.link(c)
    o = mule_parts("mule_src")
    to_col([o], c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


TRACK_X = {"W": (-T.X_OUT + 11.0, -4.6), "E": (4.6, T.X_OUT - 11.0)}     # outer track over the inner half of the wall (cutaway)


def rails(col):
    rm = flat("rail", (54, 50, 46), 0.5, 0.6)
    out = []
    for k in range(3):
        n, s, c = T.ch_y(k)
        z = T.wall_top(k)
        for x in TRACK_X["W"] + TRACK_X["E"]:
            for dx in (-0.75, 0.75):
                out.append(bx(f"rail{k}{x:.0f}{dx}", x + dx - 0.06, x + dx + 0.06, s + 9, n - 9, z, z + 0.16, rm))
    o = merge(out, "rails")
    add_cap_mod(o, grow_keys())
    to_col([o], col)
    # lamp posts
    lm = flat("lamp_pole", (90, 92, 92), 0.5, 0.5)
    lamps = []
    for k in range(3):
        n, s, c = T.ch_y(k)
        z = T.wall_top(k)
        for y in np.arange(s + 30, n - 20, 45.0):
            for x in (-T.X_OUT + 2.0, T.X_OUT - 2.0, 0.0):
                if k == 0 and x > 50 and 190 < y < 450:
                    continue                                   # cutaway section
                p = J.cyl(f"lp{k}{x:.0f}{y:.0f}", (x, y, z + 6.0), 0.18, 12.0, lm, verts=8)
                h = bx(f"lh{k}{x:.0f}{y:.0f}", x - 0.4, x + 0.4, y - 0.9, y + 0.9, z + 11.6, z + 12.1, lm)
                lamps += [p, h]
    lo = merge(lamps, "lamps")
    add_cap_mod(lo, grow_keys())
    to_col([lo], col)


def control_house(col):
    cx, cy = T.CTRL
    z = T.wall_top(1)
    cream = flat("ctrl_wall", (156, 150, 134), 0.8)
    roof = flat("ctrl_roof", (120, 58, 40), 0.75)
    win = flat("ctrl_win", (36, 42, 46), 0.2)
    ps = [bx("ch_body", cx - 7, cx + 7, cy - 22, cy + 22, z, z + 9.5, cream),
          bx("ch_roof", cx - 8, cx + 8, cy - 23, cy + 23, z + 9.5, z + 10.6, roof)]
    for yy in np.arange(cy - 19, cy + 20, 4.2):
        for zz in (z + 2.0, z + 6.0):
            ps.append(bx(f"chw{yy:.0f}{zz:.0f}", cx - 7.05, cx + 7.05, yy - 1.0, yy + 1.0, zz, zz + 2.0, win))
    o = merge(ps, "control_house")
    add_cap_mod(o, grow_keys())
    pole = J.cyl("flagpole", (cx, cy + 10, z + 10.6 + 12), 0.2, 24, flat("pole", (120, 120, 118), 0.4, 0.6), verts=10)
    vis_keys(pole, [(0, T.T_PAST), (T.T_LOCKS[1], T.END + 1)])
    to_col([o, pole], col)
    return (cx, cy + 10, z + 10.6 + 24)


# ------------------------------------------------------------------ Agua Clara (2016)
def new_locks(col):
    cm = concrete("conc_new", stain_z=None, tint=(0.70, 0.69, 0.66))
    out = []
    x0, x1 = T.NX - T.NW / 2, T.NX + T.NW / 2
    for k in range(3):
        n = T.NY0 - k * T.NL; s = n - T.NL
        top = T.LEV[k + 1] + 3.0
        fz = T.LEV[k] - 18.0
        out += [bx(f"nW{k}", x0 - T.NSW, x0, s, n, -24, top, cm), bx(f"nE{k}", x1, x1 + T.NSW, s, n, -24, top, cm),
                bx(f"nF{k}", x0, x1, s, n, -24, fz, cm)]
        # three water-saving basins per chamber, stepping down eastwards
        for j in range(3):
            bx0 = T.BAS_X[0] + j * 34.0; bx1 = bx0 + 32.0
            lvl = T.LEV[k] + (3 - j) * T.LEV[1] / 4.0
            bt = lvl + 2.0
            out += [bx(f"bw{k}{j}a", bx0, bx1, s + 20, s + 22, lvl - 7, bt, cm), bx(f"bw{k}{j}b", bx0, bx1, n - 22, n - 20, lvl - 7, bt, cm),
                    bx(f"bw{k}{j}c", bx0, bx0 + 2, s + 20, n - 20, lvl - 7, bt, cm), bx(f"bw{k}{j}d", bx1 - 2, bx1, s + 20, n - 20, lvl - 7, bt, cm),
                    bx(f"bw{k}{j}f", bx0, bx1, s + 20, n - 20, lvl - 8, lvl - 6, cm)]
    for j in range(4):
        y = T.NY0 - j * T.NL
        top = T.LEV[min(j, 2) + 1] + 3.4
        out.append(bx(f"ngb{j}", x0 - T.NSW - 3, x1 + T.NSW + 3, y - 14, y + 14, -24, top if j < 3 else 29.4, cm))
    o = merge(out, "newlocks")
    to_col([o], col)
    import terrain18 as TR
    wm = bpy.data.materials.get("lockwater") or TR.water_mat("lockwater", (44, 64, 60), 0.6)
    ws = []
    for k in range(3):
        n = T.NY0 - k * T.NL; s = n - T.NL
        lvl = T.LEV[k + 1] if k == 1 else (T.LEV[k] if k == 0 else T.LEV[3])
        ws.append(bx(f"nwat{k}", x0, x1, s + 14, n - 14, lvl - 0.05, lvl, wm))
        for j in range(3):
            bx0 = T.BAS_X[0] + j * 34.0
            lv = T.LEV[k] + (3 - j) * T.LEV[1] / 4.0 - (1.5 if k != 1 else -1.0)
            ws.append(bx(f"bwat{k}{j}", bx0 + 2, bx0 + 30, s + 22, n - 22, lv - 0.05, lv, wm))
    # rolling gates (closed), dark steel blocks in the gate niches
    sm = steel()
    for j in range(4):
        y = T.NY0 - j * T.NL
        top = T.LEV[min(j, 2) + 1] + 2.4 if j < 3 else 28.4
        ws.append(bx(f"rgate{j}", x0, x1, y - 5, y + 5, -10 if j == 0 else T.LEV[j - 1] - 18, top, sm))
    to_col(ws, col)
    a, b = T.T_NEWGROW
    gk = [(0, 80.0), (T.T_PAST - 0.05, 80.0), (T.T_PAST, -30.0), (a, -30.0), (b, 80.0)]
    add_cap_mod(o, gk)
    vis_keys(o, [(0, T.T_PAST), (a, T.END + 1)])
    for x in ws:
        if x.name.startswith("rgate"):
            apply_transform(x); add_cap_mod(x, gk)
            vis_keys(x, [(0, T.T_PAST), (a, T.END + 1)])
        else:
            z0 = x.location.z
            key_series(x, "location", [(0, z0), (T.T_PAST, z0 - 30), (b, z0 - 30), (b + 1.6, z0)], index=2)
            vis_keys(x, [(0, T.T_PAST), (b, T.END + 1)])
    return o


def outlet(col):
    """discharge at the sea end of the old locks: a boiling, lighter patch on the sea while a chamber empties."""
    import terrain18 as TR
    a, b = T.T_DRAINOUT
    m = TR.water_mat("outlet", (40, 66, 70), 0.6, boil_keys=[(0, 0.0), (a, 0.0), (a + 1.2, 1.0), (b - 1.0, 1.0), (b + 0.6, 0.0)])
    o = bx("outlet", -T.X_OUT + 4, T.X_OUT - 4, T.Y0 + 6, T.Y0 + 170, -0.02, 0.03, m)
    to_col([o], col)                     # same colour as the sea when calm: always there
    return o


# ------------------------------------------------------------------ flags
def flag_image(kind, w=300, h=200):
    img = np.zeros((h, w, 4), np.float32); img[..., 3] = 1
    def c(rgb):
        return np.array([(v / 255.0) ** 2.2 for v in rgb], np.float32)
    WHT = c((214, 214, 208)); RED = c((178, 34, 40)); BLU = c((32, 52, 120))
    yy, xx = np.mgrid[0:h, 0:w]
    v = (h - 1 - yy) / h; u = xx / w          # v: 0 bottom .. 1 top
    if kind == "us":
        stripe = (np.floor(v * 13) % 2 == 0)
        img[..., :3] = np.where(stripe[..., None], RED, WHT)
        canton = (u < 0.4) & (v > 6 / 13)
        img[canton, :3] = BLU
        for i in range(9):
            for j in range(11 if i % 2 == 0 else 10):
                cx = 0.4 * (j + (1.0 if i % 2 == 0 else 1.5)) / 12.0 * w
                cy = h - (6 / 13 * h + (i + 1) / 10.0 * (7 / 13) * h)
                img[(np.hypot(xx - cx, (h - 1 - yy) - (h - cy)) < h * 0.012)] = (*WHT, 1)
    elif kind == "pa":
        img[..., :3] = WHT
        img[(u >= 0.5) & (v >= 0.5), :3] = RED
        img[(u < 0.5) & (v < 0.5), :3] = BLU
        def star(cx, cy, r, col_):
            ang = np.arctan2((h - 1 - yy) - cy, xx - cx); rr = np.hypot(xx - cx, (h - 1 - yy) - cy)
            k = np.cos(np.pi / 5) / np.cos((ang % (2 * np.pi / 5)) - np.pi / 5)
            img[rr < r * (0.45 + 0.55 * (k - np.cos(np.pi / 5)) / (1 - np.cos(np.pi / 5)))] = (*col_, 1)
        star(0.25 * w, 0.75 * h, 0.17 * h, BLU); star(0.75 * w, 0.25 * h, 0.17 * h, RED)
    elif kind == "fr":
        img[..., :3] = np.where((u < 1 / 3)[..., None], BLU, np.where((u < 2 / 3)[..., None], WHT, RED))
    im = bpy.data.images.new(f"flag_{kind}", w, h)
    im.pixels.foreach_set(img.ravel())
    im.pack()
    return im


def flag(name, kind, loc, size=(9.0, 6.0)):  # noqa
    m, nb = new_mat(f"flagm_{kind}")
    t = nb.N.new("ShaderNodeTexImage"); t.image = flag_image(kind)
    uv = nb.N.new("ShaderNodeTexCoord"); nb.set(t.inputs["Vector"], uv.outputs["UV"])
    nb.set(nb.bsdf().inputs["Base Color"], t.outputs["Color"]); nb.set(nb.bsdf().inputs["Roughness"], 0.8)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=12, size=1.0)
    o = bpy.context.active_object; o.name = name
    o.scale = (size[0], 1, size[1]); o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for v in o.data.vertices:
        v.co.x += size[0] / 2
    o.location = loc
    o.data.materials.append(m)
    wv = o.modifiers.new("wave", "WAVE"); wv.use_normal = False; wv.use_y = True; wv.use_x = False
    wv.height = 0.35; wv.width = 2.4; wv.speed = -0.12; wv.start_position_x = 0.0
    wv.narrowness = 1.2
    return o
