"""#16 Bantargebang: ground, the terraced garbage mounds (heightfields + Geometry Nodes cap for the 1989->2026
time-lapse), haul ramp, roads, leachate ponds, 110 ha outline, kampung + trees around the site."""
import math, random
import bpy
import numpy as np
import jkt_lib as J
from env_ph import gltf_collection
import tl16 as T
from util16 import (NB, new_mat, lin, rgba, flat, coll, to_col, key_series, vis_keys, socket_keys, fr)


# ------------------------------------------------------------------ numpy value noise
class Noise:
    def __init__(s, seed=0, n=256):
        r = np.random.default_rng(seed)
        s.g = r.random((n, n)).astype(np.float64); s.n = n

    def __call__(s, x, y, scale):
        x = np.asarray(x, float) / scale; y = np.asarray(y, float) / scale
        x0 = np.floor(x); y0 = np.floor(y)
        fx, fy = x - x0, y - y0
        fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        n = s.n
        i0 = x0.astype(np.int64) % n; j0 = y0.astype(np.int64) % n
        i1 = (i0 + 1) % n; j1 = (j0 + 1) % n
        g = s.g
        a = g[i0, j0] * (1 - fx) + g[i1, j0] * fx
        b = g[i0, j1] * (1 - fx) + g[i1, j1] * fx
        return a * (1 - fy) + b * fy

    def fbm(s, x, y, scale, oct=4, gain=0.5):
        v = 0.0; amp = 1.0; tot = 0.0
        for k in range(oct):
            v = v + amp * s(x + 37.1 * k, y - 19.7 * k, scale / (2 ** k)); tot += amp; amp *= gain
        return v / tot              # ~0..1, mean 0.5


NZ = Noise(7)


def mound_height(name, X, Y, carve=True):
    """terraced landfill height (m) at world X, Y (numpy arrays)."""
    cx, cy, a, b, R, lifts, rot = T.MOUNDS[name]
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    lx = (X - cx) * c + (Y - cy) * s
    ly = -(X - cx) * s + (Y - cy) * c
    qx = np.abs(lx) - (a - R); qy = np.abs(ly) - (b - R)
    out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - R
    di = -out + (NZ.fbm(X, Y, 90.0, 3) - 0.5) * 22.0 + (NZ.fbm(X - 300, Y, 30.0, 2) - 0.5) * 6.0    # wobbly outline
    step = T.RUN + T.BENCH
    k = np.floor(np.maximum(di, 0) / step)
    frac = np.maximum(di, 0) - k * step
    # slope a little convex, benches tilt slightly outward
    u = np.clip(frac / T.RUN, 0, 1)
    u = 1 - (1 - u) ** 1.25
    bench = np.clip((frac - T.RUN) / T.BENCH, 0, 1) * 0.35
    H = T.LAYER_H * k + T.LAYER_H * u + bench
    Hmax = lifts * T.LAYER_H
    top = H >= Hmax
    H = np.minimum(H, Hmax)
    # surface lumps: small everywhere, fresh dump heaps on the top deck
    H = H + ((NZ.fbm(X, Y, 14.0, 3) - 0.5) * 1.6 + (NZ.fbm(X + 90, Y - 40, 40.0, 2) - 0.5) * 3.0) * np.clip(H / 3.0, 0, 1)
    heaps = np.clip((NZ.fbm(X + 500, Y, 22.0, 3) - 0.45) * 2.0, 0, 1) * 2.2
    # flat working pad around the tipping point (dozers keep it level)
    pad = np.clip(1 - np.hypot(X - T.DECK_DUMP[0], Y - T.DECK_DUMP[1]) / 30.0, 0, 1) * (name == "M")
    H = H + heaps * top * (1 - np.clip(pad * 2.5, 0, 1))
    # erosion gullies on the slopes (stretched noise along the fall line ~ radial)
    g = (NZ.fbm(X * 0.5 + Y * 0.0, Y * 0.5, 6.0, 2) - 0.5) * 0.9
    H = H + g * (~top) * (H > 1.0)
    apron = (NZ.fbm(X - 70, Y + 30, 7.0, 3) - 0.5) * 1.4 + 0.28 + di * 0.03 - (NZ.fbm(X, Y, 40.0, 2) < 0.45) * 0.4
    H = np.where(di < 0, np.maximum(apron, di * 0.3), H)            # spilled waste around the toe, then under the ground
    if carve and name == "M":
        H = H - slide_depth(X, Y)
    return H


def slide_depth(X, Y):
    """landslide scar on M's west face (depth of the slab that slides)."""
    sx, sy = T.SLIDE
    ex = (X - (sx + 22.0)) / 34.0
    ey = (Y - sy) / 26.0
    r = np.sqrt(ex * ex + ey * ey)
    m = np.clip(1 - r, 0, 1)
    return 5.0 * (m * m * (3 - 2 * m)) * (X < -60.0)


def grid_mesh(name, x0, x1, y0, y1, step, zfun, keep=None, mat=None):
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = zfun(X, Y)
    K = keep(X, Y, Z) if keep is not None else np.ones_like(Z, bool)
    idx = -np.ones((nx, ny), np.int64)
    kv = np.zeros((nx, ny), bool)
    # keep a vertex if any adjacent quad is kept
    q = K[:-1, :-1] | K[1:, :-1] | K[:-1, 1:] | K[1:, 1:]
    kv[:-1, :-1] |= q; kv[1:, :-1] |= q; kv[:-1, 1:] |= q; kv[1:, 1:] |= q
    n = int(kv.sum())
    idx[kv] = np.arange(n)
    verts = np.stack([X[kv], Y[kv], Z[kv]], 1)
    ii, jj = np.nonzero(q)
    faces = np.stack([idx[ii, jj], idx[ii + 1, jj], idx[ii + 1, jj + 1], idx[ii, jj + 1]], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n); me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(len(faces) * 4); me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 4, 4))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4))
    me.update(); me.validate()
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


# ------------------------------------------------------------------ Geometry Nodes: cap (time-lapse growth)
_CAP = {}


def cap_group():
    """shared node group: z = min(z, cap + noise). cap is a Value node keyed on the group's node tree (one curve for
    every mound, the ramp, the slab), following T.cap_keys()."""
    if "g" in _CAP:
        return _CAP["g"]
    ng = bpy.data.node_groups.new("cap", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    cv = N.new("ShaderNodeValue"); cv.name = "capval"
    pos = N.new("GeometryNodeInputPosition")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.05; nz.inputs["Detail"].default_value = 3
    L.new(pos.outputs[0], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 1.2
    L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(cv.outputs[0], ad.inputs[2])
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 0.6
    L.new(ad.outputs[0], sub.inputs[0])
    mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"
    L.new(sp.outputs["Z"], mn.inputs[0]); L.new(sub.outputs[0], mn.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(sp.outputs["X"], cb.inputs[0]); L.new(sp.outputs["Y"], cb.inputs[1]); L.new(mn.outputs[0], cb.inputs[2])
    st = N.new("GeometryNodeSetPosition")
    L.new(gi.outputs["Geometry"], st.inputs["Geometry"]); L.new(cb.outputs[0], st.inputs["Position"])
    L.new(st.outputs["Geometry"], go.inputs["Geometry"])
    sock = cv.outputs[0]
    for t, v in T.cap_keys():
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=fr(t))
    for fc in J.fcurves(ng.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"; k.easing = "EASE_IN_OUT"
    _CAP["g"] = ng
    return ng


CAP_WIN = (T.T_REWIND[0] - 0.05, T.T_GROW[1] + 0.35)


def add_cap(o, extra=None):
    """static object outside the time-lapse + a capped twin inside it: the animated node group then never forces a
    geometry/BVH rebuild on the frames outside 45-57 s (persistent data stays cheap)."""
    tw = o.copy(); tw.data = o.data; tw.name = o.name + "_cap"
    for c in o.users_collection:
        c.objects.link(tw)
    m = tw.modifiers.new("cap", "NODES"); m.node_group = cap_group()
    if extra:
        extra(tw)
    vis_keys(o, [(0.0, CAP_WIN[0]), (CAP_WIN[1], T.END + 1)])
    vis_keys(tw, [CAP_WIN])
    return tw


# ------------------------------------------------------------------ materials
PAL = [(0.00, (26, 26, 26)), (0.20, (60, 57, 52)), (0.32, (140, 138, 130)), (0.46, (100, 116, 132)), (0.50, (48, 62, 96)),
       (0.56, (112, 46, 38)), (0.60, (64, 86, 56)), (0.64, (140, 124, 70)), (0.68, (112, 88, 64)), (0.80, (134, 104, 106)),
       (0.83, (44, 42, 40)), (0.92, (84, 78, 70)), (0.97, (150, 148, 140))]


def _pal_cells(nb, vec, scale, pal=PAL):
    v = nb.N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = scale; v.inputs["Randomness"].default_value = 1.0
    nb.set(v.inputs["Vector"], vec)
    sep = nb.N.new("ShaderNodeSeparateColor"); nb.set(sep.inputs[0], v.outputs["Color"])
    rp = nb.N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    el = rp.color_ramp.elements
    el[0].position, el[0].color = pal[0][0], rgba(pal[0][1])
    el[1].position, el[1].color = pal[1][0], rgba(pal[1][1])
    for p, c in pal[2:]:
        e = el.new(p); e.color = rgba(c)
    nb.set(rp.inputs["Fac"], sep.outputs[0])
    return rp.outputs["Color"], v.outputs["Distance"], sep.outputs[1]


def trash_mat(name="trash", age=0.0, scar=False):
    """landfill surface by world position: dark organic muck under layers of household waste (bags, film, paper,
    bottles: black, pale, blue, red...) at three scales, soil-cover patches, weeds on older lifts, leachate streaks.
    Pale items capped (rule 42)."""
    m, nb = new_mat(name)
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    xyz = P
    warp = nb.vec(nb.math("ADD", X, nb.mr(nb.noise(xyz, 0.4, 2), 0, 1, -0.6, 0.6)), Y, Z)
    cA, dA, rA = _pal_cells(nb, warp, 3.2)      # ~0.3 m items
    cB, dB, rB = _pal_cells(nb, xyz, 0.9)       # ~1.1 m bags / clusters
    cC, dC, rC = _pal_cells(nb, xyz, 0.28)      # ~3.5 m dumped loads (overall tone)
    muck = nb.mix(nb.mr(nb.noise(xyz, 1.8, 4), 0.3, 0.7), rgba((38, 33, 28)), rgba((74, 66, 56)))
    # loads: each 3.5 m patch is darker / paler / browner
    load_tone = nb.mix(0.5, cC, rgba((96, 90, 82)))
    base = nb.mix(0.45, muck, load_tone)
    col = nb.mix(nb.mr(rB, 0.30, 0.34), base, cB)           # ~66 % covered by bags
    col = nb.mix(nb.mr(rA, 0.45, 0.48), col, cA)            # small items on top
    col = nb.mix(nb.math("MULTIPLY", nb.mr(dA, 0.32, 0.5), 0.6), col, muck)    # gaps between items
    waste = col
    # --- soil cover (greyish brown) in patches, more on slopes/benches of older lifts
    soil_t = nb.img("brown_mud_dry", "Diffuse", nb.scale(nb.vec(X, Y, 0.0), 1 / 3.0))
    soil = nb.mix(1.0, soil_t, rgba((168, 152, 136)), "MULTIPLY")
    zf = nb.mr(Z, 47.0, 4.0)
    oi = nb.N.new("ShaderNodeAttribute"); oi.attribute_type = "OBJECT"; oi.attribute_name = "age"
    agev = nb.math("MAXIMUM", nb.math("MULTIPLY", zf, 0.8), oi.outputs["Fac"])
    cov_n = nb.noise(xyz, 0.05, 5, 0.65)
    cover = nb.mr(nb.math("ADD", cov_n, nb.math("MULTIPLY", agev, 0.16)), 0.52, 0.60)
    soil = nb.mix(nb.math("MULTIPLY", nb.mr(rB, 0.85, 0.88), 0.8), soil, cB)       # bags poking through the cover
    col = nb.mix(cover, waste, soil)
    # --- weeds / grass on old slopes
    gr_t = nb.img("aerial_grass_rock", "Diffuse", nb.scale(nb.vec(X, Y, 0.0), 1 / 6.0))
    green = nb.mix(1.0, gr_t, rgba((150, 170, 110)), "MULTIPLY")
    green = nb.mix(nb.mr(nb.noise(xyz, 0.5, 3), 0.3, 0.7), green, rgba((62, 74, 40)))
    green = nb.mix(nb.mr(nb.noise(xyz, 1.4, 3), 0.35, 0.65), green, nb.mix(0.5, waste, rgba((70, 76, 46))))
    wn = nb.noise(xyz, 0.035, 5, 0.6)
    weeds = nb.mr(nb.math("ADD", wn, nb.math("MULTIPLY", agev, 0.26)), 0.68, 0.80)
    col = nb.mix(weeds, col, green)
    # --- leachate / wet streaks down the slopes (stretched along z)
    st = nb.noise(nb.vec(nb.math("MULTIPLY", X, 0.7), nb.math("MULTIPLY", Y, 0.7), nb.math("MULTIPLY", Z, 0.08)), 0.5, 3)
    wet = nb.mr(st, 0.62, 0.72)
    col = nb.mix(nb.math("MULTIPLY", wet, 0.55), col, rgba((26, 22, 18)))
    if scar:
        sx, sy = T.SLIDE
        dd = nb.N.new("ShaderNodeVectorMath"); dd.operation = "DISTANCE"; nb.set(dd.inputs[0], nb.vec(X, Y, 0.0))
        dd.inputs[1].default_value = (sx + 22.0, sy, 0)
        sc_on = nb.value("scar_on", [(0, 0.0), (T.T_SLIDE[0] + 0.6, 0.0), (T.T_SLIDE[1], 1.0)])
        scar_m = nb.math("MULTIPLY", nb.mr(dd.outputs["Value"], 30.0, 22.0), sc_on)
        col = nb.mix(nb.math("MULTIPLY", scar_m, 0.8), col, nb.mix(0.6, waste, rgba((40, 34, 28))))
    nb.set(b.inputs["Base Color"], col)
    # plastic sheen on items, matte muck/soil
    nb.set(b.inputs["Roughness"], nb.mixf(nb.math("MAXIMUM", cover, wet), nb.mr(dA, 0.0, 0.45, 0.42, 0.8), 0.9))
    h = nb.math("ADD", nb.math("MULTIPLY", nb.mr(dA, 0.0, 0.5, 1.0, 0.0), 0.35), nb.math("MULTIPLY", nb.mr(dB, 0.0, 0.6, 1.0, 0.0), 0.9))
    h = nb.math("ADD", h, nb.math("MULTIPLY", nb.mr(dC, 0.0, 0.7, 1.0, 0.0), 1.6))
    h = nb.math("ADD", h, nb.math("MULTIPLY", nb.noise(xyz, 3.0, 4), 0.3))
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.25
    nb.set(bp.inputs["Height"], h); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def ground_mat():
    """site floor (bare grey-brown dirt, tyre tracks) inside the 110 ha; fields, grass and dirt yards outside."""
    m, nb = new_mat("ground")
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    xy = nb.vec(X, Y, 0.0)
    dirt = nb.img("brown_mud_dry", "Diffuse", nb.scale(xy, 1 / 3.5))
    dirt = nb.mix(1.0, dirt, rgba((176, 164, 150)), "MULTIPLY")
    tracks = nb.img("aerial_sand", "Diffuse", nb.scale(xy, 1 / 9.0))
    dirt = nb.mix(0.35, dirt, nb.mix(1.0, tracks, rgba((150, 136, 120)), "MULTIPLY"))
    grass = nb.img("aerial_grass_rock", "Diffuse", nb.scale(xy, 1 / 7.0))
    grass = nb.mix(1.0, grass, rgba((150, 168, 120)), "MULTIPLY")
    path = nb.img("grass_path_2", "Diffuse", nb.scale(xy, 1 / 4.0))
    mac = nb.noise(xy, 0.004, 4)
    # outside: fields (green, some darker paddies / drier patches) and yards
    fld = nb.mix(nb.mr(nb.noise(xy, 0.006, 2), 0.4, 0.6), grass, nb.mix(1.0, grass, rgba((120, 150, 90)), "MULTIPLY"))
    fld = nb.mix(nb.mr(nb.noise(xy, 0.02, 3), 0.55, 0.65), fld, path)
    vor = nb.N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.012; nb.set(vor.inputs["Vector"], xy)
    sep = nb.N.new("ShaderNodeSeparateColor"); nb.set(sep.inputs[0], vor.outputs["Color"])
    fld = nb.mix(nb.math("MULTIPLY", nb.mr(sep.outputs[0], 0.6, 0.62), 0.6), fld, rgba((70, 92, 46)))
    # site mask (rounded rectangle, wobbly)
    x0, x1, y0, y1 = T.SITE
    wob = nb.mr(nb.noise(xy, 0.01, 3), 0, 1, -25, 25)
    ix = nb.math("MINIMUM", nb.math("SUBTRACT", X, x0 - 20), nb.math("SUBTRACT", x1 + 20, X))
    iy = nb.math("MINIMUM", nb.math("SUBTRACT", Y, y0 - 10), nb.math("SUBTRACT", y1 + 20, Y))
    inside = nb.mr(nb.math("ADD", nb.math("MINIMUM", ix, iy), wob), -6, 10)
    # kampung yards south of the site: packed dirt + concrete
    kam = nb.math("MULTIPLY", nb.mr(Y, -1350, -1250), nb.mr(Y, -300, -330))
    yard = nb.mix(nb.mr(nb.noise(xy, 0.05, 3), 0.4, 0.6), path, nb.mix(1.0, dirt, rgba((210, 200, 190)), "MULTIPLY"))
    col = nb.mix(nb.math("MULTIPLY", kam, nb.mr(nb.noise(xy, 0.03, 3), 0.25, 0.45, 0.55, 0.95)), fld, yard)
    col = nb.mix(inside, col, dirt)
    col = nb.mix(1.0, col, nb.vec(*(nb.mr(mac, 0.3, 0.7, 0.82, 1.12),) * 3), "MULTIPLY")
    nb.set(b.inputs["Base Color"], col)
    b.inputs["Roughness"].default_value = 0.92
    bw = nb.N.new("ShaderNodeRGBToBW"); nb.set(bw.inputs["Color"], col)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.03
    nb.set(bp.inputs["Height"], bw.outputs["Val"]); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def gravel_mat():
    m, nb = new_mat("haul_road")
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    xy = nb.vec(X, Y, 0.0)
    t = nb.img("aerial_sand", "Diffuse", nb.scale(xy, 1 / 6.0))
    d = nb.img("brown_mud_dry", "Diffuse", nb.scale(xy, 1 / 3.0))
    c = nb.mix(0.5, nb.mix(1.0, t, rgba((150, 140, 128)), "MULTIPLY"), nb.mix(1.0, d, rgba((150, 140, 128)), "MULTIPLY"))
    c = nb.mix(nb.mr(nb.noise(xy, 0.15, 3), 0.55, 0.7), c, rgba((52, 46, 40)))     # wet ruts
    nb.set(b.inputs["Base Color"], c)
    b.inputs["Roughness"].default_value = 0.9
    return m


def asphalt_mat():
    from env_ph import pbr
    return pbr("asphalt", "asphalt_02", scale=4.0, tint=(0.62, 0.62, 0.62), macro=0.3)


def pond_mat():
    """leachate pond: dark brown-black, rough enough never to mirror the sky white."""
    m, nb = new_mat("leachate")
    b = nb.bsdf()
    b.inputs["Base Color"].default_value = rgba((52, 46, 34))
    b.inputs["Roughness"].default_value = 0.6
    try:
        b.inputs["Specular IOR Level"].default_value = 0.2
    except Exception:
        pass
    return m


# ------------------------------------------------------------------ builders
def ground(col):
    g = grid_mesh("ground", -4200, 4200, -4600, 3800, 120.0, lambda X, Y: np.zeros_like(X), mat=ground_mat())
    to_col([g], col)
    return g


MOUND_OBJS = {}


def mounds(col):
    mats = {}
    for name, (cx, cy, a, b, R, lifts, rot) in T.MOUNDS.items():
        r = max(a, b) + 20
        step = 1.5 if name == "M" else 3.0
        mat = mats.setdefault("m", trash_mat("trash_M", scar=True)) if name == "M" else mats.setdefault("o", trash_mat("trash_old"))
        o = grid_mesh("mound_" + name, cx - r, cx + r, cy - r, cy + r, step, lambda X, Y, n=name: mound_height(n, X, Y),
                      keep=lambda X, Y, Z: Z > -0.2, mat=mat)
        o["age"] = 0.0 if name == "M" else {"B": 0.25, "C": 0.55, "D": 0.35, "E": 0.7}[name]
        to_col([o], col)
        add_cap(o)
        MOUND_OBJS[name] = o
    return MOUND_OBJS


def slide_slab(col):
    """the slab that slides off M's west face (top = uncarved surface, bottom = scar) + the debris fan at the toe."""
    sx, sy = T.SLIDE
    mat = bpy.data.materials["trash_M"]
    # same lattice as mound_M (origin -180, step 1.5) so the slab's rim meets the carved surface exactly
    g0 = -180.0
    x0 = g0 + 1.5 * math.floor((sx - 20 - g0) / 1.5); y0 = g0 + 1.5 * math.floor((sy - 32 - g0) / 1.5)
    x1, y1 = x0 + 1.5 * 54, y0 + 1.5 * 42
    top = grid_mesh("slab", x0, x1, y0, y1, 1.5, lambda X, Y: mound_height("M", X, Y, carve=False) + 0.03,
                    keep=lambda X, Y, Z: slide_depth(X, Y) > 0.01, mat=mat)
    to_col([top], col)
    tw = add_cap(top)
    # thicken downwards only once it moves (a static solidify pokes its walls through the rim = visible crack)
    so = top.modifiers.new("solid", "SOLIDIFY"); so.thickness = 2.5; so.offset = -1.0
    fps = bpy.context.scene.render.fps
    for t, on in ((0.0, False), (T.T_SLIDE[0] - 0.05, False), (T.T_SLIDE[0], True)):
        so.show_render = so.show_viewport = on
        so.keyframe_insert("show_render", frame=round(t * fps) + 1)
        so.keyframe_insert("show_viewport", frame=round(t * fps) + 1)
    # slide: down the fall line (-x) and down, then sink into the fan
    a, b = T.T_SLIDE
    key_series(top, "location", [(0, 0.0), (a, 0.0), (a + 1.2, -6.0), (b, -34.0)], index=0, interp="BEZIER")
    key_series(top, "location", [(0, 0.0), (a, 0.0), (a + 1.2, -3.5), (b, -24.0)], index=2, interp="BEZIER")
    key_series(top, "rotation_euler", [(0, 0.0), (a, 0.0), (b, math.radians(-6))], index=1, interp="BEZIER")
    vis_keys(top, [(0.0, CAP_WIN[0]), (CAP_WIN[1], b + 0.2)])     # twin covers the time-lapse window
    # debris fan at the toe (x < -160)
    def fan(X, Y):
        d = np.hypot((X - (sx - 26.0)) / 34.0, (Y - sy) / 40.0)
        return np.clip(1 - d, 0, 1) ** 0.8 * 7.0 + (NZ.fbm(X, Y, 5.0, 3) - 0.5) * 1.2 - 0.4
    fano = grid_mesh("slide_fan", sx - 64, sx + 12, sy - 44, sy + 44, 1.5, fan, keep=lambda X, Y, Z: Z > 0.0, mat=mat)
    fano.location.z = 0.0
    key_series(fano, "scale", [(0, 0.001), (a + 0.8, 0.001), (b + 0.2, 1.0)], index=2, interp="BEZIER")
    vis_keys(fano, [(a + 0.8, T.END + 1)])
    to_col([top, fano], col)
    return top, fano


def _smooth(pts, it=4):
    p = [np.array(v, float) for v in pts]
    for _ in range(it):
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1]); p = q
    return np.array(p)


def _resample(p, ds=1.0, closed=False):
    if closed:
        p = np.vstack([p, p[:1]])
    seg = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    n = int(s[-1] / ds)
    ss = np.linspace(0, s[-1], n + 1)
    out = np.stack([np.interp(ss, s, p[:, k]) for k in range(3)], 1)
    return out, ss


def centerline():
    pts = [(T.ROAD_X, -1700.0, 0.0), (T.ROAD_X, -600.0, 0.0)] + [tuple(v) for v in T.RAMP]
    p = _smooth(pts, 4)
    return _resample(p, 1.0)


def ramp(col):
    """haul road embankment from the gate up M's east flank to the top deck: gravel top 12 m, waste side slopes."""
    C, S = centerline()
    i0 = int(np.nonzero(C[:, 1] >= T.GATE_Y - 4)[0][0])
    C = C[i0::2]
    verts, faces, mids = [], [], []
    for k in range(len(C)):
        a = C[max(k - 1, 0)]; b = C[min(k + 1, len(C) - 1)]
        d = (b - a)[:2]; d = d / (np.linalg.norm(d) + 1e-9)
        n = np.array([-d[1], d[0]])
        z = C[k, 2]
        w = 6.5
        sw = w + 1.6 * (z + 0.6)
        row = [(-sw, -0.6), (-w, z), (w, z), (sw, -0.6)]
        for off, zz in row:
            verts.append((C[k, 0] + n[0] * off, C[k, 1] + n[1] * off, zz))
    nrow = 4
    for k in range(len(C) - 1):
        for j in range(nrow - 1):
            a = k * nrow + j
            faces.append((a, a + 1, a + nrow + 1, a + nrow)); mids.append(1 if j == 1 else 0)
    me = bpy.data.meshes.new("ramp"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new("ramp", me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(bpy.data.materials["trash_M"]); o.data.materials.append(gravel_mat())
    for p, mi in zip(me.polygons, mids):
        p.material_index = mi
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    to_col([o], col)
    add_cap(o)
    return o


def roads(col):
    """asphalt access road (x = ROAD_X) from the south to the gate, kampung lanes, haul tracks on the site floor."""
    am = asphalt_mat()
    gm = bpy.data.materials.get("haul_road") or gravel_mat()
    out = [J.box("road_main", (T.ROAD_X, -985.0, 0.03), (8.0, 1430.0, 0.06), am)]
    for y in (-520.0, -700.0, -880.0, -1060.0):
        out.append(J.box("lane", (T.ROAD_X - 260, y, 0.025), (520.0, 4.0, 0.05), am))
        out.append(J.box("lane", (T.ROAD_X + 230, y + 40, 0.025), (460.0, 4.0, 0.05), am))
    # gravel tracks between the mounds
    for (x0, y0, x1, y1) in ((T.ROAD_X, T.GATE_Y, -420.0, -200.0), (-420.0, -200.0, -520.0, 150.0), (T.ROAD_X, T.GATE_Y, 300.0, -180.0),
                             (300.0, -180.0, 640.0, -120.0), (-150.0, 160.0, 20.0, 270.0), (-150.0, 160.0, -250.0, 130.0)):
        L = math.hypot(x1 - x0, y1 - y0)
        o = J.box("track", ((x0 + x1) / 2, (y0 + y1) / 2, 0.02), (L, 10.0, 0.04), gm, rot_z=math.atan2(y1 - y0, x1 - x0))
        out.append(o)
    # gate: two posts + a beam + guard hut
    post = flat("gate_post", (120, 116, 108), 0.7)
    beam = flat("gate_beam", (168, 132, 40), 0.6)
    gy = T.GATE_Y + 4
    out += [J.box("gate_p1", (T.ROAD_X - 6.5, gy, 3.0), (0.6, 0.6, 6.0), post), J.box("gate_p2", (T.ROAD_X + 6.5, gy, 3.0), (0.6, 0.6, 6.0), post),
            J.box("gate_b", (T.ROAD_X, gy, 5.8), (13.6, 0.5, 0.9), beam),
            J.box("pos", (T.ROAD_X - 11, gy - 6, 1.6), (4.0, 3.0, 3.2), flat("pos_wall", (150, 140, 120), 0.8)),
            J.box("pos_r", (T.ROAD_X - 11, gy - 6, 3.3), (4.8, 3.8, 0.2), flat("pos_roof", (120, 60, 40), 0.7))]
    to_col(out, col)
    return out


def ponds(col):
    pm = pond_mat()
    out = []
    for (x, y, rx, ry) in ((-200.0, -215.0, 36.0, 20.0), (250.0, -200.0, 30.0, 18.0), (-120.0, 140.0, 22.0, 34.0), (560.0, 300.0, 40.0, 26.0)):
        # irregular outline (not a perfect ellipse = reads as a black hole from above)
        def keep(X, Y, Z, x=x, y=y, rx=rx, ry=ry):
            d = np.hypot((X - x) / rx, (Y - y) / ry)
            return d < 1.0 - (NZ.fbm(X + 31.0, Y - 17.0, 9.0, 3) - 0.5) * 0.7
        o = grid_mesh("pond", x - rx * 1.4, x + rx * 1.4, y - ry * 1.4, y + ry * 1.4, 1.0,
                      lambda X, Y: np.full_like(X, 0.06), keep=keep, mat=pm)
        out.append(o)
    to_col(out, col)
    return out


def boundary(col):
    """110 ha outline painted on the ground (info in 3D), only during the time-lapse."""
    x0, x1, y0, y1 = T.SITE
    m = flat("boundary", (214, 168, 40), 0.6, emit=(214, 168, 40), emit_str=0.6)
    out = []
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y0, x1 - x0 + 4, 4.0), ((x0 + x1) / 2, y1, x1 - x0 + 4, 4.0),
                             (x0, (y0 + y1) / 2, 4.0, y1 - y0 + 4), (x1, (y0 + y1) / 2, 4.0, y1 - y0 + 4)):
        o = J.box("bnd", (cx, cy, 0.6), (sx, sy, 1.2), m)
        vis_keys(o, [T.T_BOUNDARY]); out.append(o)
    to_col(out, col)
    return out


def _site_or_road(x, y):
    x0, x1, y0, y1 = T.SITE
    if x0 - 40 < x < x1 + 40 and y0 - 30 < y < y1 + 40:
        return True
    if abs(x - T.ROAD_X) < 11:
        return True
    rx, ry = T.RDF
    if abs(x - rx) < 95 and abs(y - ry) < 60:
        return True
    hx, hy = T.HOUSE
    if abs(x - hx) < 30 and abs(y - hy) < 34:
        return True
    for yl in (-520.0, -700.0, -880.0, -1060.0):
        if abs(y - yl) < 6 and x < T.ROAD_X or abs(y - yl - 40) < 6 and x > T.ROAD_X:
            return True
    return False


def kampung(col):
    out = []
    out.append(J.kampung((-560, 600, -1400, -300), 0.0, 9000, seed=16, size=(4.6, 7.6), storeys=(1, 2), avoid=_site_or_road,
                         name="kampung_s", grid=(8.6, 10.4)))
    # a few villages north/east/west of the site, separated by fields
    for i, (a, n) in enumerate((((-1500, -760, -700, 700), 900), ((760, 1600, -500, 600), 900), ((-600, 900, 760, 1300), 900))):
        out.append(J.kampung(a, 0.0, n * 2, seed=30 + i, size=(4.6, 7.6), storeys=(1, 2), avoid=_site_or_road, name=f"kampung{i}",
                             grid=(9.0, 11.0)))
    to_col(out, col)
    return out


def trees(col, n=900):
    libs = [gltf_collection(a) for a in ("island_tree_01", "island_tree_02", "tree_small_02")]
    rnd = random.Random(5)
    out = []
    tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1
        x, y = rnd.uniform(-1700, 1700), rnd.uniform(-1500, 1500)
        if _site_or_road(x, y):
            continue
        # cluster around villages / field edges
        if rnd.random() > 0.35 + 0.65 * float(NZ.fbm(np.array(x), np.array(y), 160.0, 2)) ** 2 * 2.2:
            continue
        lib = rnd.choice(libs)
        e = bpy.data.objects.new("tree", None); e.instance_type = "COLLECTION"; e.instance_collection = lib
        e.location = (x, y, 0.0); e.rotation_euler = (0, 0, rnd.uniform(0, 6.283)); e.scale = (rnd.uniform(1.4, 2.4),) * 3
        col.objects.link(e); out.append(e)
    return out
