"""#15 Gambut: ground (forest / degraded peat / burnt, keyed on the fire front), drainage canal + water,
the cross-section trench (peat profile, water table, embers) and vegetation."""
import math, random
import bpy, bmesh
from mathutils import Vector
import jkt_lib as J
from env_ph import PH, gltf_collection
import os
import tl15 as T

fr = T.fr
_M = {}


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def rgba(c):
    return (*lin(c), 1.0)


def flat(name, rgb, rough=0.75, metal=0.0, emit=None, emit_str=0.0):
    if name not in _M:
        _M[name] = J.flat(name, rgb, rough, metal, emit, emit_str)
    return _M[name]


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def to_col(objs, col):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)


# ------------------------------------------------------------------ keyframe helpers
def key_series(idb, path, keys, index=-1, interp="LINEAR"):
    for t, v in keys:
        if index >= 0:
            getattr(idb, path)[index] = v
        else:
            setattr(idb, path, v)
        idb.keyframe_insert(path, index=index, frame=fr(t))
    ad = idb.animation_data
    if ad and ad.action:
        for fc in J.fcurves(ad.action):
            if fc.data_path == path and (index < 0 or fc.array_index == index):
                for k in fc.keyframe_points:
                    k.interpolation = interp


def vis_keys(obj, ranges):
    """obj rendered only inside [(t0, t1), ...] (seconds)."""
    obj.hide_render = True; obj.keyframe_insert("hide_render", frame=0)
    for a, b in ranges:
        obj.hide_render = False; obj.keyframe_insert("hide_render", frame=max(0, fr(a)))
        obj.hide_render = True; obj.keyframe_insert("hide_render", frame=fr(b))
    for fc in J.fcurves(obj.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "CONSTANT"


def socket_keys(sock, keys, interp="LINEAR"):
    for t, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=fr(t))
    nt = sock.id_data
    if nt.animation_data and nt.animation_data.action:
        for fc in J.fcurves(nt.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = interp


def _attach(o, parent):
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()


# ------------------------------------------------------------------ tiny node builder
class NB:
    def __init__(s, m):
        s.m = m; s.N, s.L = m.node_tree.nodes, m.node_tree.links

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.L.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def math(s, op, a, b=None, clamp=False):
        n = s.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        s.set(n.inputs[0], a)
        if b is not None:
            s.set(n.inputs[1], b)
        return n.outputs[0]

    def mr(s, v, a, b, c=0.0, d=1.0, clamp=True):
        n = s.N.new("ShaderNodeMapRange"); n.clamp = clamp
        s.set(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    def mix(s, f, a, b, blend="MIX"):
        n = s.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
        s.set(n.inputs["Factor"], f); s.set(n.inputs[6], a); s.set(n.inputs[7], b)
        return n.outputs[2]

    def mixf(s, f, a, b):
        n = s.N.new("ShaderNodeMix"); n.data_type = "FLOAT"
        s.set(n.inputs["Factor"], f); s.set(n.inputs[2], a); s.set(n.inputs[3], b)
        return n.outputs[0]

    def pos(s):
        g = s.N.new("ShaderNodeNewGeometry")
        sp = s.N.new("ShaderNodeSeparateXYZ"); s.L.new(g.outputs["Position"], sp.inputs[0])
        return g.outputs["Position"], sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]

    def vec(s, x, y, z):
        n = s.N.new("ShaderNodeCombineXYZ"); s.set(n.inputs[0], x); s.set(n.inputs[1], y); s.set(n.inputs[2], z)
        return n.outputs[0]

    def scale(s, v, k):
        n = s.N.new("ShaderNodeVectorMath"); n.operation = "SCALE"; s.set(n.inputs[0], v); n.inputs["Scale"].default_value = k
        return n.outputs[0]

    def noise(s, v, scale, detail=4.0, rough=0.5, w=None):
        n = s.N.new("ShaderNodeTexNoise")
        if w is not None:
            n.noise_dimensions = "4D"; s.set(n.inputs["W"], w)
        s.set(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]

    def vor(s, v, scale, w=None, feat="F1"):
        n = s.N.new("ShaderNodeTexVoronoi"); n.feature = feat
        if w is not None:
            n.voronoi_dimensions = "4D"; s.set(n.inputs["W"], w)
        s.set(n.inputs["Vector"], v); n.inputs["Scale"].default_value = scale
        return n.outputs["Distance"]

    def value(s, name, keys, interp="LINEAR"):
        n = s.N.new("ShaderNodeValue"); n.name = name
        socket_keys(n.outputs[0], keys, interp)
        return n.outputs[0]

    def img(s, tex_id, mapn, vec, noncolor=False):
        p = None
        for ext in ("jpg", "png"):
            q = os.path.join(PH, "tex", tex_id, f"{mapn}.{ext}")
            if os.path.exists(q):
                p = q
        if not p:
            return None
        t = s.N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p, check_existing=True)
        if noncolor:
            t.image.colorspace_settings.name = "Non-Color"
        s.set(t.inputs["Vector"], vec)
        return t.outputs["Color"]

    def bsdf(s):
        return s.N["Principled BSDF"]

    def out(s):
        return [n for n in s.N if n.type == "OUTPUT_MATERIAL"][0]


def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    try:
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.3
    except Exception:
        pass
    return m, NB(m)


# ------------------------------------------------------------------ materials
def ground_mat(name="ground"):
    """world-position zones: forest (dark mottled green) | degraded peat (dry leaves + fern) | burnt (behind the
    fire front, glowing spots near the front) | far burnt patches; far canal lines; wet patches after water."""
    m, nb = new_mat(name)
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    xy = nb.vec(X, Y, 0.0)
    uv3 = nb.scale(xy, 1 / 3.2)
    deg = nb.img("dry_decay_leaves", "Diffuse", uv3)
    brn = nb.img("burned_ground_01", "Diffuse", nb.scale(xy, 1 / 3.6))
    forest_floor = nb.img("forest_leaves_02", "Diffuse", uv3)
    # macro variation
    mac = nb.noise(xy, 0.012, 4)
    macc = nb.mr(mac, 0.3, 0.7, 0.72, 1.18)
    # degraded: dry litter tinted + fern/sedge patches (green-olive) at mid scale
    degc = nb.mix(1.0, deg, rgba((176, 170, 120)), "MULTIPLY")
    fern = nb.mr(nb.noise(xy, 0.11, 5), 0.42, 0.62)
    fern2 = nb.math("MULTIPLY", fern, 0.85)
    degc = nb.mix(fern2, degc, nb.mix(nb.mr(nb.noise(xy, 0.9, 3), 0.3, 0.7), rgba((70, 78, 36)), rgba((104, 100, 52))))
    degc = nb.mix(1.0, degc, nb.vec(macc, macc, macc), "MULTIPLY")
    # forest: mottled canopy green (from above) / floor under the near trees
    fnz = nb.noise(xy, 0.045, 6, 0.6)
    fcol = nb.mix(nb.mr(fnz, 0.35, 0.65), rgba((26, 40, 20)), rgba((54, 70, 32)))
    fcol = nb.mix(0.25, fcol, forest_floor, "MULTIPLY")
    cr = nb.N.new("ShaderNodeTexVoronoi"); cr.inputs["Scale"].default_value = 0.11; cr.inputs["Randomness"].default_value = 0.9
    nb.set(cr.inputs["Vector"], xy)
    gap = nb.mr(cr.outputs["Distance"], 0.35, 0.62)
    crc = nb.mix(nb.mr(nb.noise(xy, 0.3, 2), 0.35, 0.65), rgba((40, 58, 26)), rgba((70, 86, 38)))
    crc = nb.mix(nb.math("MULTIPLY", nb.mr(nb.noise(xy, 0.0025, 3), 0.6, 0.7), 0.6), crc, rgba((98, 92, 52)))
    fcol = nb.mix(nb.math("MULTIPLY", nb.math("SUBTRACT", 1.0, gap), 1.0), rgba((16, 22, 12)), crc)
    # zone masks (wobbly edges)
    wob = nb.mr(nb.noise(xy, 0.02, 3), 0, 1, -22, 22)
    xw = nb.math("ADD", X, wob)
    f_e = nb.mr(xw, T.FOREST_X - 4, T.FOREST_X + 4)
    f_w = nb.mr(xw, T.DEGR_X0 + 4, T.DEGR_X0 - 4)
    ay = nb.math("ABSOLUTE", nb.math("ADD", Y, wob))
    f_ns = nb.mr(ay, T.DEGR_Y - 4, T.DEGR_Y + 4)
    forest = nb.math("MAXIMUM", nb.math("MAXIMUM", f_e, f_w), f_ns)
    degm = nb.math("SUBTRACT", 1.0, forest)
    # fire front (keyed), burnt behind it (north)
    F = nb.value("front", [(t, v) for t, v in T.FRONT_KEYS])
    wob2 = nb.mr(nb.noise(xy, 0.07, 3), 0, 1, -5, 5)
    d = nb.math("SUBTRACT", nb.math("ADD", Y, wob2), F)
    burnt = nb.math("MULTIPLY", degm, nb.mr(d, -0.8, 0.8))
    # far burnt patches (other fires) 2.2 km+ away
    rr = nb.N.new("ShaderNodeVectorMath"); rr.operation = "LENGTH"; nb.set(rr.inputs[0], xy)
    far = nb.mr(rr.outputs["Value"], 2000, 2600)
    pat = nb.mr(nb.noise(xy, 0.00042, 3), 0.6, 0.63)
    farb = nb.math("MULTIPLY", far, pat)
    burnt_all = nb.math("MAXIMUM", burnt, farb)
    brn2 = nb.img("burned_ground_01", "Diffuse", nb.scale(xy, 1 / 13.0))
    bsel = nb.mr(nb.noise(xy, 0.03, 3), 0.4, 0.6)
    brnc = nb.mix(bsel, brn, brn2)
    brnc = nb.mix(1.0, brnc, rgba((112, 104, 98)), "MULTIPLY")
    m1 = nb.noise(xy, 0.012, 5, 0.6); m2 = nb.noise(xy, 0.05, 5, 0.6); m3 = nb.noise(nb.scale(xy, 1.7), 0.02, 4)
    charp = nb.mr(m2, 0.42, 0.58)
    brnc = nb.mix(nb.math("MULTIPLY", charp, 0.8), brnc, rgba((20, 18, 16)))
    ashp = nb.mr(m1, 0.55, 0.68)
    brnc = nb.mix(nb.math("MULTIPLY", ashp, 0.75), brnc, nb.mix(nb.mr(m2, 0.3, 0.7), rgba((112, 108, 102)), rgba((78, 76, 72))))
    scor = nb.mr(m3, 0.6, 0.7)
    brnc = nb.mix(nb.math("MULTIPLY", scor, 0.8), brnc, nb.mix(nb.mr(m2, 0.3, 0.7), rgba((74, 54, 36)), rgba((96, 86, 54))))
    brnc = nb.mix(1.0, brnc, nb.vec(macc, macc, macc), "MULTIPLY")
    col = nb.mix(forest, degc, fcol)
    col = nb.mix(burnt_all, col, brnc)
    # far canal lines in the degraded zone (blackwater)
    cl = 0.0
    for cx in (-478.0, -878.0, 372.0 - 400.0 * 10):      # last one is far outside (no-op)
        cl = nb.math("MAXIMUM", cl, nb.mr(nb.math("ABSOLUTE", nb.math("SUBTRACT", X, cx)), 3.5, 2.5))
    for cy in (-1200.0, 1200.0):
        cl = nb.math("MAXIMUM", cl, nb.mr(nb.math("ABSOLUTE", nb.math("SUBTRACT", Y, cy)), 3.5, 2.5))
    cl = nb.math("MULTIPLY", cl, degm)
    col = nb.mix(cl, col, rgba((30, 26, 20)))
    # wet after the water drop / spray
    hd = nb.N.new("ShaderNodeVectorMath"); hd.operation = "DISTANCE"; nb.set(hd.inputs[0], xy)
    hd.inputs[1].default_value = (T.HELI_DROP[0], T.HELI_DROP[1], 0)
    wnz = nb.mr(nb.noise(xy, 0.25, 3), 0, 1, -5, 5)
    hdist = nb.math("ADD", hd.outputs["Value"], wnz)
    heli_on = nb.value("heli_wet", [(0, 0.0), (T.T_DROP[0] + 0.6, 0.0), (T.T_DROP[1] + 0.4, 1.0)])
    wet_h = nb.math("MULTIPLY", nb.mr(hdist, 24, 16), heli_on)
    wd = nb.N.new("ShaderNodeVectorMath"); wd.operation = "DISTANCE"; nb.set(wd.inputs[0], xy)
    wd.inputs[1].default_value = (T.WELL[0] + 6, T.WELL[1] + 6, 0)
    spray_on = nb.value("spray_wet", [(0, 0.0), (T.T_SPRAY[0], 0.0), (T.T_SPRAY[0] + 4, 1.0)])
    wet_w = nb.math("MULTIPLY", nb.mr(nb.math("ADD", wd.outputs["Value"], wnz), 10, 5), spray_on)
    wet = nb.math("MAXIMUM", wet_h, wet_w)
    col = nb.mix(nb.math("MULTIPLY", wet, 0.35), col, rgba((30, 24, 18)))
    nb.set(b.inputs["Base Color"], col)
    nb.set(b.inputs["Roughness"], nb.mixf(wet, 0.92, 0.42))
    # smouldering spots: strong in a band behind the front, sparse further back (months), none where wetted
    band = nb.math("MULTIPLY", nb.mr(d, 0.0, 2.5), nb.mr(d, 40.0, 6.0))
    far_s = nb.math("MULTIPLY", nb.mr(d, 0.0, 3.0), 0.22)
    bandm = nb.math("MAXIMUM", band, far_s)
    tw = nb.value("tflick", [(0, 0.0), (T.END, T.END * 0.9)])
    spots = nb.mr(nb.vor(nb.scale(xy, 1.0), 0.9, tw), 0.13, 0.03)
    flick = nb.mr(nb.noise(xy, 0.6, 2, 0.5, tw), 0.3, 0.7, 0.35, 1.0)
    glow = nb.math("MULTIPLY", nb.math("MULTIPLY", spots, flick), nb.math("MULTIPLY", bandm, burnt))
    glow = nb.math("MULTIPLY", glow, nb.math("SUBTRACT", 1.0, wet))
    b.inputs["Emission Color"].default_value = rgba((255, 92, 20))
    nb.set(b.inputs["Emission Strength"], nb.math("MULTIPLY", glow, 3.5))
    # tangent-free relief from the litter/burnt luminance
    bw = nb.N.new("ShaderNodeRGBToBW"); nb.set(bw.inputs["Color"], col)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.03
    nb.set(bp.inputs["Height"], bw.outputs["Val"]); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def bank_mat():
    """canal banks: dark wet peat with a lighter dry band above the water."""
    m, nb = new_mat("bank")
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    tex = nb.img("mud_forest", "Diffuse", nb.scale(nb.vec(Y, X, Z), 1 / 2.5))
    lvl = nb.value("bank_lvl", [(t, v) for t, v in T.CANAL_KEYS])
    above = nb.mr(nb.math("SUBTRACT", Z, lvl), 0.0, 0.25)
    wetc = nb.mix(1.0, tex, rgba((96, 80, 62)), "MULTIPLY")
    dryc = nb.mix(1.0, tex, rgba((190, 164, 128)), "MULTIPLY")
    nb.set(b.inputs["Base Color"], nb.mix(above, wetc, dryc))
    nb.set(b.inputs["Roughness"], nb.mixf(above, 0.4, 0.92))
    return m


def water_mat(name="blackwater"):
    """peat blackwater: tea-dark, soft reflections (roughness high enough that the sky never turns it white)."""
    m, nb = new_mat(name)
    b = nb.bsdf()
    b.inputs["Base Color"].default_value = rgba((40, 30, 20))
    b.inputs["Roughness"].default_value = 0.22
    try:
        b.inputs["Specular IOR Level"].default_value = 0.22
    except Exception:
        pass
    P, X, Y, Z = nb.pos()
    tw = nb.value("wflow", [(0, 0.0), (T.END, T.END * 0.5)])
    n = nb.noise(nb.vec(X, nb.math("SUBTRACT", Y, tw), 0.0), 0.9, 3, 0.5)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    nb.set(bp.inputs["Height"], n); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def section_mat():
    """peat profile on the trench walls (world position): litter, fibrous peat with wood/roots, grey clay below
    PEAT_D. Dry (above the keyed water table) vs wet (dark, sheen). Embers spread in the dry layer from IGN_X."""
    m, nb = new_mat("section")
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    # horizontal coordinate along the wall (x for the N/S walls, y for the E/W walls)
    hz = nb.math("ADD", X, Y)
    fib = nb.vec(nb.math("MULTIPLY", hz, 0.5), 0.0, nb.math("MULTIPLY", Z, 5.0))
    n1 = nb.noise(fib, 1.6, 8, 0.62)
    n2 = nb.noise(nb.vec(hz, 0.0, Z), 3.0, 4, 0.5)
    wobz = nb.mr(nb.noise(nb.vec(hz, 0.0, 0.0), 0.12, 2), 0, 1, -0.9, 0.9)
    zz = nb.math("ADD", Z, wobz)
    # peat colour: dark brown, fibre streaks
    pc = nb.mix(nb.mr(n1, 0.3, 0.7), rgba((60, 41, 27)), rgba((106, 74, 46)))
    bands = nb.N.new("ShaderNodeTexWave"); bands.wave_type = "BANDS"; bands.bands_direction = "Z"
    bands.inputs["Scale"].default_value = 0.5; bands.inputs["Distortion"].default_value = 2.5; bands.inputs["Detail"].default_value = 3
    nb.set(bands.inputs["Vector"], nb.vec(nb.math("MULTIPLY", hz, 0.2), 0.0, Z))
    bnd = nb.mr(bands.outputs["Fac"], 0, 1, 0.86, 1.12)
    dk_ = nb.mr(Z, -1.0, -9.5, 1.12, 0.78)
    shade = nb.math("MULTIPLY", bnd, dk_)
    pc = nb.mix(1.0, pc, nb.vec(shade, shade, shade), "MULTIPLY")
    # wood fragments & twigs (stretched voronoi cells), more near the top
    wood = nb.mr(nb.vor(nb.vec(nb.math("MULTIPLY", hz, 0.3), 0.0, nb.math("MULTIPLY", Z, 1.6)), 1.6), 0.1, 0.04)
    woodm = nb.math("MULTIPLY", wood, nb.mr(nb.noise(nb.vec(hz, 7.0, Z), 0.8, 2), 0.42, 0.56))
    pc = nb.mix(woodm, pc, nb.mix(nb.mr(n2, 0.3, 0.7), rgba((128, 90, 52)), rgba((92, 62, 38))))
    # roots in the top 2 m: thin near-vertical strands
    rw = nb.N.new("ShaderNodeTexWave"); rw.wave_type = "BANDS"; rw.bands_direction = "X"
    rw.inputs["Scale"].default_value = 1.6; rw.inputs["Distortion"].default_value = 9; rw.inputs["Detail"].default_value = 4
    nb.set(rw.inputs["Vector"], nb.vec(hz, 0.0, Z))
    roots = nb.math("MULTIPLY", nb.mr(rw.outputs["Fac"], 0.93, 0.99), nb.mr(Z, -2.2, -0.4))
    pc = nb.mix(roots, pc, rgba((150, 112, 72)))
    # litter layer on top
    lit = nb.mr(zz, -0.6, -0.25)
    pc = nb.mix(lit, pc, nb.mix(nb.mr(n2, 0.3, 0.7), rgba((86, 66, 42)), rgba((120, 92, 58))))
    # clay below the peat
    clay = nb.mr(zz, -T.PEAT_D + 0.15, -T.PEAT_D - 0.15)
    cc = nb.mix(nb.mr(n2, 0.3, 0.7), rgba((92, 92, 86)), rgba((118, 116, 106)))
    # water table (keyed): canal level near the canal, far level away from it
    lvl = nb.value("sec_canal", [(t, v) for t, v in T.CANAL_KEYS])
    farl = nb.value("sec_far", [(t, v) for t, v in T.WT_KEYS])
    dx = nb.math("ABSOLUTE", nb.math("SUBTRACT", hz, T.CANAL_X))
    k = nb.math("EXPONENT", nb.math("MULTIPLY", dx, -1.0 / 14.0))
    wt = nb.math("ADD", farl, nb.math("MULTIPLY", nb.math("SUBTRACT", lvl, farl), k))
    wtn = nb.math("ADD", wt, nb.mr(n2, 0, 1, -0.08, 0.08))
    dry = nb.mr(nb.math("SUBTRACT", Z, wtn), -0.04, 0.06)
    drypc = nb.mix(1.0, pc, rgba((300 if False else 255, 236, 210)), "MULTIPLY")
    drypc = nb.mix(0.35, drypc, rgba((128, 98, 70)))
    # shrinkage cracks in the dry peat
    crk = nb.N.new("ShaderNodeTexVoronoi"); crk.feature = "DISTANCE_TO_EDGE"; crk.inputs["Scale"].default_value = 1.4
    nb.set(crk.inputs["Vector"], nb.vec(hz, 0.0, nb.math("MULTIPLY", Z, 1.3)))
    crack = nb.mr(crk.outputs["Distance"], 0.03, 0.0)
    drypc = nb.mix(nb.math("MULTIPLY", crack, 0.85), drypc, rgba((24, 16, 10)))
    wetpc = nb.mix(1.0, pc, rgba((150, 140, 132)), "MULTIPLY")
    peat = nb.mix(dry, wetpc, drypc)
    col = nb.mix(clay, peat, cc)
    rough = nb.mixf(dry, 0.36, 0.95)
    rough = nb.mixf(clay, rough, 0.8)
    # embers: dry layer, within the spread radius of IGN_X; charred behind the glowing edge
    R = nb.value("ember_r", [(t, v) for t, v in T.EMBER_KEYS])
    on = nb.value("ember_on", [(0, 0.0), (T.T_EMBER[0], 0.0), (T.T_EMBER[0] + 1.5, 1.0), (T.T_REWET[0], 1.0), (T.T_EMBER[1], 0.0)])
    dxi = nb.math("ABSOLUTE", nb.math("SUBTRACT", hz, T.IGN_X))
    shp = nb.mr(nb.noise(nb.vec(hz, 3.0, Z), 0.35, 3), 0, 1, -3.0, 3.0)
    inside = nb.mr(nb.math("SUBTRACT", nb.math("ADD", dxi, shp), R), 0.4, -0.4)
    belowtop = nb.mr(Z, -0.05, -0.3)
    zone = nb.math("MULTIPLY", nb.math("MULTIPLY", inside, dry), belowtop)
    zone = nb.math("MULTIPLY", zone, nb.mr(Y, -0.6, -0.2))           # only on the main wall (y ~ 0)
    char = nb.math("MULTIPLY", zone, nb.mr(R, 0.0, 0.5))
    col = nb.mix(nb.math("MULTIPLY", char, 0.85), col, rgba((26, 18, 14)))
    tw = nb.value("eflick", [(0, 0.0), (T.END, T.END * 0.7)])
    # smouldering: irregular glowing patches + small sparks; deep red when dim, orange when hot; ash speckles
    blob = nb.mr(nb.noise(nb.vec(hz, 0.0, nb.math("MULTIPLY", Z, 1.5)), 1.4, 6, 0.6, nb.math("MULTIPLY", tw, 0.25)), 0.56, 0.72)
    spark = nb.math("MULTIPLY", nb.mr(nb.vor(nb.vec(hz, 0.0, Z), 7.0, tw), 0.09, 0.02), 0.7)
    pts = nb.math("MAXIMUM", blob, spark)
    edge = nb.mr(nb.math("SUBTRACT", nb.math("ADD", dxi, shp), R), -3.0, -0.2, 0.35, 1.0)
    fl = nb.mr(nb.noise(nb.vec(hz, 0.0, Z), 1.2, 2, 0.5, tw), 0.3, 0.7, 0.55, 1.0)
    glow = nb.math("MULTIPLY", nb.math("MULTIPLY", pts, zone), nb.math("MULTIPLY", edge, fl))
    glow = nb.math("MULTIPLY", glow, on)
    ashs = nb.math("MULTIPLY", nb.mr(nb.noise(nb.vec(hz, 2.0, Z), 6.0, 3), 0.6, 0.7), char)
    col = nb.mix(nb.math("MULTIPLY", ashs, 0.6), col, rgba((86, 82, 76)))
    ecol = nb.mix(nb.mr(glow, 0.1, 0.8), rgba((150, 26, 6)), rgba((255, 104, 20)))
    nb.set(b.inputs["Emission Color"], ecol)
    nb.set(b.inputs["Emission Strength"], nb.math("MULTIPLY", glow, 6.0))
    nb.set(b.inputs["Base Color"], col)
    nb.set(b.inputs["Roughness"], rough)
    bw = nb.N.new("ShaderNodeRGBToBW"); nb.set(bw.inputs["Color"], col)
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.05
    hh = nb.math("ADD", bw.outputs["Val"], nb.math("MULTIPLY", n1, 0.2))
    nb.set(bp.inputs["Height"], hh); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


# ------------------------------------------------------------------ meshes
def quad(name, x0, x1, y0, y1, mat, z=0.0, n=1):
    verts, faces = [], []
    for j in range(n + 1):
        for i in range(n + 1):
            verts.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n, z))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    return J.mesh_obj(name, verts, faces, mat)


def canal_profile():
    h = T.CANAL_W / 2
    return [(-h, 0.0), (-h + 0.8, -0.6), (-2.0, -T.CANAL_D), (2.0, -T.CANAL_D), (h - 0.8, -0.6), (h, 0.0)]


def canal_halfwidth(z):
    """water half-width at level z (inverse of the bank profile)."""
    h = T.CANAL_W / 2
    if z >= -0.6:
        return h - 0.8 * (-z) / 0.6
    return 2.0 + (h - 0.8 - 2.0) * (z + T.CANAL_D) / (T.CANAL_D - 0.6)


def canal_strip(name, y0, y1, mat):
    prof = canal_profile()
    verts, faces = [], []
    for y in (y0, y1):
        for off, z in prof:
            verts.append((T.CANAL_X + off, y, z))
    m = len(prof)
    for k in range(m - 1):
        faces.append((k, k + 1, m + k + 1, m + k))
    o = J.mesh_obj(name, verts, faces, mat)
    return o


def ground(col):
    """flat ground with the canal strip and the slice rectangle left open (filled by the canal mesh / slice top)."""
    gm = ground_mat()
    cx0, cx1 = T.CANAL_X - T.CANAL_W / 2, T.CANAL_X + T.CANAL_W / 2
    sx0, sx1, sy0, sy1 = T.SLICE
    BIG = 120000.0
    parts = [
        ("g_A", -BIG, sx0, -BIG, BIG), ("g_B", sx0, cx0, sy1, BIG), ("g_C", sx0, cx0, -BIG, sy0),
        ("g_D", cx1, sx1, sy1, BIG), ("g_E", cx1, sx1, -BIG, sy0), ("g_F", sx1, BIG, -BIG, BIG)]
    objs = [quad(n, a, b_, c, d, gm) for n, a, b_, c, d in parts]
    bm_ = bank_mat()
    objs.append(canal_strip("canal_N", T.SLICE[3], BIG, bm_))
    objs.append(canal_strip("canal_S", -BIG, T.SLICE[2], bm_))
    to_col(objs, col)
    return gm, bm_


def canal_water(col):
    """blackwater planes: north part + the reach between the dam and the slice rise again after the canal block;
    south of the dam stays low. The water face in the cut shows the level in the section."""
    wm = water_mat()
    cx0, cx1 = T.CANAL_X - T.CANAL_W / 2, T.CANAL_X + T.CANAL_W / 2
    keys_hi = T.CANAL_KEYS
    keys_lo = [(t, v) for t, v in T.CANAL_KEYS if t <= T.T_REWET[0]] + [(T.END, -2.75)]
    out = []
    for name, y0, y1, keys in (("water_N", T.SLICE[3], 120000.0, keys_hi), ("water_mid", T.DAM_Y, T.SLICE[2], keys_hi),
                               ("water_S", -120000.0, T.DAM_Y, keys_lo)):
        o = quad(name, cx0, cx1, y0, y1, wm)
        key_series(o, "location", keys, index=2)
        out.append(o)
    # section face (y = -0.02): trapezoid bed -> water level, two shape states blended by the level
    face_m = flat("water_face", (38, 28, 18), 0.25)
    lv_hi, lv_lo = -0.55, -2.75
    hw_hi, hw_lo = canal_halfwidth(lv_hi), canal_halfwidth(lv_lo)
    zb = -T.CANAL_D
    v = [(T.CANAL_X - 2.0, -0.02, zb), (T.CANAL_X + 2.0, -0.02, zb), (T.CANAL_X + hw_hi, -0.02, lv_hi), (T.CANAL_X - hw_hi, -0.02, lv_hi)]
    f = J.mesh_obj("water_face", v, [(0, 1, 2, 3)], face_m)
    f.shape_key_add(name="Basis")
    sk = f.shape_key_add(name="low", from_mix=False)
    sk.data[2].co = (T.CANAL_X + hw_lo, -0.02, lv_lo); sk.data[3].co = (T.CANAL_X - hw_lo, -0.02, lv_lo)
    for t, z in T.CANAL_KEYS:
        sk.value = (lv_hi - z) / (lv_hi - lv_lo) if z < lv_hi else 0.0
        sk.value = max(0.0, min(1.0, sk.value))
        sk.keyframe_insert("value", frame=fr(t))
    vis_keys(f, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
    out.append(f)
    to_col(out, col)
    return out


def section(col, gm, bm_):
    """slice top (ground + canal + vegetation, parented to 'slice') that sinks to the trench floor, and the four
    trench walls with the peat profile (only shown while the slice is down)."""
    sx0, sx1, sy0, sy1 = T.SLICE
    cx0, cx1 = T.CANAL_X - T.CANAL_W / 2, T.CANAL_X + T.CANAL_W / 2
    root = bpy.data.objects.new("slice", None); bpy.context.scene.collection.objects.link(root)
    tops = [quad("st_W", sx0, cx0, sy0, sy1, gm), quad("st_E", cx1, sx1, sy0, sy1, gm), canal_strip("st_canal", sy0, sy1, bm_)]
    wm = bpy.data.materials.get("blackwater")
    sw = quad("st_water", cx0, cx1, sy0, sy1, wm)
    key_series(sw, "location", T.CANAL_KEYS, index=2)
    tops.append(sw)
    for o in tops:
        _attach(o, root)
    drop = -T.TRENCH_Z
    key_series(root, "location", [(0, 0.0), (T.T_SLICE_DOWN[0], 0.0), (T.T_SLICE_DOWN[1], -drop), (T.T_SLICE_UP[0], -drop), (T.T_SLICE_UP[1], 0.0)],
               index=2, interp="BEZIER")
    sm = section_mat()
    zb = T.TRENCH_Z - 0.5

    def top_z(x):
        off = x - T.CANAL_X
        prof = canal_profile()
        if prof[0][0] <= off <= prof[-1][0]:
            for (a, za), (b, zb_) in zip(prof, prof[1:]):
                if a <= off <= b:
                    return za + (zb_ - za) * (off - a) / (b - a)
        return 0.0

    def wall(name, pts, nz=40):
        verts, faces = [], []
        for x, y in pts:
            zt = top_z(x) if abs(y - sy1) < 1e-6 or abs(y - sy0) < 1e-6 else 0.0
            for k in range(nz + 1):
                verts.append((x, y, zb + (zt - zb) * k / nz))
        for i in range(len(pts) - 1):
            for k in range(nz):
                a = i * (nz + 1) + k
                faces.append((a, a + nz + 1, a + nz + 2, a + 1))
        o = J.mesh_obj(name, verts, faces, sm)
        vis_keys(o, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
        return o

    def xs(a, b, step=0.25):
        n = int(round((b - a) / step))
        out = [a + (b - a) * i / n for i in range(n + 1)]
        for e in canal_profile():                       # exact canal profile vertices
            x = T.CANAL_X + e[0]
            if a < x < b:
                out.append(x)
        return sorted(set(round(v, 4) for v in out))
    walls = [wall("wall_N", [(x, sy1) for x in xs(sx0, sx1)][::-1]),
             wall("wall_S", [(x, sy0) for x in xs(sx0, sx1)]),
             wall("wall_W", [(sx0, sy0 + (sy1 - sy0) * i / 26) for i in range(27)][::-1]),
             wall("wall_E", [(sx1, sy0 + (sy1 - sy0) * i / 26) for i in range(27)])]
    for w in walls:
        for p in w.data.polygons:
            p.use_smooth = False
    # buried logs and roots cut by the wall (peat keeps wood for thousands of years)
    lm = bpy.data.materials.new("buried_wood"); lm.use_nodes = True
    nb = NB(lm); bb = nb.bsdf()
    tc = nb.N.new("ShaderNodeTexCoord")
    nn = nb.noise(nb.vec(nb.math("MULTIPLY", nb.pos()[1], 0.3), 0.0, 0.0), 1.0, 2)
    gr = nb.noise(tc.outputs["Object"], 6.0, 8, 0.6)
    nb.set(bb.inputs["Base Color"], nb.mix(nb.mr(gr, 0.3, 0.7), rgba((38, 26, 17)), rgba((74, 52, 32))))
    bb.inputs["Roughness"].default_value = 0.9
    rnd = random.Random(5)
    logs = []
    for i, (x, z, r, L_) in enumerate([(-41.0, -2.9, 0.32, 4.5), (-18.5, -5.3, 0.38, 5.5), (-7.0, -7.7, 0.28, 3.8),
                                       (5.0, -3.9, 0.42, 6.0), (11.5, -8.9, 0.3, 4.0), (-12.0, -2.3, 0.2, 2.6),
                                       (-37.5, -8.2, 0.26, 3.2), (0.5, -6.0, 0.18, 2.2)]):
        a = math.radians(rnd.uniform(-9, 9))
        lg = J.cyl(f"blog{i}", (x, 0.12 + r * 0.25, z), r, L_, lm, 14, rot=(0, math.pi / 2 + a, rnd.uniform(-0.25, 0.25)))
        vis_keys(lg, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
        logs.append(lg)
    to_col([root] + tops + walls + logs, col)
    return root, walls


# ------------------------------------------------------------------ vegetation
_VAR = {}
_FLAT = {}


def variants(aid):
    """one collection per mesh object of a Poly Haven model (several plants laid out side by side), centred."""
    if aid in _VAR:
        return _VAR[aid]
    src = gltf_collection(aid)
    out = []
    meshes = [o for o in src.all_objects if o.type == "MESH"]
    for i, o in enumerate(meshes):
        vs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2; cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
        zmin = min(v.z for v in vs); h = max(v.z for v in vs) - zmin
        c = bpy.data.collections.new(f"v_{aid}_{i}"); bpy.context.scene.collection.children.link(c)
        e = bpy.data.objects.new(f"vi_{aid}_{i}", o.data)
        e.matrix_world = o.matrix_world.copy(); e.location = (e.location.x - cx, e.location.y - cy, e.location.z - zmin)
        c.objects.link(e)
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
        out.append((c, h))
    _VAR[aid] = out
    return out


def darken(mat, k):
    """multiply a Principled material's base colour (Poly Haven stumps read almost white in the sun)."""
    if mat is None or mat.get("darkened"):
        return
    nt = mat.node_tree; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    mx.inputs[7].default_value = (*k, 1)
    lk = b.inputs["Base Color"].links
    if lk:
        nt.links.new(lk[0].from_socket, mx.inputs[6])
    else:
        mx.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    mat["darkened"] = 1


def snag_lib():
    """standing dead / burnt trees (procedural): tapered trunk, a few broken branch stubs, charred bark."""
    mat = bpy.data.materials.new("snag"); mat.use_nodes = True
    nb = NB(mat); b = nb.bsdf()
    tc = nb.N.new("ShaderNodeTexCoord")
    n = nb.noise(tc.outputs["Object"], 3.0, 6)
    nb.set(b.inputs["Base Color"], nb.mix(nb.mr(n, 0.3, 0.7), rgba((22, 20, 18)), rgba((70, 64, 56))))
    b.inputs["Roughness"].default_value = 0.9
    out = []
    rnd = random.Random(7)
    for i in range(5):
        h = rnd.uniform(9, 18)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=rnd.uniform(0.16, 0.3), radius2=0.05, depth=h)
        bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
        for k in range(rnd.randint(1, 3)):
            z = rnd.uniform(h * 0.45, h * 0.85); L_ = rnd.uniform(0.8, 2.2); a = rnd.uniform(0, 6.28)
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.07, radius2=0.03, depth=L_)
            import mathutils
            M = mathutils.Matrix.Translation((math.cos(a) * L_ / 2, math.sin(a) * L_ / 2, z)) @ \
                mathutils.Matrix.Rotation(a, 4, "Z") @ mathutils.Matrix.Rotation(math.radians(70), 4, "Y")
            bmesh.ops.transform(bm, matrix=M, verts=r["verts"])
        me = bpy.data.meshes.new(f"snag{i}"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f"snag{i}", me); o.data.materials.append(mat)
        c = bpy.data.collections.new(f"snag_{i}"); bpy.context.scene.collection.children.link(c); c.objects.link(o)
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
        out.append(c)
    return out


def inst(colsrc, loc, rot, scale, col, name="v"):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = colsrc
    e.location = loc; e.rotation_euler = (0, 0, rot)
    e.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    col.objects.link(e)
    return e


def in_canal(x, pad=0.0):
    return abs(x - T.CANAL_X) < T.CANAL_W / 2 + pad


def in_slice(x, y, pad=0.0):
    x0, x1, y0, y1 = T.SLICE
    return x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad


def degraded_veg(col, slice_root, opts):
    """ferns / shrubs / saplings that burn (hidden when the front passes), snags, stumps and logs (stay)."""
    rnd = random.Random(15)
    ferns = variants("fern_02"); shrubs = variants("shrub_02"); sap = variants("tree_small_02")
    snags = snag_lib(); stumps = variants("tree_stump_02")
    for c, h in stumps:
        for o in c.objects:
            for ms in o.material_slots:
                darken(ms.material, (0.45, 0.4, 0.36))
    dens = float(opts.get("veg", 1.0))
    regions = [  # (x0, x1, y0, y1, plants per m2)
        (-110, 40, -90, 70, 0.30),       # around the section
        (-170, 40, 140, 300, 0.22),      # hook (fire front at the start)
        (-260, 44, -260, 320, 0.04),    # rest of the near zone
    ]
    seen = set()
    made = 0
    for x0, x1, y0, y1, dpm in regions:
        n = int((x1 - x0) * (y1 - y0) * dpm * dens)
        for _ in range(n):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            key = (int(x), int(y))
            edge = in_slice(x, y, 0.6) and not in_slice(x, y, -0.6)
            if key in seen or in_canal(x, 0.6) or edge:
                continue
            seen.add(key)
            tb = T.front_time(y + rnd.uniform(-3, 3))
            if tb is not None and tb <= 0.05:
                continue                                   # already burnt at the start: no green plants there
            r = rnd.random()
            if r < 0.62:
                c, h = rnd.choice(ferns); s = rnd.uniform(2.0, 3.6)
            elif r < 0.9:
                c, h = rnd.choice(shrubs); s = rnd.uniform(0.5, 1.0) * 1.8 / max(h, 0.3)
            else:
                c, h = rnd.choice(sap); s = rnd.uniform(2.5, 5.0) / max(h, 0.3)
            if in_slice(x, y) and r >= 0.9:
                continue
            e = inst(c, (x, y, 0.0), rnd.uniform(0, 6.28), s, col)
            if in_slice(x, y):
                _attach(e, slice_root)
                vis_keys(e, [(0, T.T_SLICE_DOWN[0] + 0.6), (T.T_SLICE_UP[1] - 0.6, T.END + 1)])
            elif tb is not None:
                vis_keys(e, [(0, tb + rnd.uniform(0.0, 1.2))])
            made += 1
    # snags, stumps, logs everywhere in the near degraded zone
    for _ in range(int(900 * dens)):
        x, y = rnd.uniform(-260, 42), rnd.uniform(-240, 320)
        if in_canal(x, 1.0) or in_slice(x, y, 1.0):
            continue
        r = rnd.random()
        if r < 0.3:
            inst(rnd.choice(snags), (x, y, -0.1), rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.2), col)
        else:
            c, h = rnd.choice(stumps); inst(c, (x, y, 0.0), rnd.uniform(0, 6.28), rnd.uniform(0.8, 1.6), col)
    print("degraded plants", made, flush=True)


def forest(col, opts):
    """intact swamp forest: hair-particle instancing of Poly Haven trees (cheap), on hidden emitter quads."""
    trees = []
    for aid in ("island_tree_01", "island_tree_02", "island_tree_03"):
        try:
            for c, h in variants(aid):
                trees.append((c, h))
        except Exception as e:
            print("tree missing", aid, e)
    pach = variants("pachira_aquatica_01")
    for c, h in trees + pach:
        for o in c.objects:
            for ms in o.material_slots:
                if ms.material and "leaf" not in ms.material.name.lower() and "leaves" not in ms.material.name.lower():
                    darken(ms.material, (0.55, 0.52, 0.48))
    # particles do not expand nested collection instances: give them real mesh objects (shared, transformed copies)
    def flat_copy(c, sx, sz, cname):
        src = [o for o in c.objects if o.type == "MESH"][0]
        key = (src.data.name, "flat")
        me = _FLAT.get(key)
        if me is None:
            me = src.data.copy(); me.transform(src.matrix_world); _FLAT[key] = me
        ob = bpy.data.objects.new(cname, me); ob.scale = (sx, sx, sz)
        return ob
    tc = bpy.data.collections.new("forest_trees"); bpy.context.scene.collection.children.link(tc)
    for i, (c, h) in enumerate(trees):
        s = 24.0 / max(h, 0.1)
        tc.objects.link(flat_copy(c, s * 0.8, s, f"ft{i}"))
    bpy.context.view_layer.layer_collection.children[tc.name].exclude = True
    uc = bpy.data.collections.new("forest_under"); bpy.context.scene.collection.children.link(uc)
    for i, (c, h) in enumerate(pach):
        s = 6.0 / max(h, 0.1)
        uc.objects.link(flat_copy(c, s, s, f"fu{i}"))
    bpy.context.view_layer.layer_collection.children[uc.name].exclude = True
    dens = float(opts.get("forest", 1.0))
    em_mat = flat("emitter", (40, 50, 30))
    areas = [("fe1", T.FOREST_X + 4, 1700, -1700, 1700, 26000), ("fw1", -1700, T.DEGR_X0 - 4, -1700, 1700, 14000),
             ("fn1", T.DEGR_X0, T.FOREST_X, T.DEGR_Y + 4, 2600, 9000), ("fs1", T.DEGR_X0, T.FOREST_X, -2600, -T.DEGR_Y - 4, 9000)]
    for name, x0, x1, y0, y1, n in areas:
        q = quad(name, x0, x1, y0, y1, em_mat, z=0.0, n=8)
        q.hide_render = False
        ps = q.modifiers.new("trees", "PARTICLE_SYSTEM").particle_system
        st = ps.settings
        st.type = "HAIR"; st.use_advanced_hair = True; st.count = int(n * dens); st.hair_length = 1.0
        st.render_type = "COLLECTION"; st.instance_collection = tc; st.use_collection_pick_random = True
        st.particle_size = 1.0; st.size_random = 0.35
        st.use_rotations = True; st.rotation_mode = "GLOB_Z"; st.phase_factor_random = 2.0
        st.use_rotation_instance = True
        q.show_instancer_for_render = False
        ps.seed = hash(name) % 1000
        # understory
        ps2 = q.modifiers.new("under", "PARTICLE_SYSTEM").particle_system
        st2 = ps2.settings
        st2.type = "HAIR"; st2.use_advanced_hair = True; st2.count = int(n * 0.6 * dens); st2.hair_length = 1.0
        st2.render_type = "COLLECTION"; st2.instance_collection = uc; st2.use_collection_pick_random = True
        st2.particle_size = 1.0; st2.size_random = 0.5
        st2.use_rotations = True; st2.rotation_mode = "GLOB_Z"; st2.phase_factor_random = 2.0
        ps2.seed = (hash(name) + 7) % 1000
        q.location.z = 0.0
        to_col([q], col)
    # a few trees along the forest edge near the section (instances, so the edge is not a straight line)
    rnd = random.Random(21)
    for _ in range(int(160 * dens)):
        x = rnd.uniform(T.FOREST_X - 16, T.FOREST_X + 2); y = rnd.uniform(-220, 320)
        c, h = rnd.choice(trees)
        s = rnd.uniform(14, 22) / max(h, 0.1)
        inst(c, (x, y, 0.0), rnd.uniform(0, 6.28), (s * 0.8, s * 0.8, s), col)
