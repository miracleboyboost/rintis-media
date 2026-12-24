"""S2 (5.05-8.70 s): from high above the Sunda Strait, between Sumatra and Java, descending toward Krakatau."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, sunda

SHOT = "s02_map"
F0, F1 = 1, 92
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=64, samples_preview=16, vol_step=4.0)
lib.sky(sc, elev=45, rot=-125, strength=0.16, aerosol=1.2)
lib.sun(elev=45, rot=-125, energy=3.3)
sunda.build()
ocean = lib.plane("FarOcean", 60000, -0.4)
lib.link(ocean, lib.principled("FarOceanMat", (0.004, 0.022, 0.06), rough=0.3))
kx, ky = sunda.ll2bu(105.423, -6.102)
ax, ay = sunda.ll2bu(105.88, -6.06)
# light cumulus field (crisp edges, sparse) at ~2 km
cl = lib.cloud_layer("Clouds", 3200, 20, scale=0.0012, cover=0.62, density=0.95, seed=3.0)
cam, tgt = lib.camera(lens=30, clip_end=20000)
lib.key_path(cam, [(F0, (kx + 120, ky - 900, 1500)), (F1, (kx + 60, ky - 330, 300))])
lib.key_path(tgt, [(F0, (kx + 160, ky - 200, 0)), (F1, (kx, ky, 0))])
for o in (cam, tgt):
    for fc in lib.fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
lib.export_points(sc, SHOT, {"krakatau": (kx, ky, 2), "anyer": (ax, ay, 2),
                             "sumatra": sunda.ll2bu(104.9, -5.35) + (2,), "jawa": sunda.ll2bu(106.1, -6.55) + (2,)}, F0, F1)
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
