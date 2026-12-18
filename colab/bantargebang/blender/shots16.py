"""#16 Bantargebang: render a frame range of the ONE continuous shot.
run: blender -b -P shots16.py -- f0=0 f1=2795 engine=CYCLES samples=24 res=1 out=/path [step=1] [still=F,F,..]
     proj=1 writes proj.json (label anchors in pixels, every frame). norender=1 only builds."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
import tl16 as T

o = C.args()
F0 = int(o.get("f0", 0)); F1 = int(o.get("f1", T.NF - 1))
o.setdefault("exposure", -0.45)
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 8; sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
try:
    sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_max_steps = 96
    sc.cycles.volume_biased = True     # Blender 5: unbiased volume octree is ~100x slower on the procedural haze / dust plumes
except Exception:
    pass

import scene16 as S

cam = S.build(o)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
out = o["out"]; os.makedirs(out, exist_ok=True)
if o.get("proj"):
    C.PROJ.clear(); C.PROJ.update(S.PROJ)
    C.project_points(out, F0, F1); sys.exit(0)
if o.get("still"):
    for f in [int(x) for x in o["still"].split(",")]:
        sc.frame_set(f); sc.render.filepath = os.path.join(out, f"still_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
step = int(o.get("step", 1))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 94
sc.render.use_overwrite = False; sc.render.use_placeholder = True
sc.frame_start, sc.frame_end, sc.frame_step = F0, F1, step
sc.render.filepath = os.path.join(out, "f_")
bpy.ops.render.render(animation=True)
