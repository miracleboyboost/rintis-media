"""#22 Autograph Tower: render frames of the single shot.
run: blender -b -P shots22.py -- f0= f1= samples=24 res=1 out=/path [step=1]
     still=F,F,..  views=<json [[name, t], ...]>  proj=1 (label anchors)  norender=1  nocity=1 (fast tests)"""
import os, sys, json, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import common as C
import jkt_lib as J
import tl22 as T
import cam22
import tower22 as TW
import site22 as SI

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

# ---------------------------------------------------------------- light: Jakarta afternoon, sun from the WSW
# (sun_rot = maths angle from +x, tower frame = world rotated +6 deg -> WSW ~ 208)
sun = C.sky(sun_elev=42, sun_rot=208, strength=0.32, sun_energy=4.0, dust=0.6,
            cam_sky=((74, 120, 184), (158, 184, 208)), cam_sky_strength=1.0)

# ---------------------------------------------------------------- scene
if not o.get("nocity"):
    import city22
    city22.build()
else:
    g = J.box("ground_test", (0, 0, -0.05), (3000, 3000, 0.1), J.flat("g", (120, 118, 112), 0.9))
    TW.add_cut(g)
print(f"city {time.time() - t0:.0f}s", flush=True)
tw = TW.build()
TW.animate(tw)
TW.animate_found(tw)
SI.build()
if not o.get("nopeople"):
    import people22
    people22.build()
# interior lights for the opened belt-truss floors (rule 49: no dark interior)
for nm, loc, sz, rz, e_on in (("belt_fill_s", (8.0, -20.0, TW.zf(35) + 1.6), (26.0, 3.0), 0.0, 9000.0),
                              ("belt_fill_w", (-20.0, 0.0, TW.zf(35) + 1.6), (3.0, 40.0), 0.0, 9000.0),
                              ("belt_up", (0.0, -10.0, TW.zf(33) + 0.4), (40.0, 30.0), math.pi, 6000.0)):
    L = bpy.data.lights.new(nm, "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = sz
    L.color = (1.0, 0.95, 0.86)
    lo = bpy.data.objects.new(nm, L); J.link(lo); lo.parent = tw.root; lo.location = loc
    lo.visible_camera = False; lo.visible_glossy = False
    if rz:
        lo.rotation_euler = (rz, 0, 0)
    for t, e in ((0, 0.0), (T.T_OPEN[0], 0.0), (T.T_OPEN[1], e_on), (T.T_CLOSE[0], e_on), (T.T_CLOSE[1], 0.0)):
        L.energy = e; L.keyframe_insert("energy", frame=T.fr(t))
# soft fill on the ground section (the cut faces south, sun is low WSW -> keep the soil readable)
L = bpy.data.lights.new("section_fill", "AREA"); L.shape = "RECTANGLE"; L.size, L.size_y = 240.0, 120.0
L.color = (1.0, 0.97, 0.92)
lo = bpy.data.objects.new("section_fill", L); J.link(lo); lo.visible_camera = False; lo.visible_glossy = False
lo.location = (-40.0, TW.CUT_Y - 140.0, -40.0); lo.rotation_euler = (math.radians(90), 0, math.radians(-14))
for s0, s1 in TW.CUT_SPANS:
    for t, e in ((s0 - 0.05, 0.0), (s0, 1.0), (s1, 1.0), (s1 + 0.05, 0.0)):
        L.energy = e * float(o.get("fill", 350000.0)); L.keyframe_insert("energy", frame=T.fr(t))
print(f"built {time.time() - t0:.0f}s", flush=True)

# ---------------------------------------------------------------- camera
cam = C.camera("Cam", 30)
cam.data.clip_start, cam.data.clip_end = 0.1, 30000
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
P = cam22.path()
cam22.bake(cam, P, F0, F1)

out = o["out"]; os.makedirs(out, exist_ok=True)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
if o.get("proj"):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    Y = TW.CUT_Y
    pts = {
        "top": (tw.root, (*TW.SPIRE_XY, TW.Z_TIP)), "roof": (tw.root, (10.0, -TW.YA, TW.Z_ROOF)),
        "base": (None, (0.0, Y, 0.0)), "mud": (None, (-45.0, Y, -8.0)), "soil": (None, (-60.0, Y, -50.0)),
        "deep": (None, (-60.0, Y, -95.0)),
        "hole": (None, (0.0, Y, -4.0)), "hero": (None, (0.0, Y, -60.0)), "hero_bot": (None, (0.0, Y, TW.Z_PILE)),
        "pile": (None, (-15.0, Y, -60.0)), "pile_top": (None, (-15.0, Y, TW.PIT[1])), "pile_bot": (None, (-15.0, Y, TW.Z_PILE)),
        "z0": (None, (35.0, Y, 0.0)), "z85": (None, (35.0, Y, TW.Z_PILE)),
        "grip": (None, (16.2, Y, -55.0)), "dwall": (None, (TW.PIT[0], Y, -20.0)), "pit": (None, (0.0, 0.0, TW.PIT[1])),
        "raft": (None, (-20.0, Y + 6.0, -28.0)), "b1": (None, (-20.0, Y + 3.0, -5.0)),
        "core": (tw.root, (9.0, -9.5, 10.0)), "rig": (tw.rig, (9.0, -11.2, 0.0)),
        "belt": (tw.root, (8.0, -TW.YA, TW.zf(35))), "col": (tw.root, (-TW.XA, -TW.Y_LOW, 100.0)),
        "people": (None, (-8.0, -28.6, 1.7)), "monas": (None, (377.9, 2669.5, 132.0)),
        "mid": (tw.root, (10.0, -TW.YA, 190.0)),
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
sc.render.use_persistent_data = True       # keep the static city between frames (much faster frame loop)
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 94
for f in range(F0, F1 + 1, step):
    fn = os.path.join(out, f"f_{f:04d}.jpg")
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        continue
    open(fn, "wb").close()
    sc.frame_set(f); sc.render.filepath = fn
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"Fra:{f} {time.time() - t1:.1f}s", flush=True)
