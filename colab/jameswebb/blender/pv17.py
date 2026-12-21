"""preview helper: build once, render test views. args: views=<json file> res=0.3 samples=12 out=dir [nocam=1]
json: [[name, t, [px,py,pz], [tx,ty,tz], lens], ...]  (or [name, t] to render the baked camera at t)"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import common as C
import tl17 as T
o = C.args()
o.setdefault("exposure", -0.35)
o["engine"] = "CYCLES"
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 12; sc.cycles.volume_bounces = 0
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
sc.cycles.volume_biased = True
sc.render.use_persistent_data = False
import scene17 as S
t0 = time.time()
cam = S.build(o)
print(f"built in {time.time()-t0:.0f}s", flush=True)
out = o["out"]; os.makedirs(out, exist_ok=True)
views = json.load(open(o["views"]))
ssz = bpy.context.scene.world.node_tree.nodes["starsz"]
for v in views:
    name, t = v[0], float(v[1])
    f = T.fr(t)
    sc.frame_set(f)
    if len(v) > 2:
        cam.animation_data_clear(); cam.data.animation_data_clear()
        cam.location = v[2]
        d = mathutils.Vector(v[3]) - mathutils.Vector(v[2])
        cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
        cam.data.lens = v[4]
        if bpy.context.scene.world.animation_data:
            bpy.context.scene.world.animation_data_clear()
        S.star_static(ssz, v[4])
    sc.render.filepath = os.path.join(out, f"{name}.png")
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print("rendered", name, f"{time.time()-t1:.0f}s", flush=True)
