"""S8 (44.35-53.64 s): Anjer coast, morning 27 Aug 1883 under an ash-darkened sky. The sea draws back,
a dark wall of water appears on the horizon, then the bore floods the stilt-house village. Units: metres.
Water is a procedural height field updated every frame (frame_change handler)."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, lib, village
from scipy import ndimage

SHOT = "s08_tsunami"
F0, F1 = 1, 224
T0 = 44.35
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
sk = lib.sky(sc, elev=40, rot=60, strength=0.07, aerosol=6.0)
# ash-laden sky: darken towards the zenith (brown-grey overcast), keep the horizon lighter
wn, wl = sc.world.node_tree.nodes, sc.world.node_tree.links
wtc = wn.new("ShaderNodeTexCoord"); wsep = wn.new("ShaderNodeSeparateXYZ"); wl.new(wtc.outputs["Generated"], wsep.inputs[0])
wr = wn.new("ShaderNodeValToRGB")
wr.color_ramp.elements[0].position = 0.0; wr.color_ramp.elements[0].color = (0.58, 0.54, 0.49, 1)
wr.color_ramp.elements[1].position = 0.45; wr.color_ramp.elements[1].color = (0.22, 0.2, 0.18, 1)
wl.new(wsep.outputs[2], wr.inputs[0])
wmul = wn.new("ShaderNodeMix"); wmul.data_type = "RGBA"; wmul.blend_type = "MULTIPLY"; wmul.inputs[0].default_value = 1.0
wl.new(sk.outputs[0], wmul.inputs[6]); wl.new(wr.outputs[0], wmul.inputs[7])
wl.new(wmul.outputs[2], wn["Background"].inputs["Color"])
sun = lib.sun(elev=40, rot=60, energy=2.3, color=(1.0, 0.78, 0.55))
T_HIT = 50.0           # bore reaches the shoreline (y = 0)
t_of = lambda f: T0 + (f - 1) / 24.0


def front_y(t):
    if t < T_HIT:
        u = max(0.0, (T_HIT - t) / 3.6)
        return 3200.0 * u ** 1.6
    return -62.0 * (1 - math.exp(-(t - T_HIT) / 1.4))


# ---------------------------------------------------------------- ground
def ground(X, Y):
    rs = np.random.RandomState(1)
    g = np.where(Y > 0, -0.018 * Y - 0.002 * np.maximum(Y - 300, 0), 0.025 * (-Y) + 0.0009 * np.maximum(-Y - 60, 0) ** 2)
    g = np.maximum(g, -25)
    # headland with the lighthouse (rocky point to the right)
    hd = np.exp(-(((X - 150) / 45) ** 2 + ((Y - 10) / 30) ** 2)) * 7
    return g + hd


NXG, NYG = 360, 300
xs = np.linspace(-320, 320, NXG)
ys_land = -np.linspace(0, 200, 90)[::-1]
ys_sea = (np.linspace(0, 1, NYG - 90) ** 2.2) * 5200
ys = np.concatenate([ys_land, ys_sea[1:]])
NYG = len(ys)
X, Y = np.meshgrid(xs, ys)
G = ground(X, Y)
nz = ndimage.gaussian_filter(np.random.RandomState(3).randn(*G.shape), 2) * 0.25
G = G + nz * (Y < 30)
land_me_o, _ = lib.grid_mesh("Ground", G[::-1], 640, z_scale=1.0)
# grid_mesh lays rows north->south with uniform spacing; set real coordinates instead
co = np.stack([X[::-1], Y[::-1], G[::-1]], -1).reshape(-1, 3).astype(np.float32)
land_me_o.data.vertices.foreach_set("co", co.ravel()); land_me_o.data.update()
gm = lib.terrain_material("Shore", z_scale=1.0, veg=(0.022, 0.038, 0.014), sand=(0.2, 0.17, 0.12))
# wet dark sand / seabed below 0.3 m
n, l = gm.node_tree.nodes, gm.node_tree.links
# break up the flat beach: large grass/sand patches + fine grain variation
_b = n["Principled BSDF"]; _src = _b.inputs["Base Color"].links[0].from_socket
_g = n.new("ShaderNodeNewGeometry")
_n1 = n.new("ShaderNodeTexNoise"); _n1.inputs["Scale"].default_value = 0.035; _n1.inputs["Detail"].default_value = 6
_n2 = n.new("ShaderNodeTexNoise"); _n2.inputs["Scale"].default_value = 1.2; _n2.inputs["Detail"].default_value = 8
l.new(_g.outputs["Position"], _n1.inputs["Vector"]); l.new(_g.outputs["Position"], _n2.inputs["Vector"])
_r1 = n.new("ShaderNodeMapRange"); _r1.inputs[1].default_value = 0.48; _r1.inputs[2].default_value = 0.56
l.new(_n1.outputs["Fac"], _r1.inputs[0])
_mx = n.new("ShaderNodeMix"); _mx.data_type = "RGBA"; l.new(_r1.outputs[0], _mx.inputs[0])
l.new(_src, _mx.inputs[6]); _mx.inputs[7].default_value = (0.045, 0.06, 0.022, 1)   # scrubby grass
_mul = n.new("ShaderNodeMix"); _mul.data_type = "RGBA"; _mul.blend_type = "MULTIPLY"; _mul.inputs[0].default_value = 1.0
_r2 = n.new("ShaderNodeMapRange"); _r2.inputs[3].default_value = 0.7; _r2.inputs[4].default_value = 1.2
l.new(_n2.outputs["Fac"], _r2.inputs[0])
_cv = n.new("ShaderNodeCombineColor")
for _k in range(3):
    l.new(_r2.outputs[0], _cv.inputs[_k])
l.new(_mx.outputs[2], _mul.inputs[6]); l.new(_cv.outputs[0], _mul.inputs[7])
l.new(_mul.outputs[2], _b.inputs["Base Color"])
lib.link(land_me_o, gm)

# ---------------------------------------------------------------- water mesh
wx = np.linspace(-320, 320, 300)
wy = np.concatenate([-np.linspace(0, 200, 110)[::-1], (np.linspace(0, 1, 320) ** 2.0 * 5200)[1:]])
WX, WY = np.meshgrid(wx, wy)
WG = ground(WX, WY)
NW = WX.size
verts = np.stack([WX, WY, np.zeros_like(WX)], -1).reshape(-1, 3)
ny_, nx_ = WX.shape
idx = np.arange(NW).reshape(ny_, nx_)
faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], -1)
me = bpy.data.meshes.new("Water")
me.vertices.add(NW); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", (np.arange(len(faces)) * 4).astype(np.int32))
me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
me.update(calc_edges=True)
for p in me.polygons:
    p.use_smooth = True
foam_attr = me.attributes.new("foam", "FLOAT", "POINT")
mud_attr = me.attributes.new("mud", "FLOAT", "POINT")
water = bpy.data.objects.new("Water", me); sc.collection.objects.link(water)

wm, n, l = lib.mat("TsunamiWater")
b = n["Principled BSDF"]
b.inputs["Roughness"].default_value = 0.12
af = n.new("ShaderNodeAttribute"); af.attribute_name = "foam"
am = n.new("ShaderNodeAttribute"); am.attribute_name = "mud"
tc = n.new("ShaderNodeTexCoord")
fn_ = n.new("ShaderNodeTexNoise"); fn_.inputs["Scale"].default_value = 0.09; fn_.inputs["Detail"].default_value = 14; fn_.inputs["Roughness"].default_value = 0.72
fn_.noise_dimensions = "4D"
l.new(tc.outputs["Object"], fn_.inputs["Vector"])
lib.key_value(fn_.inputs["W"], [(F0, 0.0), (F1, 6.0)])
fm = n.new("ShaderNodeMath"); fm.operation = "MULTIPLY"; l.new(af.outputs["Fac"], fm.inputs[0]); l.new(fn_.outputs["Fac"], fm.inputs[1])
fr_ = n.new("ShaderNodeMapRange"); fr_.inputs[1].default_value = 0.45; fr_.inputs[2].default_value = 0.66
fr_.inputs[4].default_value = 0.8
l.new(fm.outputs[0], fr_.inputs[0])
watercol = n.new("ShaderNodeMix"); watercol.data_type = "RGBA"
watercol.inputs[6].default_value = (0.01, 0.028, 0.03, 1); watercol.inputs[7].default_value = (0.085, 0.068, 0.045, 1)
l.new(am.outputs["Fac"], watercol.inputs[0])
foamcol = n.new("ShaderNodeMix"); foamcol.data_type = "RGBA"
l.new(fr_.outputs[0], foamcol.inputs[0]); l.new(watercol.outputs[2], foamcol.inputs[6]); foamcol.inputs[7].default_value = (0.3, 0.28, 0.25, 1)
l.new(foamcol.outputs[2], b.inputs["Base Color"])
rr = n.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.22; rr.inputs[4].default_value = 0.8
mx_r = n.new("ShaderNodeMath"); mx_r.operation = "MAXIMUM"
mudr = n.new("ShaderNodeMath"); mudr.operation = "MULTIPLY"; mudr.inputs[1].default_value = 0.45
l.new(am.outputs["Fac"], mudr.inputs[0])
l.new(fr_.outputs[0], mx_r.inputs[0]); l.new(mudr.outputs[0], mx_r.inputs[1])
l.new(mx_r.outputs[0], rr.inputs[0]); l.new(rr.outputs[0], b.inputs["Roughness"])
# ripples
rn = n.new("ShaderNodeTexNoise"); rn.inputs["Scale"].default_value = 0.6; rn.inputs["Detail"].default_value = 10; rn.noise_dimensions = "4D"
l.new(tc.outputs["Object"], rn.inputs["Vector"]); lib.key_value(rn.inputs["W"], [(F0, 0.0), (F1, 4.0)])
bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.4
l.new(rn.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
for fc in lib.fcurves(wm.node_tree.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
lib.link(water, wm)

TURB = ndimage.gaussian_filter(np.random.RandomState(9).randn(*WX.shape), (2, 3))
TURB /= TURB.std()
TURB2 = ndimage.gaussian_filter(np.random.RandomState(10).randn(*WX.shape), (1, 1.5))
TURB2 /= TURB2.std()


WATER_CODE = r"""
import bpy, math, numpy as np
_D = np.load(bpy.path.abspath("//s08_water.npz")) if not globals().get("_WX_LOCAL") else None
if _D is not None:
    WX, WY, WG, TURB, TURB2 = _D["WX"], _D["WY"], _D["WG"], _D["TURB"], _D["TURB2"]
T0, T_HIT = 44.35, 50.0
t_of = lambda f: T0 + (f - 1) / 24.0


def front_y(t):
    if t < T_HIT:
        u = max(0.0, (T_HIT - t) / 3.6)
        return 3200.0 * u ** 1.6
    return -62.0 * (1 - math.exp(-(t - T_HIT) / 1.4))


""" + 'def water_state(t):\n    yf = front_y(t)\n    # pre-arrival: gentle swell + drawback near shore\n    dd = np.clip((t - T0) / 2.8, 0, 1)\n    draw = -4.0 * (dd * dd * (3 - 2 * dd)) * np.exp(-np.maximum(WY, 0) / 500.0)\n    swell = 0.18 * np.sin(WY / 9.0 - t * 1.7 + WX / 40.0) + 0.1 * np.sin(WY / 4.3 - t * 2.3 - WX / 23.0)\n    ahead = draw + swell\n    # bore behind the front\n    H = 11.0 * np.clip(1 - np.maximum(WY, 0) / 4200.0, 0.35, 1)\n    w = 3.0 + np.maximum(WY, 0) / 120.0\n    s = 1 / (1 + np.exp(-np.clip((WY - yf) / w, -60, 60)))   # 1 behind the front (seaward of it: y > yf)\n    hump = 3.5 * np.exp(-((WY - (yf + 2.5 * w)) / (3 * w)) ** 2)\n    turb = TURB * 0.9 + TURB2 * 0.45\n    behind = H + hump + turb * (0.4 + 0.6 * s)\n    # over land: flow depth decreasing inland\n    land = WY < 0\n    depth = np.clip(7.0 * (1 - (-WY) / 75.0), 0.3, None) * np.clip((WY - yf) / 25.0 + 0.3, 0.3, 1.0)\n    behind_land = WG + depth * (1 + 0.08 * turb)\n    behind = np.where(land, np.minimum(behind, behind_land + 0.0), behind)\n    ahead = np.where(land, WG - 1.5, np.maximum(ahead, WG - 3.0) if False else ahead)\n    z = ahead * (1 - s) + behind * s\n    # water must never be visible under the ground ahead of the front on land\n    z = np.where(land & (s < 0.5), np.minimum(z, WG - 0.3), z)\n    foam = np.clip(np.exp(-((WY - yf) / (2 * w)) ** 2) * 1.1 + s * 0.18 * (0.5 + 0.5 * np.tanh(1.5 * turb)), 0, 1)\n    mud = np.clip(s * 1.2 - 0.1 + 0.25 * (land), 0, 1)\n    return z, foam, mud\n\n\ndef update_water(scene, *a):\n    t = t_of(scene.frame_current)\n    z, foam, mud = water_state(t)\n    co = np.stack([WX, WY, z], -1).reshape(-1).astype(np.float32)\n    me.vertices.foreach_set("co", co)\n    me.attributes["foam"].data.foreach_set("value", foam.reshape(-1).astype(np.float32))\n    me.attributes["mud"].data.foreach_set("value", mud.reshape(-1).astype(np.float32))\n    me.update()\n\n\n\n' + r"""

def _h(scene, *a):
    me = bpy.data.meshes["Water"]
    t = t_of(scene.frame_current)
    z, foam, mud = water_state(t)
    me.vertices.foreach_set("co", np.stack([WX, WY, z], -1).reshape(-1).astype(np.float32))
    me.attributes["foam"].data.foreach_set("value", foam.reshape(-1).astype(np.float32))
    me.attributes["mud"].data.foreach_set("value", mud.reshape(-1).astype(np.float32))
    me.update()


for _f in list(bpy.app.handlers.frame_change_pre):
    if getattr(_f, "__name__", "") == "_h":
        bpy.app.handlers.frame_change_pre.remove(_f)
bpy.app.handlers.frame_change_pre.append(_h)
"""
_g = {"_WX_LOCAL": True, "WX": WX, "WY": WY, "WG": WG, "TURB": TURB, "TURB2": TURB2}
exec(WATER_CODE, _g)
water_state = _g["water_state"]

# far sea beyond the dynamic mesh
far = lib.plane("FarSea", 200000, -0.2, (0, 0))
lib.link(far, lib.principled("FarSeaMat", (0.008, 0.03, 0.035), rough=0.15))
far.location = (0, 105000, -0.2)

# ---------------------------------------------------------------- village
rnd = random.Random(7)
mats = {"wall": village.wood_mat("Planks", (0.14, 0.095, 0.055)), "post": village.wood_mat("Posts", (0.09, 0.06, 0.035)),
        "thatch": village.thatch_mat()}
pm = village.palm_mats()
houses = []
for i in range(14):
    x = -120 + i * 17 + rnd.uniform(-4, 4)
    y = -14 - rnd.uniform(0, 26) - (8 if i % 3 == 0 else 0)
    hgt = village.ground(x, y) if hasattr(village, "ground") else float(ground(np.array(x), np.array(y)))
    h = village.stilt_house(f"house{i}", (x, y, hgt), rnd.uniform(-0.25, 0.25) + (math.pi if i % 2 else 0), mats, rnd)
    houses.append(h)
palms = []
for i in range(48):
    x = rnd.uniform(-200, 140); y = rnd.uniform(-60, -4)
    if any(math.hypot(x - hh.location.x, y - hh.location.y) < 7 for hh in houses):
        continue
    gz = float(ground(np.array(x), np.array(y)))
    p = village.palm(f"palm{i}", (x, y, gz - 0.2), rnd.uniform(9, 15), rnd.uniform(0.5, 2.5), rnd.uniform(1.0, 2.2), pm, rnd)
    palms.append(p)
lh = village.lighthouse((150, 8, 6.6), mats)

# swept-away animation: once the bore passes an object it is carried inland, tilts and sinks
def sweep(o, heavy=1.0):
    y0 = o.location.y
    t_hit = None
    for f in range(F0, F1 + 1):
        if front_y(t_of(f)) <= y0 + 3:
            t_hit = t_of(f); break
    if t_hit is None:
        return
    base = o.location.copy(); r0 = o.rotation_euler.copy()
    fh = int(round((t_hit - T0) * 24)) + 1
    o.keyframe_insert("location", frame=fh); o.keyframe_insert("rotation_euler", frame=fh)
    sgn = 1 if rnd.random() < 0.5 else -1
    for f in range(fh + 4, F1 + 1, 4):
        dt = (f - fh) / 24.0
        d = 6.5 * dt ** 1.25 / heavy
        o.location = (base.x + sgn * 0.6 * d * 0.3, base.y - d, base.z + min(2.5, 1.5 * dt) - 0.6 * dt ** 1.5)
        o.rotation_euler = (r0.x + sgn * min(0.5, 0.18 * dt ** 1.3), r0.y + min(0.35, 0.12 * dt), r0.z + sgn * 0.25 * dt)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    lib.smooth(o)


for h in houses:
    sweep(h)
for p in palms:
    sweep(p, heavy=2.5)

# distant eruption cloud on the horizon (Krakatau ~40 km: a dark mass across the sky)
# (no distant ash blob: it read as a flat grey smear. The darkened, ash-laden sky carries the mood.)
islands_haze = None
import islands
islands.haze(sc, density=0.00005, color=(0.62, 0.58, 0.52), size=60000, height=5000)

cam, tgt = lib.camera(lens=24, clip_end=150000)
cam.data.clip_start = 0.3
lib.key_path(cam, [(F0, (-25, -92, 17)), (int(24 * (T_HIT - T0)), (-22, -88, 17.5)), (F1, (-18, -112, 22))])
lib.key_path(tgt, [(F0, (0, 120, 2)), (int(24 * (47.5 - T0)), (0, 400, 4)), (int(24 * (T_HIT - T0)), (0, 40, 2)), (F1, (0, -40, 2))])
if "--save" in sys.argv:
    os.makedirs(os.path.join(lib.HERE, "blend"), exist_ok=True)
    np.savez_compressed(os.path.join(lib.HERE, "blend", "s08_water.npz"), WX=WX, WY=WY, WG=WG, TURB=TURB, TURB2=TURB2)
    txt = bpy.data.texts.new("tsunami_water.py"); txt.write(WATER_CODE); txt.use_module = True
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
