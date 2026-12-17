"""#14 Lapindo: the whole stage in one scene (continuous camera).
Porong, Sidoarjo: rice fields + kampung (2006) -> grey mud lake inside a dyke (today). Vent at the origin, +y north,
camera mostly looks west toward Penanggungan and Arjuno-Welirang. A "cake slice" east of the vent sinks for the
cross-section (layers drawn with depth x ZS)."""
import math, random
import bpy, bmesh
from mathutils import Vector
import jkt_lib as J
from env_ph import pbr, gltf_collection
import tl14 as T

fr = T.fr
_M = {}


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def flat(name, rgb, rough=0.75, metal=0.0):
    if name not in _M:
        _M[name] = J.flat(name, rgb, rough, metal)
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


def in_slice(x, y, pad=0.0):
    x0, x1, y0, y1 = T.SLICE
    return x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad


def in_pond(x, y, pad=0.0):
    x0, x1, y0, y1 = T.POND
    return x0 - pad <= x <= x1 + pad and y0 - pad <= y <= y1 + pad


def mud_z(state, r):
    a, b = T.MUD[state]
    return a - b * r


# ------------------------------------------------------------------ keyframe helpers
def key_series(idb, path, keys, index=-1, interp="BEZIER", ease="EASE_IN_OUT", setter=None):
    """keys: [(time_s, value)]; value applied to idb.<path>[index] (or whole when index -1)."""
    for t, v in keys:
        if setter:
            setter(v)
        elif index >= 0:
            getattr(idb, path)[index] = v
        else:
            setattr(idb, path, v)
        idb.keyframe_insert(path, index=index, frame=fr(t))
    for fc in J.fcurves(idb.animation_data.action) if idb.animation_data and idb.animation_data.action else []:
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            for k in fc.keyframe_points:
                k.interpolation = interp
                if interp == "BEZIER":
                    k.easing = ease
                    k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"


def vis_keys(obj, ranges):
    """obj rendered only inside [(t0, t1), ...] (seconds); hide_render toggles are constant."""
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


# ------------------------------------------------------------------ slice mask (transparent inside the slice while it is away)
def add_mask(m):
    """mix the material with Transparent inside the slice rectangle while the slice is lowered."""
    N, L = m.node_tree.nodes, m.node_tree.links
    out = [n for n in N if n.type == "OUTPUT_MATERIAL"][0]
    src = out.inputs["Surface"].links[0].from_socket
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    x0, x1, y0, y1 = T.SLICE

    def rng(sockv, lo, hi):
        a = N.new("ShaderNodeMath"); a.operation = "GREATER_THAN"; a.inputs[1].default_value = lo; L.new(sockv, a.inputs[0])
        b = N.new("ShaderNodeMath"); b.operation = "LESS_THAN"; b.inputs[1].default_value = hi; L.new(sockv, b.inputs[0])
        m_ = N.new("ShaderNodeMath"); m_.operation = "MULTIPLY"; L.new(a.outputs[0], m_.inputs[0]); L.new(b.outputs[0], m_.inputs[1])
        return m_.outputs[0]
    ix = rng(sep.outputs["X"], x0 + 0.01, x1 - 0.01); iy = rng(sep.outputs["Y"], y0 + 0.01, y1 - 0.01)
    inside = N.new("ShaderNodeMath"); inside.operation = "MULTIPLY"; L.new(ix, inside.inputs[0]); L.new(iy, inside.inputs[1])
    on = N.new("ShaderNodeValue"); on.name = "slice_on"
    socket_keys(on.outputs[0], [(0, 0.0), (T.T_SLICE_DOWN[0], 1.0), (T.T_SLICE_UP[1], 0.0)], interp="CONSTANT")
    fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; L.new(inside.outputs[0], fac.inputs[0]); L.new(on.outputs[0], fac.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); L.new(fac.outputs[0], mx.inputs[0]); L.new(src, mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    return m


# ------------------------------------------------------------------ materials
def sawah_mat():
    """Javanese rice paddies: plots ~30 x 18 m (brick texture), pematang (bunds) as mortar, mixed growth stages.
    Far away it calms down to an average colour (no shimmer)."""
    m = bpy.data.materials.new("sawah"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    try:
        b.inputs["Specular IOR Level"].default_value = 0.2
    except Exception:
        pass
    tc = N.new("ShaderNodeTexCoord")
    warp = N.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.0025; warp.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], warp.inputs["Vector"])
    wsub = N.new("ShaderNodeVectorMath"); wsub.operation = "SUBTRACT"; wsub.inputs[1].default_value = (0.5, 0.5, 0.5)
    L.new(warp.outputs["Color"], wsub.inputs[0])
    wsc = N.new("ShaderNodeVectorMath"); wsc.operation = "SCALE"; wsc.inputs["Scale"].default_value = 60.0
    L.new(wsub.outputs[0], wsc.inputs[0])
    wad = N.new("ShaderNodeVectorMath"); wad.operation = "ADD"; L.new(tc.outputs["Object"], wad.inputs[0]); L.new(wsc.outputs[0], wad.inputs[1])
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(8))
    L.new(wad.outputs[0], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1 / 30.0
    br.inputs["Mortar Size"].default_value = 0.035
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 0.6
    br.offset = 0.37; br.squash = 1.0
    br.inputs["Color1"].default_value = (*lin((66, 88, 42)), 1)
    br.inputs["Color2"].default_value = (*lin((84, 100, 48)), 1)
    br.inputs["Mortar"].default_value = (*lin((92, 92, 66)), 1)
    br.inputs["Bias"].default_value = 0.0
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    # some plots fallow / freshly planted (brown-olive with water)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 3
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (1, 1, 1, 1)
    e = rp.color_ramp.elements.new(0.64); e.color = (1.12, 1.0, 0.82, 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(br.outputs["Color"], mx.inputs[6]); L.new(rp.outputs["Color"], mx.inputs[7])
    # fine rice rows + grain
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 3.0; wv.inputs["Distortion"].default_value = 1.5
    L.new(mp.outputs["Vector"], wv.inputs["Vector"])
    gr = N.new("ShaderNodeMapRange"); gr.inputs["To Min"].default_value = 0.85; gr.inputs["To Max"].default_value = 1.05
    L.new(wv.outputs["Fac"], gr.inputs["Value"])
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs["Factor"].default_value = 1
    L.new(mx.outputs[2], mx2.inputs[6]); L.new(gr.outputs["Result"], mx2.inputs[7])
    # distance calm-down
    cd = N.new("ShaderNodeCameraData")
    dm = N.new("ShaderNodeMapRange"); dm.inputs["From Min"].default_value = 2500; dm.inputs["From Max"].default_value = 9000
    L.new(cd.outputs["View Distance"], dm.inputs["Value"])
    mx3 = N.new("ShaderNodeMix"); mx3.data_type = "RGBA"
    mx3.inputs[7].default_value = (*lin((74, 90, 52)), 1)
    L.new(dm.outputs["Result"], mx3.inputs["Factor"]); L.new(mx2.outputs[2], mx3.inputs[6])
    L.new(mx3.outputs[2], b.inputs["Base Color"])
    return add_mask(m)


def mud_mat(name="mud", masked=True):
    """Lusi mud: grey-beige dry crust with cracks, darker wet grey near the vent, a few shallow grey pools."""
    m = pbr(name, "brown_mud_dry", scale=6.0, macro=0.3)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    base = b.inputs["Base Color"].links[0].from_socket
    # desaturate to the grey of Lusi mud
    bw = N.new("ShaderNodeRGBToBW"); L.new(base, bw.inputs["Color"])
    gm = N.new("ShaderNodeMath"); gm.operation = "MULTIPLY"; gm.inputs[1].default_value = 1.0; L.new(bw.outputs[0], gm.inputs[0])
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1
    cr = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(gm.outputs[0], cr.inputs[i])
    L.new(cr.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (*lin((215, 205, 186)), 1)
    # wet zone: distance from the vent and noise patches
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    cxy = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], cxy.inputs["X"]); L.new(sep.outputs["Y"], cxy.inputs["Y"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(cxy.outputs[0], ln.inputs[0])
    wr = N.new("ShaderNodeMapRange"); wr.inputs["From Min"].default_value = 160; wr.inputs["From Max"].default_value = 30
    L.new(ln.outputs["Value"], wr.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.006; nz.inputs["Detail"].default_value = 6
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    pr = N.new("ShaderNodeMapRange"); pr.inputs["From Min"].default_value = 0.63; pr.inputs["From Max"].default_value = 0.66
    L.new(nz.outputs["Fac"], pr.inputs["Value"])
    wet = N.new("ShaderNodeMath"); wet.operation = "MAXIMUM"; L.new(wr.outputs["Result"], wet.inputs[0]); L.new(pr.outputs["Result"], wet.inputs[1])
    wc = N.new("ShaderNodeMix"); wc.data_type = "RGBA"
    L.new(wet.outputs[0], wc.inputs["Factor"]); L.new(tint.outputs[2], wc.inputs[6]); wc.inputs[7].default_value = (*lin((72, 70, 64)), 1)
    L.new(wc.outputs[2], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.92; rr.inputs["To Max"].default_value = 0.72
    L.new(wet.outputs[0], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    # boiling at the vent: moving voronoi bubbles (bump)
    tc = N.new("ShaderNodeTexCoord")
    vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "4D"; vo.inputs["Scale"].default_value = 0.22
    L.new(tc.outputs["Object"], vo.inputs["Vector"])
    socket_keys(vo.inputs["W"], [(0, 0.0), (T.END, T.END * 0.8)])
    vr = N.new("ShaderNodeMapRange"); vr.inputs["From Min"].default_value = 45; vr.inputs["From Max"].default_value = 10
    L.new(ln.outputs["Value"], vr.inputs["Value"])
    bm_ = N.new("ShaderNodeMath"); bm_.operation = "MULTIPLY"; L.new(vo.outputs["Distance"], bm_.inputs[0]); L.new(vr.outputs["Result"], bm_.inputs[1])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.4
    L.new(bm_.outputs[0], bp.inputs["Height"])
    nl = b.inputs["Normal"].links
    if nl:
        L.new(nl[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return add_mask(m) if masked else m


def geology_mat():
    """cross-section wall: layers by depth (x ZS), crack/conduit near y=0 revealed bottom-up, magma glow at depth."""
    m = bpy.data.materials.new("geology"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    # wobble the layer boundaries
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 3
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    wob = N.new("ShaderNodeMapRange"); wob.inputs["To Min"].default_value = -18; wob.inputs["To Max"].default_value = 18
    L.new(nz.outputs["Fac"], wob.inputs["Value"])
    zz = N.new("ShaderNodeMath"); zz.operation = "ADD"; L.new(sep.outputs["Z"], zz.inputs[0]); L.new(wob.outputs["Result"], zz.inputs[1])
    # depth (real metres) = -z / ZS ; ramp over 0..3400 m
    dep = N.new("ShaderNodeMapRange"); dep.inputs["From Min"].default_value = 0; dep.inputs["From Max"].default_value = -3400 * T.ZS
    L.new(zz.outputs[0], dep.inputs["Value"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    E = rp.color_ramp.elements
    # (real depth m, colour)
    layers = [(0, (112, 96, 74)),       # alluvium / sand-clay
              (60, (128, 112, 86)),     # upper sediments (Pucangan)
              (900, (98, 104, 108)),    # thick soft clay (Upper Kalibeng) - mud source
              (1900, (82, 80, 76)),     # volcanic sand / lower shale
              (2830, (62, 82, 104))]    # Kujung limestone holding hot pressurised water
    E[0].position = 0.0; E[0].color = (*lin(layers[0][1]), 1)
    E[1].position = layers[1][0] / 3400; E[1].color = (*lin(layers[1][1]), 1)
    for d, c in layers[2:]:
        e = E.new(d / 3400); e.color = (*lin(c), 1)
    L.new(dep.outputs["Result"], rp.inputs["Fac"])
    # rock grain
    tx = N.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = 0.06; tx.inputs["Detail"].default_value = 10
    L.new(geo.outputs["Position"], tx.inputs["Vector"])
    tr = N.new("ShaderNodeMapRange"); tr.inputs["To Min"].default_value = 0.72; tr.inputs["To Max"].default_value = 1.12
    L.new(tx.outputs["Fac"], tr.inputs["Value"])
    grain = N.new("ShaderNodeMix"); grain.data_type = "RGBA"; grain.blend_type = "MULTIPLY"; grain.inputs["Factor"].default_value = 1
    L.new(rp.outputs["Color"], grain.inputs[6]); L.new(tr.outputs["Result"], grain.inputs[7])
    # fine strata (bedding) lines
    st_ = N.new("ShaderNodeTexWave"); st_.wave_type = "BANDS"; st_.bands_direction = "Z"
    st_.inputs["Scale"].default_value = 0.035; st_.inputs["Distortion"].default_value = 6; st_.inputs["Detail"].default_value = 3
    L.new(geo.outputs["Position"], st_.inputs["Vector"])
    sr = N.new("ShaderNodeMapRange"); sr.inputs["To Min"].default_value = 0.9; sr.inputs["To Max"].default_value = 1.04
    L.new(st_.outputs["Fac"], sr.inputs["Value"])
    strata = N.new("ShaderNodeMix"); strata.data_type = "RGBA"; strata.blend_type = "MULTIPLY"; strata.inputs["Factor"].default_value = 1
    L.new(grain.outputs[2], strata.inputs[6]); L.new(sr.outputs["Result"], strata.inputs[7])
    col = strata.outputs[2]
    # crack / conduit: |y| < w(z) with wiggle; revealed where z < reveal level (keyed bottom -> top)
    wig = N.new("ShaderNodeTexNoise"); wig.inputs["Scale"].default_value = 0.01; wig.inputs["Detail"].default_value = 2
    L.new(geo.outputs["Position"], wig.inputs["Vector"])
    wg = N.new("ShaderNodeMapRange"); wg.inputs["To Min"].default_value = -14; wg.inputs["To Max"].default_value = 14
    L.new(wig.outputs["Fac"], wg.inputs["Value"])
    yy = N.new("ShaderNodeMath"); yy.operation = "ADD"; L.new(sep.outputs["Y"], yy.inputs[0]); L.new(wg.outputs["Result"], yy.inputs[1])
    ay = N.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; L.new(yy.outputs[0], ay.inputs[0])
    cw = N.new("ShaderNodeMath"); cw.operation = "LESS_THAN"; cw.inputs[1].default_value = 7.0; L.new(ay.outputs[0], cw.inputs[0])
    rv = N.new("ShaderNodeValue"); rv.name = "crack_reveal"
    zmax = 20.0; zmin = -3000 * T.ZS
    socket_keys(rv.outputs[0], [(0, zmin), (T.T_CRACK[0], zmin), (T.T_CRACK[1], zmax)], interp="LINEAR")
    below = N.new("ShaderNodeMath"); below.operation = "LESS_THAN"; L.new(sep.outputs["Z"], below.inputs[0]); L.new(rv.outputs[0], below.inputs[1])
    deep = N.new("ShaderNodeMath"); deep.operation = "LESS_THAN"; deep.inputs[1].default_value = -2830 * T.ZS + 40; L.new(sep.outputs["Z"], deep.inputs[0])
    notdeep = N.new("ShaderNodeMath"); notdeep.operation = "SUBTRACT"; notdeep.inputs[0].default_value = 1.0; L.new(deep.outputs[0], notdeep.inputs[1])
    crk = N.new("ShaderNodeMath"); crk.operation = "MULTIPLY"; L.new(cw.outputs[0], crk.inputs[0]); L.new(below.outputs[0], crk.inputs[1])
    crk2 = N.new("ShaderNodeMath"); crk2.operation = "MULTIPLY"; L.new(crk.outputs[0], crk2.inputs[0]); L.new(notdeep.outputs[0], crk2.inputs[1])
    # conduit colour: hot water (orange) in the deep part turning to grey mud through the clay, moving upward
    zc = N.new("ShaderNodeMapRange"); zc.inputs["From Min"].default_value = -2830 * T.ZS; zc.inputs["From Max"].default_value = -900 * T.ZS
    L.new(sep.outputs["Z"], zc.inputs["Value"])
    flow = N.new("ShaderNodeTexWave"); flow.wave_type = "BANDS"; flow.bands_direction = "Z"
    flow.inputs["Scale"].default_value = 0.02; flow.inputs["Distortion"].default_value = 3
    L.new(geo.outputs["Position"], flow.inputs["Vector"])
    socket_keys(flow.inputs["Phase Offset"], [(0, 0.0), (T.END, -T.END * 1.6)])
    fl = N.new("ShaderNodeMapRange"); fl.inputs["To Min"].default_value = 0.94; fl.inputs["To Max"].default_value = 1.04
    L.new(flow.outputs["Fac"], fl.inputs["Value"])
    cc = N.new("ShaderNodeMix"); cc.data_type = "RGBA"
    L.new(zc.outputs["Result"], cc.inputs["Factor"]); cc.inputs[6].default_value = (*lin((196, 104, 44)), 1); cc.inputs[7].default_value = (*lin((66, 66, 64)), 1)
    cf = N.new("ShaderNodeMix"); cf.data_type = "RGBA"; cf.blend_type = "MULTIPLY"; cf.inputs["Factor"].default_value = 1
    L.new(cc.outputs[2], cf.inputs[6]); L.new(fl.outputs["Result"], cf.inputs[7])
    withc = N.new("ShaderNodeMix"); withc.data_type = "RGBA"
    L.new(crk2.outputs[0], withc.inputs["Factor"]); L.new(col, withc.inputs[6]); L.new(cf.outputs[2], withc.inputs[7])
    # pressurised water in the limestone: bluish streaks (always)
    L.new(withc.outputs[2], b.inputs["Base Color"])
    # magma glow: from the deep west/south-west, emission rises with T_MAGMA
    gz = N.new("ShaderNodeMapRange"); gz.inputs["From Min"].default_value = -2700 * T.ZS; gz.inputs["From Max"].default_value = -3400 * T.ZS
    L.new(sep.outputs["Z"], gz.inputs["Value"])
    gy = N.new("ShaderNodeMapRange"); gy.inputs["From Min"].default_value = 300; gy.inputs["From Max"].default_value = -700
    L.new(sep.outputs["Y"], gy.inputs["Value"])
    gg = N.new("ShaderNodeMath"); gg.operation = "MULTIPLY"; L.new(gz.outputs["Result"], gg.inputs[0]); L.new(gy.outputs["Result"], gg.inputs[1])
    mg = N.new("ShaderNodeValue"); mg.name = "magma"
    socket_keys(mg.outputs[0], [(0, 0.0), (T.T_MAGMA[0], 0.0), (T.T_MAGMA[1], 1.2)], interp="LINEAR")
    ge = N.new("ShaderNodeMath"); ge.operation = "MULTIPLY"; L.new(gg.outputs[0], ge.inputs[0]); L.new(mg.outputs[0], ge.inputs[1])
    b.inputs["Emission Color"].default_value = (*lin((210, 84, 24)), 1)
    L.new(ge.outputs[0], b.inputs["Emission Strength"])
    return m


def tile_roof(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 2.2
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = 0.35
    mx.inputs[6].default_value = (*lin(rgb), 1); mx.inputs[7].default_value = (*lin(tuple(int(c * 0.7) for c in rgb)), 1)
    mf = N.new("ShaderNodeMath"); mf.operation = "MULTIPLY"; mf.inputs[1].default_value = 0.6
    L.new(wv.outputs["Fac"], mf.inputs[0]); L.new(mf.outputs[0], mx.inputs["Factor"])
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs["Factor"].default_value = 0.5
    L.new(mx.outputs[2], mx2.inputs[6]); L.new(nz.outputs["Color"], mx2.inputs[7])
    L.new(mx2.outputs[2], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ meshes
def grid(name, x0, x1, y0, y1, step, zf, mat=None):
    nx = int(round((x1 - x0) / step)) + 1; ny = int(round((y1 - y0) / step)) + 1
    verts = []
    for j in range(ny):
        y = y0 + (y1 - y0) * j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            verts.append((x, y, zf(x, y)))
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    o = J.mesh_obj(name, verts, faces, mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def prism_along(name, path, profile, mat, closed=True):
    """extrude a 2D profile [(offset, z)] along a polyline path [(x,y)] (offset is to the left of travel)."""
    verts, faces = [], []
    n = len(path); m = len(profile)
    for i, (x, y) in enumerate(path):
        a = path[i - 1] if (closed or i > 0) else path[i]
        c = path[(i + 1) % n] if (closed or i < n - 1) else path[i]
        tx, ty = c[0] - a[0], c[1] - a[1]
        L_ = math.hypot(tx, ty) or 1.0
        nx_, ny_ = -ty / L_, tx / L_
        for off, z in profile:
            verts.append((x + nx_ * off, y + ny_ * off, z))
    rings = n if closed else n - 1
    for i in range(rings):
        i2 = (i + 1) % n
        for k in range(m - 1):
            faces.append((i * m + k, i2 * m + k, i2 * m + k + 1, i * m + k + 1))
    return J.mesh_obj(name, verts, faces, mat)


def rounded_rect(x0, x1, y0, y1, r, step=40.0):
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for k in range(7):
            a = math.radians(a0 + 15 * k)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # densify straight edges
    out = []
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        d = math.hypot(q[0] - p[0], q[1] - p[1]); k = max(1, int(d / step))
        for s in range(k):
            out.append((p[0] + (q[0] - p[0]) * s / k, p[1] + (q[1] - p[1]) * s / k))
    return out


# ------------------------------------------------------------------ builders
def ground(col):
    g = grid("ground", -120000, 120000, -120000, 120000, 20000, lambda x, y: 0.0, sawah_mat())
    to_col([g], col)
    return g


def _edge_noise(x, y):
    """smooth -1..1 field so the mud front is lobed, not a circle."""
    return (0.55 * math.sin(x * 0.011 + 1.3) * math.cos(y * 0.009 - 0.4) + 0.3 * math.sin(x * 0.027 - y * 0.021 + 2.0)
            + 0.15 * math.sin(x * 0.061 + y * 0.047))


def mud(col):
    """the mud surface over the pond: shape keys S0..S5 (cone a - b r), blended along MUD_KEYS."""
    x0, x1, y0, y1 = T.POND
    m = mud_mat()
    o = grid("mud", x0 - 10, x1 + 10, y0 - 10, y1 + 10, 10.0, lambda x, y: -6.0, m)
    o.shape_key_add(name="Basis")
    keys = {}
    for st in ("S1", "S2", "S3", "S4", "S5"):
        k = o.shape_key_add(name=st, from_mix=False)
        amp = {"S1": 0.5, "S2": 1.2, "S3": 2.2, "S4": 2.2, "S5": 0.6}[st]
        for v, d in zip(o.data.vertices, k.data):
            r = math.hypot(v.co.x, v.co.y)
            d.co.z = mud_z(st, r) + amp * _edge_noise(v.co.x, v.co.y)
        keys[st] = k
    # blend: at each MUD_KEYS time exactly one state has weight 1 (S0 = basis = all weights 0)
    names = [s for _, s in T.MUD_KEYS]
    for st, k in keys.items():
        for t, s in T.MUD_KEYS:
            k.value = 1.0 if s == st else 0.0
            k.keyframe_insert("value", frame=fr(t))
    sk = o.data.shape_keys
    for fc in J.fcurves(sk.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    to_col([o], col)
    return o


def dyke(col):
    """main dyke around the pond (height keyed, top is a gravel road) + 2006 ring dyke (east half rides on the slice)."""
    soil = pbr("dyke_soil", "excavated_soil_wall", scale=8.0, macro=0.35, tint=(0.82, 0.8, 0.76))
    path = rounded_rect(*[v + d for v, d in zip(T.POND, (-6, 6, -6, 6))], r=220)
    prof = [(20.0, -0.5), (4.0, 12.0), (-4.0, 12.0), (-20.0, -0.5)]
    d = prism_along("dyke", path, prof, soil)
    key_series(d, "scale", [(t, h / 12.0) for t, h in T.DYKE_KEYS], index=2)
    road = prism_along("dyke_top", path, [(3.6, 12.05), (-3.6, 12.05)], flat("gravel", (120, 114, 102), 0.95))
    road.parent = d
    to_col([d, road], col)
    # ring dyke r=RING_R, height 6, two halves
    out = []
    for half, a0, a1 in (("W", 90, 270), ("E", -90, 90)):
        pts = [(T.RING_R * math.cos(math.radians(a)), T.RING_R * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 4)]
        rd = prism_along("ring_" + half, pts, [(14.0, -0.5), (3.0, 6.0), (-3.0, 6.0), (-14.0, -0.5)], soil, closed=False)
        key_series(rd, "scale", [(t, h / 6.0 + 1e-3) for t, h in T.RING_KEYS], index=2)
        to_col([rd], col); out.append(rd)
    return d, out


_PROTO = {}


def house_proto(kind, rnd):
    """Javanese kampung house: plaster walls, clay-tile or zinc gable roof, small porch. Returned as a collection."""
    if kind in _PROTO:
        return _PROTO[kind]
    c = bpy.data.collections.new(f"house_{kind}"); bpy.context.scene.collection.children.link(c)
    wall_cols = [(160, 152, 136), (150, 160, 140), (146, 156, 162), (166, 150, 128), (158, 158, 150), (170, 160, 138)]
    roofs = [(128, 70, 50), (116, 64, 48), (140, 84, 60), (104, 106, 104)]
    w, d = rnd.uniform(6.5, 9.0), rnd.uniform(8.0, 12.0); h = rnd.uniform(2.9, 3.4)
    wm = flat(f"wall{kind % 6}", wall_cols[kind % 6], 0.85)
    objs = [J.box("hw", (0, 0, h / 2), (w, d, h), wm)]
    rr = roofs[kind % 4]
    rm = _M.get(f"roof{kind % 4}") or _M.setdefault(f"roof{kind % 4}", tile_roof(f"roof{kind % 4}", rr) if kind % 4 != 3 else J.flat("zinc", rr, 0.5, 0.3))
    rh = rnd.uniform(1.6, 2.4); ov = 0.6
    verts = [(-w / 2 - ov, -d / 2 - ov, h), (w / 2 + ov, -d / 2 - ov, h), (0, -d / 2 - ov, h + rh),
             (-w / 2 - ov, d / 2 + ov, h), (w / 2 + ov, d / 2 + ov, h), (0, d / 2 + ov, h + rh)]
    faces = [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
    objs.append(J.mesh_obj("hr", verts, faces, rm))
    # door + windows on the -x side (street side)
    dark = flat("hwin", (34, 32, 30), 0.4)
    objs.append(J.box("hd", (-w / 2 - 0.03, 0, 1.0), (0.06, 1.0, 2.0), flat("hdoor", (78, 58, 40), 0.7)))
    for yy in (-d / 3, d / 3):
        objs.append(J.box("hwi", (-w / 2 - 0.03, yy, 1.6), (0.06, 1.1, 1.0), dark))
    if kind % 3 == 0:   # porch roof
        objs.append(J.box("hp", (-w / 2 - 1.2, 0, h - 0.3), (2.4, d * 0.7, 0.08), rm))
    to_col(objs, c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    _PROTO[kind] = c
    return c


def place_inst(col_src, loc, rot, scale=1.0, col=None, slice_ob=None, name="inst"):
    e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = col_src
    e.location = loc; e.rotation_euler = (0, 0, rot); e.scale = (scale,) * 3
    (col or bpy.context.scene.collection).objects.link(e)
    if slice_ob is not None and in_slice(loc[0], loc[1], 15):
        _attach(e, slice_ob)
    return e


def _attach(o, parent):
    mw = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()


def village(col, cx, cy, n, rnd, spread=140.0, slice_ob=None, trees=None, street_rot=None):
    """houses along a few lanes (grid rotated), trees between them."""
    ang = street_rot if street_rot is not None else rnd.uniform(0, math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    placed = []
    lanes = max(1, int(spread * 0.7 / 28))
    for li in range(-lanes, lanes + 1):
        v = li * 28.0
        u = -spread * 1.6
        while u < spread * 1.6:
            for side in (-1, 1):
                if rnd.random() < 0.16:
                    continue
                lu, lv = u + rnd.uniform(-1, 1), v + side * rnd.uniform(7.5, 9.5)
                if (lu / 1.6) ** 2 + (lv / 0.7) ** 2 > spread * spread:
                    continue
                x, y = cx + lu * ca - lv * sa, cy + lu * sa + lv * ca
                if in_slice(x, y, 3) and not in_slice(x, y, -12):    # never straddle the slice edge
                    continue
                k = rnd.randrange(12)
                placed.append(place_inst(house_proto(k, random.Random(k * 31 + 7)), (x, y, 0), ang + (0 if side < 0 else math.pi), 1.0, col, slice_ob, "house"))
            u += rnd.uniform(10, 13)
    if trees:
        for _ in range(int(n * 2.2)):
            a = rnd.uniform(0, 2 * math.pi); r = spread * math.sqrt(rnd.random()) * 1.15
            lu, lv = r * math.cos(a) * 1.6, r * math.sin(a) * 0.8
            x, y = cx + lu * ca - lv * sa, cy + lu * sa + lv * ca
            if in_slice(x, y, 6) and not in_slice(x, y, -20):
                continue
            placed.append(place_inst(rnd.choice(trees), (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(0.9, 1.5), col, slice_ob, "tree"))
    return placed


def mosque(col, x, y, slice_ob=None):
    c = bpy.data.collections.new("mosque_src"); bpy.context.scene.collection.children.link(c)
    wm = flat("mosque_wall", (166, 162, 150), 0.8)
    dm = flat("mosque_dome", (70, 104, 92), 0.45, 0.2)
    objs = [J.box("mq", (0, 0, 3.5), (18, 18, 7), wm), J.box("mqp", (-11, 0, 2.6), (4, 14, 0.25), tile_roof("mq_porch", (120, 68, 50)))]
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=7.0)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context="VERTS")
    me = bpy.data.meshes.new("dome"); bm.to_mesh(me); bm.free()
    dome = bpy.data.objects.new("dome", me); dome.location = (0, 0, 7); dome.data.materials.append(dm); bpy.context.scene.collection.objects.link(dome)
    for p in dome.data.polygons:
        p.use_smooth = True
    objs.append(dome)
    objs.append(J.cyl("mnr", (11, 9, 11), 1.2, 22, wm, 16))
    objs.append(J.cyl("mnr_t", (11, 9, 22.6), 1.6, 1.2, dm, 16))
    to_col(objs, c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return place_inst(c, (x, y, 0), 0.0, 1.0, col, slice_ob, "mosque")


def sheds(col, x, y, n, rnd, slice_ob=None, kind="factory"):
    c = bpy.data.collections.new(f"{kind}_src"); bpy.context.scene.collection.children.link(c)
    roof = pbr(f"{kind}_roof", "box_profile_metal_sheet", scale=3.0, macro=0.25, tint=(0.62, 0.64, 0.66))
    wall = flat(f"{kind}_wall", (150, 148, 140), 0.85)
    L_, W_, H_ = (70, 32, 9) if kind == "factory" else (48, 10, 4)
    objs = [J.box("sw", (0, 0, H_ / 2), (L_, W_, H_), wall)]
    verts = [(-L_ / 2 - 1, -W_ / 2 - 1, H_), (L_ / 2 + 1, -W_ / 2 - 1, H_), (L_ / 2 + 1, 0, H_ + W_ * 0.15), (-L_ / 2 - 1, 0, H_ + W_ * 0.15),
             (-L_ / 2 - 1, W_ / 2 + 1, H_), (L_ / 2 + 1, W_ / 2 + 1, H_)]
    objs.append(J.mesh_obj("sr", verts, [(0, 1, 2, 3), (3, 2, 5, 4)], roof))
    to_col(objs, c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    out = []
    for i in range(n):
        out.append(place_inst(c, (x + (i % 2) * (L_ + 12), y + (i // 2) * (W_ + 14), 0), 0.0, 1.0, col, slice_ob, kind))
    return out


def roads(col):
    asph = pbr("asphalt", "asphalt_02", scale=6.0, macro=0.2, tint=(0.8, 0.8, 0.8))
    out = []
    # old Porong toll road through the west of the pond (buried today), and the new arterial road outside the dyke
    for name, x, w in (("toll_old", -930.0, 26.0), ("road_new", -1520.0, 16.0)):
        out.append(J.box(name, (x, 0, 0.06), (w, 48000, 0.12), asph))
        mk = flat("lane_paint", (150, 148, 140), 0.7)
        for k in (-1, 1):
            out.append(J.box(name + "_ln", (x + k * w * 0.42, 0, 0.13), (0.25, 48000, 0.02), mk))
    # railway Surabaya - Malang west of the new road
    ball = flat("ballast", (96, 90, 82), 0.95); rail = flat("rail", (70, 66, 62), 0.4, 0.6)
    out.append(J.box("rail_bed", (-1600, 0, 0.3), (5, 48000, 0.6), ball))
    for k in (-0.75, 0.75):
        out.append(J.box("rail", (-1600 + k, 0, 0.7), (0.12, 48000, 0.18), rail))
    # village lanes east-west
    lane = flat("lane", (110, 104, 92), 0.9)
    for y in (-2600, 1900, 3200):
        out.append(J.box("lane_ew", (0, y, 0.05), (48000, 7, 0.1), lane))
    to_col(out, col)
    return out


def cars(col, rnd):
    c = bpy.data.collections.new("cars_src"); bpy.context.scene.collection.children.link(c)
    protos = []
    for i, rgb in enumerate([(150, 30, 30), (40, 60, 120), (160, 160, 156), (30, 30, 32), (200, 170, 60), (60, 90, 70)]):
        cc = bpy.data.collections.new(f"car{i}"); c.children.link(cc)
        body = J.box("cb", (0, 0, 0.75), (1.8, 4.3 if i != 4 else 8.0, 1.1 if i != 4 else 2.6), flat(f"car{i}", rgb, 0.35, 0.3))
        top = J.box("ct", (0, -0.2, 1.5), (1.6, 2.2, 0.6), flat("carglass", (30, 34, 38), 0.2))
        to_col([body] + ([top] if i != 4 else []), cc)
        protos.append(cc)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    out = []
    for x0, w in ((-1520.0, 16.0),):
        for k in range(70):
            y = rnd.uniform(-5000, 5000)
            lane = rnd.choice((-1, 1))
            out.append(place_inst(rnd.choice(protos), (x0 + lane * w * 0.22, y, 0.1), 0.0 if lane > 0 else math.pi, 1.0, col, None, "car"))
    return out


def river(col):
    w = flat("river_water", (74, 68, 54), 0.62)
    r = J.box("kali_porong", (0, T.RIVER_Y, 0.08), (48000, 150, 0.1), w)
    bank = flat("river_bank", (96, 108, 70), 0.9)
    objs = [r]
    for s in (-1, 1):
        objs.append(prism_along(f"bank{s}", [(-24000, T.RIVER_Y + s * 95), (24000, T.RIVER_Y + s * 95)],
                                [(12, 0), (3, 4), (-3, 4), (-12, 0)], bank, closed=False))
    to_col(objs, col)
    return r


def mountains(col):
    """Penanggungan (cone, 1653 m) and the Arjuno-Welirang massif (3339 m) far to the west-south-west; hazy blue-green."""
    m = bpy.data.materials.new("mount"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 1.0
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0; hz.inputs["From Max"].default_value = 3000
    L.new(sep.outputs["Z"], hz.inputs["Value"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*lin((84, 104, 96)), 1); rp.color_ramp.elements[1].color = (*lin((110, 122, 132)), 1)
    L.new(hz.outputs["Result"], rp.inputs["Fac"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.004; nz.inputs["Detail"].default_value = 10
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.8; mr.inputs["To Max"].default_value = 1.06
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(rp.outputs["Color"], mx.inputs[6]); L.new(mr.outputs["Result"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    rnd = random.Random(3)

    def peak(name, cx, cy, h, r, seed, extra=()):
        def zf(x, y):
            z = 0.0
            for (px, py, ph, pr) in ((cx, cy, h, r),) + tuple(extra):
                d = math.hypot(x - px, y - py) / pr
                z = max(z, ph * max(0.0, 1 - d) ** 1.6)
            n = (math.sin(x * 0.0011 + seed) * math.cos(y * 0.0013 - seed) * 0.06 + math.sin(x * 0.004 + y * 0.003) * 0.03
                 + abs(math.sin(math.atan2(y - cy, x - cx) * 9 + seed)) * 0.05 * min(1.0, math.hypot(x - cx, y - cy) / r))
            return max(0.0, z * (1 + n)) - 3.0   # flat foot sinks under the ground (no coplanar z-fight / black shadow)
        R = r * 1.2 + max([e[3] for e in extra] + [0])
        o = grid(name, cx - R, cx + R, cy - R, cy + R, R / 150, zf, m)
        to_col([o], col)
        return o
    peak("penanggungan", -16500, -6500, 1653, 5200, 1.0)
    peak("arjuno_welirang", -33000, -9000, 3339, 9000, 2.0, extra=((-30500, -2500, 3150, 8000), (-38000, -14000, 2200, 9000)))
    return m


def rig(col):
    """2006 drilling rig: lattice derrick ~35 m, substructure, doghouse, mud tanks. Rises/sinks with RIG_KEYS."""
    root = bpy.data.objects.new("rig", None); bpy.context.scene.collection.objects.link(root)
    root.location = (*T.RIG, 0)
    steel = flat("rig_steel", (150, 120, 60), 0.5, 0.4)
    grey = flat("rig_grey", (110, 112, 112), 0.6, 0.3)
    objs = [J.box("sub", (0, 0, 3.5), (12, 12, 7), grey)]
    H, b0, b1 = 34.0, 4.5, 1.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = Vector((sx * b0, sy * b0, 7)); c = Vector((sx * b1, sy * b1, 7 + H))
            o = J.cyl("leg", (a + c) / 2, 0.22, (c - a).length, steel, 8)
            o.rotation_euler = (c - a).to_track_quat("Z", "Y").to_euler(); objs.append(o)
    for k in range(1, 9):
        z = 7 + H * k / 9; s = b0 + (b1 - b0) * k / 9
        for (ax, ay, bx, by) in ((-s, -s, s, -s), (s, -s, s, s), (s, s, -s, s), (-s, s, -s, -s)):
            a = Vector((ax, ay, z)); c = Vector((bx, by, z))
            o = J.cyl("brace", (a + c) / 2, 0.1, (c - a).length, steel, 6)
            o.rotation_euler = (c - a).to_track_quat("Z", "Y").to_euler(); objs.append(o)
    objs.append(J.box("crown", (0, 0, 7 + H + 0.8), (2.6, 2.6, 1.6), grey))
    objs.append(J.box("dog", (10, -4, 2), (6, 3, 3), flat("rig_dog", (60, 90, 120), 0.6)))
    for k in range(3):
        objs.append(J.box("tank", (-12, -6 + k * 4.5, 1.6), (9, 3.2, 3.2), grey))
    objs.append(J.box("pad", (0, 0, 0.1), (40, 34, 0.2), flat("rig_pad", (122, 116, 104), 0.95)))
    for o in objs:
        _attach(o, root)
    to_col(objs + [root], col)
    key_series(root, "location", [(t, z) for t, z in T.RIG_KEYS], index=2)
    return root


def steam(col):
    """grey steam over the vent (volume), follows the mud height at the vent."""
    st = bpy.data.materials.new("steam"); st.use_nodes = True
    N, L = st.node_tree.nodes, st.node_tree.links
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED":
            N.remove(n)
    out = N["Material Output"]
    pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*lin((138, 138, 134)), 1)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Location"].default_value = (0, 0, 0)
    socket_keys(mp.inputs["Location"], [(0, (0, 0, 0)), (T.END, (0.6, 0.2, -T.END * 0.05))])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 5
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    # fade out with height and radius (object space -1..1)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = -1; hz.inputs["From Max"].default_value = 1
    hz.inputs["To Min"].default_value = 1; hz.inputs["To Max"].default_value = 0
    L.new(sep.outputs["Z"], hz.inputs["Value"])
    cx = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], cx.inputs["X"]); L.new(sep.outputs["Y"], cx.inputs["Y"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(cx.outputs[0], ln.inputs[0])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 1.0; rr.inputs["From Max"].default_value = 0.2
    L.new(ln.outputs["Value"], rr.inputs["Value"])
    d1 = N.new("ShaderNodeMapRange"); d1.inputs["From Min"].default_value = 0.45; d1.inputs["From Max"].default_value = 0.75
    L.new(nz.outputs["Fac"], d1.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(d1.outputs["Result"], m1.inputs[0]); L.new(hz.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L.new(m1.outputs[0], m2.inputs[0]); L.new(rr.outputs["Result"], m2.inputs[1])
    m3 = N.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = 0.075; L.new(m2.outputs[0], m3.inputs[0])
    L.new(m3.outputs[0], pv.inputs["Density"])
    L.new(pv.outputs[0], out.inputs["Volume"])
    o = J.cyl("steam", (0, 0, 0), 1.0, 2.0, st, 24)
    o.scale = (70, 70, 45)
    zs = []
    for t, s in T.MUD_KEYS:
        zs.append((t, T.MUD[s][0] + 44))
    key_series(o, "location", zs, index=2)
    to_col([o], col)
    return o


def surge(col):
    """boiling mud dome at the vent centre: pulses."""
    m = mud_mat("surge_mud", masked=False)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    me = bpy.data.meshes.new("surge"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("surge", me); o.data.materials.append(m); bpy.context.scene.collection.objects.link(o)
    for p in o.data.polygons:
        p.use_smooth = True
    zs = [(t, T.MUD[s][0] - 0.5) for t, s in T.MUD_KEYS]
    key_series(o, "location", zs, index=2)
    rnd = random.Random(5)
    t = 0.0
    while t < T.END:
        o.scale = (9, 9, rnd.uniform(1.5, 3.0)); o.keyframe_insert("scale", frame=fr(t))
        t += rnd.uniform(1.2, 2.2)
        o.scale = (11, 11, rnd.uniform(3.5, 5.5)); o.keyframe_insert("scale", frame=fr(t))
        t += rnd.uniform(0.8, 1.4)
    vis_keys(o, [(0, T.T_SLICE_DOWN[0]), (T.T_SLICE_UP[1], T.END + 1)])
    to_col([o], col)
    return o


def slice_parts(col):
    """the removable east slice: a mud top (S4 shape) that sinks to the trench floor, trench walls + floor shown only while away."""
    x0, x1, y0, y1 = T.SLICE
    root = bpy.data.objects.new("slice", None); bpy.context.scene.collection.objects.link(root)
    top = grid("slice_top", x0, x1, y0, y1, 10.0, lambda x, y: mud_z("S4", math.hypot(x, y)) + 2.2 * _edge_noise(x, y) + 0.02, mud_mat("slice_mud", masked=False))
    _attach(top, root)
    drop = mud_z("S4", 0) - T.TRENCH_Z
    key_series(root, "location", [(0, 0.0), (T.T_SLICE_DOWN[0], 0.0), (T.T_SLICE_DOWN[1], -drop), (T.T_SLICE_UP[0], -drop), (T.T_SLICE_UP[1], 0.0)],
               index=2)
    vis_keys(top, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
    gm = geology_mat()
    walls = []
    zb = T.TRENCH_Z - 30

    def wall(name, pts):
        # pts: list of (x, y) along the wall; top follows the S4 mud surface, bottom at zb
        verts, faces = [], []
        for i, (x, y) in enumerate(pts):
            zt = max(mud_z("S4", math.hypot(x, y)) + 2.2 * _edge_noise(x, y), 0.0)
            for k in range(13):
                verts.append((x, y, zb + (zt - zb) * k / 12))
        for i in range(len(pts) - 1):
            for k in range(12):
                a = i * 13 + k
                faces.append((a, a + 13, a + 14, a + 1))
        o = J.mesh_obj(name, verts, faces, gm)
        vis_keys(o, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
        walls.append(o)
    n = 80
    wall("wall_W", [(x0, y0 + (y1 - y0) * i / n) for i in range(n + 1)][::-1])
    wall("wall_N", [(x0 + (x1 - x0) * i / n, y1) for i in range(n + 1)][::-1])
    wall("wall_E", [(x1, y0 + (y1 - y0) * i / n) for i in range(n + 1)])
    wall("wall_S", [(x0 + (x1 - x0) * i / n, y0) for i in range(n + 1)])
    floor = J.box("trench_floor", ((x0 + x1) / 2, (y0 + y1) / 2, zb + 5), (x1 - x0, y1 - y0, 1), gm)
    vis_keys(floor, [(T.T_SLICE_DOWN[0], T.T_SLICE_UP[1])])
    to_col([root, top, floor] + walls, col)
    return root
