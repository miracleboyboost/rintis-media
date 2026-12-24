"""S13 (83.08-90.7 s): closing. Anak Krakatau at golden dusk, a thin smoke trail, calm sea, Rakata beyond.
Slow pull back; the story ends quietly."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, islands

SHOT = "s13_final"
F0, F1 = 1, 184
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
lib.sky(sc, elev=4, rot=250, strength=0.2, aerosol=2.2)
lib.sun(elev=4, rot=250, energy=2.6, color=(1.0, 0.62, 0.32))
isl = islands.build(keys=("anak",))
isl.data.shape_keys.key_blocks["anak"].value = 1.0
islands.sea(f0=F0, f1=F1, deep=(0.01, 0.03, 0.045))
islands.haze(sc, density=0.00004, color=(0.8, 0.62, 0.5))
ax, ay = islands.ANAK
# thin, wind-bent smoke: soft-edged, low-density puffs that widen and thin out downwind (no solid "sausage")
smoke = lib.puff_material("DuskSmoke", color=(0.55, 0.52, 0.5), density=0.12, noise_scale=1.6, edge=0.7, fine=0.2,
                          f0=F0, f1=F1, churn=0.2, soft=0.55)
thin = lib.puff_material("DuskSmokeThin", color=(0.55, 0.52, 0.5), density=0.035, noise_scale=1.3, edge=0.75, fine=0.2,
                         f0=F0, f1=F1, churn=0.2, soft=0.7)
rnd = random.Random(4)
for i in range(26):
    t = i / 25
    bend = t ** 0.7
    x = ax + 15 + bend * 420 + rnd.uniform(-12, 12) * (0.3 + t)
    y = ay + 10 + bend * 150 + rnd.uniform(-12, 12) * (0.3 + t)
    z = 30 + 70 * t ** 0.5 + 40 * t + rnd.uniform(-6, 6) * t
    lib.puff(f"ds{i}", (x, y, z), 10 + t * 70 + rnd.uniform(-3, 3), smoke if t < 0.55 else thin,
             drift=(rnd.uniform(8, 20), rnd.uniform(2, 8), rnd.uniform(1, 4)), f_on=F0, f_last=F1, grow=1, r0=1.0)
cam, tgt = lib.camera(lens=50)
lib.key_path(cam, [(F0, (ax - 760, ay - 620, 22)), (F1, (ax - 900, ay - 740, 26))])
lib.key_path(tgt, [(F0, (ax + 20, ay + 40, 22)), (F1, (ax + 40, ay + 60, 26))])
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
