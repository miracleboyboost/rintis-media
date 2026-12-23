"""#21 Giza plateau: site terrain (2 m grid) + outer terrain (20 m grid), escarpment down to the Nile floodplain,
harbour basin and the Khufu branch channel, stepped quarry south of the pyramid, levelled bedrock pad, the sand
layer stripped at the start, rough bedrock that flattens, quay + causeway, date palms on the floodplain."""
import math, random
import bpy, bmesh
import numpy as np
import tl21 as T
import lib21 as L
import jkt_lib as J


def _noise2(x, y, seed=0):
    """cheap smooth value-noise sum (numpy), metres."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x)
    for k, (f, a) in enumerate(((1 / 260.0, 1.0), (1 / 90.0, 0.45), (1 / 33.0, 0.18))):
        ph = rng.uniform(0, 6.28, 4)
        out += a * (np.sin(x * f * 6.28 + ph[0]) * np.cos(y * f * 5.1 + ph[1]) +
                    0.6 * np.sin((x * 0.7 + y * 0.7) * f * 7.3 + ph[2]))
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def box_mask(x, y, b, soft):
    """1 inside box (x0,x1,y0,y1), fading to 0 over `soft` metres outside."""
    x0, x1, y0, y1 = b
    dx = np.maximum(np.maximum(x0 - x, x - x1), 0); dy = np.maximum(np.maximum(y0 - y, y - y1), 0)
    d = np.hypot(dx, dy)
    return 1 - smoothstep(0, soft, d)


def channel_dist(x, y):
    """distance to the Khufu branch centre line (harbour -> north-east)."""
    pts = np.array([(300.0, -110.0), (520.0, -40.0), (900.0, 160.0), (1500.0, 380.0), (2600.0, 700.0), (4200.0, 1200.0)])
    best = np.full_like(x, 1e9)
    for a, b in zip(pts, pts[1:]):
        ab = b - a; t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(x - (a[0] + ab[0] * t), y - (a[1] + ab[1] * t))
        best = np.minimum(best, d)
    return best


def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    # escarpment (wavy edge)
    ex = T.ESCARP_X[0] + 8 * np.sin(y / 140.0) + 5 * np.sin(y / 47.0 + 1.0)
    esc = smoothstep(ex, ex + (T.ESCARP_X[1] - T.ESCARP_X[0]), x)
    z_plat = 0.0 + 1.6 * _noise2(x, y, 1) * (1 - box_mask(x, y, (-150, 150, -150, 150), 120))
    z_plat += np.clip((-x - 300) / 2000.0, 0, 1) * 6.0          # desert rises slowly to the west
    # keep work areas flat
    for b, s in (((T.KH_HOOK[0] - 14, T.KH_HOOK[0] + 14, T.KH_HOOK[1] - 14, T.KH_HOOK[1] + 14), 30), (T.VILLAGE_BOX, 25), ((140, 200, -175, -118), 20), ((T.APP_X[0] - 8, T.APP_X[1] + 8, -185, -112), 12),
                 ((T.QUARRY_BOX[0] - 6, T.QUARRY_BOX[1] + 6, T.QUARRY_BOX[2] - 6, T.QUARRY_BOX[3] + 6), 15)):
        z_plat *= 1 - box_mask(x, y, b, s)
    z_flood = T.FLOOD_Z + 0.35 * _noise2(x * 2, y * 2, 3)
    z = z_plat * (1 - esc) + z_flood * esc
    # harbour basin + channel
    hb = box_mask(x, y, T.HARB_BOX, 7.0)
    ch = 1 - smoothstep(28.0, 38.0, channel_dist(x, y))
    w = np.maximum(hb, ch * (x > 280))
    z = z * (1 - w) + (T.WATER_Z - 2.6) * w
    # quarry: stepped terraces
    x0, x1, y0, y1 = T.QUARRY_BOX
    inq = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    dq = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    step = np.where(dq < 5, -2.4, np.where(dq < 10, -4.8, T.QUARRY_Z))
    z = np.where(inq, step, z)
    return z


def _grid(name, x0, x1, y0, y1, dx, zfn, mats, mat_fn):
    nx = int(round((x1 - x0) / dx)) + 1; ny = int(round((y1 - y0) / dx)) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys)
    Z = zfn(X, Y)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    faces = np.stack([a, b, c, d], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(len(faces) * 4); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
    me.update(); me.validate()
    o = J.link(bpy.data.objects.new(name, me))
    for m in mats:
        o.data.materials.append(m)
    # per-face material by centre / slope
    fc = verts[faces].mean(1)
    nrm = np.zeros(len(faces) * 3, np.float32); me.polygons.foreach_get("normal", nrm); nrm = nrm.reshape(-1, 3)
    mi = mat_fn(fc, nrm)
    me.polygons.foreach_set("material_index", mi.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    me.update()
    return o


def materials():
    return [L.tinted("sand", "coast_sand_01", (176, 148, 110), scale=5.0, macro=0.28, rough_add=0.2),           # 0 desert sand
            L.block_stone("quarry_rock", base=(166, 144, 110), brick_w=3.2, row_h=1.2, var=0.10, mortar=0.006,
                          mortar_dark=0.8, tscale=3.0),                                               # 1 cut limestone
            L.tinted("flood", "dry_ground_01", (112, 100, 70), scale=14.0, macro=0.3),               # 2 floodplain silt
            L.tinted("bedrock", "old_sandstone_02", (160, 138, 104), scale=4.0, macro=0.16, rough_add=0.35),         # 3 levelled bedrock
            L.tinted("fields", "dry_ground_01", (88, 104, 56), scale=10.0, macro=0.35)]              # 4 green fields


def mat_index(fc, nrm):
    x, y, z = fc[:, 0], fc[:, 1], fc[:, 2]
    mi = np.zeros(len(fc), int)
    x0, x1, y0, y1 = T.QUARRY_BOX
    inq = (x > x0 - 1) & (x < x1 + 1) & (y > y0 - 1) & (y < y1 + 1)
    mi[inq] = 1
    mi[(nrm[:, 2] < 0.55) & (z > T.FLOOD_Z + 2) & (np.abs(x) < 400)] = 1
    fl = z < T.FLOOD_Z + 2.5
    mi[fl] = 2
    rng = np.random.default_rng(5)
    fields = fl & (np.sin(x / 37.0 + np.sin(y / 53.0)) * np.cos(y / 29.0) > 0.15) & (x > 360)
    mi[fields] = 4
    pad = (np.abs(x) <= T.HALF + 3) & (np.abs(y) <= T.HALF + 3)
    mi[pad] = 3
    return mi


def build_terrain():
    mats = materials()
    site = (-260.0, 420.0, -440.0, 220.0)
    inner = lambda X, Y: height(X, Y)
    t_site = _grid("terrain_site", *site, 2.0, inner, mats, mat_index)
    def outer(X, Y):
        z = height(X, Y)
        ins = box_mask(X, Y, (site[0] + 25, site[1] - 25, site[2] + 25, site[3] - 25), 1.0)
        return z - 3.0 * ins
    t_out = _grid("terrain_outer", -4000.0, 6000.0, -4500.0, 4500.0, 20.0, outer, mats, mat_index)
    return t_site, t_out, mats


def build_water():
    """harbour basin + channel water surface (flat plane over the wet area)."""
    w = J.box("water", (1500.0, 0.0, T.WATER_Z - 0.05), (9000.0, 9000.0, 0.1), mat=L.water())
    # water only shows where the terrain is below it; elsewhere it is hidden under the ground
    return w


def sand_layer(mats):
    """loose sand covering the base square before work starts (sinks away during T_SAND)."""
    n = 64; s = T.HALF + 8
    xs = np.linspace(-s, s, n); X, Y = np.meshgrid(xs, xs)
    Z = 0.9 + 0.55 * _noise2(X * 3, Y * 3, 9)
    bm = bmesh.new()
    vv = [[bm.verts.new((X[j, i], Y[j, i], Z[j, i])) for i in range(n)] for j in range(n)]
    for j in range(n - 1):
        for i in range(n - 1):
            bm.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    # skirt down the edges
    edge = [vv[0][i] for i in range(n)] + [vv[j][n - 1] for j in range(1, n)] + [vv[n - 1][i] for i in range(n - 2, -1, -1)] + \
           [vv[j][0] for j in range(n - 2, 0, -1)]
    low = [bm.verts.new((v.co.x * 1.04, v.co.y * 1.04, -0.6)) for v in edge]
    for k in range(len(edge)):
        a, b = edge[k], edge[(k + 1) % len(edge)]
        try:
            bm.faces.new((b, a, low[k], low[(k + 1) % len(edge)]))
        except ValueError:
            pass
    bm.normal_update()
    o = L.mesh_from_bm("sand_layer", bm, mats[0], smooth=True)
    s0, s1 = T.T_SAND
    for t, z in ((0, 0.0), (s0, 0.0), (s1, -2.2)):
        o.location.z = z; o.keyframe_insert("location", index=2, frame=T.fr(t))
    L.vis_keys(o, [(T.T_REWIND[1] - 0.6, s1 + 0.1)])
    return o


def rough_bedrock(mats):
    """bumpy bedrock inside the base square; scale z -> 0 while it is levelled (T_FLAT)."""
    n = 90; s = T.HALF + 2
    xs = np.linspace(-s, s, n); X, Y = np.meshgrid(xs, xs)
    Z = 0.45 + 0.4 * _noise2(X * 4, Y * 4, 13)
    bm = bmesh.new()
    vv = [[bm.verts.new((X[j, i], Y[j, i], Z[j, i])) for i in range(n)] for j in range(n)]
    for j in range(n - 1):
        for i in range(n - 1):
            bm.faces.new((vv[j][i], vv[j][i + 1], vv[j + 1][i + 1], vv[j + 1][i]))
    o = L.mesh_from_bm("rough_bedrock", bm, mats[3], smooth=True)
    f0, f1 = T.T_FLAT
    for t, sz in ((0, 1.0), (f0, 1.0), (f1, 0.0)):
        o.scale = (1, 1, max(sz, 0.001)); o.keyframe_insert("scale", index=2, frame=T.fr(t))
    o.location.z = -0.04
    L.vis_keys(o, [(T.T_SAND[0], f1 + 0.1)])
    return o


def quay_and_causeway():
    st = L.block_stone("quay_stone", base=(160, 140, 108), brick_w=1.6, row_h=0.8)
    x0, x1, y0, y1 = T.HARB_BOX
    q = J.box("quay", (T.QUAY_X + 2.5, (y0 + y1) / 2, (T.QUAY_Z + T.WATER_Z - 3) / 2), (9.0, y1 - y0 + 10, T.QUAY_Z - T.WATER_Z + 3), st)
    # causeway: embankment from the quay up the escarpment to the plateau at the sledge lanes
    bm = bmesh.new()
    ya, yb = T.LANE_Y[0] - 6.0, T.LANE_Y[1] + 6.0
    xs = np.linspace(T.QUAY_X - 1.0, T.LANE_X[0] - 6.0, 30)
    prev = None
    for x in xs:
        u = (x - xs[0]) / (xs[-1] - xs[0])
        z = T.QUAY_Z + (0.0 - T.QUAY_Z) * (u * u * (3 - 2 * u))
        ring = [bm.verts.new((x, ya - 3, T.FLOOD_Z - 1)), bm.verts.new((x, ya, z)), bm.verts.new((x, yb, z)), bm.verts.new((x, yb + 3, T.FLOOD_Z - 1))]
        if prev:
            for i in range(3):
                bm.faces.new((prev[i], ring[i], ring[i + 1], prev[i + 1]))
        prev = ring
    cw = L.mesh_from_bm("causeway", bm, L.tinted("causeway", "coast_sand_01", (178, 150, 112), scale=3.0), smooth=False)
    return q, cw


def palm_collection():
    """one date palm (trunk + 16 fronds), kept in an excluded collection for instancing."""
    col = bpy.data.collections.new("lib_palm"); bpy.context.scene.collection.children.link(col)
    trunk_m = L.tinted("palm_trunk", "brown_planks_03", (96, 78, 58), scale=0.6, macro=0.1)
    leaf_m = bpy.data.materials.new("palm_leaf"); leaf_m.use_nodes = True
    b = leaf_m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*L.lin((58, 74, 38)), 1); b.inputs["Roughness"].default_value = 0.7
    out = []
    for v in range(3):
        rnd = random.Random(40 + v)
        H_ = rnd.uniform(9.0, 14.0)
        bm = bmesh.new()
        segs = 10; prev = None
        lean = rnd.uniform(-0.06, 0.06)
        for i in range(segs + 1):
            z = H_ * i / segs; r = 0.24 - 0.06 * i / segs
            ring = [bm.verts.new((math.cos(a) * r + lean * z * z / H_, math.sin(a) * r, z)) for a in np.linspace(0, 6.283, 9)[:-1]]
            if prev:
                for k in range(8):
                    bm.faces.new((prev[k], prev[(k + 1) % 8], ring[(k + 1) % 8], ring[k]))
            prev = ring
        top = (lean * H_, 0.0, H_)
        tr = L.mesh_from_bm(f"palm_trunk{v}", bm, trunk_m, smooth=True)
        bm = bmesh.new()
        for k in range(16):
            az = 2 * math.pi * k / 16 + rnd.uniform(-0.15, 0.15)
            el = rnd.uniform(0.15, 0.75); Lf = rnd.uniform(3.2, 4.4)
            pts = []
            for j in range(9):
                u = j / 8.0
                d = Lf * u
                zz = d * math.sin(el) - 1.6 * u * u * Lf / 4
                rr = d * math.cos(el)
                w = 0.45 * math.sin(math.pi * min(1.0, u * 1.1 + 0.05))
                c = (top[0] + rr * math.cos(az), top[1] + rr * math.sin(az), top[2] + zz)
                sd = (-math.sin(az) * w, math.cos(az) * w, 0)
                pts.append((bm.verts.new((c[0] - sd[0], c[1] - sd[1], c[2] - 0.08 * w)), bm.verts.new((c[0] + sd[0], c[1] + sd[1], c[2] - 0.08 * w)),
                            bm.verts.new((c[0], c[1], c[2] + 0.05))))
            for a, bb in zip(pts, pts[1:]):
                bm.faces.new((a[0], bb[0], bb[2], a[2])); bm.faces.new((a[2], bb[2], bb[1], a[1]))
        lf = L.mesh_from_bm(f"palm_leaves{v}", bm, leaf_m, smooth=True)
        sub = bpy.data.collections.new(f"palm{v}"); col.children.link(sub)
        for o in (tr, lf):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            sub.objects.link(o)
        out.append(sub)
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True
    return out


def palms(n=900, seed=7):
    libs = palm_collection()
    rnd = random.Random(seed)
    k = 0; tries = 0
    pts = []
    while k < n and tries < n * 30:
        tries += 1
        x = rnd.uniform(205, 3200); y = rnd.uniform(-2200, 2400)
        d = float(channel_dist(np.array([x]), np.array([y]))[0])
        hb = float(box_mask(np.array([x]), np.array([y]), T.HARB_BOX, 1.0)[0])
        if d < 42 or hb > 0 or x < 215:
            continue
        # groves: denser along the channel and in clumps
        dens = 0.7 * math.exp(-max(0.0, d - 42) / 160.0) + 0.3 * (math.sin(x / 90.0) * math.cos(y / 70.0) > 0.4)
        if rnd.random() > dens:
            continue
        z = float(height(np.array([x]), np.array([y]))[0])
        e = bpy.data.objects.new("palm", None); e.instance_type = "COLLECTION"; e.instance_collection = rnd.choice(libs)
        e.location = (x, y, z - 0.2); e.rotation_euler = (0, 0, rnd.uniform(0, 6.283)); s = rnd.uniform(0.85, 1.15); e.scale = (s, s, s)
        J.link(e); k += 1
    return k


def build():
    ts, to, mats = build_terrain()
    w = build_water()
    sl = sand_layer(mats)
    rb = rough_bedrock(mats)
    q = quay_and_causeway()
    npalm = palms()
    print("palms", npalm, flush=True)
    return {"terrain": ts, "outer": to, "mats": mats, "sand_layer": sl, "rough": rb}
