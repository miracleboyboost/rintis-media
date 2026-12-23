"""#20 Taipei 101: the city around the tower. Real map data (Overture, OSM-derived, ODbL) in data/tpe.npz and real
terrain (AWS Terrain Tiles) in data/dem.npz, both with the origin at TW_NPZ in npz metres; here everything is
shifted so the tower centre is the origin. Hills to the south-east (Four Beasts Mountains), Yangmingshan north."""
import math, os, random
import bpy, bmesh
import numpy as np
import common as C
import env_ph as E
import jkt_lib as J
import city_lib as CL
import tower20 as TW

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
TW_NPZ = np.array([-30.0, 40.0])        # tower centre inside the Taipei 101 footprint (npz metres)
R_CITY = 2600.0


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


class DEM:
    def __init__(self):
        d = np.load(os.path.join(DATA, "dem.npz"))
        h = d["h"].astype(np.float64)
        bad = h < -5
        if bad.any():
            h[bad] = np.median(h[~bad])
        self.h, self.x0, self.y0, self.g = h, float(d["x0"]), float(d["y0"]), float(d["g"])
        self.h0 = self.raw(TW_NPZ[0], TW_NPZ[1])

    def raw(self, x, y):
        """bilinear height at npz coordinates (vectorised)."""
        fx = (np.asarray(x, float) - self.x0) / self.g; fy = (np.asarray(y, float) - self.y0) / self.g
        n1, n0 = self.h.shape
        x0 = np.clip(np.floor(fx).astype(int), 0, n0 - 2); y0 = np.clip(np.floor(fy).astype(int), 0, n1 - 2)
        wx = np.clip(fx - x0, 0, 1); wy = np.clip(fy - y0, 0, 1)
        H = self.h
        return (H[y0, x0] * (1 - wx) * (1 - wy) + H[y0, x0 + 1] * wx * (1 - wy) + H[y0 + 1, x0] * (1 - wx) * wy
                + H[y0 + 1, x0 + 1] * wx * wy)

    def z(self, xl, yl):
        """ground height relative to the tower base at LOCAL coordinates; flat city floor (<= 12 m) is levelled."""
        h = self.raw(np.asarray(xl) + TW_NPZ[0], np.asarray(yl) + TW_NPZ[1]) - self.h0
        return np.where(h < 12.0, np.clip(h, -3, 12) * 0.25, h - 9.0)


def terrain(dem):
    """18 x 18 km height field (30 m), forest on the slopes, grey urban ground on the flat."""
    G = 30.0
    # grid lines exactly on the cutaway / pit edges so deleting by face centre leaves straight borders
    x0, x1, y0, y1, _ = TW.CUT_BOX
    xs = np.unique(np.r_[np.arange(-8800, 8801, G), [x0, x1, -TW.PIT[0], TW.PIT[0]]])
    ys = np.unique(np.r_[np.arange(-8800, 8801, G), [y0, y1, TW.PIT[0]]])
    xs = xs[np.r_[True, np.diff(xs) > 1.0]]; ys = ys[np.r_[True, np.diff(ys) > 1.0]]
    for need in (x0, x1, -TW.PIT[0], TW.PIT[0]):
        assert np.isclose(xs, need).any()
    for need in (y0, y1, TW.PIT[0]):
        assert np.isclose(ys, need).any()
    XX, YY = np.meshgrid(xs, ys)
    Z = dem.z(XX, YY) - 0.25
    n1, n0 = Z.shape
    v = np.c_[XX.ravel(), YY.ravel(), Z.ravel()].astype(np.float32)
    ii = np.arange(n1 * n0).reshape(n1, n0)
    q = np.c_[ii[:-1, :-1].ravel(), ii[:-1, 1:].ravel(), ii[1:, 1:].ravel(), ii[1:, :-1].ravel()].astype(np.int32)
    me = bpy.data.meshes.new("terrain")
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(q), 4, np.int32))
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    o = J.link(bpy.data.objects.new("terrain", me))
    # material: urban grey ground below ~6 m, forest canopy texture on hills (by height + noise), no white
    m = bpy.data.materials.new("terrain"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 10
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.35; nz2.inputs["Detail"].default_value = 8
    L.new(geo.outputs["Position"], nz2.inputs["Vector"])
    hm = N.new("ShaderNodeMapRange"); hm.inputs["From Min"].default_value = 3.0; hm.inputs["From Max"].default_value = 14.0
    L.new(sep.outputs["Z"], hm.inputs["Value"])
    forest = N.new("ShaderNodeValToRGB")
    forest.color_ramp.elements[0].color = (*lin((34, 52, 30), ), 1); forest.color_ramp.elements[1].color = (*lin((74, 92, 52)), 1)
    e = forest.color_ramp.elements.new(0.55); e.color = (*lin((52, 74, 40)), 1)
    mx0 = N.new("ShaderNodeMath"); mx0.operation = "MULTIPLY_ADD"; mx0.inputs[1].default_value = 0.5
    L.new(nz.outputs["Fac"], mx0.inputs[0]); L.new(nz2.outputs["Fac"], mx0.inputs[2])
    L.new(mx0.outputs[0], forest.inputs["Fac"])
    urban = N.new("ShaderNodeValToRGB")
    urban.color_ramp.elements[0].color = (*lin((96, 94, 88)), 1); urban.color_ramp.elements[1].color = (*lin((128, 124, 116)), 1)
    L.new(nz2.outputs["Fac"], urban.inputs["Fac"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(hm.outputs["Result"], mix.inputs["Factor"])
    L.new(urban.outputs["Color"], mix.inputs[6]); L.new(forest.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; L.new(nz2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    me.materials.append(m)
    TW.add_cut(o)
    return o


def drape(name, v2, f, dem, dz, mat):
    """flat triangles from the npz, shifted to local and draped on the terrain (+dz)."""
    v = v2.astype(np.float64) - TW_NPZ
    keep = np.hypot(v[f].mean(1)[:, 0], v[f].mean(1)[:, 1]) < R_CITY + 1500
    f = f[keep]
    used, inv = np.unique(f, return_inverse=True)
    v = v[used]; f = inv.reshape(-1, 3)
    z = dem.z(v[:, 0], v[:, 1]) + dz
    o = CL.tri_mesh(name, v.astype(np.float32), f.astype(np.int32), 0.0, mat)
    co = np.zeros(len(v) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    co[:, 2] = z; o.data.vertices.foreach_set("co", co.ravel()); o.data.update()
    TW.add_cut(o)
    return o


def ground(d, dem):
    asph = E.pbr("asphalt", "asphalt_02", scale=3.0, tint=(0.6, 0.6, 0.6), macro=0.3)
    grass = E.pbr("grass", "aerial_grass_rock", scale=6.0, tint=(0.78, 0.9, 0.68), macro=0.3)
    drape("road_major", d["road_major_v"], d["road_major_f"], dem, 0.06, asph)
    drape("road_minor", d["road_minor_v"], d["road_minor_f"], dem, 0.05, asph)
    drape("green", d["green_v"], d["green_f"], dem, 0.08, grass)
    drape("water", d["water_v"], d["water_f"], dem, -0.2, CL.water_mat((54, 66, 62), 0.05, 2.0, "river"))


def buildings(d, dem):
    """real footprints, each building set on the terrain at its lowest corner."""
    dd = {k: d[k] for k in d.files}
    v = dd["b_v"].astype(np.float64).copy()
    v[:, :2] -= TW_NPZ
    loops, st, ln, bid, roof = dd["b_loops"], dd["b_start"], dd["b_len"], dd["b_id"], dd["b_roof"]
    # per building base height (min over its roof polygon vertices)
    rf = np.flatnonzero(roof == 1)
    base = np.zeros(len(dd["b_h"]))
    zz = dem.z(v[:, 0], v[:, 1])
    for k, fi in enumerate(rf):
        idx = loops[st[fi]:st[fi] + ln[fi]]
        base[bid[fi]] = zz[idx].min() - 0.3
    vb = np.zeros(len(v), np.int64)
    for fi in range(len(st)):
        vb[loops[st[fi]:st[fi] + ln[fi]]] = bid[fi]
    v[:, 2] += base[vb]
    dd["b_v"] = v.astype(np.float32)
    dist = np.hypot(v[:, 0], v[:, 1])
    keep = lambda xs, ys: np.hypot(xs, ys) < R_CITY
    o = CL.buildings(dd, keep=keep, name="bld")
    TW.add_cut(o)
    return o


def mall_from_points(pts):
    m = bpy.data.materials.new("mall"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 5.2; L.new(sep.outputs["Z"], dv.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(dv.outputs[0], fr.inputs[0])
    band = N.new("ShaderNodeMath"); band.operation = "LESS_THAN"; band.inputs[1].default_value = 0.3; L.new(fr.outputs[0], band.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(band.outputs[0], mx.inputs["Factor"])
    mx.inputs[6].default_value = (*lin((38, 64, 64)), 1); mx.inputs[7].default_value = (*lin((150, 144, 132)), 1)
    L.new(mx.outputs[2], b.inputs["Base Color"])
    ro = N.new("ShaderNodeMix"); ro.data_type = "FLOAT"; L.new(band.outputs[0], ro.inputs["Factor"])
    ro.inputs[2].default_value = 0.18; ro.inputs[3].default_value = 0.7; L.new(ro.outputs[0], b.inputs["Roughness"])
    bm = bmesh.new()
    A = [bm.verts.new((x, y, -0.3)) for x, y in pts]; B = [bm.verts.new((x, y, 31.2)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(B)
    me = bpy.data.meshes.new("mall"); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new("mall", me)); me.materials.append(m)
    # roof: grey concrete with a different material slot
    roofm = J.flat("mall_roof", (110, 108, 102), 0.85)
    me.materials.append(roofm)
    for p in me.polygons:
        if p.normal.z > 0.9:
            p.material_index = 1
    return o


def trees(d, dem, seed=3):
    """canopy instances: dense on the forested hills (in view), in parks and along big roads near the tower."""
    can = CL.tree_lib()
    rnd = np.random.default_rng(seed)
    pts = []
    # hills: sample the DEM area; keep where the terrain is clearly above the city floor
    n = 140000
    xs = rnd.uniform(-7000, 7000, n); ys = rnd.uniform(-7000, 7000, n)
    zz = dem.z(xs, ys)
    ok = zz > 6.0
    pts.append(np.c_[xs[ok], ys[ok], zz[ok] - 1.0])
    # parks / green polygons near the tower
    v = d["green_v"].astype(np.float64) - TW_NPZ; f = d["green_f"]
    tri = v[f]
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    c = tri.mean(1)
    near = np.hypot(c[:, 0], c[:, 1]) < R_CITY
    w = area * near
    k = int(w.sum() / 90.0)
    if k > 0:
        pick = rnd.choice(len(f), size=k, p=w / w.sum())
        r1, r2 = rnd.random(k), rnd.random(k)
        s1 = np.sqrt(r1)
        P = tri[pick, 0] * (1 - s1)[:, None] + tri[pick, 1] * (s1 * (1 - r2))[:, None] + tri[pick, 2] * (s1 * r2)[:, None]
        pts.append(np.c_[P, dem.z(P[:, 0], P[:, 1])])
    P = np.vstack(pts)
    # keep the tower site and the cutaway clear
    P = P[(np.abs(P[:, 0]) > 80) | (np.abs(P[:, 1]) > 80)]
    o = CL.scatter_trees(can, P, (3.2, 6.5), seed)
    # cutaway: delete instance points inside the cut box
    m = o.modifiers.new("cutzone", "NODES"); ng = TW.cut_group(); m.node_group = ng
    # point domain for the delete node inside a copy of the group
    ng2 = ng.copy(); ng2.name = "cutzone_pts"
    for nd in ng2.nodes:
        if nd.bl_idname == "GeometryNodeDeleteGeometry":
            nd.domain = "POINT"
    m.node_group = ng2
    sid = TW._sock(ng2, "Cut")
    import tl20 as T
    for f_, val in ((0, 0.0), (T.fr(T.T_CUT[0]), 1.0), (T.fr(T.T_CUT[1]), 0.0)):
        TW.gn_set(m, sid, val); TW.gn_key(o, m, sid, f_)
    for fc in J.fcurves(o.animation_data.action):
        for kk in fc.keyframe_points:
            kk.interpolation = "CONSTANT"
    o.modifiers.move(len(o.modifiers) - 1, 0)
    print("trees", len(P), flush=True)
    return o


def build():
    d = np.load(os.path.join(DATA, "tpe_cut.npz"))
    dem = DEM()
    terrain(dem)
    ground(d, dem)
    buildings(d, dem)
    mp = os.path.join(DATA, "tpe_mall.npy")
    mall_o = mall_from_points(np.load(mp) - TW_NPZ) if os.path.exists(mp) else None
    trees(d, dem)
    return dem, mall_o
