"""#21 the Great Pyramid: stepped limestone core (one face set per course, attribute zk = course top), white Tura casing
(strips per course on the 4 faces, zk = strip bottom), spiral mud-brick ramp on the faces (zk = ramp height), and
the steep Hatnub-style approach ramp (central slope + stairs both sides + wooden posts)."""
import math
import bpy, bmesh
import numpy as np
import tl21 as T
import lib21 as L
import jkt_lib as J

WR = 5.5            # spiral ramp width
RSLOPE = 0.075      # spiral ramp gradient
R_TOP = 136.0


def build_core(seed=21):
    """weathered core as individual blocks (random length, slight inset/height jitter, 2 cm joints), like the
    pyramid today; a filler box per course behind them. Face attrs: zk (course top), blk (random tone)."""
    rng = np.random.default_rng(seed)
    V = []; F = []; ZK = []; BK = []
    quads = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    def box(x0, x1, y0, y1, z0, z1, zk, bk):
        n = len(V)
        V.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        F.extend((quads + n).tolist()); ZK.extend([zk] * 6); BK.extend([bk] * 6)
    k = 0
    D = 1.0                                   # block depth into the core
    while k * T.COURSE < T.HEIGHT - 0.05:
        z0 = k * T.COURSE; z1 = min((k + 1) * T.COURSE, T.HEIGHT)
        w = max(0.35, T.half_w(z1) - 0.25)
        # filler behind the blocks (dark joints read as depth)
        wf = max(0.2, w - 0.35)
        box(-wf, wf, -wf, wf, z0, z1 - 0.01, z1, 0.0)
        if w > 1.6:
            for side in range(4):
                # south/north blocks span the full width; east/west sit between them
                lo, hi = (-w, w) if side in (0, 2) else (-w + D, w - D)
                cur = lo
                while cur < hi - 0.3:
                    L_ = rng.uniform(0.9, 2.0); nx = min(hi, cur + L_)
                    if hi - nx < 0.5:
                        nx = hi
                    ins = rng.uniform(0.0, 0.16) + (0.10 if rng.random() < 0.08 else 0.0)
                    ztop = z1 - rng.uniform(0.0, 0.05) - (0.12 if rng.random() < 0.05 else 0.0)
                    a, b = cur + 0.012, nx - 0.012
                    o, i_ = w - ins, w - ins - D
                    bk = float(rng.random())
                    if side == 0:   box(a, b, -o, -i_, z0, ztop, z1, bk)
                    elif side == 2: box(a, b, i_, o, z0, ztop, z1, bk)
                    elif side == 1: box(i_, o, a, b, z0, ztop, z1, bk)
                    else:           box(-o, -i_, a, b, z0, ztop, z1, bk)
                    cur = nx
        k += 1
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    me = bpy.data.meshes.new("core")
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(F) * 4); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32))
    me.update(calc_edges=True)
    o = J.link(bpy.data.objects.new("core", me))
    o.data.materials.append(L.weathered_core())
    L.set_zk_attr(o.data, ZK)
    at = me.attributes.new("blk", "FLOAT", "FACE"); at.data.foreach_set("value", np.asarray(BK, np.float32))
    L.add_zk(o)
    print("core blocks faces", len(F), flush=True)
    return o


def build_casing():
    bm = bmesh.new(); zk = []
    lay = bm.faces.layers.float.new("zk")
    k = 0
    while k * T.COURSE < T.HEIGHT - 0.05:
        z0 = k * T.COURSE; z1 = min((k + 1) * T.COURSE, T.HEIGHT)
        w0, w1 = T.half_w(z0), T.half_w(z1)
        for sx, sy, axis in ((0, -1, 0), (1, 0, 1), (0, 1, 0), (-1, 0, 1)):
            if axis == 0:
                a = [(-w0, sy * w0, z0), (w0, sy * w0, z0), (w1, sy * w1, z1), (-w1, sy * w1, z1)]
            else:
                a = [(sx * w0, -w0, z0), (sx * w0, w0, z0), (sx * w1, w1, z1), (sx * w1, -w1, z1)]
            if sy > 0 or sx < 0:
                a = a[::-1]
            if w1 < 1e-3:
                a = a[:3]
            fc = bm.faces.new([bm.verts.new(p) for p in a]); fc[lay] = z0
        k += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()
    m = L.block_stone("casing", base=(168, 148, 116), tex="beige_wall_001", tscale=5.0, brick_w=1.9, row_h=T.COURSE, var=0.09,
                      mortar=0.012, mortar_dark=0.72, rough_add=0.35, top_thr=0.9, macro=0.22)
    o = L.mesh_from_bm("casing", bm, m)
    L.add_zk(o)
    return o


# ------------------------------------------------------------------------------------------------ spiral ramp
SIDES = [  # (fixed axis, fixed sign, moving axis, moving dir, outward normal)
    (1, -1, 0, -1, (0, -1)),   # south face, going west
    (0, -1, 1, 1, (-1, 0)),    # west face, going north
    (1, 1, 0, 1, (0, 1)),      # north face, going east
    (0, 1, 1, -1, (1, 0)),     # east face, going south
]


def spiral_sections(x0=(T.APP_X[0] + T.APP_X[1]) / 2, z0=T.APP_Z, ds=1.0):
    secs = []
    side = 0; z = z0; c = x0
    def pt(side, c, z):
        fa, fs, ma, md, n = SIDES[side]
        w = T.half_w(z)
        p = [0.0, 0.0]; p[fa] = fs * w; p[ma] = c
        return p, n
    while z < R_TOP:
        p, n = pt(side, c, z)
        secs.append((p, n, z))
        fa, fs, ma, md, nn = SIDES[side]
        c2 = c + md * ds; z2 = z + RSLOPE * ds
        w2 = T.half_w(z2)
        if md * c2 >= w2:       # reached the corner: corner point with both normals, then the next side
            pc, _ = pt(side, md * w2, z2)
            secs.append((pc, nn, z2))
            side = (side + 1) % 4
            fa2, fs2, ma2, md2, n2 = SIDES[side]
            c = -md2 * w2 if False else pc[ma2]
            secs.append((pc, n2, z2))
            z = z2
            continue
        c, z = c2, z2
    return secs


def build_spiral():
    secs = spiral_sections()
    bm = bmesh.new(); zk = []
    rings = []
    for p, n, z in secs:
        I = (p[0], p[1], z + 0.15)
        O = (p[0] + n[0] * WR, p[1] + n[1] * WR, z + 0.15)
        B = (O[0], O[1], z - WR * T.SLOPE - 0.4)
        rings.append([bm.verts.new(I), bm.verts.new(O), bm.verts.new(B)])
    for (a, s0), b in zip(zip(rings, secs), rings[1:]):
        z = s0[2]
        for f in ((a[0], b[0], b[1], a[1]), (a[1], b[1], b[2], a[2]), (a[2], b[2], b[0], a[0])):
            try:
                bm.faces.new(f); zk.append(z)
            except ValueError:
                pass
    bm.normal_update()
    o = L.mesh_from_bm("spiral_ramp", bm, L.mud("ramp_mud", (150, 116, 82), scale=2.5))
    L.set_zk_attr(o.data, zk)
    L.add_zk(o)
    return o


# ------------------------------------------------------------------------------------------------ approach ramp (Hatnub)
APP_LAND = -T.half_w(T.APP_Z) - WR       # y where the landing meets the spiral ramp outer edge


def app_z(y):
    """surface height of the central slope at y."""
    y0, y1 = T.APP_Y
    return T.APP_Z * min(1.0, max(0.0, (y - y0) / (y1 - y0)))


def build_approach():
    x0, x1 = T.APP_X
    y0, y1 = T.APP_Y
    bm = bmesh.new(); zk = []
    n = 27
    # central slope: solid wedge (top, two sides), plus a flat landing to the spiral ramp
    ys = list(np.linspace(y0, y1, n)) + [APP_LAND + 0.5]
    zs = [app_z(y) for y in ys[:-1]] + [T.APP_Z]
    prev = None
    for y, z in zip(ys, zs):
        ring = [bm.verts.new((x0, y, -0.3)), bm.verts.new((x0, y, z)), bm.verts.new((x1, y, z)), bm.verts.new((x1, y, -0.3))]
        if prev is not None:
            pz = prev[1]
            for f in ((prev[0][0], ring[0], ring[1], prev[0][1]), (prev[0][1], ring[1], ring[2], prev[0][2]),
                      (prev[0][2], ring[2], ring[3], prev[0][3])):
                bm.faces.new(f); zk.append(max(0.0, pz))
        prev = (ring, z)
    bm.faces.new(prev[0][::-1]); zk.append(T.APP_Z)
    # stairs on both sides (2.3 m wide), risers ~0.28 m: one non-overlapping column per step
    nst = int(T.APP_Z / 0.28)
    lay = None
    for sx0, sx1 in ((x0 - 2.3, x0), (x1, x1 + 2.3)):
        for i in range(nst):
            zt = (i + 1) * T.APP_Z / nst
            ya = y0 + (y1 - y0) * i / nst; yb = y0 + (y1 - y0) * (i + 1) / nst
            nb = len(bm.faces)
            L.bm_box(bm, ((sx0 + sx1) / 2, (ya + yb) / 2, zt / 2 - 0.15), (sx1 - sx0, yb - ya, zt + 0.3))
            zk += [max(0.0, zt - 0.3)] * (len(bm.faces) - nb)
    bm.normal_update()
    o = L.mesh_from_bm("approach_ramp", bm, L.mud("app_mud", (150, 116, 82), scale=2.0))
    L.set_zk_attr(o.data, zk)
    L.add_zk(o)
    return o


POST_Y = list(np.arange(T.APP_Y[0] + 3.0, T.APP_Y[1] - 1.0, 4.5))


def posts():
    """wooden posts set in post holes along the inner edge of both stairs (Hatnub)."""
    x0, x1 = T.APP_X
    bm = bmesh.new()
    pts = []
    for y in POST_Y:
        z = app_z(y)
        for x in (x0 - 0.45, x1 + 0.45):
            L.bm_cyl(bm, (x, y, z + 0.55), 0.16, 1.6, seg=10)
            pts.append((x, y, z))
    o = L.mesh_from_bm("posts", bm, L.wood("post_wood", (112, 84, 56)), smooth=True)
    return o, pts


def build():
    core = build_core(); cas = build_casing(); sp = build_spiral(); ap = build_approach(); po, pts = posts()
    # ---------------- keys: core (Hi), casing (Lo), ramps (Hi)
    r0, r1 = T.T_REWIND
    g0, g1 = T.T_GROW1
    h0, h1 = T.T_GROW2
    c0, c1 = T.T_CASE
    top = T.HEIGHT + 1
    L.key_zk(core, "Hi", [(0, top), (r0 + 0.8, top), (r1, -1), (g0, -1), (g1, T.H1), (h0, T.H1), (h1, top)])
    s0, s1 = T.T_STRIP
    L.key_zk(cas, "Lo", [(0, top), (c0, top), (c1, -1), (s0, -1), (s1, top)])
    for o in (sp, ap):
        L.key_zk(o, "Hi", [(0, -5), (g0, -5), (g0 + 0.01, -0.5), (g1, T.H1 - 0.3), (h0, T.H1 - 0.3), (h1, top), (c0, top), (c1, -5)])
    L.vis_keys(po, [(g0 + 2.0, c1 - 1.0)])
    return {"core": core, "casing": cas, "spiral": sp, "approach": ap, "posts": po, "post_pts": pts}
