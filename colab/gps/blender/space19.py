"""#19 GPS: the space stage (km units, S1 at the origin, Earth centre at geo19.C).
Earth (photo texture, brightened), thin blue limb, lit navy sky (rule 49: not pitch black), 31 GPS satellites
(x2000 illustration scale) on 6 orbit rings, KAL 007 routes, signal pulse S1 -> Jakarta, range circles, pin,
ground-station uplink."""
import math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix
import geo19 as G
import tl19 as T

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "tex")
fr = T.fr
SUN = np.array([0.18, -0.30, 1.0]); SUN /= np.linalg.norm(SUN)     # direction TO the sun (world)
SUN = (SUN + 0.9 * G.DJ); SUN /= np.linalg.norm(SUN)


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def link(o, col=None):
    (col or bpy.context.scene.collection).objects.link(o)
    return o


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def fcurves(action):
    try:
        return list(action.fcurves)
    except AttributeError:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out


def set_interp(idb, kind="LINEAR", path=None):
    ad = idb.animation_data
    if ad and ad.action:
        for fc in fcurves(ad.action):
            if path is None or fc.data_path == path:
                for k in fc.keyframe_points:
                    k.interpolation = kind


def vis(o, ranges):
    o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
    for a, b in ranges:
        o.hide_render = False; o.keyframe_insert("hide_render", frame=max(0, fr(a)))
        o.hide_render = True; o.keyframe_insert("hide_render", frame=fr(b))
    set_interp(o, "CONSTANT", "hide_render")


def only_camera(o):
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        try:
            setattr(o, a, False)
        except Exception:
            pass


# ------------------------------------------------------------------ materials
_M = {}


def emit(name, rgb, strength=1.0):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*lin(rgb), 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    _M[name] = m
    return m


def pbr(name, rgb, rough=0.5, metal=0.0, bump=0.0, bscale=40.0):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = 0.3
    except Exception:
        pass
    if bump > 0:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bscale; nz.inputs["Detail"].default_value = 6
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _M[name] = m
    return m


def solar_mat():
    if "solar" in _M:
        return _M["solar"]
    m = bpy.data.materials.new("solar"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Color1"].default_value = (*lin((30, 46, 96)), 1)
    br.inputs["Color2"].default_value = (*lin((24, 38, 84)), 1)
    br.inputs["Mortar"].default_value = (*lin((120, 124, 132)), 1)
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 0.18; br.inputs["Row Height"].default_value = 0.18
    br.offset = 0.0
    L.new(tc.outputs["Object"], br.inputs["Vector"])
    L.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.32; b.inputs["Metallic"].default_value = 0.2
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except Exception:
        pass
    _M["solar"] = m
    return m


# ------------------------------------------------------------------ mesh helpers
def box(name, c, s, mat, col=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0] + c[0], v.co.y * s[1] + c[1], v.co.z * s[2] + c[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), col)


def cyl(name, c, r, h, mat, n=16, col=None, axis="Z"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=h)
    for v in bm.verts:
        x, y, z = v.co
        if axis == "X":
            x, y, z = z, y, -x
        elif axis == "Y":
            x, y, z = x, z, -y
        v.co = Vector((x + c[0], y + c[1], z + c[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), col)


def sphere(name, c, r, mat, seg=24, col=None):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me), col); o.location = c
    return o


def poly_curve(name, pts, radius, mat, cyclic=False, col=None, res=2):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (float(q[0]), float(q[1]), float(q[2]), 1.0)
    sp.use_cyclic_u = cyclic
    cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), col)


def draw_on(o, t0, t1, start=0.0):
    cu = o.data
    cu.bevel_factor_mapping_end = "SPLINE"
    cu.bevel_factor_end = start; cu.keyframe_insert("bevel_factor_end", frame=fr(t0))
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=fr(t1))
    ad = cu.animation_data
    for fc in fcurves(ad.action):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"; k.easing = "AUTO"


def slerp_path(a, b, n, lift=15.0):
    a = (a - G.C) / np.linalg.norm(a - G.C); b = (b - G.C) / np.linalg.norm(b - G.C)
    w = math.acos(max(-1, min(1, a @ b)))
    out = []
    for s in np.linspace(0, 1, n):
        v = (math.sin((1 - s) * w) * a + math.sin(s * w) * b) / math.sin(w) if w > 1e-6 else a
        out.append(G.C + v * (G.RE + lift))
    return out


def route(waypts, lift=15.0, step_km=60.0):
    pts = []
    for (la1, lo1), (la2, lo2) in zip(waypts, waypts[1:]):
        a, b = G.world(la1, lo1), G.world(la2, lo2)
        ang = math.acos(max(-1, min(1, ((a - G.C) @ (b - G.C)) / G.RE ** 2)))
        n = max(4, int(ang * G.RE / step_km))
        seg = slerp_path(a, b, n, lift)
        pts += seg if not pts else seg[1:]
    return np.array(pts)


def quat_np(M):
    w, x, y, z = G.mat_to_quat(M)
    return Quaternion((w, x, y, z))


# ------------------------------------------------------------------ sky + sun
def world_sky():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    # lit navy (rule 49) + faint stars (tiny, never white)
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 260.0
    L.new(tc.outputs["Generated"], vor.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.045; mr.inputs["From Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], mr.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90.0
    L.new(tc.outputs["Generated"], nz.inputs["Vector"])
    gate = N.new("ShaderNodeMapRange"); gate.inputs["From Min"].default_value = 0.62; gate.inputs["From Max"].default_value = 0.70
    L.new(nz.outputs["Fac"], gate.inputs["Value"])
    st = N.new("ShaderNodeMath"); st.operation = "MULTIPLY"; L.new(mr.outputs[0], st.inputs[0]); L.new(gate.outputs[0], st.inputs[1])
    # soft vertical gradient: a little lighter towards screen bottom/Earth (world -Z)
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    gz = N.new("ShaderNodeMapRange"); gz.inputs["From Min"].default_value = -1.0; gz.inputs["From Max"].default_value = 1.0
    L.new(sep.outputs["Z"], gz.inputs["Value"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(gz.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value = (*lin((60, 86, 132)), 1)
    mix.inputs[7].default_value = (*lin((48, 70, 112)), 1)
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"
    L.new(st.outputs[0], mix2.inputs["Factor"]); L.new(mix.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = (*lin((170, 178, 196)), 1)
    lp = N.new("ShaderNodeLightPath")
    cam = N.new("ShaderNodeBackground"); L.new(mix2.outputs[2], cam.inputs["Color"]); cam.inputs["Strength"].default_value = 1.0
    bg.inputs["Color"].default_value = (*lin((52, 62, 84)), 1); bg.inputs["Strength"].default_value = 0.35
    mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(cam.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["World Output"].inputs["Surface"])
    lamp = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    lamp.data.energy = 4.2; lamp.data.angle = math.radians(0.6); lamp.data.color = (1.0, 0.97, 0.92)
    lamp.rotation_mode = "QUATERNION"; lamp.rotation_quaternion = Vector(-SUN).to_track_quat("-Z", "Y")
    link(lamp)
    return lamp


# ------------------------------------------------------------------ Earth
def earth(col):
    nu, nv = 512, 256
    lat = np.linspace(-90, 90, nv + 1); lon = np.linspace(-180, 180, nu + 1)
    LA, LO = np.meshgrid(np.radians(lat), np.radians(lon), indexing="ij")
    V = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1).reshape(-1, 3) * G.RE
    UV = np.stack(np.meshgrid(np.linspace(0, 1, nv + 1), np.linspace(0, 1, nu + 1), indexing="ij")[::-1], -1).reshape(-1, 2)
    W = nu + 1
    j, i = np.meshgrid(np.arange(nv), np.arange(nu), indexing="ij")
    a = (j * W + i).ravel()
    F = np.stack([a, a + 1, a + W + 1, a + W], 1)
    me = bpy.data.meshes.new("earth")
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32))
    me.update(); me.validate()
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", UV[F.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    o = link(bpy.data.objects.new("earth", me), col)
    o.location = G.C; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = quat_np(G.R0)
    m = bpy.data.materials.new("earth"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    tc = N.new("ShaderNodeTexCoord")
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "earth_day.jpg"), check_existing=True)
    t.interpolation = "Cubic"
    L.new(tc.outputs["UV"], t.inputs["Vector"])
    # brighten (the source is a dark navy ocean): gamma + gain, ocean lifted to a clear sea blue
    gm = N.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = 0.66; L.new(t.outputs["Color"], gm.inputs["Color"])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.08; hs.inputs["Value"].default_value = 1.36
    L.new(gm.outputs[0], hs.inputs["Color"])
    # sparse grey clouds (never white)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0 / G.RE; nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.5
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.60; cl.inputs["From Max"].default_value = 0.76
    cl.inputs["To Max"].default_value = 0.55
    L.new(nz.outputs["Fac"], cl.inputs["Value"])
    mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"; L.new(cl.outputs[0], mc.inputs["Factor"]); L.new(hs.outputs[0], mc.inputs[6])
    mc.inputs[7].default_value = (*lin((176, 182, 190)), 1)
    # day factor from the sun (world normal . sun)
    gn = N.new("ShaderNodeNewGeometry")
    dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(gn.outputs["Normal"], dt.inputs[0])
    dt.inputs[1].default_value = tuple(float(x) for x in SUN)
    day = N.new("ShaderNodeMapRange"); day.inputs["From Min"].default_value = -0.15; day.inputs["From Max"].default_value = 0.55
    day.inputs["To Min"].default_value = 0.16; day.inputs["To Max"].default_value = 1.0
    L.new(dt.outputs["Value"], day.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    L.new(mc.outputs[2], mul.inputs[6])
    cc = N.new("ShaderNodeCombineColor")
    for k in range(3):
        L.new(day.outputs[0], cc.inputs[k])
    L.new(cc.outputs[0], mul.inputs[7])
    e = N.new("ShaderNodeEmission"); L.new(mul.outputs[2], e.inputs["Color"]); e.inputs["Strength"].default_value = 1.0
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    me.materials.append(m)
    only_camera(o)
    # thin blue limb
    at = link(bpy.data.objects.new("atmo", me.copy()), col)
    at.location = G.C; at.rotation_mode = "QUATERNION"; at.rotation_quaternion = o.rotation_quaternion
    at.scale = (1.012, 1.012, 1.012)
    ma = bpy.data.materials.new("atmo"); ma.use_nodes = True
    N2, L2 = ma.node_tree.nodes, ma.node_tree.links
    for n in list(N2):
        if n.type != "OUTPUT_MATERIAL":
            N2.remove(n)
    lw = N2.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = N2.new("ShaderNodeMath"); pw.operation = "POWER"; L2.new(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = 5.0
    f = N2.new("ShaderNodeMath"); f.operation = "MULTIPLY"; L2.new(pw.outputs[0], f.inputs[0]); f.inputs[1].default_value = 0.85
    e2 = N2.new("ShaderNodeEmission"); e2.inputs["Color"].default_value = (*lin((96, 150, 226)), 1); e2.inputs["Strength"].default_value = 1.0
    tr = N2.new("ShaderNodeBsdfTransparent")
    mx = N2.new("ShaderNodeMixShader"); L2.new(f.outputs[0], mx.inputs["Fac"]); L2.new(tr.outputs[0], mx.inputs[1]); L2.new(e2.outputs[0], mx.inputs[2])
    L2.new(mx.outputs[0], N2["Material Output"].inputs["Surface"])
    at.data.materials.clear(); at.data.materials.append(ma)
    only_camera(at)
    return o


# ------------------------------------------------------------------ GPS satellite (model in metres; nadir = -Z)
WING_X0, PANEL = 2.0, (2.3, 1.9)
HB = 1.5        # half bus height


def sat_parts(prefix, col, cut=False):
    gold = pbr("mli_gold", (204, 156, 70), rough=0.42, metal=0.55, bump=0.25, bscale=9.0)
    grey = pbr("sat_grey", (160, 162, 166), rough=0.5, metal=0.3)
    dark = pbr("sat_dark", (40, 42, 46), rough=0.6)
    plate = pbr("ant_plate", (150, 150, 146), rough=0.5)
    helix = pbr("ant_helix", (168, 166, 158), rough=0.4, metal=0.3)
    parts = []
    W, D, H = 2.4, 2.0, 3.0
    if cut:
        # five walls, the -Y wall is a separate door that slides away
        t = 0.06
        parts += [box(prefix + "wx0", (-W / 2 + t / 2, 0, 0), (t, D, H), gold, col),
                  box(prefix + "wx1", (W / 2 - t / 2, 0, 0), (t, D, H), gold, col),
                  box(prefix + "wy1", (0, D / 2 - t / 2, 0), (W, t, H), gold, col),
                  box(prefix + "wz0", (0, 0, -H / 2 + t / 2), (W, D, t), gold, col),
                  box(prefix + "wz1", (0, 0, H / 2 - t / 2), (W, D, t), grey, col)]
        inner = pbr("sat_inner", (92, 96, 104), rough=0.7)
        parts.append(box(prefix + "back", (0, D / 2 - 0.1, 0), (W - 0.14, 0.04, H - 0.14), inner, col))
        parts.append(box(prefix + "shelf", (0, 0.1, -0.62), (W - 0.14, D - 0.3, 0.05), inner, col))
        # three atomic clocks with green displays, cables to a rack
        clk = pbr("clock_case", (168, 170, 174), rough=0.35, metal=0.7)
        disp = emit("clock_disp", (70, 226, 150), 2.2)
        for k, x in enumerate((-0.74, 0.0, 0.74)):
            parts.append(box(prefix + f"clk{k}", (x, 0.15, -0.14), (0.66, 0.9, 0.92), clk, col))
            parts.append(box(prefix + f"dsp{k}", (x, -0.31, -0.06), (0.50, 0.012, 0.22), disp, col))
            parts.append(box(prefix + f"led{k}", (x - 0.18, -0.31, -0.40), (0.08, 0.012, 0.08), emit("led", (240, 180, 60), 2.0), col))
            parts.append(cyl(prefix + f"cab{k}", (x, 0.45, 0.6), 0.04, 0.5, dark, 8, col))
        parts.append(box(prefix + "rack", (0, 0.2, 0.98), (W - 0.2, 0.7, 0.5), pbr("rack", (110, 114, 122), 0.6, 0.3), col))
        panel = box(prefix + "door", (0, 0.03, H / 2), (W, 0.06, H), gold, col)   # pivot = bottom edge
        panel.location = (0, -D / 2, -H / 2)
    else:
        parts.append(box(prefix + "bus", (0, 0, 0), (W, D, H), gold, col))
        parts.append(box(prefix + "top", (0, 0, H / 2 + 0.02), (W * 0.96, D * 0.96, 0.04), grey, col))
        panel = None
    # nadir antenna panel + 12 helices
    parts.append(box(prefix + "aplate", (0, 0, -H / 2 - 0.05), (2.1, 1.8, 0.1), plate, col))
    for k in range(12):
        a = 2 * math.pi * k / 12
        r = 0.62 if k % 2 == 0 else 0.42
        parts.append(cyl(prefix + f"hx{k}", (r * math.cos(a), r * math.sin(a), -H / 2 - 0.35), 0.075, 0.5, helix, 10, col))
    parts.append(cyl(prefix + "hxc", (0, 0, -H / 2 - 0.35), 0.075, 0.5, helix, 10, col))
    # solar wings on +-X, facing the sun-ish (+Z)
    for sgn in (-1, 1):
        parts.append(cyl(prefix + f"yoke{sgn}", (sgn * (W / 2 + 0.4), 0, 0.2), 0.05, 0.8, grey, 8, col, axis="X"))
        for k in range(2):
            cx = sgn * (W / 2 + 0.8 + PANEL[0] / 2 + k * (PANEL[0] + 0.08))
            parts.append(box(prefix + f"pn{sgn}{k}", (cx, 0, 0.2), (PANEL[0], PANEL[1], 0.04), solar_mat(), col))
            parts.append(box(prefix + f"pf{sgn}{k}", (cx, 0, 0.17), (PANEL[0] + 0.04, PANEL[1] + 0.04, 0.02), grey, col))
    return parts, panel


def join(objs, name):
    ctx = bpy.context
    for o in ctx.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = ctx.view_layer.objects.active; o.name = name
    return o


def sat_orient(p):
    nadir = (G.C - p); nadir /= np.linalg.norm(nadir)
    x = np.cross(nadir, G.AXIS); x /= np.linalg.norm(x)
    z = -nadir; y = np.cross(z, x)
    return Matrix(((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2])))


BEACON = (255, 204, 80)
CIRC_COL = [(244, 200, 60), (70, 200, 236), (244, 128, 60), (112, 222, 112)]


F_HERO = 5400.0 * 24.0 / 2500.0     # frame height of the hero close-up (cam19.HERO)


def boost(t, cam_fn):
    """(scale factor, ramp) for S1 during the dives: on screen it grows ~12x over the dive instead of
    ~1200x, so it is never just a dot. ramp 0 -> 1 over 1.5 s from the wide end (true size there)."""
    for t0, t1, wide in T.BOOST:
        if t0 <= t <= t1:
            p, g, l = cam_fn(t)
            F = float(np.linalg.norm(np.asarray(g) - np.asarray(p))) * 24.0 / l
            ramp = min(max(((t - t0) if wide == 0 else (t1 - t)) / 1.5, 0.0), 1.0)
            ramp = ramp * ramp * (3 - 2 * ramp)
            return max(1.0, F / F_HERO) ** (0.65 * ramp), ramp
    return 1.0, 0.0


def satellites(col, cam_fn=None):
    k = G.SAT_SCALE / 1000.0
    # hero S1 (cutaway) at the origin, identity orientation (nadir = -Z, wings along X)
    parts, door = sat_parts("s1_", col, cut=True)
    hero = bpy.data.objects.new("S1", None); link(hero, col)
    for o in parts + [door]:
        o.parent = hero
    hero.scale = (k, k, k)
    # door: slides out (-Y) and down, then away, then comes back for the end
    a, b = T.T_CUT
    c, d = T.T_CUT_CLOSE
    door.rotation_mode = "XYZ"
    for t, ang in ((0, 0), (a, 0), (b, 105), (c, 105), (d, 0)):
        door.rotation_euler = (math.radians(ang), 0, 0); door.keyframe_insert("rotation_euler", frame=fr(t))
    set_interp(door, "BEZIER")
    # dives: draw S1 bigger than true scale so it stays a satellite on the way in/out (tl19.BOOST)
    if cam_fn is not None:
        for t0, t1, wide in T.BOOST:
            hero.scale = (k, k, k)
            for f in (fr(t0) - 1, fr(t1) + 1):
                hero.keyframe_insert("scale", frame=f)
            for f in range(fr(t0), fr(t1) + 1):
                b_, _ = boost(f / T.FPS, cam_fn)
                hero.scale = (k * b_,) * 3; hero.keyframe_insert("scale", frame=f)
        set_interp(hero, "LINEAR")
    # the other 30: one shared mesh
    base_parts, _ = sat_parts("sb_", col, cut=False)
    base = join(base_parts, "sat_base")
    base.hide_render = True; base.hide_viewport = True
    sats = [hero]
    for i, p in enumerate(G.SAT_POS):
        if i == 0:
            continue
        o = bpy.data.objects.new(f"sat{i:02d}", base.data); link(o, col)
        o.matrix_world = Matrix.Translation(Vector(p)) @ sat_orient(p).to_4x4() @ Matrix.Scale(k, 4)
        sats.append(o)
    # beacons (wide shots only); pop in staggered with the orbit rings
    bm = emit("beacon", BEACON, 1.3)
    order = np.argsort([np.linalg.norm(p - G.SAT_POS[0]) for p in G.SAT_POS])
    a, b = T.T_SATS
    beacons = []
    for rank, i in enumerate(order):
        cm = bm
        if i in G.FIX:
            cm = emit(f"beacon{G.FIX.index(i)}", CIRC_COL[G.FIX.index(i)], 1.3)
        o = sphere(f"bc{i:02d}", G.SAT_POS[i], 210.0, cm, 16, col)
        t_in = a + (b - a) * rank / len(order)
        rngs = [(t_in, 35.0), (47.5, 88.0), (110.0, T.SPACE[1] + 1)]
        if i == 0:
            rngs = [(t_in, 33.5), (49.0, 85.0), (112.5, 121.0)]
        vis(o, rngs)
        o.scale = (0.01, 0.01, 0.01); o.keyframe_insert("scale", frame=fr(t_in))
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=fr(t_in + 0.5))
        if i == 0 and cam_fn is not None:
            o.animation_data_clear()
            vis(o, [(t_in, T.SPACE[1] + 1)])
            for f in range(fr(t_in), fr(T.SPACE[1]) + 2, 2):
                tt = f / T.FPS
                p, g, l = cam_fn(tt)
                FH = np.linalg.norm(np.asarray(g) - p) * 24.0 / l
                k_ = min(max((FH - 900.0) / 1600.0, 0.0), 1.0) if tt > t_in + 0.5 else min((tt - t_in) / 0.5, 1.0)
                r = 0.0055 * FH * k_ * (1.0 - boost(tt, cam_fn)[1]) / 210.0
                o.scale = (max(r, 1e-4),) * 3; o.keyframe_insert("scale", frame=f)
        beacons.append(o)
    # wide-shot sats are tiny: hide the instanced models when the camera is far (beacons do the work)
    return hero, sats, beacons


def orbit_rings(col):
    m = emit("orbit", (128, 170, 226), 0.9)
    out = []
    a, b = T.T_ORBITS
    for k, raan in enumerate(G.PLANES):
        p, q = G.plane_basis(raan)
        ph = np.linspace(0, 2 * math.pi, 361)
        pts = G.C[None, :] + G.RS * (np.cos(ph)[:, None] * p + np.sin(ph)[:, None] * q)
        o = poly_curve(f"orbit{k}", pts, 55.0, m, col=col)
        t0 = a + (b - a) * k / 8
        draw_on(o, t0, t0 + 2.2)
        vis(o, [(t0, 31.2), (57.5, 85.0), (113.6, T.SPACE[1] + 1)])
        out.append(o)
    return out


# ------------------------------------------------------------------ KAL 007
PLAN = [G.KAL["anc"], G.KAL["bethel"], (57.5, 172.0), (51.0, 162.0), (45.0, 152.5), (41.0, 142.5), G.KAL["sel"]]
ACT = [G.KAL["anc"], G.KAL["bethel"], (58.4, 168.0), (55.5, 162.5), G.KAL["kamch"], (51.0, 152.0), (48.6, 146.0),
       G.KAL["sakh"]]


def plane_icon(name, mat, col, L=320.0):
    s = L
    v = [(0.5, 0, 0), (-0.5, 0.06, 0), (-0.5, -0.06, 0), (0.05, 0.42, 0), (0.05, -0.42, 0), (-0.1, 0.0, 0),
         (-0.48, 0.17, 0), (-0.48, -0.17, 0), (-0.38, 0, 0)]
    v = [(x * s, y * s, z + 10) for x, y, z in v]
    f = [(0, 1, 2), (0, 3, 5), (0, 5, 4), (8, 6, 1), (8, 2, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me), col)


def kal(col):
    plan = route(PLAN, 18.0)
    act = route(ACT, 22.0)
    pl = poly_curve("kal_plan", plan, 14.0, emit("kal_plan", (196, 200, 210), 0.9), col=col)
    draw_on(pl, *T.T_KAL_PLAN)
    ac = poly_curve("kal_act", act, 18.0, emit("kal_act", (236, 62, 52), 1.2), col=col)
    draw_on(ac, *T.T_KAL_ACT)
    for o in (pl, ac):
        vis(o, [(T.T_KAL_PLAN[0] - 0.2, T.T_KAL_OFF)])
    # plane icon flies along the actual track (keys every 3 frames; arc-length parametrised)
    ic = plane_icon("kal_icon", emit("kal_icon", (214, 214, 206), 1.0), col)
    seg = np.linalg.norm(np.diff(act, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)]); cum /= cum[-1]
    a, b = T.T_KAL_ACT
    ic.rotation_mode = "QUATERNION"
    for f in range(fr(a), fr(b) + 1, 3):
        u = (f / T.FPS - a) / (b - a); u = u * u * (3 - 2 * u)
        i = min(np.searchsorted(cum, u), len(act) - 1); i = max(i, 1)
        w = (u - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-9)
        p = act[i - 1] + (act[i] - act[i - 1]) * w
        fwd = act[i] - act[i - 1]; fwd /= np.linalg.norm(fwd)
        up = (p - G.C) / np.linalg.norm(p - G.C)
        y = np.cross(up, fwd); x = np.cross(y, up)
        M = Matrix(((x[0], y[0], up[0]), (x[1], y[1], up[1]), (x[2], y[2], up[2])))
        ic.location = Vector(p); ic.rotation_quaternion = M.to_quaternion()
        ic.keyframe_insert("location", frame=f); ic.keyframe_insert("rotation_quaternion", frame=f)
    vis(ic, [(a, T.T_KAL_DOWN)])
    # red cross where it was shot down
    end = act[-1]; up = (end - G.C) / np.linalg.norm(end - G.C)
    e1 = np.cross(up, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1)
    xm = emit("kal_x", (236, 50, 44), 1.3)
    xs = []
    for d in (e1 + e2, e1 - e2):
        d = d / np.linalg.norm(d)
        xs.append(poly_curve("kal_x", [end - d * 150 + up * 25, end + d * 150 + up * 25], 26.0, xm, col=col))
    for o in xs:
        vis(o, [(T.T_KAL_DOWN, T.T_KAL_OFF)])
    return {"plan": pl, "act": ac, "icon": ic}


# ------------------------------------------------------------------ signal: pulses from S1, travel to Jakarta
def billboard_ring(name, mat, radius_keys, center, cam_fn, col, tube=14.0, t_range=None, step=2):
    """unit circle curve (r=1) scaled per frame, facing the camera."""
    ph = np.linspace(0, 2 * math.pi, 97)
    pts = np.stack([np.cos(ph), np.sin(ph), np.zeros_like(ph)], 1)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 1.0; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1.0)
    sp.use_cyclic_u = True
    cu.materials.append(mat)
    o = link(bpy.data.objects.new(name, cu), col)
    o.rotation_mode = "QUATERNION"
    a, b = t_range
    for f in range(fr(a), fr(b) + 1, step):
        t = f / T.FPS
        r = max(radius_keys(t), 1e-3)
        c = np.asarray(center(t) if callable(center) else center, float)
        cp = np.asarray(cam_fn(t)[0], float)
        n = cp - c; n /= np.linalg.norm(n)
        o.location = Vector(c); o.rotation_quaternion = Vector(n).to_track_quat("Z", "Y")
        # bevel scales with the object: keep the tube width constant
        tw = tube if tube > 0 else 0.0042 * np.linalg.norm(cp - c) * 26.0 / cam_fn(t)[2]
        cu.bevel_depth = tw / r
        o.scale = (r, r, r)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f)
        o.keyframe_insert("scale", frame=f); cu.keyframe_insert("bevel_depth", frame=f)
    vis(o, [t_range])
    return o


def signal(col, cam_fn):
    J = G.world(*G.JKT)
    m = emit("sig", (110, 186, 255), 1.4)
    # pings at the antenna during the close-up (3 rings, sawtooth radius)
    ant = np.array([0, 0, -2.0 * G.SAT_SCALE / 1000.0])
    a, b = T.T_PING
    for k in range(3):
        per = 1.2

        def rk(t, k=k):
            u = ((t - a) / per + k / 3.0) % 1.0
            return 3.0 + 27.0 * u
        billboard_ring(f"ping{k}", m, rk, ant, cam_fn, col, tube=0.55, t_range=(a, b))
    # travel: dot + 3 wave rings centred on S1, radius = distance travelled (slow motion)
    a, b = T.T_TRAVEL
    dist = np.linalg.norm(J)
    R0_ = 12.0

    def rad(t, lag=0.0):
        # exponential growth matches the camera pull-back; Remotion's timer shows radius / c
        u = min(max((t - a) / (b - a) - lag, 0.0), 1.0)
        return R0_ * (dist / R0_) ** u if u > 0 else 0.0

    for k, lag in enumerate((0.0, 0.05, 0.10)):
        billboard_ring(f"wave{k}", m, lambda t, lag=lag: rad(t, lag), np.zeros(3), cam_fn, col,
                       tube=0.0, t_range=(a + lag * (b - a) + 0.05, b + 0.4), step=2)
    dot = sphere("sig_dot", (0, 0, 0), 1.0, emit("sig_dot", (255, 214, 92), 1.5), 20, col)
    for f in range(fr(a), fr(b) + 1, 2):
        t = f / T.FPS
        r = rad(t)
        dot.location = Vector(J * (r / dist))
        cp_, _, l_ = cam_fn(t)
        sz = 0.0075 * np.linalg.norm(np.asarray(cp_) - J * (r / dist)) * 24.0 / l_
        dot.scale = (sz, sz, sz)
        dot.keyframe_insert("location", frame=f); dot.keyframe_insert("scale", frame=f)
    set_interp(dot, "LINEAR")
    vis(dot, [(a, b + 0.5)])
    # dashed path S1 -> Jakarta
    dm = emit("sig_path", (150, 200, 250), 0.9)
    n = 36
    for k in range(n):
        if k % 2:
            continue
        p0, p1 = J * (k / n), J * ((k + 1) / n)
        o = poly_curve(f"dash{k}", [p0, p1], 30.0, dm, col=col)
        vis(o, [(48.6, 56.6)])
    # Jakarta receive: pulse rings on the ground
    up = (J - G.C) / G.RE
    rx = emit("rx", (90, 180, 255), 1.6)
    for k in range(2):
        def rr(t, k=k):
            u = ((t - T.T_RX) / 1.4 + k * 0.5) % 1.0
            return 40 + 420 * u
        o = billboard_ring(f"rx{k}", rx, rr, J + up * 12, lambda t: (J + up * 50000, 0, 0), col, tube=18.0,
                           t_range=(T.T_RX, 57.0))
    return dot


# ------------------------------------------------------------------ range circles, points, pin
DR_ERR = 420.0          # receiver clock error drawn as +420 km on every range (~1.4 ms), fixed by the 4th satellite


def circle_obj(name, n, th0, mat, col, lift=14.0, tube=24.0):
    """circle on the sphere: local frame z = n; scaled/moved to change its angular radius."""
    ph = np.linspace(0, 2 * math.pi, 241)
    rr = G.RE + lift
    pts = np.stack([rr * math.sin(th0) * np.cos(ph), rr * math.sin(th0) * np.sin(ph), np.full_like(ph, rr * math.cos(th0))], 1)
    o = poly_curve(name, pts, tube, mat, col=col)
    o.data.splines[0].use_cyclic_u = False
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, a); u /= np.linalg.norm(u); v = np.cross(n, u)
    M = Matrix(((u[0], v[0], n[0]), (u[1], v[1], n[1]), (u[2], v[2], n[2])))
    o.location = Vector(G.C); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = M.to_quaternion()
    return o


def circles(col):
    J = G.world(*G.JKT)
    objs = []
    for k, si in enumerate(G.FIX):
        s = G.SAT_POS[si]
        n, th_t = G.range_circle(s)
        _, th_e = G.range_circle(s, DR_ERR)
        m = emit(f"circ{k}", CIRC_COL[k], 1.25)
        o = circle_obj(f"circ{k}", n, th_e, m, col)
        a, b = T.T_C[k]
        draw_on(o, a, b)
        # fix: shrink to the true radius (scale xy, slide along n)
        rr = G.RE + 14.0
        f0, f1 = T.T_FIX
        for t, th in ((f0, th_e), (f1, th_t)):
            kx = math.sin(th) / math.sin(th_e)
            o.scale = (kx, kx, 1.0)
            o.location = Vector(G.C + n * rr * (math.cos(th) - math.cos(th_e)))
            o.keyframe_insert("scale", frame=fr(t)); o.keyframe_insert("location", frame=fr(t))
        ad = o.animation_data
        for fc in fcurves(ad.action):
            if fc.data_path in ("scale", "location"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
        vis(o, [(a, T.T_CIRC_OFF)])
        # range line satellite -> you (the distance that circle stands for)
        ln = poly_curve(f"rline{k}", [s, J + (J - G.C) / G.RE * 20], 22.0, emit(f"rline{k}", CIRC_COL[k], 1.0), col=col)
        draw_on(ln, a - 0.4, a + 0.8)
        vis(ln, [(a - 0.4, T.T_CIRC_OFF)])
        objs.append(o)
    # C1 x C2 (with the clock error): two points
    c1 = G.range_circle(G.SAT_POS[G.FIX[0]], DR_ERR); c2 = G.range_circle(G.SAT_POS[G.FIX[1]], DR_ERR)
    pts = G.circle_intersections(c1, c2)
    pts.sort(key=lambda p: np.linalg.norm(p - J))
    pm = emit("pt", (238, 84, 66), 1.4)
    for k, p in enumerate(pts):
        up = (p - G.C) / G.RE
        o = sphere(f"pt{k}", p + up * 30, 95.0, pm, 20, col)
        vis(o, [(T.T_PTS, T.T_FIX[0] + 0.3 if k == 0 else T.T_PT_OFF)])
        o.scale = (0.01, 0.01, 0.01); o.keyframe_insert("scale", frame=fr(T.T_PTS))
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=fr(T.T_PTS + 0.4))
    # pin "kamu"
    up = (J - G.C) / G.RE
    pin = bpy.data.objects.new("pin", None); link(pin, col)
    blue = emit("pin", (46, 128, 246), 1.4)
    head = sphere("pin_head", (0, 0, 430), 150.0, blue, 24, col)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=4.0, radius2=95.0, depth=360)
    for v in bm.verts:
        v.co.z += 180 + 10
    me = bpy.data.meshes.new("pin_cone"); bm.to_mesh(me); bm.free(); me.materials.append(blue)
    cone = link(bpy.data.objects.new("pin_cone", me), col)
    ring = billboard_ring("pin_ring", emit("pin_ring", (46, 128, 246), 1.2), lambda t: 140.0, J + up * 14,
                          lambda t: (J + up * 50000, 0, 0), col, tube=22.0, t_range=(T.T_PIN, T.SPACE[1] + 1), step=24)
    for o in (head, cone):
        o.parent = pin
    pin.location = Vector(J); pin.rotation_mode = "QUATERNION"; pin.rotation_quaternion = Vector(up).to_track_quat("Z", "Y")
    pin.scale = (0.01, 0.01, 0.01); pin.keyframe_insert("scale", frame=fr(T.T_PIN))
    pin.scale = (1.15, 1.15, 1.15); pin.keyframe_insert("scale", frame=fr(T.T_PIN + 0.35))
    pin.scale = (1.0, 1.0, 1.0); pin.keyframe_insert("scale", frame=fr(T.T_PIN + 0.6))
    for o in (head, cone):
        vis(o, [(T.T_PIN, T.SPACE[1] + 1)])
    return objs, pin


# ------------------------------------------------------------------ ground station uplink
def uplink(col):
    g = G.world(*G.DIEGO); up = (g - G.C) / G.RE
    gm = emit("uplink", (110, 226, 124), 1.4)
    st = sphere("station", g + up * 20, 110.0, gm, 20, col)
    vis(st, [(T.T_UPLINK[0] - 0.8, T.SPACE[1] + 1)])
    a, b = T.T_UPLINK
    beam = poly_curve("uplink_beam", [g + up * 30, np.zeros(3) + (g - 0) * 0.0], 34.0, gm, col=col)
    draw_on(beam, a, a + 1.6)
    vis(beam, [(a, T.SPACE[1] + 1)])
    path = -g
    for k in range(6):
        d = sphere(f"up{k}", g, 150.0, emit("uplink_dot", (170, 250, 170), 1.5), 12, col)
        for t in np.linspace(a, b, 25):
            u = ((t - a - 0.25 * k) / 1.6) % 1.0 if t >= a + 0.25 * k else 0.0
            d.location = Vector(g + path * u); d.keyframe_insert("location", frame=fr(t))
        set_interp(d, "LINEAR")
        vis(d, [(a + 0.25 * k, b)])
    return st


def build(cam_fn):
    col = coll("space")
    world_sky()
    e = earth(col)
    hero, sats, beacons = satellites(coll("sats"), cam_fn)
    orbit_rings(coll("orbits"))
    kal(coll("kal"))
    signal(coll("signal"), cam_fn)
    circles(coll("circles"))
    uplink(coll("uplink"))
    return {"earth": e, "hero": hero, "sats": sats}


# Remotion label anchors (world points)
def proj_points():
    J = G.world(*G.JKT)
    up = (J - G.C) / G.RE
    k = G.SAT_SCALE / 1000.0
    pts = {
        "jkt": J + up * 20,
        "pin": J + up * 620,
        "s1": np.zeros(3),
        "clock": np.array([0.0, -0.31 * k, -0.06 * k]),
        "antenna": np.array([0.0, 0.0, -2.0 * k]),
        "kamch": G.world(*G.KAL["kamch"]),
        "sakh": G.world(*G.KAL["sakh"]),
        "anc": G.world(*G.KAL["anc"]),
        "sel": G.world(*G.KAL["sel"]),
        "diego": G.world(*G.DIEGO),
        "mid": J * 0.5,
    }
    for i, si in enumerate(G.FIX):
        pts[f"S{i + 1}"] = G.SAT_POS[si]
    return pts
