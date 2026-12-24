"""#17 James Webb: space around the observatory.
World (stars for the camera, a soft gradient for reflections), lights (the Sun under the sunshield + a soft fill),
galaxies (procedural numpy textures on emissive planes on a far shell), the Earth (emission, 1:100, moves),
the light ribbon (galaxy -> mirror), Hubble, the fairing hoop, the Ariane 5 fairing + upper stage."""
import math, os
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import jkt_lib as J
import tl17 as T
from util17 import NB, new_mat, lin, rgba, to_col, key_series, vis_keys, socket_keys, fr

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "..", "tex")


def V(t):
    return Vector(t)


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    return e


def only_camera(o):
    for a in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(o, a, False)


# ------------------------------------------------------------------ world
def world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    for n in list(N):
        if n.type != "OUTPUT_WORLD":
            N.remove(n)
    out = [n for n in N if n.type == "OUTPUT_WORLD"][0]

    def node(t, **kw):
        n = N.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(a, b):
        L.new(a, b)

    def val(sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            L.new(v, sock)
        else:
            sock.default_value = v

    def math_(op, a, b=None):
        n = node("ShaderNodeMath", operation=op); val(n.inputs[0], a)
        if b is not None:
            val(n.inputs[1], b)
        return n.outputs[0]

    def mr(v, a, b, c, d, interp="LINEAR"):
        n = node("ShaderNodeMapRange", clamp=True, interpolation_type=interp); val(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
        return n.outputs["Result"]

    tc = node("ShaderNodeTexCoord")
    D = tc.outputs["Generated"]                     # world: the view direction
    # star size (keyed from the camera lens so stars stay pinpoints in the telephoto zoom)
    ssz = node("ShaderNodeValue", name="starsz"); ssz.outputs[0].default_value = 0.16

    def stars(scale, density, bright, seed):
        vo = node("ShaderNodeTexVoronoi", feature="F1"); vo.inputs["Scale"].default_value = scale
        vo.inputs["Randomness"].default_value = 1.0
        link(D, vo.inputs["Vector"])
        mp = node("ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed * 1.7, seed * 3.1, seed * 0.7)
        link(D, mp.inputs["Vector"]); link(mp.outputs[0], vo.inputs["Vector"])
        sep = node("ShaderNodeSeparateColor"); link(vo.outputs["Color"], sep.inputs[0])
        keep = mr(sep.outputs[0], 1.0 - density, 1.0 - density + 0.0001, 0.0, 1.0)
        mag = math_("POWER", mr(sep.outputs[1], 0.0, 1.0, 0.0, 1.0), 6.0)          # most stars faint
        core = mr(math_("DIVIDE", vo.outputs["Distance"], ssz.outputs[0]), 0.0, 1.0, 1.0, 0.0, "SMOOTHSTEP")
        a = math_("MULTIPLY", math_("MULTIPLY", keep, core), math_("ADD", math_("MULTIPLY", mag, bright), bright * 0.06))
        tint = node("ShaderNodeMix", data_type="RGBA"); link(sep.outputs[2], tint.inputs["Factor"])
        tint.inputs[6].default_value = (1.0, 0.80, 0.62, 1); tint.inputs[7].default_value = (0.70, 0.80, 1.0, 1)
        m = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); m.inputs["Factor"].default_value = 1.0
        link(tint.outputs[2], m.inputs[6]); cm = node("ShaderNodeCombineColor")
        link(a, cm.inputs[0]); link(a, cm.inputs[1]); link(a, cm.inputs[2]); link(cm.outputs[0], m.inputs[7])
        return m.outputs[2]

    s1 = stars(420.0, 0.05, 0.55, 0.0)
    s2 = stars(1300.0, 0.05, 0.20, 2.0)
    # faint milky band (dust lanes from noise), almost black background
    band_n = Vector((0.55, -0.25, 0.80)).normalized()
    dp = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); link(D, dp.inputs[0]); dp.inputs[1].default_value = band_n
    band = math_("EXPONENT", math_("MULTIPLY", math_("MULTIPLY", dp.outputs["Value"], dp.outputs["Value"]), -28.0))
    nz = node("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.62; link(D, nz.inputs["Vector"])
    bandv = math_("MULTIPLY", band, mr(nz.outputs["Fac"], 0.42, 0.72, 0.0, 1.0))
    bc = node("ShaderNodeMix", data_type="RGBA"); link(bandv, bc.inputs["Factor"])
    bc.inputs[6].default_value = (*lin((4, 5, 9)), 1); bc.inputs[7].default_value = (*lin((18, 17, 22)), 1)
    add1 = node("ShaderNodeMix", data_type="RGBA", blend_type="ADD"); add1.inputs["Factor"].default_value = 1.0
    link(bc.outputs[2], add1.inputs[6]); link(s1, add1.inputs[7])
    add2 = node("ShaderNodeMix", data_type="RGBA", blend_type="ADD"); add2.inputs["Factor"].default_value = 1.0
    link(add1.outputs[2], add2.inputs[6]); link(s2, add2.inputs[7])
    bg_cam = node("ShaderNodeBackground"); link(add2.outputs[2], bg_cam.inputs["Color"])
    # reflections: a soft studio-like gradient so the gold reads gold (space itself would mirror black)
    dg = node("ShaderNodeVectorMath", operation="DOT_PRODUCT"); link(D, dg.inputs[0])
    dg.inputs[1].default_value = Vector((0.15, 0.85, -0.25)).normalized()
    g = mr(dg.outputs["Value"], -0.1, 0.95, 0.0, 1.0, "SMOOTHSTEP")
    gr = node("ShaderNodeMix", data_type="RGBA"); link(g, gr.inputs["Factor"])
    gr.inputs[6].default_value = (*lin((10, 11, 15)), 1); gr.inputs[7].default_value = (*lin((150, 148, 150)), 1)
    bg_gl = node("ShaderNodeBackground"); link(gr.outputs[2], bg_gl.inputs["Color"]); bg_gl.inputs["Strength"].default_value = 1.4
    bg_dif = node("ShaderNodeBackground"); bg_dif.inputs["Color"].default_value = (*lin((40, 42, 50)), 1)
    bg_dif.inputs["Strength"].default_value = 0.05
    lp = node("ShaderNodeLightPath")
    m1 = node("ShaderNodeMixShader"); link(lp.outputs["Is Glossy Ray"], m1.inputs["Fac"])
    link(bg_dif.outputs[0], m1.inputs[1]); link(bg_gl.outputs[0], m1.inputs[2])
    m2 = node("ShaderNodeMixShader"); link(lp.outputs["Is Camera Ray"], m2.inputs["Fac"])
    link(m1.outputs[0], m2.inputs[1]); link(bg_cam.outputs[0], m2.inputs[2])
    link(m2.outputs[0], out.inputs["Surface"])
    return ssz


def lights():
    sc = bpy.context.scene

    def sun(name, d, energy, col, angle=0.5):
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        o.data.energy = energy; o.data.color = col; o.data.angle = math.radians(angle)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (-V(d)).to_track_quat("-Z", "Y")
        sc.collection.objects.link(o)
        return o
    s = sun("Sun", T.D_SUN, 3.2, (1.0, 0.95, 0.88))
    f = sun("Fill", (0.45, 0.62, 0.65), 1.5, (0.86, 0.90, 1.0), 3.0)
    return [s, f]


# ------------------------------------------------------------------ galaxies (numpy textures)
def _img(name, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(arr[::-1].astype(np.float32)).ravel())
    im.pack()
    return im


def _blur(a, sigma):
    """gaussian blur via FFT (Blender's Python has numpy but no scipy)"""
    n0, n1 = a.shape
    fy = np.fft.fftfreq(n0)[:, None]; fx = np.fft.fftfreq(n1)[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


def _grid(n):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def tex_spiral(n, rng, arms=2, pitch=14.0, bulge=0.10, blue=1.0):
    x, y, r, th = _grid(n)
    k = 1.0 / math.tan(math.radians(pitch))
    ph = arms * (th - k * np.log(np.maximum(r, 1e-3)))
    arm = (0.5 + 0.5 * np.cos(ph)) ** 3
    disk = np.exp(-r / 0.22)
    noise = rng.random((n // 8 + 1, n // 8 + 1))
    noise = np.kron(noise, np.ones((8, 8)))[:n, :n]
    noise = _blur(noise, n / 60.0)
    noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6)
    knots = np.zeros((n, n))
    for _ in range(int(n * 0.35)):
        rr = rng.uniform(0.08, 0.8); a = rng.uniform(0, 2 * math.pi)
        # put knots on the arms
        a = (a // (2 * math.pi / arms)) * (2 * math.pi / arms) + k * math.log(rr) + rng.normal(0, 0.15)
        i, j = int((rr * math.sin(a) + 1) / 2 * (n - 1)), int((rr * math.cos(a) + 1) / 2 * (n - 1))
        if 0 <= i < n and 0 <= j < n:
            knots[i, j] += rng.uniform(0.5, 1.5)
    knots = _blur(knots, n / 300.0) * (n / 60.0) ** 2 * 0.25
    armlum = disk * (0.25 + 1.6 * arm * (0.5 + noise)) + knots * disk ** 0.3
    dust = 1.0 - 0.55 * ((0.5 + 0.5 * np.cos(ph + 0.6)) ** 6) * np.clip(r / 0.12, 0, 1) * (r < 0.85)
    bul = np.exp(-(r / bulge) ** 0.8) * 1.4
    lum = armlum * dust + bul
    lum *= np.clip((1.0 - r) / 0.25, 0, 1)
    c_arm = np.array([0.62, 0.72, 1.0]) * blue + np.array([1.0, 0.88, 0.75]) * (1 - blue)
    c_bul = np.array([1.0, 0.80, 0.55])
    wb = np.clip(bul / (bul + armlum * dust + 1e-6), 0, 1)[..., None]
    col = (c_arm * (1 - wb) + c_bul * wb) * lum[..., None]
    a = np.clip(lum * 2.2, 0, 1)
    rgb = np.clip(col / np.maximum(a[..., None], 1e-4), 0, 1)
    return np.dstack([rgb * 0.85, a])


def tex_elliptical(n, rng, col=(1.0, 0.78, 0.55), re=0.22):
    x, y, r, th = _grid(n)
    q = rng.uniform(0.6, 1.0)
    rr = np.hypot(x, y / q)
    lum = np.exp(-7.67 * ((np.maximum(rr, 1e-4) / re) ** 0.25 - 1)) / 900.0
    lum *= np.clip((1.0 - rr) / 0.3, 0, 1)
    a = np.clip(lum * 3.0, 0, 1)
    rgb = np.ones((n, n, 3)) * np.array(col)
    return np.dstack([rgb * 0.85, a])


def tex_blob(n, rng, col=(1.0, 0.30, 0.18), clumps=5):
    """high-redshift smudge: a few red clumps"""
    x, y, r, th = _grid(n)
    lum = np.exp(-(r / 0.32) ** 2) * 0.6
    for _ in range(clumps):
        cx, cy = rng.normal(0, 0.2, 2)
        s = rng.uniform(0.07, 0.16)
        lum += np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s)) * rng.uniform(0.5, 1.0)
    lum = _blur(lum, n / 64.0)
    lum *= np.clip((1.0 - r) / 0.3, 0, 1)
    a = np.clip(lum * 1.6, 0, 1)
    rgb = np.ones((n, n, 3)) * np.array(col)
    return np.dstack([rgb, a])


def gal_mat(name, im, strength):
    m, nb = new_mat(name)
    N, L = nb.N, nb.L
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    t = N.new("ShaderNodeTexImage"); t.image = im; t.extension = "CLIP"
    e = N.new("ShaderNodeEmission"); L.new(t.outputs["Color"], e.inputs["Color"]); e.inputs["Strength"].default_value = strength
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); L.new(t.outputs["Alpha"], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], nb.out().inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def _plane(name, d, ang_deg, mat, roll, incl, R=T.R_GAL):
    """plane on the far shell in direction d, angular size ang_deg, facing the origin"""
    size = 2 * R * math.tan(math.radians(ang_deg) / 2)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    d = V(d).normalized()
    q = (-d).to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), roll)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
    o.location = d * R
    o.scale = (size, size * incl, 1)
    only_camera(o)
    return o


def galaxies(seed=17):
    rng = np.random.default_rng(seed)
    objs = []
    mats = []
    for i in range(10):
        mats.append(gal_mat(f"gs{i}", _img(f"gs{i}", tex_spiral(192, rng, arms=int(rng.integers(2, 4)),
                                                                  pitch=rng.uniform(10, 22), bulge=rng.uniform(0.06, 0.16),
                                                                  blue=rng.uniform(0.3, 1.0))), 1.0))
    for i in range(6):
        c = [(1.0, 0.80, 0.58), (1.0, 0.72, 0.50), (1.0, 0.86, 0.70)][i % 3]
        mats.append(gal_mat(f"ge{i}", _img(f"ge{i}", tex_elliptical(128, rng, c, rng.uniform(0.15, 0.3))), 1.0))
    reds = [gal_mat(f"gr{i}", _img(f"gr{i}", tex_blob(96, rng, (1.0, rng.uniform(0.25, 0.45), rng.uniform(0.12, 0.25)),
                                                       int(rng.integers(2, 6)))), 0.9) for i in range(4)]
    # sky-wide field: ~420 galaxies, sizes power-law 0.03 .. 0.5 deg
    for i in range(420):
        v = rng.normal(0, 1, 3); v /= np.linalg.norm(v)
        a = 0.03 * (1 - rng.random()) ** -0.9
        a = min(a, 0.5)
        objs.append(_plane(f"gal{i:03d}", v, a, mats[int(rng.integers(0, len(mats)))], rng.uniform(0, 6.28), rng.uniform(0.3, 1.0)))
    # deep field around MoM-z14
    z = V(T.D_Z14).normalized()
    t1 = z.orthogonal().normalized(); t2 = z.cross(t1)
    for i in range(70):
        r = math.radians(abs(rng.normal(0, 0.9)) + 0.05); a = rng.uniform(0, 6.28)
        d = (z + t1 * math.tan(r) * math.cos(a) + t2 * math.tan(r) * math.sin(a)).normalized()
        sz = rng.uniform(0.012, 0.09)
        m = reds[int(rng.integers(0, 4))] if rng.random() < 0.25 else mats[int(rng.integers(0, len(mats)))]
        objs.append(_plane(f"dfield{i:02d}", d, sz, m, rng.uniform(0, 6.28), rng.uniform(0.35, 1.0)))
    # MoM-z14 itself
    zm = gal_mat("z14", _img("z14", tex_blob(128, np.random.default_rng(14), (1.0, 0.26, 0.14), 4)), 1.1)
    objs.append(_plane("z14", z, 0.17, zm, 0.4, 0.8))
    # hero galaxy (the light source of the ribbon)
    hm = gal_mat("hero", _img("hero", tex_spiral(768, np.random.default_rng(5), arms=2, pitch=13.0, bulge=0.09, blue=0.85)), 1.0)
    objs.append(_plane("hero", T.D_GAL, 6.0, hm, 0.6, 0.78))
    return objs


# ------------------------------------------------------------------ Earth
def earth():
    R = T.R_EARTH
    nu, nv = 256, 128
    vs, uvs, fs = [], [], []
    for j in range(nv + 1):
        lat = -90 + 180 * j / nv
        for i in range(nu + 1):
            lon = -180 + 360 * i / nu
            la, lo = math.radians(lat), math.radians(lon)
            vs.append((R * math.cos(la) * math.cos(lo), R * math.cos(la) * math.sin(lo), R * math.sin(la)))
            uvs.append((i / nu, j / nv))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            fs.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    me = bpy.data.meshes.new("earth"); me.from_pydata(vs, [], fs)
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            uv.data[li].uv = uvs[me.loops[li].vertex_index]
    o = bpy.data.objects.new("earth", me); bpy.context.scene.collection.objects.link(o)
    # orientation: Indonesia (lon 118 E, lat -2) faces Webb; north roughly up
    m, nb = new_mat("earth")
    N, L = nb.N, nb.L
    for n in list(N):
        if n.type != "OUTPUT_MATERIAL":
            N.remove(n)
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, "earth_day.jpg"), check_existing=True)
    tc = N.new("ShaderNodeTexCoord")
    L.new(tc.outputs["UV"], t.inputs["Vector"])
    # day/night: light direction in object space (sun from the upper right of the disc as seen from Webb)
    ldir = N.new("ShaderNodeVectorMath"); ldir.operation = "DOT_PRODUCT"
    L.new(tc.outputs["Normal"], ldir.inputs[0])
    ldir.inputs[1].default_value = (0, 0, 0)
    ldir.name = "ldot"
    day = N.new("ShaderNodeMapRange"); day.inputs["From Min"].default_value = -0.08; day.inputs["From Max"].default_value = 0.35
    L.new(ldir.outputs["Value"], day.inputs["Value"])
    # clouds (procedural, kept grey so they never clip to white)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 12.0
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value = 5.0 / R
    cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.52; cl.inputs["From Max"].default_value = 0.70
    L.new(nz.outputs["Fac"], cl.inputs["Value"])
    mixc = N.new("ShaderNodeMix"); mixc.data_type = "RGBA"
    L.new(cl.outputs["Result"], mixc.inputs["Factor"]); L.new(t.outputs["Color"], mixc.inputs[6])
    mixc.inputs[7].default_value = (*lin((188, 190, 194)), 1)
    shade = N.new("ShaderNodeMix"); shade.data_type = "RGBA"; shade.blend_type = "MULTIPLY"
    shade.inputs["Factor"].default_value = 1.0
    L.new(mixc.outputs[2], shade.inputs[6])
    cd = N.new("ShaderNodeCombineColor"); L.new(day.outputs[0], cd.inputs[0]); L.new(day.outputs[0], cd.inputs[1]); L.new(day.outputs[0], cd.inputs[2])
    L.new(cd.outputs[0], shade.inputs[7])
    e = N.new("ShaderNodeEmission"); L.new(shade.outputs[2], e.inputs["Color"]); e.inputs["Strength"].default_value = 0.85
    L.new(e.outputs[0], nb.out().inputs["Surface"])
    o.data.materials.append(m)
    only_camera(o)
    # atmosphere rim
    at = bpy.data.objects.new("atmo", me.copy()); bpy.context.scene.collection.objects.link(at)
    at.scale = (1.018, 1.018, 1.018); at.parent = o
    ma, nb2 = new_mat("atmo")
    N2, L2 = nb2.N, nb2.L
    for n in list(N2):
        if n.type != "OUTPUT_MATERIAL":
            N2.remove(n)
    lw = N2.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = N2.new("ShaderNodeMath"); pw.operation = "POWER"; L2.new(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = 4.0
    tc2 = N2.new("ShaderNodeTexCoord")
    ld2 = N2.new("ShaderNodeVectorMath"); ld2.operation = "DOT_PRODUCT"; ld2.name = "ldot"
    L2.new(tc2.outputs["Normal"], ld2.inputs[0])
    dl = N2.new("ShaderNodeMapRange"); dl.inputs["From Min"].default_value = -0.2; dl.inputs["From Max"].default_value = 0.4
    L2.new(ld2.outputs["Value"], dl.inputs["Value"])
    f = N2.new("ShaderNodeMath"); f.operation = "MULTIPLY"; L2.new(pw.outputs[0], f.inputs[0]); L2.new(dl.outputs[0], f.inputs[1])
    e2 = N2.new("ShaderNodeEmission"); e2.inputs["Color"].default_value = (*lin((80, 140, 240)), 1); e2.inputs["Strength"].default_value = 1.4
    tr = N2.new("ShaderNodeBsdfTransparent")
    mx = N2.new("ShaderNodeMixShader"); L2.new(f.outputs[0], mx.inputs["Fac"]); L2.new(tr.outputs[0], mx.inputs[1]); L2.new(e2.outputs[0], mx.inputs[2])
    L2.new(mx.outputs[0], nb2.out().inputs["Surface"])
    at.data.materials.clear(); at.data.materials.append(ma)
    only_camera(at)
    # rotate: local direction of (lon 118, lat -2) -> towards Webb (-D_EARTH); local +z -> world up-ish
    la, lo = math.radians(-2), math.radians(118)
    loc_dir = V((math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)))
    tgt = -V(T.D_EARTH).normalized()
    q1 = loc_dir.rotation_difference(tgt)
    up = q1 @ V((0, 0, 1))
    want = (V((0, 0, 1)) - tgt * tgt.dot(V((0, 0, 1)))).normalized()
    upp = (up - tgt * tgt.dot(up)).normalized()
    ang = math.atan2(tgt.dot(upp.cross(want)), upp.dot(want))
    q = Quaternion(tgt, ang) @ q1
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
    # sunlight direction (object space): from the upper right of the disc, so a bright gibbous Earth
    side = tgt.cross(V((0, 0, 1))).normalized()
    lw_ = (tgt * 0.75 + side * -0.55 + V((0, 0, 0.35))).normalized()
    lo_ = q.inverted() @ lw_
    for mm in (m, ma):
        mm.node_tree.nodes["ldot"].inputs[1].default_value = lo_
    # distance keys: far (small) until the rewind, near at launch, recedes to "1,5 juta km"
    d = V(T.D_EARTH).normalized()
    ks = [(0.0, T.EARTH_FAR), (T.T_REWIND[0], T.EARTH_FAR), (T.T_REWIND[1], T.EARTH_NEAR),
          (T.T_EARTH_OUT[0], T.EARTH_NEAR)]
    # recede geometrically (constant apparent shrink)
    a, b = T.T_EARTH_OUT
    for i in range(1, 13):
        s = i / 12.0
        ss = s * s * (3 - 2 * s)
        ks.append((a + (b - a) * s, T.EARTH_NEAR * (T.EARTH_FAR / T.EARTH_NEAR) ** ss))
    # rewind: approach geometrically too
    a, b = T.T_REWIND
    ks2 = [(0.0, T.EARTH_FAR), (a, T.EARTH_FAR)]
    for i in range(1, 13):
        s = i / 12.0
        ss = s * s * (3 - 2 * s)
        ks2.append((a + (b - a) * s, T.EARTH_FAR * (T.EARTH_NEAR / T.EARTH_FAR) ** ss))
    ks = ks2 + ks[3:]
    for t, dist in ks:
        o.location = d * dist
        o.keyframe_insert("location", frame=fr(t))
    J.interp(o, "LINEAR")
    return o


# ------------------------------------------------------------------ light ribbon (galaxy -> mirror)
def ribbon(pm_world, sm_world=None):
    """wavy tube from the mirror out along D_GAL; attribute d = distance from the mirror (m)"""
    L_ = 4200.0
    dirv = V(T.D_GAL).normalized()
    p1 = dirv.cross(V((0, 0, 1))).normalized(); p2 = p1.cross(dirv)
    # centreline samples
    ds = [0.0]
    while ds[-1] < L_:
        d = ds[-1]
        lam = 8.0 / (1.0 + d / 80.0) + 1.5
        ds.append(d + lam / 14.0)
    ds = np.array(ds)
    lam = 8.0 / (1.0 + ds / 80.0) + 1.5
    ph = np.concatenate([[0], np.cumsum(np.diff(ds) * 2 * np.pi / lam[:-1])])
    amp = 0.18 + 0.55 / (1.0 + ds / 60.0)
    rad = 0.05 + ds * 0.0022
    start = V(pm_world) + dirv * 0.4
    C = np.array(start)[None, :] + ds[:, None] * np.array(dirv)[None, :] + (amp * np.sin(ph))[:, None] * np.array(p1)[None, :]
    nseg = 6
    vs, fs, dv = [], [], []
    for i, c in enumerate(C):
        for k in range(nseg):
            a = 2 * math.pi * k / nseg
            off = (np.array(p1) * math.cos(a) + np.array(p2) * math.sin(a)) * rad[i]
            vs.append(tuple(c + off)); dv.append(ds[i])
    n = len(C)
    for i in range(n - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            fs.append((i * nseg + k, i * nseg + k2, (i + 1) * nseg + k2, (i + 1) * nseg + k))
    me = bpy.data.meshes.new("ribbon"); me.from_pydata(vs, [], fs)
    at = me.attributes.new("d", "FLOAT", "POINT"); at.data.foreach_set("value", np.array(dv, np.float32))
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("ribbon", me); bpy.context.scene.collection.objects.link(o)
    m, nb = new_mat("ribbon")
    N, Lk = nb.N, nb.L
    for x in list(N):
        if x.type != "OUTPUT_MATERIAL":
            N.remove(x)
    atn = N.new("ShaderNodeAttribute"); atn.attribute_name = "d"
    dd = atn.outputs["Fac"]
    a, b = T.T_RIBBON
    hk = [(0.0, L_), (a, L_)] + [(a + (b - a) * i / 16.0, L_ * (3.0 / L_) ** (i / 16.0)) for i in range(1, 17)] + [(b + 0.3, -5.0)]
    head = nb.value("head", hk, "LINEAR")
    # head travels at constant apparent speed: drive it in log space
    vis = nb.value("vis", [(0.0, 0.0), (T.T_RIB_VIS[0], 0.0), (T.T_RIB_VIS[0] + 0.6, 1.0),
                           (T.T_RIB_VIS[1] - 0.8, 1.0), (T.T_RIB_VIS[1], 0.0)], "LINEAR")
    shift = nb.value("shift", [(0.0, 0.0), (30.6, 0.0), (32.6, 1.0)], "LINEAR")
    alive = nb.mr(nb.math("SUBTRACT", dd, head), -1.5, 0.5, 0.0, 1.0)
    near = nb.mr(dd, 2.0, 14.0, 0.0, 1.0)
    far = nb.mr(dd, L_ - 1500.0, L_, 1.0, 0.0)
    fac = nb.math("MULTIPLY", nb.math("MULTIPLY", alive, near), nb.math("MULTIPLY", far, vis))
    # colour: before the stretch the whole ray is blue-white; then near = red (infrared), far = blue
    grad = nb.mr(nb.math("LOGARITHM", nb.math("ADD", dd, 1.0), 10.0), 1.0, 3.2, 0.0, 1.0)
    red = N.new("ShaderNodeValToRGB")
    cr = red.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = rgba((255, 64, 36))
    cr.elements[1].position = 1.0; cr.elements[1].color = rgba((96, 150, 255))
    e1 = cr.elements.new(0.45); e1.color = rgba((255, 150, 60))
    Lk.new(grad, red.inputs["Fac"])
    col = nb.mix(shift, rgba((120, 170, 255)), red.outputs["Color"])
    em = N.new("ShaderNodeEmission"); nb.set(em.inputs["Color"], col); em.inputs["Strength"].default_value = 3.0
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); nb.set(mx.inputs["Fac"], fac)
    Lk.new(tr.outputs[0], mx.inputs[1]); Lk.new(em.outputs[0], mx.inputs[2])
    Lk.new(mx.outputs[0], nb.out().inputs["Surface"])
    o.data.materials.append(m)
    only_camera(o)
    vis_keys(o, [(T.T_RIB_VIS[0] - 0.1, T.T_RIB_VIS[1] + 0.1)])
    return o


# ------------------------------------------------------------------ Hubble
def hubble():
    root = empty("hubble")
    foil = new_mat("hub_foil")[0]
    b = foil.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba((168, 168, 166)); b.inputs["Metallic"].default_value = 0.9
    b.inputs["Roughness"].default_value = 0.34
    dark = J.flat("hub_dark", (30, 30, 34), 0.5)
    pan = new_mat("hub_panel")[0]
    pb = pan.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = rgba((40, 46, 86)); pb.inputs["Metallic"].default_value = 0.4
    pb.inputs["Roughness"].default_value = 0.25
    # tube along +y, aperture at +y. Length 13.2 m, diameter 4.2 m
    for nm, c, r, h in (("hub_tube", (0, 1.6, 0), 1.5, 6.6), ("hub_aft", (0, -3.4, 0), 2.1, 4.2), ("hub_eq", (0, -0.25, 0), 2.1, 1.1),
                        ("hub_light", (0, 5.6, 0), 1.5, 1.6)):
        o = J.cyl(nm, c, r, h, foil, 40, (math.radians(-90), 0, 0)); o.parent = root
    J.cyl("hub_tube_out", (0, 2.6, 0), 1.55, 4.6, foil, 40, (math.radians(-90), 0, 0)).parent = root
    J.cyl("hub_ap", (0, 6.42, 0), 1.2, 0.02, dark, 40, (math.radians(-90), 0, 0)).parent = root
    door = J.box("hub_door", (0, 0, 0), (3.0, 0.08, 3.0), foil); door.parent = root
    door.location = (0, 5.3, 2.0); door.rotation_euler = (math.radians(-70), 0, 0)
    for side in (-1, 1):
        mast = J.cyl(f"hub_mast{side}", (side * 3.0, -0.25, 0), 0.06, 2.0, dark, 8, (0, math.radians(90), 0)); mast.parent = root
        p = J.box(f"hub_sa{side}", (side * 4.3, -0.25, 0), (2.5, 0.04, 7.4), pan); p.parent = root
        p.rotation_euler = (0, 0, 0)
    root.rotation_mode = "XYZ"
    root.rotation_euler = (math.radians(T.PM_TILT), 0, 0)
    a, b_ = T.T_HUBBLE_IN, T.T_HUBBLE_OUT
    pin, pout = V((-5.1, -5.6, 44.0)), V((-5.1, -5.6, 44.0))
    pk = V((-5.1, -5.6, 10.8))
    ks = [(0.0, pin), (a[0], pin), (a[1], pk), (b_[0], pk), (b_[1], pout)]
    for t, p in ks:
        root.location = p; root.keyframe_insert("location", frame=fr(t))
    for o in [root] + list(root.children):
        pass
    kids = [o for o in bpy.data.objects if o.parent == root]
    for o in [root] + kids:
        vis_keys(o, [(a[0] - 0.1, b_[1] + 0.1)])
    return root


# ------------------------------------------------------------------ fairing hoop (usable fairing diameter)
def hoop():
    R = 2.285
    bpy_m = bpy.data.meshes.new("hoop")
    import bmesh
    bm = bmesh.new()
    seg, sides, r = 128, 10, 0.045
    rings = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c = V((R * math.cos(a), R * math.sin(a), 0)); n = V((math.cos(a), math.sin(a), 0))
        ring = []
        for k in range(sides):
            b = 2 * math.pi * k / sides
            ring.append(bm.verts.new(c + (n * math.cos(b) + V((0, 0, 1)) * math.sin(b)) * r))
        rings.append(ring)
    for i in range(seg):
        r0, r1 = rings[i], rings[(i + 1) % seg]
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    bm.to_mesh(bpy_m); bm.free()
    o = bpy.data.objects.new("hoop", bpy_m); bpy.context.scene.collection.objects.link(o)
    m = J.flat("hoop", (255, 120, 40), 0.5, 0.0, (255, 110, 36), 2.2)
    o.data.materials.append(m)
    o.location = (0, -1.6, T.PM_C[2])
    for p in o.data.polygons:
        p.use_smooth = True
    o.visible_shadow = False
    a, b = T.T_RING_IN, T.T_RING_OUT
    # grows in from a larger radius (drops down from above), then leaves upwards
    ks = [(0.0, 16.0), (a[0], 16.0), (a[1], T.PM_C[2]), (b[0], T.PM_C[2]), (b[1], 16.0)]
    for t, z in ks:
        o.location.z = z; o.keyframe_insert("location", index=2, frame=fr(t))
    vis_keys(o, [(a[0], b[1])])
    return o


# ------------------------------------------------------------------ Ariane 5 fairing + upper stage
def _lathe(name, prof, mat, seg=96, a0=0.0, a1=2 * math.pi, closed=False):
    """surface of revolution about z; prof = [(r, z)]"""
    n = seg + (0 if closed else 1)
    vs, fs = [], []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        for r, z in prof:
            vs.append((r * math.cos(a), r * math.sin(a), z))
    m = len(prof)
    for i in range(seg):
        i2 = (i + 1) % n if closed else i + 1
        for j in range(m - 1):
            fs.append((i * m + j, i2 * m + j, i2 * m + j + 1, i * m + j + 1))
    o = J.mesh_obj(name, vs, fs, mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def rocket():
    white = new_mat("fairing")[0]
    b = white.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba((176, 176, 172)); b.inputs["Roughness"].default_value = 0.5
    dark = J.flat("rk_dark", (34, 34, 36), 0.5)
    # ogive profile: radius 2.7 m cylinder from z -3.2 to 8.5, ogive to the tip at 14.5
    prof = [(2.7, -3.2), (2.7, 8.5)]
    for i in range(1, 13):
        s = i / 12.0
        prof.append((2.7 * math.sqrt(max(0.0, 1 - s ** 1.6)) if i < 12 else 0.02, 8.5 + 6.0 * s))
    halves = []
    for side, (a0, a1) in ((1, (0.0, math.pi)), (-1, (math.pi, 2 * math.pi))):
        h = _lathe(f"fair{side}", prof, white, 48, a0, a1)
        # inner surface (dark) so the open halves are not see-through shells
        inner = _lathe(f"fairin{side}", [(r - 0.04, z) for r, z in prof], dark, 48, a0, a1)
        for p in inner.data.polygons:
            p.flip()
        piv = empty(f"fair_piv{side}", (0, -1.6, -3.2))
        for o in (h, inner):
            o.parent = piv
        halves.append((side, piv, h, inner))
    R0, R1 = T.T_REWIND
    for side, piv, h, inner in halves:
        # closing during the rewind (halves come in from the sides), opening and drifting away at T_FAIRING
        ks = [(0.0, 9.0), (R0 + 0.6, 9.0), (R1 - 0.6, 0.0), (T.T_FAIRING[0], 0.0), (T.T_FAIRING[1], 12.0)]
        key_series(piv, "location", [(t, -1.6 + side * x) for t, x in ks], index=1, interp="BEZIER")
        rk = [(0.0, 0.0), (T.T_FAIRING[0], 0.0), (T.T_FAIRING[1], side * math.radians(-28))]
        key_series(piv, "rotation_euler", rk, index=0, interp="BEZIER")
        for o in (piv, h, inner):
            vis_keys(o, [(R0 + 0.8, T.T_FAIRING[1] + 0.5)])
    # upper stage + adapter cone + nozzle
    st = empty("stage", (0, -1.6, 0))
    us = _lathe("stage_body", [(0.0, -3.25), (2.7, -3.25), (2.7, -9.0), (2.4, -9.6), (0.0, -9.6)], white, 64, closed=True)
    us.parent = st
    ring = _lathe("stage_ring", [(2.72, -3.3), (2.72, -3.6)], dark, 64, closed=True); ring.parent = st
    noz = _lathe("stage_noz", [(0.35, -9.6), (0.6, -10.4), (1.0, -11.6)], dark, 32, closed=True); noz.parent = st
    for o in (us, ring, noz):
        o.location = (0, 0, 0)
    sep = [(0.0, 0.0), (T.T_SEP[0], 0.0), (T.T_SEP[1], -26.0)]
    key_series(st, "location", sep, index=2, interp="BEZIER")
    for o in (st, us, ring, noz):
        vis_keys(o, [(R1 - 0.6, T.T_SEP[1] + 0.3)])
    # the stage rises into place at the end of the rewind
    key_series(st, "location", [(R1 - 0.6, -8.0), (R1, 0.0)], index=2, interp="BEZIER")
    return st


def build(col, pm_world):
    ssz = world()
    objs = lights()
    gal = galaxies()
    e = earth()
    rb = ribbon(pm_world)
    hb = hubble()
    hp = hoop()
    st = rocket()
    to_col([o for o in bpy.context.scene.collection.objects], col)
    return {"starsz": ssz, "earth": e, "ribbon": rb, "hubble": hb, "hoop": hp, "stage": st}
