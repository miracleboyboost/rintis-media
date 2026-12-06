"""S11 (68.71-75.62 s): 1927. From the drowned caldera a new cone pushes up out of the sea, throwing dark
'cock's-tail' jets of wet ash, and grows into Anak Krakatau. Same real terrain (shape key 'anak')."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, islands

SHOT = "s11_anak"
F0, F1 = 1, 167
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
lib.sky(sc, elev=32, rot=200, strength=0.16, aerosol=1.6)
lib.sun(elev=32, rot=200, energy=3.3)
isl = islands.build(keys=("anak",))
kb = isl.data.shape_keys.key_blocks["anak"]
kb.value = 0.0; kb.keyframe_insert("value", frame=20)
kb.value = 1.0; kb.keyframe_insert("value", frame=150)
for fc in lib.fcurves(isl.data.shape_keys.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
islands.sea(f0=F0, f1=F1)
islands.haze(sc, density=0.00003)
ax, ay = islands.ANAK
# Surtseyan "cock's-tail" jets (1 BU = 10 m): bursts of 3-5 dark fingers, 250-500 m tall, fanned out from the
# vent; each burst has its own material whose density fades, so jets thin out instead of hanging like rocks.
rnd = random.Random(11)
for burst in range(8):
    f_b = 8 + burst * 19 + rnd.randint(-3, 3)
    m = lib.puff_material(f"Jet{burst}", color=(0.13, 0.12, 0.11), density=2.2, noise_scale=2.6, edge=0.5, fine=0.2,
                          f0=F0, f1=F1, churn=0.5, soft=0.25)
    dm = m.node_tree.nodes[m["dm"]]
    lib.key_value(dm.inputs[1], [(F0, 1.0), (f_b + 14, 1.0), (min(F1, f_b + 46), 0.0)])
    for fi in range(rnd.randint(3, 5)):
        ang = rnd.uniform(0, math.tau); tilt = rnd.uniform(0.05, 0.6)
        L = rnd.uniform(25, 50)
        for k in range(8):
            t = (k + 1) / 8
            x = ax + math.cos(ang) * math.sin(tilt) * L * t
            y = ay + math.sin(ang) * math.sin(tilt) * L * t
            z = 3 + math.cos(tilt) * L * t - 6 * t * t * tilt
            lib.puff(f"jet{burst}_{fi}_{k}", (x, y, z), 1.6 + 4.5 * t, m, f_on=f_b + k, grow=4 + k, f_last=min(F1, f_b + 50),
                     drift=(4, 2, 6 * t), rise_from=(ax, ay, 2), r0=0.3)
# grey steam cloud building above the vent, drifting downwind (soft edged, not white, never a solid lump)
steam = lib.puff_material("Steam", color=(0.56, 0.55, 0.53), density=0.18, noise_scale=1.4, edge=0.7, fine=0.2,
                          f0=F0, f1=F1, churn=0.25, soft=0.45)
for i in range(18):
    f_on = 14 + i * 8
    if f_on >= F1 - 4:
        break
    r = rnd.uniform(14, 26)
    lib.puff(f"st{i}", (ax + rnd.uniform(-8, 8), ay + rnd.uniform(-8, 8), rnd.uniform(45, 75)), r, steam,
             f_on=f_on, grow=36, f_last=F1, drift=(30 + rnd.uniform(0, 15), -6, 25), rise_from=(ax, ay, 15), r0=0.35)
# camera: on the water NNW of the vent, ~3 km away, Rakata's cliff as backdrop
cam, tgt = lib.camera(lens=45)
lib.key_path(cam, [(F0, (ax - 70, ay + 300, 4)), (F1, (ax - 60, ay + 270, 4.5))])
lib.key_path(tgt, [(F0, (ax + 10, ay - 20, 16)), (F1, (ax + 10, ay - 20, 20))])
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
