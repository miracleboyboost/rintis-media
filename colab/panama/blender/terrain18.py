"""#18 Panama: landscape. Height field (numpy) -> grid meshes (outer 24 m + core 5 m), swappable patches for the old
locks site, the 2016 locks site and the French cut; sea, lake, swamps, Gatun Dam, landslide slab, jungle trees."""
import math, random
import bpy
import numpy as np
import jkt_lib as J
import tl18 as T
from util18 import NB, new_mat, lin, rgba, flat, coll, to_col, key_series, vis_keys, socket_keys, fr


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
        return v / tot


NZ = Noise(18)


def ss(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def river_x(Y):
    return -640.0 + 170.0 * np.sin(np.asarray(Y, float) / 520.0) + 60.0 * np.sin(np.asarray(Y, float) / 170.0 + 1.0)


# ------------------------------------------------------------------ height field
RECT_OLD = (-60.0, 100.0, -520.0, 520.0)
RECT_NEW = (300.0, 620.0, -700.0, 700.0)
RECT_CUT = (820.0, 1140.0, -640.0, 700.0)
PIT = (58.5, 95.0, 200.0, 440.0)          # cutaway pit beside east lane, chamber 0


def natural(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    n1 = NZ.fbm(X, Y, 650.0, 4); n2 = NZ.fbm(X + 3000, Y - 500, 170.0, 3); n3 = NZ.fbm(X - 900, Y + 200, 60.0, 2)
    land = 2.6 + 2.6 * n2 + 1.2 * n3
    # east hills (jungle), crest ~80 m
    east = 82.0 * ss(520, 1000, X + 90 * (n1 - 0.5)) * (0.65 + 0.7 * n1) * (1 - 0.35 * ss(1500, 2600, X))
    # west / south hills; islands in the lake basin
    west = 70.0 * ss(-1500, -2500, X + 200 * (n1 - 0.5)) * (0.6 + 0.8 * n2)
    isl = 48.0 * np.clip((NZ.fbm(X + 77, Y - 41, 520.0, 4) - 0.52) * 3.2, 0, 1) * ss(-700, -1100, Y)
    south = 60.0 * ss(-2600, -3600, Y) * (0.6 + 0.8 * n1)
    # lake basin floor (south of the dam line) sits lower, but above the river level 3.5
    basin = ss(T.DAM_Y + 80, T.DAM_Y - 120, Y)
    land = land * (1 - basin) + (6.2 + 5.0 * n2 + 2.0 * n3) * basin
    h = land + np.maximum.reduce([east, west, isl, south])
    # bank between old and new locks / east of the old upper approach stays above the lake (z ~ 31)
    bank = ss(66, 110, X) * ss(330, 300, X) * ss(-470, -500, Y) * ss(-900, -760, Y)
    h = np.maximum(h, 31.0 * bank + h * (1 - bank))
    # dam abutment west of the old locks
    abut = ss(-150, -120, X) * ss(-60, -70, X) * ss(-640, -610, Y) * ss(-460, -480, Y)
    h = h * (1 - abut) + 31.0 * abut
    # Chagres: channel to the sea north of the dam (sea plane fills it), in the valley south of it (lake plane, 3.5)
    d = np.abs(X - river_x(Y))
    north = Y > T.DAM_Y - 60
    ch_n = -2.6 * (1 - ss(28, 44, d)) + h * ss(28, 44, d)
    ch_s = 1.8 * (1 - ss(24, 38, d)) + h * ss(24, 38, d)
    h = np.where(north, np.minimum(h, ch_n), np.minimum(h, ch_s))
    # coast: land falls into the sea north of COAST_Y
    w = ss(T.COAST_Y - 70, T.COAST_Y + 50, Y + 90 * (n1 - 0.5))
    sea = -4.0 - np.clip((Y - T.COAST_Y) * 0.012, 0, 22) + 2.0 * (n2 - 0.5)
    h = h * (1 - w) + sea * w
    # swamps (shallow depressions)
    for (cx, cy, rx, ry) in (T.SWAMP1, T.SWAMP2):
        e = np.hypot((X - cx) / rx, (Y - cy) / ry) + 0.25 * (n3 - 0.5)
        h = np.where(e < 1.6, np.minimum(h, 0.6 + 0.9 * np.clip(e, 0, 1.6) + (h - 2.3) * ss(1.0, 1.6, e)), h)
    return h


def _chamber_of(Y):
    k = np.clip(np.floor((T.Y0 - Y) / T.L_CH), 0, 2).astype(int)
    return k


def old_site(X, Y, h):
    """graded pads beside the old locks, approach channels (outside the patch rect too)."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    ax = np.abs(X)
    # pad level by chamber, ramped across the gate lines
    pad = np.interp(-Y, [-520, -T.Y0 + 30, -T.gate_y(1) - 30, -T.gate_y(1) + 30, -T.gate_y(2) - 30, -T.gate_y(2) + 30, 520],
                    [T.PAD[0], T.PAD[0], T.PAD[0], T.PAD[1], T.PAD[1], T.PAD[2], T.PAD[2]])
    inpad = ss(240, 150, ax) * ss(560, 500, Y) * ss(-560, -500, Y)
    h = h * (1 - inpad) + pad * inpad
    # north approach channel to the sea
    chn = ss(95, 75, ax) * ss(470, 500, Y)
    h = h * (1 - chn) + (-13.0) * chn
    # south (lake) approach
    chs = ss(80, 66, ax) * ss(-500, -540, Y)
    h = h * (1 - chs) + 10.0 * chs
    return h


def new_site(X, Y, h):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    ys = [T.NY0 - j * T.NL for j in range(4)]
    pad = np.interp(-Y, [-760, -ys[0], -ys[1] - 30, -ys[1] + 30, -ys[2] - 30, -ys[2] + 30, 760],
                    [T.PAD[0], T.PAD[0], T.PAD[0], T.PAD[1], T.PAD[1], T.PAD[2], T.PAD[2]])
    inpad = ss(250, 300, X) * ss(640, 600, X) * ss(720, 660, Y) * ss(-720, -660, Y)
    h = h * (1 - inpad) + pad * inpad
    chn = ss(330, 345, X) * ss(430, 415, X) * ss(T.NY0 - 10, T.NY0 + 20, Y)
    h = h * (1 - chn) + (-13.0) * chn
    chs = ss(330, 345, X) * ss(430, 415, X) * ss(ys[3] + 10, ys[3] - 20, Y)
    h = h * (1 - chs) + 10.0 * chs
    lane = (X > T.NX - T.NW / 2 - T.NSW - 1) & (X < T.NX + T.NW / 2 + T.NSW + 1) & (Y < ys[0] + 1) & (Y > ys[3] - 1)
    return np.where(lane, -22.0, h)


def cut_shape(X, Y, h):
    d = np.abs(np.asarray(X, float) - T.CUT_X)
    prof = T.CUT_BOT + np.maximum(0, d - 20) * 0.62 + np.maximum(0, d - 60) * 0.5
    inside = (Y > T.CUT_Y[0] - 40) & (Y < T.CUT_Y[1] + 60)
    taper = ss(T.CUT_Y[0] - 40, T.CUT_Y[0] + 60, Y)
    prof = prof + (1 - taper) * 60.0
    return np.where(inside, np.minimum(h, prof), h)


def height(X, Y, old_cut=True, new_cut=True, dug=True):
    h = natural(X, Y)
    h = old_site(X, Y, h)
    if dug:
        h = cut_shape(X, Y, h)
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    if old_cut:
        lock = (X > -60.5) & (X < 60.5) & (Y > -500.5) & (Y < 500.5)
        h = np.where(lock, -22.0, h)
        pit = (X > PIT[0] - 0.5) & (X < PIT[1]) & (Y > PIT[2]) & (Y < PIT[3])
        h = np.where(pit, -14.0, h)
    if new_cut:
        h = new_site(X, Y, h)
    return h


# ------------------------------------------------------------------ meshes
def grid(name, x0, x1, y0, y1, step, zfun, holes=(), lower_in=None, attrs=None):
    nx = int(round((x1 - x0) / step)) + 1; ny = int(round((y1 - y0) / step)) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys, indexing="xy")
    Z = zfun(X, Y)
    if lower_in is not None:
        a, b, c, d = lower_in
        m = (X > a) & (X < b) & (Y > c) & (Y < d)
        Z = np.where(m, Z - 2.5, Z)
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="xy")
    a = (jj * nx + ii).ravel()
    F = np.stack([a, a + 1, a + nx + 1, a + nx], 1)
    if holes:
        cx = (X[:-1, :-1] + step / 2).ravel(); cy = (Y[:-1, :-1] + step / 2).ravel()
        keep = np.ones(len(F), bool)
        for (h0, h1, h2, h3) in holes:
            keep &= ~((cx > h0) & (cx < h1) & (cy > h2) & (cy < h3))
        F = F[keep]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 4); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32))
    me.update(); me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    if hasattr(me, "shade_smooth"):
        me.shade_smooth()
    if attrs:
        for an, fn in attrs.items():
            at = me.attributes.new(an, "FLOAT", "POINT")
            at.data.foreach_set("value", fn(X, Y).astype(np.float32).ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o, X, Y, Z


# ------------------------------------------------------------------ materials
def ground_mat(name="ground", soil_value=None):
    """by height/slope: sea floor sand, beach, grass clearings near the works, jungle canopy on hills (domes of
    crowns, several greens), mud band on the lake shore (22-26.6, shows in the 2023 drought), fresh soil where the
    'soil' attribute says so (French cut, graded pads)."""
    m, nb = new_mat(name)
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    g = nb.N.new("ShaderNodeNewGeometry")
    nz = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(nz.inputs[0], g.outputs["Normal"])
    flatn = nb.mr(nz.outputs["Z"], 0.80, 0.95)                        # 1 = flat
    att = nb.N.new("ShaderNodeAttribute"); att.attribute_name = "soil"
    clr = nb.N.new("ShaderNodeAttribute"); clr.attribute_name = "clear"
    # canopy: crowns 6-12 m
    vc = nb.N.new("ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value = 0.11; nb.set(vc.inputs["Vector"], P)
    vc2 = nb.N.new("ShaderNodeTexVoronoi"); vc2.inputs["Scale"].default_value = 0.32; nb.set(vc2.inputs["Vector"], P)
    tone = nb.noise(P, 0.004, 3)
    crown = nb.N.new("ShaderNodeValToRGB"); el = crown.color_ramp.elements
    el[0].position, el[0].color = 0.0, rgba((30, 46, 22)); el[1].position, el[1].color = 1.0, rgba((70, 92, 40))
    e = el.new(0.35); e.color = rgba((44, 64, 28)); e = el.new(0.7); e.color = rgba((58, 80, 34))
    sepc = nb.N.new("ShaderNodeSeparateColor"); nb.set(sepc.inputs[0], vc.outputs["Color"])
    nb.set(crown.inputs["Fac"], nb.math("ADD", nb.math("MULTIPLY", sepc.outputs[0], 0.6), nb.math("MULTIPLY", tone, 0.5)))
    shade = nb.mr(vc.outputs["Distance"], 0.2, 0.75, 1.0, 0.45)          # dark gaps between crowns
    canopy = nb.mix(1.0, crown.outputs["Color"], nb.vec(shade, shade, shade), "MULTIPLY")
    # leaf clumps inside each crown: breaks the flat voronoi cells (read as low-poly facets up close)
    leaf = nb.noise(P, 0.55, 8)
    lf = nb.mr(leaf, 0.3, 0.7, 0.62, 1.18)
    canopy = nb.mix(1.0, canopy, nb.vec(lf, lf, lf), "MULTIPLY")
    # grass / clearings (dull, slightly yellow)
    gtone = nb.noise(P, 0.03, 4)
    grass = nb.mix(gtone, rgba((78, 88, 46)), rgba((104, 104, 60)))
    gimg = nb.img("aerial_grass_rock", "Diffuse", nb.scale(P, 1 / 14.0))
    if gimg is not None:
        gph = nb.mix(1.0, gimg, rgba((150, 150, 120)), "MULTIPLY")
        grass = nb.mix(0.75, grass, gph)
    soil = nb.mix(nb.noise(P, 0.08, 4), rgba((112, 84, 58)), rgba((138, 108, 74)))
    mud = nb.mix(nb.noise(P, 0.05, 3), rgba((92, 80, 64)), rgba((118, 104, 82)))
    sand = nb.mix(nb.noise(P, 0.05, 3), rgba((140, 126, 96)), rgba((156, 142, 110)))
    seabed = rgba((70, 70, 56))
    # clearings: flat & low, or attribute 'clear' (pads, camps)
    lowflat = nb.math("MULTIPLY", flatn, nb.mr(Z, 9.0, 5.0))
    isgrass = nb.math("MAXIMUM", lowflat, clr.outputs["Fac"])
    col = nb.mix(isgrass, canopy, grass)
    col = nb.mix(nb.mr(Z, 2.2, 1.0), col, sand)                       # beach
    col = nb.mix(nb.mr(Z, 0.0, -1.5), col, seabed)
    # lake shore mud band (only where the ground is outside the clearing pads, west/south basin)
    band = nb.math("MULTIPLY", nb.mr(Z, 21.4, 22.6), nb.mr(Z, 26.9, 26.4))
    band = nb.math("MULTIPLY", band, nb.mr(Y, -470.0, -520.0))
    col = nb.mix(band, col, mud)
    sv = att.outputs["Fac"]
    if soil_value is not None:
        sv = nb.math("MULTIPLY", sv, soil_value)
    col = nb.mix(sv, col, soil)
    nb.set(b.inputs["Base Color"], col)
    nb.set(b.inputs["Roughness"], 0.92)
    # crown relief
    bump = nb.N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 2.0
    hgt = nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, nb.math("ADD", vc.outputs["Distance"], nb.math("MULTIPLY", vc2.outputs["Distance"], 0.4))),
                  nb.math("SUBTRACT", 1.0, isgrass))
    nb.set(bump.inputs["Height"], hgt)
    nb.set(b.inputs["Normal"], bump.outputs["Normal"])
    return m


def water_mat(name, rgb=(46, 66, 62), rough=0.62, boil_keys=None, spec=0.22):
    """matte water (rule: glossy water mirrors the sky white). boil_keys: [(t, 0..1)] -> turbulent lighter patch."""
    m, nb = new_mat(name)
    boil = nb.value("boil", boil_keys, "BEZIER") if boil_keys else None
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    n = nb.noise(P, 0.06, 4)
    col = nb.mix(n, rgba(tuple(int(c * 0.86) for c in rgb)), rgba(rgb))
    bump = nb.N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.18; bump.inputs["Distance"].default_value = 0.4
    w = nb.noise(P, 0.35, 3)
    hg = w
    if boil is not None:
        bn = nb.N.new("ShaderNodeTexNoise"); bn.noise_dimensions = "4D"; bn.inputs["Scale"].default_value = 0.22
        bn.inputs["Detail"].default_value = 5; nb.set(bn.inputs["Vector"], P)
        tw = nb.N.new("ShaderNodeValue"); socket_keys(tw.outputs[0], [(0, 0.0), (T.END, T.END * 1.6)])
        nb.set(bn.inputs["W"], tw.outputs[0])
        hg = nb.math("ADD", w, nb.math("MULTIPLY", bn.outputs["Fac"], nb.math("MULTIPLY", boil, 3.0)))
        foam = nb.math("MULTIPLY", nb.mr(bn.outputs["Fac"], 0.55, 0.75), boil)
        col = nb.mix(foam, col, rgba((112, 124, 116)))
    nb.set(bump.inputs["Height"], hg)
    nb.set(b.inputs["Normal"], bump.outputs["Normal"])
    nb.set(b.inputs["Base Color"], col)
    nb.set(b.inputs["Roughness"], rough)
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except Exception:
        pass
    return m


# ------------------------------------------------------------------ build
def ground(col):
    holes = [RECT_OLD, RECT_NEW, RECT_CUT]
    core = (-700.0, 1300.0, -900.0, 900.0)
    gm = ground_mat("ground")

    def clear(X, Y):
        ax = np.abs(X)
        c = ss(250, 160, ax) * ss(580, 500, Y) * ss(-560, -500, Y)
        c = np.maximum(c, ss(260, 300, X) * ss(660, 620, X) * ss(760, 700, Y) * ss(-760, -700, Y))
        for (cx, cy), r in ((T.CAMP_F, 70.0), (T.CAMP_US, 60.0)):
            c = np.maximum(c, ss(r, r * 0.7, np.hypot(X - cx, Y - cy)))
        dam = ss(-2300, -2250, X) * ss(-60, -100, X) * ss(T.DAM_Y + 110, T.DAM_Y + 90, Y) * ss(T.DAM_Y - 110, T.DAM_Y - 90, Y)
        return np.maximum(c, dam)

    zero = lambda X, Y: np.zeros_like(X)
    out, *_ = grid("ground_outer", -3600, 3600, -4200, 4800, 24.0, lambda X, Y: height(X, Y), holes=[core],
                   lower_in=None, attrs={"soil": zero, "clear": clear})
    out.data.materials.append(gm)
    cor, *_ = grid("ground_core", core[0], core[1], core[2], core[3], 5.0, lambda X, Y: height(X, Y), holes=holes,
                   attrs={"soil": zero, "clear": clear})
    cor.data.materials.append(gm)
    to_col([out, cor], col)
    # ---- old locks site: cut (present) / natural (1881-1906) that is excavated top-down before the walls rise
    soil_old = lambda X, Y: ((X > 58) & (X < 96) & (Y > 199) & (Y < 441)).astype(float)
    ocut, *_ = grid("site_old_cut", *RECT_OLD, 5.0, lambda X, Y: height(X, Y, old_cut=True), attrs={"soil": soil_old, "clear": lambda X, Y: np.ones_like(X)})
    onat, *_ = grid("site_old_nat", *RECT_OLD, 5.0, lambda X, Y: height(X, Y, old_cut=False),
                    attrs={"soil": zero, "clear": clear, "zcut": lambda X, Y: height(X, Y, old_cut=True)})
    for o in (ocut, onat):
        o.data.materials.append(gm)
    vis_keys(ocut, [(0, T.T_PAST), (T.T_LOCKS[0] - 0.2, T.END + 1)])
    vis_keys(onat, [(T.T_PAST, T.T_LOCKS[0] - 0.2)])
    import locks18 as LK
    LK.add_cap_mod(onat, [(0, 120.0), (T.T_LOCKS[0] - 2.0, 120.0), (T.T_LOCKS[0] - 0.25, -22.0)], noise=2.0, floor_attr="zcut")
    # ---- new locks site
    ncut, *_ = grid("site_new_cut", *RECT_NEW, 5.0, lambda X, Y: height(X, Y), attrs={"soil": zero, "clear": lambda X, Y: np.ones_like(X)})
    nnat, *_ = grid("site_new_nat", *RECT_NEW, 5.0, lambda X, Y: height(X, Y, new_cut=False),
                    attrs={"soil": zero, "clear": clear, "zcut": lambda X, Y: height(X, Y, new_cut=True)})
    for o in (ncut, nnat):
        o.data.materials.append(gm)
    vis_keys(ncut, [(0, T.T_PAST), (T.T_NEWDIG[1] - 0.05, T.END + 1)])
    vis_keys(nnat, [(T.T_PAST, T.T_NEWDIG[1])])
    LK.add_cap_mod(nnat, [(0, 120.0), (T.T_NEWDIG[0], 120.0), (T.T_NEWDIG[1] - 0.1, -24.0)], noise=2.0, floor_attr="zcut")
    # ---- French cut: shape key natural -> dug, soil colour follows the digging
    dig = [(0, 1.0), (T.T_PAST - 0.05, 1.0), (T.T_PAST, 0.0), (T.T_DIG[0], 0.0), (T.T_DIG[1], 1.0)]
    cm = gm.copy(); cm.name = "ground_cut"
    nbc = NB(cm)
    # soil colour only while the French dig (bare earth); before 1881 and after 1914 the cut is overgrown
    dv = nbc.value("digval", [(0, 0.0), (T.T_DIG[0], 0.0), (T.T_DIG[1], 1.0), (T.T_DAM[0], 1.0), (T.T_DAM[0] + 0.05, 0.25)])
    # multiply the soil attribute by the dig value
    att = [n for n in cm.node_tree.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "soil"][0]
    old = [lk for lk in cm.node_tree.links if lk.from_node == att]
    mul = nbc.math("MULTIPLY", att.outputs["Fac"], dv)
    for lk in old:
        to = lk.to_socket
        cm.node_tree.links.remove(lk)
        cm.node_tree.links.new(mul, to)
    def soil_cut(X, Y):
        hn = height(X, Y, dug=False); hd = height(X, Y, dug=True)
        return np.clip((hn - hd) / 1.5, 0, 1)
    cut, X, Y, Z = grid("site_cut", *RECT_CUT, 5.0, lambda X, Y: height(X, Y, dug=True), attrs={"soil": soil_cut, "clear": clear})
    cut.data.materials.append(cm)
    Zn = height(X, Y, dug=False)
    cut.shape_key_add(name="Basis")
    sk_nat = cut.shape_key_add(name="natural")
    co = np.stack([X.ravel(), Y.ravel(), Zn.ravel()], 1).astype(np.float32).ravel()
    sk_nat.data.foreach_set("co", co)
    # value 1 -> natural, 0 -> dug
    key_series(sk_nat, "value", [(t, 1.0 - v) for t, v in dig])
    to_col([ocut, onat, ncut, nnat, cut], col)
    return gm


def seas(col):
    """sea (z=0) with holes over both lock sites; lake (keyed level); swamps."""
    sm = water_mat("sea", (40, 66, 70), 0.78, spec=0.05)
    def flat0(X, Y):
        return np.zeros_like(X)
    sea, *_ = grid("sea", -6000, 6000, T.DAM_Y, 9000, 60.0, flat0, holes=[(-60, 60, -520, 480), (300, 620, -700, T.NY0)])
    sea.data.materials.append(sm)
    lm = water_mat("lake", (46, 70, 60), 0.75, spec=0.08)
    lake, X, Y, _ = grid("lake", -4800, 4800, -5200, -470, 40.0, flat0)
    me = lake.data
    # keep faces south of the dam crest, the old upper approach, the new upper approach
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        ok = (c.y < T.DAM_Y) or (abs(c.x) < 66) or (300 < c.x < 620 and c.y < T.NY0 - 3 * T.NL)
        if c.x > 66 and not (300 < c.x < 620) and c.y > T.DAM_Y:
            ok = False
        if not ok:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me); bm.free()
    lake.data.materials.append(lm)
    key_series(lake, "location", T.lake_keys(), index=2)
    # swamp 1: always wet; swamp 2 drains
    sw = water_mat("swamp", (48, 54, 34), 0.7)
    out = [sea, lake]
    for i, (cx, cy, rx, ry) in enumerate((T.SWAMP1, T.SWAMP2)):
        o, *_ = grid(f"swamp{i+1}", cx - rx * 1.7, cx + rx * 1.7, cy - ry * 1.7, cy + ry * 1.7, 4.0, lambda X, Y: np.full_like(X, 1.55))
        o.data.materials.append(sw)
        out.append(o)
        if i == 1:
            key_series(o, "location", [(0, 0.0), (T.T_DRAIN[0], 0.0), (T.T_DRAIN[1], -1.3)], index=2, interp="BEZIER")
    to_col(out, col)
    return sea, lake


def dam(col):
    """Gatun Dam: earth embankment along DAM_Y west of the locks, crest 32 m, rises in T_DAM (cap)."""
    import locks18 as LK
    x0, x1 = T.DAM_X
    def z(X, Y):
        d = np.abs(Y - T.DAM_Y)
        prof = T.DAM_CREST - np.maximum(0, d - 15) * 0.18
        return np.maximum(prof, natural(X, Y) - 0.5)
    o, *_ = grid("dam", x0, x1, T.DAM_Y - 170, T.DAM_Y + 170, 10.0, z, attrs={"clear": lambda X, Y: np.ones_like(X), "soil": lambda X, Y: np.zeros_like(X)})
    o.data.materials.append(bpy.data.materials["ground"])
    to_col([o], col)
    LK.add_cap_mod(o, [(0, 60.0), (T.T_PAST - 0.05, 60.0), (T.T_PAST, -5.0), (T.T_DAM[0], -5.0), (T.T_DAM[1], 60.0)], noise=1.5)
    # spillway road on the crest
    road = J.box("dam_road", ((x0 + x1) / 2, T.DAM_Y, T.DAM_CREST + 0.15), (x1 - x0, 8.0, 0.3), flat("asphalt", (62, 62, 60), 0.85))
    to_col([road], col)
    vis_keys(road, [(0, T.T_PAST), (T.T_DAM[1], T.END + 1)])
    return o


def slide_mat():
    """fresh, damp earth: darker and lumpier than the dry cut, so the moving mass reads."""
    m = bpy.data.materials.get("slide_earth")
    if m:
        return m
    m, nb = new_mat("slide_earth"); b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    n = nb.noise(P, 0.35, 6)
    nb.set(b.inputs["Base Color"], nb.mix(n, rgba((72, 52, 36)), rgba((112, 84, 58))))
    nb.set(b.inputs["Roughness"], 0.92)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.6
    nb.set(bp.inputs["Height"], nb.noise(P, 1.1, 5)); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def slide_slab(col):
    """landslide as mass transfer (no floating plate): a bulge of the cut wall deflates while the same earth piles up
    on the floor at its toe. Both are shape-keyed mounds whose rims sit on the dug surface."""
    import bmesh
    sx, sy = T.SLIDE
    a, b = T.T_SLIDE
    hx, hy = sx + 20.0, sy + 4.0
    out = []
    for name, cx, cy, rx, ry, amp, pw, keys, vis in (
            ("slide_slab", sx - 28.0, sy, 18.0, 42.0, 9.0, 0.8, [(0, 1.0), (a, 1.0), (b - 0.3, 0.0)], [(T.T_PAST, b)]),
            ("slide_heap", hx, hy, 20.0, 38.0, 9.0, 0.8, [(0, 0.0), (a + 0.3, 0.0), (b, 1.0)], [(a, T.T_DAM[0])])):
        def base(X, Y):
            return height(X, Y, dug=True) - 0.35          # flat = hidden under the 5 m cut mesh; the mound emerges
        o, X, Y, Z = grid(name, cx - rx, cx + rx, cy - ry, cy + ry, 1.5, base,
                          attrs={"soil": lambda X, Y: np.full_like(X, 0.85), "clear": lambda X, Y: np.zeros_like(X)})
        R = np.clip(1 - np.hypot((X - cx) / rx, (Y - cy) / ry), 0, 1).ravel()
        o.shape_key_add(name="Basis")
        kb = o.shape_key_add(name="mound")
        co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3); co[:, 2] += amp * (R * R * (3 - 2 * R)) ** pw   # smooth rim
        kb.data.foreach_set("co", co.ravel())
        bm = bmesh.new(); bm.from_mesh(o.data)          # keep the mound only (outside it would z-fight the cut floor)
        kill = [f for f in bm.faces if math.hypot((f.calc_center_median().x - cx) / rx, (f.calc_center_median().y - cy) / ry) > 0.97]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(o.data); bm.free()
        o.data.materials.append(bpy.data.materials["ground_cut"])
        key_series(o.data.shape_keys.key_blocks["mound"], "value", keys, interp="BEZIER")
        vis_keys(o, vis)
        out.append(o)
    to_col(out, col)
    return out[0]


def trees(col, n=1400, seed=4):
    """Poly Haven tropical trees, scattered where the camera passes close (camps, swamps, cut rims, lock pads edge,
    dam ends); never inside lock sites, water or the cut."""
    from env_ph import gltf_collection, instance
    libs = []
    for aid in ("island_tree_01", "island_tree_02", "island_tree_03", "pachira_aquatica_01"):
        try:
            libs.append(gltf_collection(aid))
        except Exception as e:
            print("tree lib missing", aid, e)
    if not libs:
        return []
    rnd = random.Random(seed)
    zones = [  # (x0, x1, y0, y1, count weight)
        (560, 820, 300, 690, 3.0),       # swamp 1 + coast jungle (P2)
        (820, 1160, -600, 640, 4.0),     # cut rims (P3-P4)
        (620, 900, -520, -60, 2.5),      # camps (P4-P5)
        (140, 300, -520, 560, 1.5),      # between old and new locks
        (-400, -140, -520, 600, 1.5),    # west pad edge
    ]
    tot = sum(z[4] for z in zones)
    out = []
    for (x0, x1, y0, y1, w) in zones:
        k = int(n * w / tot); tries = 0; made = 0
        while made < k and tries < k * 30:
            tries += 1
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            z = float(height(np.array([x]), np.array([y]), dug=True)[0])
            if z < 2.4:
                continue
            if RECT_OLD[0] - 8 < x < RECT_OLD[1] + 8 and RECT_OLD[2] - 8 < y < RECT_OLD[3] + 8:
                continue
            if RECT_NEW[0] - 10 < x < RECT_NEW[1] + 10 and RECT_NEW[2] - 10 < y < RECT_NEW[3] + 10:
                continue
            if abs(x - T.CUT_X) < 90 and T.CUT_Y[0] - 40 < y < T.CUT_Y[1] + 60:
                continue
            if any(math.hypot(x - cx, y - cy) < r for (cx, cy), r in ((T.CAMP_F, 75.0), (T.CAMP_US, 64.0))):
                continue
            if abs(np.hypot(x - T.SWAMP1[0], y - T.SWAMP1[1]) < 70) or abs(np.hypot(x - T.SWAMP2[0], y - T.SWAMP2[1]) < 62):
                continue
            if abs(x) < 150 and abs(y) < 560:
                continue
            if not cam_free(np.array([x]), np.array([y]), np.array([z]), top=50.0)[0]:
                continue
            gx = np.array([x]); gy = np.array([y])
            # slope check
            dz = abs(float(height(gx + 3, gy)[0]) - float(height(gx - 3, gy)[0])) + abs(float(height(gx, gy + 3)[0]) - float(height(gx, gy - 3)[0]))
            if dz > 8:
                continue
            e = instance(rnd.choice(libs), (x, y, z - 0.3), rnd.uniform(0, 6.283), rnd.uniform(1.3, 2.4))
            out.append(e); made += 1
    to_col(out, col)
    print("trees", len(out))
    return out


# ------------------------------------------------------------------ jungle: hair-particle instancing of Poly Haven trees
_TREES = {}


def tree_objects():
    """one joined mesh object per tree (particles pick objects, they do not expand nested collection instances)."""
    if "lib" in _TREES:
        return _TREES["lib"]
    from env_ph import gltf_collection
    tc = bpy.data.collections.new("jungle_trees"); bpy.context.scene.collection.children.link(tc)
    out = []
    for aid in ("island_tree_01", "island_tree_02", "island_tree_03", "pachira_aquatica_01"):
        try:
            c = gltf_collection(aid)
        except Exception as e:
            print("tree lib missing", aid, e); continue
        bpy.context.view_layer.update()
        parts = []
        for o in c.all_objects:
            if o.type != "MESH":
                continue
            me = o.data.copy(); me.transform(o.matrix_world)
            n = bpy.data.objects.new(f"jt_{aid}_{len(parts)}", me)
            bpy.context.scene.collection.objects.link(n); parts.append(n)
        if not parts:
            continue
        for o in bpy.context.selected_objects:
            o.select_set(False)
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active; j.name = f"jt_{aid}"
        zs = [v.co.z for v in j.data.vertices]
        h = max(zs) - min(zs)
        target = 7.0 if aid.startswith("pachira") else 22.0
        s = target / max(h, 0.1)
        j.data.transform(__import__("mathutils").Matrix.Diagonal((s, s, s, 1.0)))
        to_col([j], tc)
        out.append(j)
    bpy.context.view_layer.layer_collection.children[tc.name].exclude = True
    _TREES["lib"] = tc
    return tc


_CAM = {}


def cam_free(X, Y, Z, top=26.0, r=40.0):
    """False where a tree (top above Z) would come within r m (horizontal) of a low camera."""
    if "p" not in _CAM:
        import cam18
        _CAM["p"] = np.array([cam18.sample(t)[0] for t in np.arange(0, T.END, 0.25)])
    P = _CAM["p"]
    X = np.asarray(X, float); Y = np.asarray(Y, float); Z = np.asarray(Z, float)
    ok = np.ones(X.shape, bool)
    for p in P:
        d = np.hypot(X - p[0], Y - p[1])
        ok &= ~((d < r) & (Z + top > p[2] - 4.0))
    return ok


def jungle_mask(X, Y, H):
    m = (H > 4.5).astype(float) * cam_free(X, Y, H)
    m *= 1.0 - ((X > RECT_CUT[0] - 30) & (X < RECT_CUT[1] + 30) & (np.abs(X - T.CUT_X) < 115) & (Y > T.CUT_Y[0] - 60) & (Y < T.CUT_Y[1] + 80))
    for (cx, cy), r in ((T.CAMP_F, 95.0), (T.CAMP_US, 85.0)):
        m *= np.hypot(X - cx, Y - cy) > r
    for (cx, cy, rx, ry) in (T.SWAMP1, T.SWAMP2):
        m *= np.hypot((X - cx) / rx, (Y - cy) / ry) > 1.5
    m *= ~((X > 250) & (X < 680) & (Y > -760) & (Y < 760))        # new locks site
    m *= ~((np.abs(X) < 300) & (Y > -620) & (Y < 760))             # old locks + pads
    m *= ~((Y > T.DAM_Y - 150) & (Y < T.DAM_Y + 150) & (X < 0))    # dam
    m *= ~((X > T.SWAMP2[0] + 40) & (X < T.SWAMP2[0] + 230) & (np.abs(Y - T.SWAMP2[1]) < 12))   # ditch
    return m


def jungle(col, dens=1.0):
    tc = tree_objects()
    em = flat("emitter", (40, 50, 30))
    areas = [  # name, rect, count, keep (vis ranges or None), sink keys
        ("jg_hills", (420.0, 1800.0, -1100.0, 1000.0), 22000, None),
        ("jg_valley", (-2100.0, -140.0, -1700.0, -630.0), 9000, "valley"),
        ("jg_west", (-2600.0, -300.0, -560.0, 760.0), 9000, None),
    ]
    for name, (x0, x1, y0, y1), n, kind in areas:
        if kind == "valley":
            zf = lambda X, Y: height(X, Y)
        else:
            zf = lambda X, Y: height(X, Y)
        o, X, Y, Z = grid(name, x0, x1, y0, y1, 20.0, zf)
        m = jungle_mask(X, Y, Z)
        if kind == "valley":
            m *= (Z > 4.5) & (Z < 25.5)            # only what drowns; higher ground keeps its canopy shader
        elif name == "jg_west":
            m *= (Y > T.DAM_Y + 150) | (Z > 27.0)
        vg = o.vertex_groups.new(name="dens")
        w = m.ravel()
        for i in np.nonzero(w > 0)[0]:
            vg.add([int(i)], float(w[i]), "REPLACE")
        o.data.materials.append(em)
        ps = o.modifiers.new("trees", "PARTICLE_SYSTEM").particle_system
        st = ps.settings
        st.type = "HAIR"; st.use_advanced_hair = True; st.count = int(n * dens); st.hair_length = 1.0
        st.render_type = "COLLECTION"; st.instance_collection = tc; st.use_collection_pick_random = True
        st.particle_size = 1.0; st.size_random = 0.4
        st.use_rotations = True; st.rotation_mode = "GLOB_Z"; st.phase_factor_random = 2.0
        st.use_rotation_instance = True
        ps.vertex_group_density = "dens"
        ps.seed = abs(hash(name)) % 1000
        o.show_instancer_for_render = False
        if kind == "valley":
            # drowns while the lake fills (the trees sink below the rising water), only there in 1881-1913
            a, b = T.T_LAKE
            key_series(o, "location", [(0, -60.0), (T.T_PAST - 0.05, -60.0), (T.T_PAST, 0.0), (a, 0.0), (b - 0.5, -24.0)], index=2,
                       interp="LINEAR")
            vis_keys(o, [(T.T_PAST, b)])
        to_col([o], col)
