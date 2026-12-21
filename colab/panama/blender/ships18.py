"""#18 Panama: procedural merchant ships (lofted hull + deck types) built once into excluded library collections and
instanced. Local frame: bow +y, waterline z = 0, origin midships. Instances carry the keyed motion."""
import math, random
import bpy, bmesh
import numpy as np
import jkt_lib as J
import tl18 as T
from util18 import NB, new_mat, lin, rgba, flat, coll, to_col, key_series, vis_keys, fr
from locks18 import bx, merge, apply_transform

CONT_PAL = [(150, 46, 38), (44, 70, 118), (60, 98, 70), (150, 120, 60), (118, 118, 112), (150, 84, 40), (88, 52, 74),
            (40, 92, 110), (164, 156, 140), (70, 70, 72), (124, 40, 46), (54, 110, 150)]


def hull_mat(name, top, boot=(120, 40, 34), band=None):
    m, nb = new_mat(name); b = nb.bsdf()
    tc = nb.N.new("ShaderNodeTexCoord")
    sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], tc.outputs["Object"])
    z = sp.outputs["Z"]
    col = nb.mix(nb.mr(z, 0.6, 0.9), rgba(boot), rgba(top))
    if band:
        zb, rgb2 = band
        col = nb.mix(nb.mr(z, zb - 0.2, zb + 0.2), col, rgba(rgb2))
    dirt = nb.noise(tc.outputs["Object"], 0.25, 4)
    col = nb.mix(nb.math("MULTIPLY", dirt, 0.25), col, rgba((40, 34, 30)))
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.55); nb.set(b.inputs["Metallic"], 0.2)
    return m


def hull(name, L, B, D, draft, mat, deck_mat, stern_full=0.78, bow_len=0.26, bow_pow=2.2, sheer=8.0, blunt=0.0):
    NS, NG = 72, 10
    ss_ = np.concatenate([np.linspace(0, 0.2, 14), np.linspace(0.2, 0.72, 10)[1:], np.linspace(0.72, 1.0, 50)[1:]])
    verts = []; rows = []
    for s in ss_:
        y = (s - 0.5) * L
        deck = D - draft + max(0.0, (s - 0.82)) / 0.18 * sheer * 0.25 + max(0.0, (0.1 - s)) * 6
        keel = -draft + max(0.0, (0.07 - s)) / 0.07 * draft * 0.55
        row = []
        for j in range(NG + 1):
            zr = j / NG
            z = keel + (deck - keel) * zr
            # midship section: flat bottom, round bilge
            bm = B / 2 * (1 - 0.3 * max(0.0, (0.12 - zr) / 0.12) ** 2)
            f = 1.0
            if s > 1 - bow_len:
                t = (s - (1 - bow_len)) / bow_len
                f = max(0.0, 1 - t ** bow_pow) ** (0.55 + 0.25 * (1 - zr)) * (1 - blunt) + blunt * max(0.0, 1 - t ** 8)
                f = max(f, 0.0)
            elif s < 0.2:
                t = (0.2 - s) / 0.2
                f_deck = 1 - (1 - stern_full) * t ** 1.5
                f_keel = max(0.0, 1 - t ** 0.8)
                f = f_keel + (f_deck - f_keel) * zr ** 0.6
            row.append((bm * f, y, z))
        rows.append(row)
    V = []
    for row in rows:
        for (x, y, z) in row:
            V.append((x, y, z))
        for (x, y, z) in row:
            V.append((-x, y, z))
    n = NG + 1
    F = []
    for i in range(len(rows) - 1):
        a0 = i * 2 * n; a1 = (i + 1) * 2 * n
        for j in range(NG):
            F.append((a0 + j, a1 + j, a1 + j + 1, a0 + j + 1))                     # starboard
            F.append((a0 + n + j, a0 + n + j + 1, a1 + n + j + 1, a1 + n + j))     # port
        F.append((a0 + 0, a0 + n + 0, a1 + n + 0, a1 + 0))                         # bottom
    # transom
    F.append(tuple([j for j in range(n)][::-1] + [n + j for j in range(n)]))
    o = J.mesh_obj(name, V, F, mat)
    # deck
    DV = []; DF = []
    for i, row in enumerate(rows):
        x, y, z = row[-1]
        DV += [(x, y, z + 0.02), (-x, y, z + 0.02)]
    for i in range(len(rows) - 1):
        DF.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    d = J.mesh_obj(name + "_deck", DV, DF, deck_mat)
    for p in o.data.polygons:
        p.use_smooth = True
    me = o.data
    bm_ = bmesh.new(); bm_.from_mesh(me); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(me); bm_.free()
    return o, d, rows


def deck_z(rows, y):
    ys = [r[0][1] for r in rows]
    zs = [r[-1][2] for r in rows]
    xs = [r[-1][0] for r in rows]
    return float(np.interp(y, ys, zs)), float(np.interp(y, ys, xs))


def boxes_mesh(name, boxes, mat, colors=None):
    """boxes: list of (x0,x1,y0,y1,z0,z1); colors: per-box rgb -> FACE color attribute 'ccol'."""
    V = []; F = []
    for i, (x0, x1, y0, y1, z0, z1) in enumerate(boxes):
        b = len(V)
        V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        F += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
              (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]
    o = J.mesh_obj(name, V, F, mat)
    if colors:
        at = o.data.color_attributes.new("ccol", "FLOAT_COLOR", "FACE")
        arr = np.repeat(np.array([[*lin(c), 1.0] for c in colors], np.float32), 6, axis=0)
        at.data.foreach_set("color", arr.ravel())
    return o


def cont_mat():
    m = bpy.data.materials.get("containers")
    if m:
        return m
    m, nb = new_mat("containers"); b = nb.bsdf()
    at = nb.N.new("ShaderNodeAttribute"); at.attribute_name = "ccol"
    P, X, Y, Z = nb.pos()
    rib = nb.N.new("ShaderNodeTexWave"); rib.inputs["Scale"].default_value = 3.0
    tc = nb.N.new("ShaderNodeTexCoord"); nb.set(rib.inputs["Vector"], tc.outputs["Object"])
    shade = nb.mr(rib.outputs["Fac"], 0.0, 1.0, 0.82, 1.0)
    col = nb.mix(1.0, at.outputs["Color"], nb.vec(shade, shade, shade), "MULTIPLY")
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.6)
    return m


def superstructure(name, y0, y1, half_w, z0, decks, white=(158, 156, 148)):
    wm = flat("ss_white", white, 0.6)
    wn = flat("ss_window", (30, 36, 40), 0.2)
    ps = [bx(name + "_blk", -half_w, half_w, y0, y1, z0, z0 + decks * 2.9, wm)]
    for k in range(decks):
        zz = z0 + 1.2 + k * 2.9
        ps.append(bx(f"{name}_w{k}", -half_w - 0.05, half_w + 0.05, y1 - 0.2, y1 + 0.05, zz, zz + 1.1, wn))
        ps.append(bx(f"{name}_ws{k}", -half_w - 0.05, half_w + 0.05, y0 + 1, y1 - 1, zz, zz + 1.0, wn))
    zt = z0 + decks * 2.9
    ps.append(bx(name + "_bridge", -half_w - 3.5, half_w + 3.5, y1 - 6, y1, zt, zt + 3.0, wm))
    ps.append(bx(name + "_bwin", -half_w - 3.55, half_w + 3.55, y1 - 0.15, y1 + 0.05, zt + 1.2, zt + 2.5, wn))
    ps.append(bx(name + "_mast", -0.4, 0.4, y1 - 4, y1 - 3.2, zt + 3, zt + 9, wm))
    return ps, zt


def funnel(name, y, z0, h=9.0, col_=(40, 44, 48), band=(150, 40, 34)):
    fm = flat(f"funnel_{name}", col_, 0.5)
    bm_ = flat(f"funnelb_{name}", band, 0.5)
    return [bx(name + "_f", -2.6, 2.6, y - 3.2, y + 3.2, z0, z0 + h, fm), bx(name + "_fb", -2.65, 2.65, y - 3.25, y + 3.25, z0 + h * 0.55, z0 + h * 0.75, bm_)]


def lib(name, objs):
    c = bpy.data.collections.new(f"lib_{name}"); bpy.context.scene.collection.children.link(c)
    o = merge(objs, f"ship_{name}")
    to_col([o], c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


def container_ship(name="container", L=290.0, B=32.2, rows_=12, tiers=5, house_s=0.14, seed=1, top=(36, 42, 60)):
    rnd = random.Random(seed)
    D, draft = 24.0, 12.0
    hm = hull_mat(f"hull_{name}", top)
    dm = flat("deck_grey", (70, 72, 70), 0.8)
    h, d, rows = hull(f"{name}_hull", L, B, D, draft, hm, dm)
    parts = [h, d]
    dz = D - draft
    hy = (house_s - 0.5) * L
    ps, zt = superstructure(name + "_ss", hy - 8, hy + 8, B / 2 - 2.5, dz, 6)
    parts += ps + funnel(name, hy - 12, dz, 12)
    boxes = []; cols = []
    bay = 13.0
    y = -0.5 * L + 0.2 * L
    ystop = 0.5 * L - 0.1 * L
    while y + 12.2 < ystop:
        if abs(y + 6 - hy) < 24:
            y += bay; continue
        zdeck, half = deck_z(rows, y + 6)
        n = min(rows_, int((half * 2 - 1.0) / 2.5))
        x0 = -n * 2.5 / 2
        for r in range(n):
            nt = rnd.choice([tiers, tiers, tiers - 1, tiers - 2]) if rnd.random() < 0.5 else tiers
            for k in range(nt):
                boxes.append((x0 + r * 2.5 + 0.03, x0 + r * 2.5 + 2.47, y, y + 12.2, zdeck + 1.0 + k * 2.6, zdeck + 1.0 + k * 2.6 + 2.55))
                cols.append(rnd.choice(CONT_PAL))
        y += bay
    parts.append(boxes_mesh(name + "_cont", boxes, cont_mat(), cols))
    # hatch coamings
    parts.append(bx(name + "_coam", -B / 2 + 1.5, B / 2 - 1.5, -0.5 * L + 0.2 * L, ystop, dz, dz + 1.0, dm))
    return lib(name, parts)


def bulk_ship(name="bulk", L=225.0, B=32.2, seed=2):
    D, draft = 19.5, 12.0
    hm = hull_mat(f"hull_{name}", (30, 32, 34))
    dm = flat("deck_red", (110, 46, 36), 0.8)
    h, d, rows = hull(f"{name}_hull", L, B, D, draft, hm, dm)
    parts = [h, d]
    dz = D - draft
    hy = (0.1 - 0.5) * L
    ps, zt = superstructure(name + "_ss", hy - 7, hy + 7, B / 2 - 3.0, dz, 5)
    parts += ps + funnel(name, hy - 10, dz, 10, (36, 40, 44), (40, 90, 60))
    hc = flat("hatch", (96, 44, 36), 0.7)
    cr = flat("crane", (170, 140, 40), 0.55)
    ys = np.linspace(-0.5 * L + 0.24 * L, 0.5 * L - 0.12 * L, 7)
    for i, y in enumerate(ys):
        parts.append(bx(f"{name}_h{i}", -B / 2 + 4, B / 2 - 4, y - 8, y + 8, dz, dz + 2.0, hc))
        if 0 < i < 6 and i % 2 == 1:
            yc = (y + ys[i + 1]) / 2
            parts.append(J.cyl(f"{name}_cp{i}", (0, yc, dz + 4), 1.4, 8, cr, verts=12))
            j = bx(f"{name}_cj{i}", -0.6, 0.6, 0, 26, -0.6, 0.6, cr)
            j.location = (0, yc, dz + 8); j.rotation_euler = (math.radians(28), 0, math.radians(180 if i % 4 == 1 else 0))
            parts.append(j)
    return lib(name, parts)


def tanker(name="tanker", L=228.0, B=32.2):
    D, draft = 20.0, 12.0
    hm = hull_mat(f"hull_{name}", (88, 38, 34))
    dm = flat("deck_green", (64, 84, 66), 0.8)
    h, d, rows = hull(f"{name}_hull", L, B, D, draft, hm, dm)
    parts = [h, d]
    dz = D - draft
    hy = (0.1 - 0.5) * L
    ps, zt = superstructure(name + "_ss", hy - 7, hy + 7, B / 2 - 3.0, dz, 5)
    parts += ps + funnel(name, hy - 10, dz, 10, (40, 40, 42), (170, 140, 40))
    pm = flat("pipes", (120, 118, 110), 0.5, 0.4)
    for i, x in enumerate((-2.0, -1.0, 0.0, 1.0, 2.0)):
        parts.append(J.cyl(f"{name}_p{i}", (x, 15.0, dz + 1.0), 0.32, L * 0.68, pm, verts=8, rot=(math.pi / 2, 0, 0)))
    parts.append(bx(name + "_cw", -0.8, 0.8, -0.5 * L + 0.18 * L, 0.5 * L - 0.08 * L, dz + 2.4, dz + 2.6, pm))
    parts.append(bx(name + "_man", -B / 2 + 2, B / 2 - 2, -4, 4, dz, dz + 2.2, pm))
    return lib(name, parts)


def car_carrier(name="pctc", L=200.0, B=32.2):
    D, draft = 40.0, 9.5
    # lower part dark blue, upper off-white (rule 42 cap)
    m, nb = new_mat(f"hull_{name}"); b = nb.bsdf()
    tc = nb.N.new("ShaderNodeTexCoord"); sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], tc.outputs["Object"])
    z = sp.outputs["Z"]
    col = nb.mix(nb.mr(z, 0.6, 0.9), rgba((120, 40, 34)), rgba((34, 46, 86)))
    col = nb.mix(nb.mr(z, 11.0, 11.4), col, rgba((160, 158, 150)))
    col = nb.mix(nb.math("MULTIPLY", nb.mr(z, 28.8, 29.0), nb.mr(z, 29.6, 29.4)), col, rgba((34, 46, 86)))
    nb.set(b.inputs["Base Color"], col); nb.set(b.inputs["Roughness"], 0.5)
    dm = flat("deck_grey", (70, 72, 70), 0.8)
    h, d, rows = hull(f"{name}_hull", L, B, D, draft, m, dm, stern_full=0.95, bow_len=0.14, bow_pow=2.0, sheer=0.0, blunt=0.55)
    wn = flat("ss_window", (30, 36, 40), 0.2)
    parts = [h, d, bx(name + "_bw", -B / 2 + 1.0, B / 2 - 1.0, 0.5 * L - 0.17 * L, 0.5 * L - 0.16 * L, D - draft - 3.0, D - draft - 1.2, wn)]
    return lib(name, parts)


# ------------------------------------------------------------------ placement
def put(c, name, loc, rot_z=0.0, col=None):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = c
    e.location = loc; e.rotation_euler = (0, 0, rot_z)
    (col or bpy.context.scene.collection).objects.link(e)
    return e


def build(col):
    libs = {
        "container": container_ship(),
        "bulk": bulk_ship(),
        "tanker": tanker(),
        "pctc": car_carrier(),
        "neo": container_ship("neo", L=366.0, B=48.3, rows_=19, tiers=7, house_s=0.74, seed=5, top=(70, 30, 34)),
        "container2": container_ship("container2", L=260.0, seed=8, top=(60, 34, 30)),
    }
    import locks18 as LK
    ships = {}
    LX = T.LANE_X
    A, B = T.T_FILL0

    def zk(ln, k):
        """ride the chamber level; in 1914 surface through the filling water from below the floor."""
        keys = LK.level_keys(ln, k)
        v_end = T.interp(keys, B)
        return sorted([(t, v) for t, v in keys if t < T.T_PAST] + [(T.T_PAST, T.floor_z(k) - 34.0), (A, T.floor_z(k) - 34.0), (B, v_end)]
                      + [(t, v) for t, v in keys if t > B])
    LOCK_VIS = [(0, T.T_PAST), (A, T.END + 1)]
    # H: container ship, east lane, enters chamber 0 from the sea (bow south)
    H = put(libs["container"], "H", (LX["E"], 600.0, 0.0), math.pi, col)
    key_series(H, "location", [(0, 600.0), (T.T_ENTER[0], 600.0), (T.T_ENTER[1], 323.0)], index=1, interp="BEZIER")
    key_series(H, "location", [(0, 0.0), (T.T_RISE[0], 0.0), (T.T_RISE[1], T.LEV[1])], index=2, interp="BEZIER")
    vis_keys(H, [(T.T_LOCKS[0], T.END + 1)])          # out at sea, appears while the camera looks at the valley
    ships["H"] = H
    # D: car carrier, west lane chamber 1: rises in the hook, goes down in T_DOWN
    D = put(libs["pctc"], "D", (LX["W"], T.ch_y(1)[2] - 2.0, T.LEV[1]), math.pi, col)
    key_series(D, "location", zk("W", 1), index=2, interp="LINEAR")
    vis_keys(D, LOCK_VIS)
    ships["D"] = D
    # S1 bulk (east lane, chamber 1, high), S2 tanker (east lane, chamber 2, high; leaves to the lake at the end)
    S1 = put(libs["bulk"], "S1", (LX["E"], T.ch_y(1)[2] + 20, T.LEV[2]), math.pi, col)
    S2 = put(libs["tanker"], "S2", (LX["E"], T.ch_y(2)[2], T.LEV[3]), math.pi, col)
    key_series(S1, "location", zk("E", 1), index=2, interp="LINEAR")
    key_series(S2, "location", zk("E", 2), index=2, interp="LINEAR")
    y2 = T.ch_y(2)[2]
    key_series(S2, "location", [(0, y2), (T.T_OPEN[1] - 0.4, y2), (T.END, y2 - 22.0)], index=1, interp="BEZIER")
    for s in (S1, S2):
        vis_keys(s, LOCK_VIS)
    ships["S1"], ships["S2"] = S1, S2
    # west lane: chamber 2 container2 heading north, chamber 0 bulk heading north
    W2 = put(libs["container2"], "W2", (LX["W"], T.ch_y(2)[2], T.LEV[3]), 0.0, col)
    W0 = put(libs["bulk"], "W0", (LX["W"], T.ch_y(0)[2], T.LEV[0]), 0.0, col)
    key_series(W2, "location", zk("W", 2), index=2, interp="LINEAR")
    key_series(W0, "location", zk("W", 0), index=2, interp="LINEAR")
    ships["W2"], ships["W0"] = W2, W0
    for s in (W2, W0):
        vis_keys(s, LOCK_VIS)
    # Neopanamax in the new locks (chamber 1): surfaces with the first water
    g1 = T.T_NEWGROW[1]
    N = put(libs["neo"], "N", (T.NX, T.NY0 - 1.5 * T.NL, T.LEV[2]), math.pi, col)
    key_series(N, "location", [(0, T.LEV[2]), (T.T_PAST, T.LEV[2] - 40), (g1, T.LEV[2] - 40), (g1 + 1.6, T.LEV[2])], index=2)
    vis_keys(N, [(0, T.T_PAST), (g1, T.END + 1)])
    # anchorage at sea + ships waiting in the lake
    rnd = random.Random(11)
    kinds = ["container", "bulk", "tanker", "container2", "pctc"]
    for i in range(12):
        x = rnd.uniform(-1800, 2200); y = rnd.uniform(1500, 3600)
        e = put(libs[kinds[i % 5]], f"anch{i}", (x, y, 0.0), rnd.uniform(0, 6.28), col)
        vis_keys(e, [(0, 27.0), (T.T_DAM[0], T.END + 1)])  # out of frame from 26.5
    lake = []
    for i in range(9):
        x = -300 - 260 * (i % 3) + rnd.uniform(-60, 60); y = -1150 - 330 * (i // 3) + rnd.uniform(-80, 80)
        e = put(libs[kinds[(i + 2) % 5]], f"wait{i}", (x, y, T.LEV[3]), rnd.uniform(0, 6.28), col)
        key_series(e, "location", T.lake_keys(), index=2)
        vis_keys(e, [(0, T.T_PAST), (88.0, T.END + 1)])
        lake.append(e)
    ships["libs"] = libs
    return ships


LEN = {"container": 290.0, "container2": 260.0, "bulk": 225.0, "tanker": 228.0, "pctc": 200.0, "neo": 366.0}
DECK = {"container": 12.0, "container2": 12.0, "bulk": 7.5, "tanker": 8.0, "pctc": 30.5, "neo": 12.0}


def bollard(ship, kind, yy, sx, col):
    e = bpy.data.objects.new(f"{ship.name}_bol{yy:+.2f}{sx:+d}", None)
    e.parent = ship
    z = DECK[kind] if kind != "pctc" else 8.0          # car carrier: fairleads low in the hull side
    e.location = (sx * 15.0, yy * LEN[kind], z + 0.6)
    col.objects.link(e)
    return e


def mules(col, ships):
    """4 electric mules per ship in the old locks (2 ahead, 2 astern, one on each wall), steel cables to the ship.
    H's mules travel with it; the others stand."""
    import locks18 as LK
    lib = LK.mule_lib()
    cm = flat("cable", (36, 36, 34), 0.5, 0.6)
    TR_ = LK.TRACK_X
    spec = [("H", "container", "E", 0), ("S1", "bulk", "E", 1), ("S2", "tanker", "E", 2), ("D", "pctc", "W", 1),
            ("W2", "container2", "W", 2), ("W0", "bulk", "W", 0)]
    for name, kind, ln, k in spec:
        sh = ships[name]
        n, s, c = T.ch_y(k)
        ztop = T.wall_top(k)
        heading_south = abs(sh.rotation_euler.z - math.pi) < 0.1
        for xi, xt in enumerate(TR_[ln]):
            # ship-local x side facing this track
            side = 1 if (xt > T.LANE_X[ln]) else -1
            if heading_south:
                side = -side
            for fwd in (1, -1):
                yy = 0.42 * fwd
                b = bollard(sh, kind, yy, side, col)
                # mule ahead/astern of the bollard along the wall (world y)
                dy = (1 if not heading_south else -1) * fwd * 34.0
                m = put(lib, f"mule_{name}{xi}{fwd}", (xt, 0.0, ztop), 0.0 if fwd > 0 else math.pi, col)
                if name == "H":
                    ks = []
                    for t in np.linspace(T.T_ENTER[0], T.T_ENTER[1], 9):
                        hy = T.interp([(T.T_ENTER[0], 600.0), (T.T_ENTER[1], 323.0)], t)
                        yb = hy + (-1 if heading_south else 1) * yy * LEN[kind]
                        ks.append((float(t), float(np.clip(yb + dy, s + 10, n - 10))))
                    key_series(m, "location", ks, index=1, interp="LINEAR")
                else:
                    yb = sh.location.y + (-1 if heading_south else 1) * yy * LEN[kind]
                    m.location.y = float(np.clip(yb + dy, s + 10, n - 10))
                key_series(m, "location", [(0, ztop), (T.T_PAST - 0.05, ztop), (T.T_PAST, ztop - 40), (T.T_LOCKS[0], ztop - 40),
                                           (T.T_LOCKS[1], ztop)], index=2, interp="LINEAR")
                vis_keys(m, [(0, T.T_PAST), (T.T_LOCKS[0], T.END + 1)])
                # cable: unit-length bar along +y stretched to the bollard
                cb = J.mesh_obj(f"cab_{name}{xi}{fwd}", [(-0.035, 0, -0.035), (0.035, 0, -0.035), (0.035, 0, 0.035), (-0.035, 0, 0.035),
                                                        (-0.035, 1, -0.035), (0.035, 1, -0.035), (0.035, 1, 0.035), (-0.035, 1, 0.035)],
                                [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], cm)
                to_col([cb], col)
                cb.parent = m; cb.location = (0.0, 0.0, 3.2)
                st = cb.constraints.new("STRETCH_TO"); st.target = b; st.rest_length = 1.0; st.volume = "NO_VOLUME"
                vis_keys(cb, [(0, T.T_PAST), (T.T_FILL0[1] if name != "H" else T.T_ENTER[0], T.END + 1)])
