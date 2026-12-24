"""S1 hook (0.00-5.05 s): Krakatau 1883 from the south-east, morning; the island explodes:
a billowing ash column and a base surge (no white veil)."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, islands

SHOT = "s01_hook"
F0, F1 = 1, 122  # 5.05 s @24
BOOM = 14
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=1.0 if q == "final" else 2.0)
lib.sky(sc, elev=45, rot=20, strength=0.16, aerosol=1.8)
lib.sun(elev=45, rot=20, energy=3.4)

isl = islands.build(keys=("before",))
isl.data.shape_keys.key_blocks["before"].value = 1.0
islands.sea(f0=F0, f1=F1)
islands.haze(sc, density=0.00006)

cx, cy = islands.DANAN
ash = lib.puff_material("Ash", color=(0.58, 0.55, 0.50), density=0.8, noise_scale=2.0, edge=0.42, fine=0.13, f0=F0, f1=F1, churn=0.22)
dark = lib.puff_material("AshDark", color=(0.34, 0.31, 0.28), density=1.1, noise_scale=2.2, edge=0.4, fine=0.12, f0=F0, f1=F1, churn=0.3)
lib.ash_column((cx, cy, 25), 270, 55, ash, BOOM, 100, F1, seed=3, n=46, spread=0.9)
lib.ash_column((cx, cy, 15), 120, 42, dark, BOOM + 2, 50, F1, seed=11, n=16, spread=0.6)
# hot glow at the vent, under the ash
core = lib.puff_material("Core", color=(0.25, 0.2, 0.17), density=1.5, noise_scale=3, edge=0.4, glow=(1.0, 0.33, 0.06), glow_strength=2.0, f0=F0, f1=F1)
for i in range(3):
    lib.puff(f"core{i}", (cx + random.Random(i).uniform(-15, 15), cy + random.Random(i + 9).uniform(-15, 15), 10 + i * 14), 26 - i * 4, core, f_on=BOOM + i * 2, grow=8, f_last=F1)
# base surge rolling over the sea (low, dark, wide)
rnd = random.Random(5)
for i in range(22):
    a = i / 22 * math.tau + rnd.uniform(-0.1, 0.1)
    r0 = 45
    lib.puff(f"surge{i}", (cx + math.cos(a) * r0, cy + math.sin(a) * r0, 14), 30 + rnd.uniform(-6, 8), dark if i % 3 == 0 else ash,
             f_on=BOOM + 4 + rnd.randint(0, 6), grow=16, f_last=F1, drift=(math.cos(a) * 240, math.sin(a) * 240, 18))

cam, tgt = lib.camera(lens=32)
lib.key_path(cam, [(F0, (cx + 680, cy + 70, 20)), (F1, (cx + 620, cy + 60, 18))])
lib.key_path(tgt, [(F0, (cx, cy, 120)), (F1, (cx, cy, 160))])

if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
