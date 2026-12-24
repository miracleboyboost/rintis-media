"""#22: Jakarta around Autograph Tower. Real map data (Overture Maps, OSM-derived, ODbL) cut by data/prep_agt.py and
rotated into the tower frame (footprint axis-aligned). Jakarta is flat: ground z = 0. Neighbour Luminary Tower
(Thamrin Nine, ~300 m) modelled from its footprint; Monas (132 m) 2.7 km north from city_lib."""
import math, os, random
import bpy, bmesh
import numpy as np
import env_ph as E
import jkt_lib as J
import city_lib as CL
import tower22 as TW
import tl22 as T

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
R_CITY = 2600.0


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def in_cut(x, y):
    x0, x1, y0, y1, _ = TW.CUT_BOX
    P = TW.PIT[0]
    return ((x > x0) & (x < x1) & (y > y0) & (y < y1)) | ((np.abs(x) < P) & (y > y1 - 0.01) & (y < P))


def ground():
    """flat grid (grey urban ground) with lines exactly on the cutaway + pit edges, so the cut leaves straight borders."""
    x0, x1, y0, y1, _ = TW.CUT_BOX
    P = TW.PIT[0]
    base = np.arange(-6000, 6001, 60.0)
    xs = np.unique(np.r_[base, [x0, x1, -P, P], np.arange(-300, 301, 15.0)])
    ys = np.unique(np.r_[base, [y0, y1, P], np.arange(-450, 301, 15.0)])
    xs = xs[np.r_[True, np.diff(xs) > 0.5]]; ys = ys[np.r_[True, np.diff(ys) > 0.5]]
    XX, YY = np.meshgrid(xs, ys)
    n1, n0 = XX.shape
    v = np.c_[XX.ravel(), YY.ravel(), np.full(XX.size, -0.03)].astype(np.float32)
    ii = np.arange(n1 * n0).reshape(n1, n0)
    q = np.c_[ii[:-1, :-1].ravel(), ii[:-1, 1:].ravel(), ii[1:, 1:].ravel(), ii[1:, :-1].ravel()].astype(np.int32)
    me = bpy.data.meshes.new("ground")
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(q), 4, np.int32))
    me.update()
    o = J.link(bpy.data.objects.new("ground", me))
    m = E.pbr("ground", "concrete_pavers_02", scale=4.0, tint=(0.82, 0.8, 0.76), macro=0.35)
    me.materials.append(m)
    TW.add_cut(o)
    return o


def flat(name, v2, f, z, mat):
    o = CL.tri_mesh(name, v2.astype(np.float32), f.astype(np.int32), z, mat)
    TW.add_cut(o)
    return o


def maps(d):
    asph = E.pbr("asphalt", "asphalt_02", scale=3.0, tint=(0.6, 0.6, 0.6), macro=0.3)
    grass = E.pbr("grass", "aerial_grass_rock", scale=6.0, tint=(0.78, 0.9, 0.68), macro=0.3)
    flat("road_major", d["road_major_v"], d["road_major_f"], 0.05, asph)
    flat("road_minor", d["road_minor_v"], d["road_minor_f"], 0.04, asph)
    flat("green", d["green_v"], d["green_f"], 0.06, grass)
    flat("water", d["water_v"], d["water_f"], -0.25, CL.water_mat((58, 66, 58), 0.05, 2.0, "canal"))


def buildings(d):
    """real footprints; buildings touching the cutaway region go to a second object hidden while the cut is open."""
    dd = {k: d[k] for k in ("b_v", "b_loops", "b_start", "b_len", "b_id", "b_roof", "b_h")}
    v, loops, st, ln, bid = dd["b_v"], dd["b_loops"], dd["b_start"], dd["b_len"], dd["b_id"]
    nb = len(dd["b_h"])
    hit = np.zeros(nb, bool)
    vb = np.zeros(len(v), np.int64)
    for fi in range(len(st)):
        vb[loops[st[fi]:st[fi] + ln[fi]]] = bid[fi]
    inside = in_cut(v[:, 0].astype(np.float64), v[:, 1].astype(np.float64))
    hit[np.unique(vb[inside])] = True
    roof = dd["b_roof"]
    first = v[loops[st[roof == 1]]]
    order_ids = bid[roof == 1]
    flag = hit[order_ids]
    near = np.hypot(first[:, 0], first[:, 1]) < R_CITY
    # no building next to the camera path (foreground blobs at the frame edge, or the camera inside a block)
    import cam22
    cp = np.array([p for p, _, _ in cam22.path()[::6]])
    cp = cp[cp[:, 2] > -1.0]
    dmin = np.full(len(first), 1e9)
    for p in cp:
        dmin = np.minimum(dmin, np.hypot(first[:, 0] - p[0], first[:, 1] - p[1]))
    clear = dmin < 100.0
    print("buildings removed near the camera path:", int((near & clear).sum()), flush=True)
    near &= ~clear
    keep_a = lambda xs, ys: near & ~flag
    keep_b = lambda xs, ys: near & flag
    a = CL.buildings(dd, keep=keep_a, name="bld")
    b = CL.buildings(dd, keep=keep_b, name="bld_cut") if flag.any() else None
    if b is not None:
        b.hide_render = False; b.keyframe_insert("hide_render", frame=0)
        for s0, s1 in TW.CUT_SPANS:
            b.hide_render = True; b.keyframe_insert("hide_render", frame=T.fr(s0))
            b.hide_render = False; b.keyframe_insert("hide_render", frame=T.fr(s1))
        for fc in J.fcurves(b.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"
    return a, b


def luminary(fp):
    """Luminary Tower (~300 m) next door: same glass family, stepped massing (from the Commons photo)."""
    glass = TW.agt_glass("lum_glass", tint=0.92)
    fp = [tuple(p) for p in fp]
    # orientation CCW
    a = sum(fp[i][0] * fp[(i + 1) % len(fp)][1] - fp[(i + 1) % len(fp)][0] * fp[i][1] for i in range(len(fp)))
    if a < 0:
        fp = fp[::-1]
    xs = [p[0] for p in fp]; ys = [p[1] for p in fp]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    TW.faces_ring(bm, uvl, fp, 0.0, 182.0)
    # upper part: west 60 % of the footprint
    x0, x1, y0, y1 = min(xs) + 1.0, min(xs) + 0.6 * (max(xs) - min(xs)), min(ys) + 1.0, max(ys) - 1.0
    TW.faces_ring(bm, uvl, TW.rect(x0, x1, y0, y1), 182.0, 288.0)
    me_roof = bmesh.new()
    TW.slab(me_roof, [(p[0], p[1]) for p in fp], 182.3, 0.4)
    TW.slab(me_roof, TW.rect(x0, x1, y0, y1), 288.3, 0.4)
    o = TW.mesh_from_bm("luminary", bm, glass)
    r = TW.mesh_from_bm("luminary_roof", me_roof, J.flat("lum_roof", (100, 100, 96), 0.85))
    # crown frame (open steel frame on the top, as in the photo)
    bmc = bmesh.new()
    for x in np.linspace(x0, x1, 5):
        for y in (y0, y1):
            TW.bm_box(bmc, (x, y, 294.0), (0.6, 0.6, 12.0))
    for y in np.linspace(y0, y1, 6):
        for x in (x0, x1):
            TW.bm_box(bmc, (x, y, 294.0), (0.6, 0.6, 12.0))
    for z in (292.0, 300.0):
        TW.faces_ring(bmc, None, TW.rect(x0, x1, y0, y1), z - 0.3, z + 0.3)
    TW.mesh_from_bm("lum_crown", bmc, J.flat("lum_frame", (120, 124, 126), 0.5, 0.5))
    return o


def trees(d, seed=3):
    can = CL.tree_lib()
    rnd = np.random.default_rng(seed)
    pts = []
    v = d["green_v"].astype(np.float64); f = d["green_f"]
    tri = v[f]
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    c = tri.mean(1)
    w = area * (np.hypot(c[:, 0], c[:, 1]) < R_CITY)
    k = int(w.sum() / 80.0)
    if k > 0:
        pick = rnd.choice(len(f), size=k, p=w / w.sum())
        r1, r2 = rnd.random(k), rnd.random(k)
        s1 = np.sqrt(r1)
        P = tri[pick, 0] * (1 - s1)[:, None] + tri[pick, 1] * (s1 * (1 - r2))[:, None] + tri[pick, 2] * (s1 * r2)[:, None]
        pts.append(np.c_[P, np.zeros(len(P))])
    # street trees along the big roads near the tower (edge points of the major-road triangles)
    v = d["road_major_v"].astype(np.float64); f = d["road_major_f"]
    c = v[f].mean(1)
    near = np.hypot(c[:, 0], c[:, 1]) < 1500
    cc = c[near][::3]
    cc = cc + rnd.normal(0, 6.0, cc.shape)
    pts.append(np.c_[cc, np.zeros(len(cc))])
    P = np.vstack(pts)
    P = P[~in_cut(P[:, 0], P[:, 1])]
    P = P[(np.abs(P[:, 0]) > 45) | (np.abs(P[:, 1]) > 45)]
    o = CL.scatter_trees(can, P, (3.0, 6.0), seed)
    print("trees", len(P), flush=True)
    return o


def build():
    d = np.load(os.path.join(DATA, "agt.npz"))
    ground()
    maps(d)
    buildings(d)
    luminary(d["lum_fp"])
    mo = CL.monas(0.0)
    mo.location = (float(d["monas"][0]), float(d["monas"][1]), 0.0)
    mo.rotation_euler = (0, 0, float(d["rot"]))
    trees(d)
    return d
