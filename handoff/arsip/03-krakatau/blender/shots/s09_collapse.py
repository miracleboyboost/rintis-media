"""S9 (53.64-57.26 s): aerial view. The 1883 island is there; on '70%' it collapses into the sea, leaving the
Rakata cliff and a drowned caldera; a low dark ash blanket and churned water. Exports the pre-1883 coastline
(screen px) so Remotion can draw a thin dashed 'before' outline."""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, lib, islands
from scipy import ndimage

SHOT = "s09_collapse"
F0, F1 = 1, 88
T0 = 53.64
fr_at = lambda t: int(round(1 + (t - T0) * 24))
C0, C1 = fr_at(54.40), fr_at(55.9)
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
lib.sky(sc, elev=35, rot=20, strength=0.12, aerosol=1.5)
lib.sun(elev=35, rot=20, energy=2.6, color=(1.0, 0.9, 0.78))
isl = islands.build(keys=("before",), ash=0.22)
kb = isl.data.shape_keys.key_blocks["before"]
lib.key_value(kb, [(F0, 1.0), (C0, 1.0), (C1, 0.0)]) if False else None
kb.value = 1.0; kb.keyframe_insert("value", frame=C0)
kb.value = 0.0; kb.keyframe_insert("value", frame=C1)
for fc in lib.fcurves(isl.data.shape_keys.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"; kp.easing = "EASE_IN"
islands.sea(f0=F0, f1=F1, deep=(0.006, 0.03, 0.04))
islands.haze(sc, density=0.00003, color=(0.5, 0.52, 0.55))
cx, cy = islands.CENTER
# (no ash puffs here: at this scale they read as brown boulders; the churned water carries the collapse)
cam, tgt = lib.camera(lens=30)
lib.key_path(cam, [(F0, (cx + 380, cy - 1250, 1150)), (F1, (cx + 330, cy - 1120, 1050))])
lib.key_path(tgt, [(F0, (cx - 10, cy + 40, 0)), (F1, (cx - 10, cy + 40, 0))])

# 'before' coastline outline for the overlay
from skimage import measure
no_anak, before, coast = islands.heights()
cs = measure.find_contours((before > 3).astype(float), 0.5)
main = max(cs, key=len)
step = max(1, len(main) // 220)
pts3 = []
for (py, px) in main[::step]:
    x, y = islands.px2bu(px, py)
    pts3.append((x, y, 0.5))
from bpy_extras.object_utils import world_to_camera_view
import mathutils
out = {}
for f in range(F0, F1 + 1):
    sc.frame_set(f)
    out[f] = {"before": [[round(v.x * 1080, 1), round((1 - v.y) * 1920, 1)] for v in
                         (world_to_camera_view(sc, sc.camera, mathutils.Vector(p)) for p in pts3)]}
d = os.path.join(lib.HERE, "renders", "points"); os.makedirs(d, exist_ok=True)
json.dump(out, open(os.path.join(d, SHOT + ".json"), "w"))
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
