"""#13 Baiturrahman: render one shot.
run: blender -b -P shots13.py -- shot=A engine=CYCLES samples=24 res=1 out=/path
     Still shots render one PNG (still_FFFF.png, held in Remotion); animated shots render every frame (f_FFFF.jpg).
     proj=1 writes proj.json (label anchors in pixels) instead of rendering. norender=1 only builds."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import common as C
from tl13 import SHOTS, FPS

o = C.args()
SHOT = o.get("shot", "A")
spec = SHOTS[SHOT]
F0, F1 = spec["f"]
if "exposure" not in o:
    o["exposure"] = spec.get("exposure", -0.35)
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 6 if spec.get("interior") else 4
sc.cycles.diffuse_bounces = 3 if spec.get("interior") else 2
sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.03 if spec.get("interior") else 0.05
sc.cycles.adaptive_min_samples = 8

import scene13 as S

cam = S.build(SHOT, spec, o)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", SHOT, flush=True); sys.exit(0)
sc.frame_start, sc.frame_end = F0, F1
if o.get("proj"):
    C.PROJ.clear(); C.PROJ.update(spec.get("proj", {}))
    out = os.path.join(o["out"], f"shot_{SHOT}"); os.makedirs(out, exist_ok=True)
    C.project_points(out, F0, F1); sys.exit(0)
if spec.get("still") and not o.get("still"):
    C.render(o, f"shot_{SHOT}", F0, F1, stills=spec["still"])
else:
    o.setdefault("fmt", "jpg")
    C.render(o, f"shot_{SHOT}", F0, F1)
