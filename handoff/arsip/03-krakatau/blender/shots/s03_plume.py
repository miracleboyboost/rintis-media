"""S3 (8.70-11.88 s): closer on the 1883 cone. On 'meledak' (10.81 s) the vent blasts a dark, billowing column;
short volcanic lightning flickers inside the ash. No white veils."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, islands

SHOT = "s03_plume"
F0, F1 = 1, 77
T0 = 8.70
BOOM = int(round(1 + (10.81 - T0) * 24)) - 3
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
lib.sky(sc, elev=45, rot=20, strength=0.14, aerosol=2.2)
lib.sun(elev=45, rot=20, energy=3.2)
isl = islands.build(keys=("before",))
isl.data.shape_keys.key_blocks["before"].value = 1.0
islands.sea(f0=F0, f1=F1)
islands.haze(sc, density=0.00006)
cx, cy = islands.DANAN
vz = 450 * 0.115
# pre-blast: steady grey-brown plume already rising (Krakatau had been erupting since May)
pre = lib.puff_material("PrePlume", color=(0.5, 0.47, 0.43), density=0.5, noise_scale=2.0, edge=0.42, f0=F0, f1=F1, churn=0.2)
rnd = random.Random(8)
for i in range(10):
    t = i / 9
    lib.puff(f"pre{i}", (cx + 20 + t * 90, cy + 10 + t * 40, vz + 20 + t * 220), 22 + t * 50, pre)
ash = lib.puff_material("Ash", color=(0.5, 0.47, 0.42), density=0.9, noise_scale=2.0, edge=0.42, fine=0.13, f0=F0, f1=F1, churn=0.3)
dark = lib.puff_material("AshDark", color=(0.28, 0.26, 0.24), density=1.2, noise_scale=2.2, edge=0.4, fine=0.12, f0=F0, f1=F1, churn=0.35)
lib.ash_column((cx, cy, vz), 300, 48, ash, BOOM, 55, F1, seed=21, n=40, spread=0.8)
lib.ash_column((cx, cy, vz - 5), 150, 36, dark, BOOM, 30, F1, seed=22, n=18, spread=0.6)
core = lib.puff_material("Core", color=(0.25, 0.2, 0.17), density=1.5, noise_scale=3, edge=0.4, glow=(1.0, 0.33, 0.06), glow_strength=3.0, f0=F0, f1=F1)
for i in range(3):
    lib.puff(f"core{i}", (cx, cy, vz + 8 + i * 12), 20 - i * 3, core, f_on=BOOM + i, grow=6, f_last=F1)
# volcanic lightning: thin jagged emissive tubes visible for 2 frames each
bolt_m, n, l = lib.mat("Bolt")
bb = n["Principled BSDF"]; bb.inputs["Base Color"].default_value = (0, 0, 0, 1)
bb.inputs["Emission Color"].default_value = (0.75, 0.8, 1.0, 1); bb.inputs["Emission Strength"].default_value = 40
for k in range(4):
    fk = BOOM + 18 + k * 11 + rnd.randint(-2, 2)
    pts = []
    x, y, z = cx + rnd.uniform(-30, 30), cy + rnd.uniform(-30, 30), vz + rnd.uniform(60, 140)
    for s_ in range(14):
        pts.append((x, y, z))
        x += rnd.uniform(-9, 9); y += rnd.uniform(-9, 9); z -= rnd.uniform(4, 9)
    cu = bpy.data.curves.new(f"bolt{k}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.45
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(f"bolt{k}", cu); sc.collection.objects.link(o); lib.link(o, bolt_m)
    for f_, h in ((0, True), (fk, False), (fk + 2, True)):
        o.hide_render = h; o.keyframe_insert("hide_render", frame=max(f_, 0))
    for fc in lib.fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"
cam, tgt = lib.camera(lens=35)
lib.key_path(cam, [(F0, (cx + 430, cy - 70, 14)), (F1, (cx + 395, cy - 62, 13))])
lib.key_path(tgt, [(F0, (cx, cy, 90)), (BOOM, (cx, cy, 100)), (F1, (cx, cy, 190))])
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
