"""#11 Woyla: render one chunk of the single continuous camera.
run: blender -b -P shots11.py -- shot=A engine=CYCLES samples=16 res=1 fmt=jpg out=/path
     still=100,300 renders only those frames (png); proj=1 writes proj.json (label positions) for the chunk."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
from tl11 import SHOTS, SETS, NF

o = C.args()
SHOT = o.get("shot", "A")
sc = C.reset(o)
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
sc.render.use_simplify = True; sc.render.simplify_subdivision_render = 1
sets = o.get("sets") or (SETS[SHOT] + ",people")
import world11 as W

cam = W.build(sets, lite=o.get("lite") == "1")
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
F0, F1 = SHOTS[SHOT]
if o.get("proj"):
    out = os.path.join(o["out"], f"shot_{SHOT}"); os.makedirs(out, exist_ok=True)
    W.proj_points(out, F0, F1); sys.exit(0)
sc.frame_start, sc.frame_end = F0, F1
C.render(o, f"shot_{SHOT}", F0, F1)
