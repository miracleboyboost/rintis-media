"""#10 Ahok & banjir: render one shot of the single continuous camera.
run: blender -b -P shots10.py -- shot=A engine=CYCLES samples=40 res=1 fmt=jpg out=/path
     still=300,600 renders only those frames (png). shot=ISTANA renders the phone-screen photo to ../data/istana_flood.jpg
Shots (24 fps, one camera path, split only for rendering):
 A    0- 449  Monas, 2.200 red points -> dive to Kampung Pulo, Ahok on the bank (wagub 2012, gubernur end 2014)
 B  450- 935  the section opens: narrow river, mud, houses on stilts -> time-lapse normalisation, turap, rusun, protest
 C  936-1404  rise -> Waduk Pluit cleaned -> pump house, power cut, phone shows the flood near the Istana, lights back
 D 1405-1666  out of the pump house -> Balai Kota, pasukan oranye at the drain, the culvert full of cable skins
 E 1667-2039  Monas aerial, red points drop 2.200 -> 480 -> 80; down to Cipinang Melayu still flooded
 F 2040-2279  back to the opening composition, golden light, slow pull back"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C

o = C.args()
SHOT = o.get("shot", "A")
RANGES = {"A": (0, 449), "B": (450, 935), "C": (936, 1404), "D": (1405, 1666), "E": (1667, 2039), "F": (2040, 2279)}
sc = C.reset(o)
# speed (11 Des: first Colab estimate was far too long): no motion blur, fewer bounces, adaptive sampling
sc.render.use_motion_blur = False
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.cycles.adaptive_threshold = 0.05; sc.cycles.adaptive_min_samples = 8
sc.render.use_simplify = True; sc.render.simplify_subdivision_render = 1
if o.get("mblur") == "0":
    sc.render.use_persistent_data = False
# each shot builds only the sets the camera can see in it (the real map fills the rest, no holes)
SETS = {"A": "kp", "B": "kp", "C": "kp,waduk,pump", "D": "pump,bk", "E": "bk,cm", "F": "cm", "ISTANA": "cm"}
if "W10_SETS" not in os.environ and SHOT in SETS:
    os.environ["W10_SETS"] = SETS[SHOT]
import world10 as W

cam = W.build()
if SHOT == "ISTANA":
    W.istana_photo(o)
    sys.exit(0)
if o.get("norender"):
    bpy.context.view_layer.update(); print("built ok", flush=True); sys.exit(0)
F0, F1 = RANGES[SHOT]
sc.frame_start, sc.frame_end = F0, F1
C.render(o, f"shot_{SHOT}", F0, F1)
