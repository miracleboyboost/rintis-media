"""#19 GPS: render frames of one shot.
run: blender -b -P shots19.py -- shot=space|city f0= f1= engine=CYCLES samples=24 res=1 out=/path [step=1]
     still=F,F,..  (stills)   proj=1 (label anchors json)   norender=1 (build only)
     views=<json> (preview: [[name, t], ...] baked camera)"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
import tl19 as T
import cam19

o = C.args()
shot = o.get("shot", "space")
# frames each shot owns (a little overlap at the joins for the Remotion crossfades)
RANGES = {"space": [(T.fr(T.SPACE[0]) - 6, T.fr(T.SPACE[1]) + 6)],
          "city": [(0, T.fr(T.CITY_A[1]) + 6), (T.fr(T.CITY_B[0]) - 6, T.NF - 1)]}
FRAMES = [f for a, b in RANGES[shot] for f in range(a, b + 1)]
F0 = int(o.get("f0", FRAMES[0])); F1 = int(o.get("f1", FRAMES[-1]))
FRAMES = [f for f in FRAMES if F0 <= f <= F1]
o.setdefault("exposure", "-0.45" if shot == "space" else "-0.45")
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
t0 = time.time()
cam = C.camera("Cam", 30)
sc.camera = cam
if shot == "space":
    import space19 as S
    cam.data.clip_start, cam.data.clip_end = 0.5, 400000
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
    S.build(cam19.space)
    cam19.bake(cam, cam19.K_SPACE, F0 / T.FPS, F1 / T.FPS)
    PROJ = S.proj_points()
else:
    import city19 as S
    cam.data.clip_start, cam.data.clip_end = 0.01, 6000
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24.0
    S.build()
    cam19.bake(cam, S.K_CITY, F0 / T.FPS, F1 / T.FPS)
    PROJ = S.proj_points()
print(f"built {shot} in {time.time() - t0:.0f}s", flush=True)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
out = o["out"]; os.makedirs(out, exist_ok=True)
if o.get("proj"):
    # per-frame pixel positions of the label anchors (portrait 1080x1920)
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    res = {}
    for f in FRAMES:
        sc.frame_set(f)
        row = {}
        for k, p in PROJ.items():
            v = world_to_camera_view(sc, cam, Vector(tuple(float(x) for x in p)))
            row[k] = [round(v.x, 4), round(1 - v.y, 4), 1 if v.z > 0 else 0]
        res[f] = row
    json.dump(res, open(os.path.join(out, f"proj_{shot}.json"), "w"))
    print("proj written", flush=True); sys.exit(0)
if o.get("views"):
    from mathutils import Vector
    for v in json.load(open(o["views"])):
        name, t = v[0], float(v[1])
        sc.frame_set(T.fr(t)); sc.render.filepath = os.path.join(out, f"{name}.png")
        if len(v) >= 5:                      # free view: [name, t, pos, target, lens]
            cam.animation_data_clear(); cam.data.animation_data_clear()
            cam.location = v[2]; cam.rotation_mode = "QUATERNION"
            cam.rotation_quaternion = (Vector(v[3]) - Vector(v[2])).to_track_quat("-Z", "Y"); cam.data.lens = v[4]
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
for f in FRAMES[::step]:
    fn = os.path.join(out, f"f_{f:04d}.jpg")
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        continue
    open(fn, "wb").close()                       # placeholder (a second Colab worker would skip it)
    sc.frame_set(f); sc.render.filepath = fn
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"Fra:{f} {time.time() - t1:.1f}s", flush=True)
