"""#20 Taipei 101: render frames of the single shot.
run: blender -b -P shots20.py -- f0= f1= samples=24 res=1 out=/path [step=1]
     still=F,F,..  views=<json [[name, t], ...]>  proj=1 (label anchors)  norender=1"""
import os, sys, json, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import common as C
import jkt_lib as J
import tl20 as T
import cam20
import tower20 as TW
import city20 as CY
import site20 as SI

o = C.args()
F0 = int(o.get("f0", 0)); F1 = int(o.get("f1", T.NF - 1))
o.setdefault("exposure", "-0.45")
o["engine"] = "CYCLES"
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
try:
    sc.cycles.volume_biased = True
except Exception:
    pass
sc.frame_start, sc.frame_end = 0, T.NF - 1
t0 = time.time()


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


# ---------------------------------------------------------------- light: Taipei afternoon, sun from the SSE
sun = C.sky(sun_elev=52, sun_rot=165, strength=0.32, sun_energy=4.0, dust=0.5,
            cam_sky=((70, 118, 186), (156, 184, 212)), cam_sky_strength=1.0)
W = sc.world.node_tree
bg_cam = [n for n in W.nodes if n.bl_idname == "ShaderNodeBackground"][1]
ramp = [n for n in W.nodes if n.bl_idname == "ShaderNodeValToRGB"][0]
# Soudelor: overcast grey sky + weaker sun (kept bright: rule 49)
s0, s1 = T.T_STORM
for t, zen, hor, se, bs in ((0, (70, 118, 186), (156, 184, 212), 4.0, 1.0), (s0 - 0.2, (70, 118, 186), (156, 184, 212), 4.0, 1.0),
                            (s0 + 1.6, (118, 126, 134), (160, 166, 170), 1.4, 1.0), (s1 + 1.0, (118, 126, 134), (160, 166, 170), 1.4, 1.0),
                            (s1 + 4.5, (70, 118, 186), (156, 184, 212), 4.0, 1.0)):
    f = T.fr(t)
    ramp.color_ramp.elements[1].color = (*lin(zen), 1); ramp.color_ramp.elements[0].color = (*lin(hor), 1)
    ramp.color_ramp.elements[1].keyframe_insert("color", frame=f); ramp.color_ramp.elements[0].keyframe_insert("color", frame=f)
    sun.data.energy = se; sun.data.keyframe_insert("energy", frame=f)

# ---------------------------------------------------------------- scene
dem, mall = CY.build()
print(f"city {time.time() - t0:.0f}s", flush=True)
tw = TW.build()
TW.animate(tw)
TW.animate_found(tw)
SI.build()
import people20
people20.build(tw)
if mall is not None:
    TW.add_cap(mall)
    g0, g1 = T.T_GROW
    TW.key_cap(mall, [(0, 1e5), (T.fr(T.T_REWIND[0]), 1e5), (T.fr(T.T_REWIND[0]) + 1, -1.0), (T.fr(g1 - 2.0), -1.0), (T.fr(g1 + 0.4), 31.5),
                      (T.fr(g1 + 0.5), 1e5)])
# interior light for the damper void while the facade is open (rule 49: no dark interior)
lights = []
for nm, loc, sz, e_on in (("void_light", (0, -2.0, TW.ANCHOR_Z - 1.6), (16.0, 10.0), 8000.0),
                          ("fill_hi", (0, -12.0, TW.zf(94) - 0.6), (34.0, 14.0), 26000.0),
                          ("fill_lo", (0, -12.0, TW.zf(88) - 0.6), (34.0, 14.0), 3500.0),
                          ("fill_86", (0, -12.0, TW.zf(87) - 0.6), (34.0, 14.0), 9000.0),
                          ("fill_85", (0, -12.0, TW.zf(86) - 0.6), (34.0, 14.0), 9000.0),
                          ("soffit_up", (0, -15.0, TW.zf(88) + 0.3), (34.0, 5.0), 9000.0)):
    L = bpy.data.lights.new(nm, "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = sz
    L.color = (1.0, 0.95, 0.86)
    lo = bpy.data.objects.new(nm, L); J.link(lo); lo.parent = tw.root; lo.location = loc
    if nm == "soffit_up":
        lo.rotation_euler = (math.pi, 0, 0); L.spread = math.radians(120)
    for t, e in ((0, 0.0), (T.T_OPEN[0], 0.0), (T.T_OPEN[1], e_on), (T.T_CLOSE[0], e_on), (T.T_CLOSE[1], 0.0)):
        L.energy = e; L.keyframe_insert("energy", frame=T.fr(t))
print(f"built {time.time() - t0:.0f}s", flush=True)

# ---------------------------------------------------------------- camera
cam = C.camera("Cam", 30)
cam.data.clip_start, cam.data.clip_end = 0.1, 30000
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
t_, ub, ud = tw.sway
P = cam20.path(lambda f: math.atan2(ub[f], TW.Z_REF))
cam20.bake(cam, P, F0, F1)

out = o["out"]; os.makedirs(out, exist_ok=True)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
if o.get("proj"):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    pts = {
        "top": (tw.root, (0, 0, TW.Z_TIP)), "roof": (tw.root, (0, 0, TW.Z_ROOF)),
        "soft": (None, (-30.0, TW.CUT_Y, -30.0)), "rock": (None, (-30.0, TW.CUT_Y, -68.0)),
        "pile": (None, (10.0, TW.CUT_Y - 0.8, -60.0)), "pile_top": (None, (0.0, 0.0, TW.PIT[1])),
        "mat": (None, (20.0, TW.CUT_Y, -18.5)), "ground": (None, (-60.0, TW.CUT_Y, 0.0)),
        "mega": (tw.root, (10.5, -19.0, 40.0)), "outr": (tw.root, (10.5, -16.0, TW.SEGS[0][1] - 3.0)),
        "f87": (tw.root, (12.0, -16.0, TW.zf(87))), "f92": (tw.root, (12.0, -16.0, TW.zf(92))),
        "ball": (tw.ball, (0, 0, 0)), "ball_top": (tw.ball, (0, 0, TW.BALL_R)), "cable": (tw.root, (3.2, -3.2, 388.0)),
        "damper": (tw.root, (-3.2, -2.8, 375.6)), "people": (tw.root, (-14.0, -8.0, TW.zf(89) + 1.8)),
        "z400": (tw.root, (0, 0, 400.0)),
    }
    res = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        row = {}
        for k, (par, p) in pts.items():
            wv = (par.matrix_world @ Vector(p)) if par is not None else Vector(p)
            v = world_to_camera_view(sc, cam, wv)
            row[k] = [round(v.x, 4), round(1 - v.y, 4), 1 if v.z > 0 else 0]
        res[f] = row
    json.dump(res, open(os.path.join(out, "proj.json"), "w"))
    print("proj written", flush=True); sys.exit(0)
if o.get("views"):
    for v in json.load(open(o["views"])):
        name, t = v[0], float(v[1])
        sc.frame_set(T.fr(t)); sc.render.filepath = os.path.join(out, f"{name}.png")
        t1 = time.time(); bpy.ops.render.render(write_still=True)
        print("rendered", name, f"{time.time() - t1:.1f}s", flush=True)
    sys.exit(0)
if o.get("still"):
    for f in [int(x) for x in o["still"].split(",")]:
        sc.frame_set(f); sc.render.filepath = os.path.join(out, f"still_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
step = int(o.get("step", 1))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 94
for f in range(F0, F1 + 1, step):
    fn = os.path.join(out, f"f_{f:04d}.jpg")
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        continue
    open(fn, "wb").close()
    sc.frame_set(f); sc.render.filepath = fn
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"Fra:{f} {time.time() - t1:.1f}s", flush=True)
