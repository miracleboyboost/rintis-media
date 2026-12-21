"""#18 Panama: the history sets (1881-1906) in the east hills: French bucket-ladder excavators + dump trains in the cut,
French camp (huts, hospital, flag, cemetery), mosquito swarms, American camp (houses with screened verandas, flag),
drainage ditch, workers. All visible only inside the history window."""
import math, random
import bpy
import numpy as np
import jkt_lib as J
import tl18 as T
import terrain18 as TR
from util18 import NB, new_mat, lin, rgba, flat, coll, to_col, key_series, vis_keys, socket_keys, fr
from locks18 import bx, merge, add_cap_mod, apply_transform

H0, H1 = T.T_PAST, T.T_DAM[0]          # history window


def hz(x, y, dug=True):
    return float(TR.height(np.array([x]), np.array([y]), dug=dug)[0])


def dig_val(t):
    return T.interp([(T.T_DIG[0], 0.0), (T.T_DIG[1], 1.0)], t)


def floor_keys(x, y):
    zn, zd = hz(x, y, dug=False), hz(x, y, dug=True)
    ts = np.linspace(T.T_DIG[0], T.T_DIG[1], 10)
    return [(H0, zn)] + [(float(t), zn + (zd - zn) * dig_val(t)) for t in ts]


# ------------------------------------------------------------------ materials
def rust_paint(name, paint):
    m, nb = new_mat(name); b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    r = nb.value("rust", [(0, 0.0), (T.T_RUST[0], 0.0), (T.T_RUST[1], 1.0)])
    n = nb.noise(P, 0.7, 5)
    patch = nb.math("MULTIPLY", nb.mr(n, 0.62, 0.40), r)
    rust = nb.mix(nb.noise(P, 3.0, 3), rgba((92, 46, 26)), rgba((124, 66, 34)))
    col = nb.mix(nb.math("MINIMUM", nb.math("ADD", patch, nb.math("MULTIPLY", r, 0.35)), 1.0), rgba(paint), rust)
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.7); nb.set(b.inputs["Metallic"], 0.3)
    return m


def wood(name, rgb=(112, 88, 62)):
    m, nb = new_mat(name); b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    w = nb.N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"; w.inputs["Scale"].default_value = 1.6
    w.inputs["Distortion"].default_value = 2.0; nb.set(w.inputs["Vector"], P)
    col = nb.mix(nb.mr(w.outputs["Fac"], 0.2, 0.9), rgba(tuple(int(c * 0.72) for c in rgb)), rgba(rgb))
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.85)
    return m


def tin_roof(name="tin_roof"):
    m, nb = new_mat(name); b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    w = nb.N.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 12.0; w.bands_direction = "X"
    tc = nb.N.new("ShaderNodeTexCoord"); nb.set(w.inputs["Vector"], tc.outputs["Object"])
    n = nb.noise(P, 0.4, 4)
    col = nb.mix(nb.mr(n, 0.4, 0.7), rgba((104, 100, 94)), rgba((116, 70, 44)))
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.6); nb.set(b.inputs["Metallic"], 0.4)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; nb.set(bp.inputs["Height"], w.outputs["Fac"])
    nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def screen_mat():
    """insect screen: fine dark mesh, you see the wall behind it dimly."""
    m, nb = new_mat("screen"); b = nb.bsdf()
    nb.set(b.inputs["Base Color"], rgba((40, 42, 42))); nb.set(b.inputs["Roughness"], 0.8)
    tr = nb.N.new("ShaderNodeBsdfTransparent")
    mx = nb.N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.72
    nb.L.new(tr.outputs[0], mx.inputs[1]); nb.L.new(b.outputs[0], mx.inputs[2])
    nb.L.new(mx.outputs[0], nb.out().inputs["Surface"])
    return m


# ------------------------------------------------------------------ simple shapes
def prism_roof(name, x0, x1, y0, y1, z0, h, mat, axis="y"):
    """gable roof, ridge along y (or x)."""
    if axis == "y":
        xm = (x0 + x1) / 2
        V = [(x0, y0, z0), (x1, y0, z0), (xm, y0, z0 + h), (x0, y1, z0), (x1, y1, z0), (xm, y1, z0 + h)]
    else:
        ym = (y0 + y1) / 2
        V = [(x0, y0, z0), (x0, y1, z0), (x0, ym, z0 + h), (x1, y0, z0), (x1, y1, z0), (x1, ym, z0 + h)]
    F = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    return J.mesh_obj(name, V, F, mat)


def hut(name, cx, cy, w, l, wall_h, stilt, wm, rm, rot90=False):
    z = hz(cx, cy)
    x0, x1, y0, y1 = (cx - w / 2, cx + w / 2, cy - l / 2, cy + l / 2) if not rot90 else (cx - l / 2, cx + l / 2, cy - w / 2, cy + w / 2)
    ps = []
    for sx in (x0 + 0.3, x1 - 0.3):
        for sy in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
            ps.append(bx(f"{name}_st{sx:.0f}{sy:.0f}", sx - 0.15, sx + 0.15, sy - 0.15, sy + 0.15, z - 1.0, z + stilt, wm))
    ps.append(bx(name + "_body", x0, x1, y0, y1, z + stilt, z + stilt + wall_h, wm))
    dark = flat("hut_win", (30, 28, 26), 0.8)
    ax = "y" if not rot90 else "x"
    n = int((l if not rot90 else l) / 3.2)
    for i in range(n):
        if not rot90:
            yy = y0 + (i + 0.5) * (y1 - y0) / n
            ps.append(bx(f"{name}_w{i}", x0 - 0.05, x1 + 0.05, yy - 0.5, yy + 0.5, z + stilt + 1.0, z + stilt + 2.1, dark))
        else:
            xx = x0 + (i + 0.5) * (x1 - x0) / n
            ps.append(bx(f"{name}_w{i}", xx - 0.5, xx + 0.5, y0 - 0.05, y1 + 0.05, z + stilt + 1.0, z + stilt + 2.1, dark))
    ps.append(prism_roof(name + "_roof", x0 - 0.7, x1 + 0.7, y0 - 0.5, y1 + 0.5, z + stilt + wall_h, (min(w, l) if True else w) * 0.32, rm, ax))
    return ps, z


# ------------------------------------------------------------------ French machines
def excavator_lib():
    paint = rust_paint("exc_paint", (46, 44, 40))
    wd = wood("exc_wood", (96, 76, 56))
    ps = [bx("ex_base", -3.0, 3.0, -5.0, 5.0, 0.6, 1.6, paint)]
    for sx in (-2.4, 2.4):
        for sy in (-3.6, 3.6):
            ps.append(J.cyl(f"ex_wh{sx}{sy}", (sx, sy, 0.55), 0.55, 0.3, paint, verts=14, rot=(0, math.pi / 2, 0)))
    ps.append(bx("ex_house", -2.6, 2.6, -4.4, 2.6, 1.6, 5.2, wd))
    ps.append(prism_roof("ex_roof", -3.0, 3.0, -4.8, 3.0, 5.2, 1.0, paint))
    ps.append(J.cyl("ex_boiler", (0.0, -2.0, 3.0), 1.0, 4.2, paint, verts=16, rot=(math.pi / 2, 0, 0)))
    ps.append(J.cyl("ex_stack", (0.0, -3.4, 7.6), 0.35, 5.0, paint, verts=12))
    # bucket ladder: from the house towards -x, up the slope
    Lb = 26.0; ang = math.radians(30)
    boom = bx("ex_boom", 0.0, Lb, -0.9, 0.9, -0.45, 0.45, paint)
    boom.location = (-2.6, 3.6, 2.4); boom.rotation_euler = (0, -ang, math.pi)
    ps.append(boom)
    for i in range(16):
        u = 1.2 + i * (Lb - 2.0) / 15
        b = bx(f"ex_bk{i}", -0.55, 0.55, -0.6, 0.6, -0.5, 0.5, paint)
        b.location = (-2.6 - u * math.cos(ang), 3.6, 2.4 + u * math.sin(ang) - 0.85)
        b.rotation_euler = (0, ang, 0)
        ps.append(b)
    # gantry holding the ladder
    g = bx("ex_gan", -0.25, 0.25, -0.25, 0.25, 0.0, 9.0, paint); g.location = (-1.0, 3.6, 1.6); g.rotation_euler = (0, -0.25, 0)
    ps.append(g)
    c = bpy.data.collections.new("lib_exc"); bpy.context.scene.collection.children.link(c)
    o = merge(ps, "exc_src"); to_col([o], c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


def train_lib():
    paint = rust_paint("loco_paint", (34, 34, 32))
    wd = wood("car_wood", (110, 86, 60))
    ps = [bx("lo_frame", -1.2, 1.2, -3.5, 3.5, 0.5, 1.0, paint),
          J.cyl("lo_boiler", (0, 0.6, 1.9), 0.75, 4.2, paint, verts=14, rot=(math.pi / 2, 0, 0)),
          J.cyl("lo_stack", (0, 2.5, 3.2), 0.22, 1.6, paint, verts=10),
          bx("lo_cab", -1.2, 1.2, -3.5, -1.6, 1.0, 3.4, paint)]
    for sy in (-2.4, 0.0, 2.4):
        for sx in (-0.9, 0.9):
            ps.append(J.cyl(f"lo_w{sx}{sy}", (sx, sy, 0.45), 0.45, 0.2, paint, verts=12, rot=(0, math.pi / 2, 0)))
    for k in range(6):
        y0 = -5.0 - k * 5.2
        ps.append(bx(f"car{k}_f", -1.1, 1.1, y0 - 4.4, y0, 0.5, 0.8, paint))
        V = [(-1.5, y0 - 4.3, 2.0), (1.5, y0 - 4.3, 2.0), (0.7, y0 - 4.3, 0.85), (-0.7, y0 - 4.3, 0.85),
             (-1.5, y0 - 0.1, 2.0), (1.5, y0 - 0.1, 2.0), (0.7, y0 - 0.1, 0.85), (-0.7, y0 - 0.1, 0.85)]
        F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 5, 6, 2)]
        ps.append(J.mesh_obj(f"car{k}_b", V, F, wd))
        ps.append(bx(f"car{k}_s", -1.3, 1.3, y0 - 4.1, y0 - 0.3, 1.2, 1.85, flat("spoil", (124, 96, 66), 0.95)))
        for sy in (y0 - 3.6, y0 - 0.8):
            for sx in (-0.8, 0.8):
                ps.append(J.cyl(f"car{k}_w{sx}{sy:.0f}", (sx, sy, 0.38), 0.38, 0.18, paint, verts=10, rot=(0, math.pi / 2, 0)))
    c = bpy.data.collections.new("lib_train"); bpy.context.scene.collection.children.link(c)
    o = merge(ps, "train_src"); to_col([o], c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


def inst(c, name, loc, rz, col):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = c
    e.location = loc; e.rotation_euler = (0, 0, rz); col.objects.link(e)
    return e


# ------------------------------------------------------------------ people
_LIB = {}


def crowd(kind):
    if kind in _LIB:
        return _LIB[kind]
    import people as P, mh_human as H
    hat = flat("straw_hat", (150, 128, 84), 0.9) if kind == "fr" else flat("campaign_hat", (112, 96, 66), 0.85)

    def mk(seed):
        def f(n, c):
            rnd = random.Random(seed)
            if kind == "fr":
                sh = rnd.choice([(0.42, 0.40, 0.36), (0.28, 0.30, 0.34), (0.38, 0.30, 0.22), (0.46, 0.44, 0.40)])
                tone = rnd.choice([(0.20, 0.11, 0.06), (0.26, 0.15, 0.085), (0.32, 0.19, 0.11)])
            else:
                sh = rnd.choice([(0.36, 0.33, 0.24), (0.30, 0.28, 0.22), (0.40, 0.38, 0.32)])
                tone = rnd.choice([(0.22, 0.12, 0.07), (0.34, 0.21, 0.13), (0.40, 0.26, 0.17)])
            h = rnd.uniform(1.62, 1.76)
            arm, parts = H.build_person(n, age=rnd.randint(20, 45), weight=rnd.uniform(0.3, 0.5), muscle=0.7, tone=tone,
                                        height=h, outfit="checked", shirt_color=sh, trouser_color=(0.10, 0.09, 0.08),
                                        tie=False, hair="black", collection=c)
            brim = J.cyl(n + "_brim", (0, 0.0, h - 0.06), 0.24, 0.015, hat, verts=20)
            crown = J.cyl(n + "_crown", (0, 0.0, h + 0.0), 0.115, 0.11, hat, verts=16)
            for o in (brim, crown):
                to_col([o], c)
            return arm, parts + [brim, crown]
        return f
    import people as P
    _LIB[kind] = P.crowd_lib([mk(s + (0 if kind == "fr" else 50)) for s in range(5)], prefix=f"wk{kind}")
    return _LIB[kind]


def people_at(kind, pts, col, rng, parent=None, seed=0):
    import people as P
    rnd = random.Random(seed)
    lib = crowd(kind)
    out = []
    for (x, y, z, rz) in pts:
        if parent is not None:
            e = P.place(lib, (x - parent.location.x, y - parent.location.y, 0.0), rz, rnd, col)
            e.parent = parent
        else:
            e = P.place(lib, (x, y, z), rz, rnd, col)
        vis_keys(e, rng)
        out.append(e)
    return out


# ------------------------------------------------------------------ mosquito swarm (Geometry Nodes points)
def swarm(name, center, size, count, dens_keys, col, amp=1.4, seed=0):
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); col.objects.link(o)
    ng = bpy.data.node_groups.new("swarm_" + name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    go = N.new("NodeGroupOutput")
    pts = N.new("GeometryNodePoints"); pts.inputs["Count"].default_value = count
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
    rv.inputs["Min"].default_value = (-1, -1, -1); rv.inputs["Max"].default_value = (1, 1, 1); rv.inputs["Seed"].default_value = seed
    # cluster: cube the random numbers -> denser core
    cube = N.new("ShaderNodeVectorMath"); cube.operation = "MULTIPLY"
    L.new(rv.outputs["Value"], cube.inputs[0]); L.new(rv.outputs["Value"], cube.inputs[1])
    cube2 = N.new("ShaderNodeVectorMath"); cube2.operation = "MULTIPLY"
    L.new(cube.outputs[0], cube2.inputs[0]); L.new(rv.outputs["Value"], cube2.inputs[1])
    mix = N.new("ShaderNodeVectorMath"); mix.operation = "ADD"
    sc1 = N.new("ShaderNodeVectorMath"); sc1.operation = "SCALE"; sc1.inputs["Scale"].default_value = 0.5
    L.new(cube2.outputs[0], sc1.inputs[0])
    sc2 = N.new("ShaderNodeVectorMath"); sc2.operation = "SCALE"; sc2.inputs["Scale"].default_value = 0.5
    L.new(rv.outputs["Value"], sc2.inputs[0])
    L.new(sc1.outputs[0], mix.inputs[0]); L.new(sc2.outputs[0], mix.inputs[1])
    sz = N.new("ShaderNodeVectorMath"); sz.operation = "MULTIPLY"; sz.inputs[1].default_value = size
    L.new(mix.outputs[0], sz.inputs[0])
    # jitter: 4D noise over time
    tv = N.new("ShaderNodeValue"); tv.name = "time"
    socket_keys(tv.outputs[0], [(0, 0.0), (T.END, T.END * 2.2)])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 0.9
    nz.inputs["Detail"].default_value = 1.0
    L.new(sz.outputs[0], nz.inputs["Vector"]); L.new(tv.outputs[0], nz.inputs["W"])
    off = N.new("ShaderNodeVectorMath"); off.operation = "SUBTRACT"; off.inputs[1].default_value = (0.5, 0.5, 0.5)
    L.new(nz.outputs["Color"], off.inputs[0])
    offs = N.new("ShaderNodeVectorMath"); offs.operation = "SCALE"; offs.inputs["Scale"].default_value = amp * 2
    L.new(off.outputs[0], offs.inputs[0])
    p1 = N.new("ShaderNodeVectorMath"); p1.operation = "ADD"; L.new(sz.outputs[0], p1.inputs[0]); L.new(offs.outputs[0], p1.inputs[1])
    p2 = N.new("ShaderNodeVectorMath"); p2.operation = "ADD"; p2.inputs[1].default_value = center
    L.new(p1.outputs[0], p2.inputs[0])
    L.new(p2.outputs[0], pts.inputs["Position"])
    pts.inputs["Radius"].default_value = 0.03
    # density (0..1) keyed
    dv = N.new("ShaderNodeValue"); dv.name = "density"
    socket_keys(dv.outputs[0], dens_keys)
    rv2 = N.new("FunctionNodeRandomValue"); rv2.data_type = "FLOAT"; rv2.inputs["Seed"].default_value = seed + 7
    cmp = N.new("ShaderNodeMath"); cmp.operation = "GREATER_THAN"
    L.new(rv2.outputs["Value"], cmp.inputs[0]); L.new(dv.outputs[0], cmp.inputs[1])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"
    L.new(pts.outputs[0], dl.inputs["Geometry"]); L.new(cmp.outputs[0], dl.inputs["Selection"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.028; ico.inputs["Subdivisions"].default_value = 1
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dl.outputs[0], iop.inputs["Points"]); L.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    # elongate a bit (body + legs read as a speck with a tail)
    iop.inputs["Scale"].default_value = (0.7, 1.9, 0.7)
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"; rr.inputs["Max"].default_value = (6.3, 6.3, 6.3)
    L.new(rr.outputs["Value"], iop.inputs["Rotation"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = flat("mosquito", (22, 20, 18), 0.7)
    L.new(iop.outputs[0], sm.inputs["Geometry"]); L.new(sm.outputs[0], go.inputs["Geometry"])
    m = o.modifiers.new("swarm", "NODES"); m.node_group = ng
    return o


# ------------------------------------------------------------------ build
def build(col):
    out = []
    # ---------- French machines in the cut (ride down with the dug floor, rust when abandoned)
    exc = excavator_lib(); trn = train_lib()
    machines = []
    for i, y in enumerate((-330.0, 210.0, 470.0)):
        x = T.CUT_X + 7.0
        e = inst(exc, f"exc{i}", (x, y, 0.0), 0.0, col)
        key_series(e, "location", floor_keys(x, y), index=2, interp="LINEAR")
        vis_keys(e, [(H0, H1)])
        machines.append(e)
    for i, (y0, y1) in enumerate(((-120.0, 40.0), (330.0, 380.0))):
        x = T.CUT_X + 13.0
        e = inst(trn, f"train{i}", (x, y0, 0.0), 0.0, col)
        fk = floor_keys(x, (y0 + y1) / 2)
        key_series(e, "location", fk, index=2, interp="LINEAR")
        key_series(e, "location", [(H0, y0), (T.T_DIG[0], y0), (T.T_DIG[1], y1)], index=1, interp="LINEAR")
        vis_keys(e, [(H0, H1)])
        machines.append(e)
    # rails along the cut floor (appear with the dug floor)
    rm = flat("rail_old", (58, 50, 44), 0.6, 0.5)
    rl = []
    for xr in (T.CUT_X + 12.25, T.CUT_X + 13.75, T.CUT_X + 6.25, T.CUT_X + 7.75):
        rl.append(bx(f"crail{xr:.0f}", xr - 0.05, xr + 0.05, T.CUT_Y[0] + 60, T.CUT_Y[1] - 20, T.CUT_BOT + 0.05, T.CUT_BOT + 0.2, rm))
    ro = merge(rl, "cut_rails"); vis_keys(ro, [(T.T_DIG[1] - 0.6, H1)]); out.append(ro)
    # workers around the machines (gone when the project collapses)
    rnd = random.Random(3)
    for i, e in enumerate(machines[:3]):
        x, y = e.location.x, e.location.y
        z0 = hz(x, y, dug=False)
        pts = [(x + rnd.uniform(-7, 6), y + rnd.uniform(-9, 9), z0, rnd.uniform(0, 6.28)) for _ in range(5)]
        people_at("fr", pts, col, [(H0, T.T_RUST[0])], parent=e, seed=i)
    # ---------- French camp: huts, hospital, flag, cemetery
    cx, cy = T.CAMP_F
    wm = wood("hut_wood", (126, 102, 74)); rf = tin_roof()
    hut_parts = []
    spots = [(-40, 30), (-22, 34), (-4, 30), (14, 34), (-40, 6), (-22, 8), (32, 22), (36, -2)]
    for i, (dx, dy) in enumerate(spots):
        ps, _ = hut(f"fhut{i}", cx + dx, cy + dy, 6.0, 11.0, 3.0, 1.0, wm, rf)
        hut_parts += ps
    ps, _ = hut("fhosp", cx - 6, cy - 14, 8.0, 34.0, 3.4, 1.2, wm, rf, rot90=True)
    hut_parts += ps
    fh = merge(hut_parts, "french_camp")
    zc = hz(cx, cy)
    add_cap_mod(fh, [(H0, zc - 3), (T.T_DIG[0], zc - 3), (T.T_DIG[0] + 3.0, zc + 30)], noise=0.0)
    vis_keys(fh, [(H0, H1)]); out.append(fh)
    pole = J.cyl("fpole", (cx + 4, cy + 18, zc + 6), 0.12, 12, flat("pole_wood", (90, 80, 64), 0.8), verts=8)
    vis_keys(pole, [(T.T_DIG[0] + 2, H1)]); out.append(pole)
    import locks18 as LK
    ff = LK.flag("flag_fr", "fr", (cx + 4.1, cy + 18, zc + 10.2), (2.7, 1.8))
    key_series(ff, "location", [(H0, zc + 10.2), (T.T_RUST[0], zc + 10.2), (T.T_RUST[1], zc + 0.6)], index=2, interp="BEZIER")
    vis_keys(ff, [(T.T_DIG[0] + 2.5, T.T_RUST[1])]); out.append(ff)
    # cemetery: rows of dark wooden crosses, row by row
    gx, gy = cx + 34, cy - 44
    cw = flat("cross_wood", (64, 50, 38), 0.85)
    nrow = 8
    for r in range(nrow):
        ps = []
        for k in range(14):
            x = gx - 16 + k * 2.4 + (0.6 if r % 2 else 0.0); y = gy + r * 2.8
            z = hz(x, y)
            ps.append(bx(f"cr{r}_{k}a", x - 0.07, x + 0.07, y - 0.05, y + 0.05, z - 0.2, z + 1.45, cw))
            ps.append(bx(f"cr{r}_{k}b", x - 0.42, x + 0.42, y - 0.05, y + 0.05, z + 0.95, z + 1.09, cw))
            ps.append(bx(f"cr{r}_{k}m", x - 0.35, x + 0.35, y - 0.9, y + 0.0, z - 0.1, z + 0.12, flat("grave_soil", (96, 76, 56), 0.95)))
        o = merge(ps, f"graves{r}")
        t = T.T_GRAVES[0] + r * (T.T_GRAVES[1] - T.T_GRAVES[0]) / nrow
        vis_keys(o, [(t, H1)]); out.append(o)
    # ---------- mosquitoes: swamp 1 (camera passes close at ~30 s), French camp (T_SICK), swamp 2 (until gone)
    s1x, s1y = T.SWAMP1[0], T.SWAMP1[1]
    import cam18
    cp, cg, _ = cam18.sample(30.3)
    dv = (cg - cp) / np.linalg.norm(cg - cp)
    c0 = cp + dv * 9.0
    out.append(swarm("mosq_cam", tuple(float(v) for v in c0), (5.0, 5.0, 2.4), 2600,
                     [(0, 0.0), (H0, 0.0), (H0 + 0.1, 1.0), (33.0, 1.0), (33.1, 0.0)], col, amp=1.1, seed=4))
    out.append(swarm("mosq1", (s1x - 46, s1y - 2, 2.6), (14, 10, 1.6), 9000, [(0, 0.0), (H0, 0.0), (H0 + 0.1, 1.0), (T.T_MOSQ_END - 1.0, 1.0), (T.T_MOSQ_END, 0.0)], col, seed=1))
    out.append(swarm("mosq_camp", (cx - 6, cy - 14, 4.0), (26, 14, 3.0), 14000,
                     [(0, 0.0), (T.T_SICK[0] - 1.0, 0.0), (T.T_SICK[0] + 1.0, 1.0), (T.T_SICK[1] + 2.0, 1.0), (T.T_RUST[1], 0.3), (T.T_MOSQ_END - 1.0, 0.3), (T.T_MOSQ_END, 0.0)], col, amp=2.2, seed=2))
    s2x, s2y = T.SWAMP2[0], T.SWAMP2[1]
    out.append(swarm("mosq2", (s2x, s2y, 3.0), (40, 26, 2.5), 16000,
                     [(0, 0.0), (H0, 0.0), (H0 + 0.1, 1.0), (T.T_DRAIN[0], 1.0), (T.T_MOSQ_END, 0.0)], col, amp=2.0, seed=3))
    # ---------- American camp: houses grow (time-lapse), screens go up, flag raised; drainage ditch
    ux, uy = T.CAMP_US
    wm2 = wood("us_wood", (150, 140, 118)); rf2 = flat("us_roof", (70, 74, 70), 0.6, 0.3)
    sm = screen_mat()
    houses = []; screens = []
    for i, (dx, dy) in enumerate([(-34, 22), (-10, 26), (14, 22), (-30, -6), (-6, -2), (18, -8)]):
        x, y = ux + dx, uy + dy
        z = hz(x, y)
        ps = []
        for sx in (x - 6.5, x + 6.5):
            for sy in (y - 5, y, y + 5):
                ps.append(bx(f"uh{i}st{sx:.0f}{sy:.0f}", sx - 0.15, sx + 0.15, sy - 0.15, sy + 0.15, z - 1.0, z + 1.4, wm2))
        ps.append(bx(f"uh{i}fl", x - 6.8, x + 6.8, y - 5.3, y + 5.3, z + 1.4, z + 1.7, wm2))
        ps.append(bx(f"uh{i}body", x - 4.2, x + 4.2, y - 3.2, y + 3.2, z + 1.7, z + 7.4, wm2))
        for k, xx in enumerate(np.linspace(x - 3, x + 3, 4)):
            for zz in (z + 2.7, z + 5.4):
                ps.append(bx(f"uh{i}w{k}{zz:.0f}", xx - 0.5, xx + 0.5, y - 3.25, y + 3.25, zz, zz + 1.2, flat("hut_win", (30, 28, 26), 0.8)))
        # veranda posts + roof
        for sx in np.linspace(x - 6.6, x + 6.6, 6):
            for sy in (y - 5.1, y + 5.1):
                ps.append(bx(f"uh{i}p{sx:.0f}{sy:.0f}", sx - 0.1, sx + 0.1, sy - 0.1, sy + 0.1, z + 1.7, z + 4.4, wm2))
        ps.append(bx(f"uh{i}vr", x - 7.0, x + 7.0, y - 5.5, y + 5.5, z + 4.4, z + 4.6, rf2))
        ps.append(prism_roof(f"uh{i}rf", x - 5.0, x + 5.0, y - 4.0, y + 4.0, z + 7.4, 2.6, rf2, "x"))
        houses += ps
        # screens on the veranda sides
        s = [bx(f"uh{i}sN", x - 6.6, x + 6.6, y + 5.05, y + 5.1, z + 1.75, z + 4.4, sm), bx(f"uh{i}sS", x - 6.6, x + 6.6, y - 5.1, y - 5.05, z + 1.75, z + 4.4, sm),
             bx(f"uh{i}sW", x - 6.65, x - 6.6, y - 5.1, y + 5.1, z + 1.75, z + 4.4, sm), bx(f"uh{i}sE", x + 6.6, x + 6.65, y - 5.1, y + 5.1, z + 1.75, z + 4.4, sm)]
        so = merge(s, f"screens{i}")
        t = T.T_SCREEN[0] + i * (T.T_SCREEN[1] - T.T_SCREEN[0]) / 6
        add_cap_mod(so, [(0, z + 1.7), (t, z + 1.7), (t + 0.5, z + 4.5)], noise=0.0)
        vis_keys(so, [(t, H1)]); screens.append(so)
    ho = merge(houses, "us_camp")
    zc2 = hz(ux, uy)
    add_cap_mod(ho, [(0, zc2 - 3), (T.T_USFLAG[0] - 1.0, zc2 - 3), (T.T_USFLAG[0] + 2.5, zc2 + 30)], noise=0.0)
    vis_keys(ho, [(T.T_USFLAG[0] - 1.0, H1)]); out += [ho] + screens
    upole = J.cyl("uspole", (ux - 22, uy + 8, hz(ux - 22, uy + 8) + 6), 0.12, 12, flat("pole", (120, 120, 118), 0.4, 0.6), verts=8)
    vis_keys(upole, [(T.T_USFLAG[0] - 1.0, H1)]); out.append(upole)
    z0 = hz(ux - 22, uy + 8)
    uf = LK.flag("flag_us_camp", "us", (ux - 21.9, uy + 8, z0 + 1.0), (2.85, 1.5))
    key_series(uf, "location", [(0, z0 + 1.0), (T.T_USFLAG[0], z0 + 1.0), (T.T_USFLAG[1], z0 + 10.3)], index=2, interp="BEZIER")
    vis_keys(uf, [(T.T_USFLAG[0] - 0.2, H1)]); out.append(uf)
    # drainage ditch from swamp 2 to the east
    dm = flat("ditch", (52, 50, 36), 0.85)
    dz = lambda X, Y: TR.height(X, Y) + 0.06
    dch, *_ = TR.grid("ditch", s2x + 55, s2x + 210, s2y - 2.0, s2y + 2.0, 1.0, dz)
    dch.data.materials.append(dm)
    vis_keys(dch, [(T.T_DRAIN[0] + 0.4, H1)]); out.append(dch)
    # American workers at the ditch + camp
    pts = [(s2x + 60 + k * 9 + rnd.uniform(-2, 2), s2y + rnd.choice((-3.2, 3.2)), hz(s2x + 60 + k * 9, s2y + 3.2), rnd.uniform(0, 6.28)) for k in range(7)]
    pts += [(ux + rnd.uniform(-30, 20), uy + rnd.uniform(6, 14), 0, rnd.uniform(0, 6.28)) for _ in range(5)]
    pts = [(x, y, z if z else hz(x, y), r) for (x, y, z, r) in pts]
    people_at("us", pts, col, [(T.T_USFLAG[0] + 1.0, H1)], seed=9)
    to_col(out, col)
    return out
