"""#08 sample still A: the drowned mosque (Wal Adhuna-like) in Jakarta Bay, seawall + Muara Baru behind. Midday.
run: python scene_hook.py -- engine=CYCLES res=0.5 samples=24 still=1"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
from env_ph import hdri_world, gltf_collection, instance
import jkt_lib as J

o = C.args()
o.setdefault("exposure", "-0.55")
sc = C.reset(o)
hdri_world("kloofendal_48d_partly_cloudy_puresky", sun_az=float(o.get("sunaz", 160)), light=0.9, sun=float(o.get("sun", 3.6)),
           backplate=True, bg_gain=float(o.get("bg", 0.62)))

J.sea_water()
J.mosque_ruin(0, 0, rot=math.radians(-8))

# seawall ~24 m behind the mosque, gently bending
wall_pts = [(-260, 30), (-120, 27), (-40, 24), (0, 23), (40, 24.5), (110, 28), (260, 36)]
J.seawall(wall_pts, top=2.7, bottom=-3.5, thick=1.8)
# land behind the wall sits BELOW the sea surface
land = J.mesh_obj("land", [(-400, 25, -1.3), (400, 25, -1.3), (400, 900, -1.3), (-400, 900, -1.3)], [(0, 1, 2, 3)],
                  J.flat("land", (92, 88, 78), 0.95))


def behind_wall(x, y):
    # keep houses on the land side
    for (x0, y0), (x1, y1) in zip(wall_pts, wall_pts[1:]):
        if x0 <= x <= x1:
            yw = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            return y < yw + 4.0
    return True


J.kampung((-220, 220, 26, 160), -1.3, 4000, seed=4, size=(3.2, 5.0), storeys=(1, 3), avoid=behind_wall, grid=(5.2, 7.4))
J.kampung((-300, 300, 160, 520), -1.3, 5000, seed=5, size=(4.0, 7.0), storeys=(2, 4), grid=(7, 9.5), name="kampung2")
# rusunawa blocks + taller apartments far behind (Pluit skyline)
rnd = random.Random(2)
for i, (x, y) in enumerate([(-70, 95), (-35, 100), (40, 110), (75, 104), (-120, 130), (120, 140)]):
    J.flats_block((x, y, -1.3), 34, 12, 5, rot=math.radians(rnd.uniform(-6, 6)), name=f"rusun{i}")
for i, (x, y, f) in enumerate([(-180, 420, 32), (-140, 470, 40), (150, 450, 28), (200, 520, 36), (60, 600, 45), (-40, 640, 30)]):
    J.flats_block((x, y, -1.3), 28, 28, f, rot=math.radians(rnd.uniform(-20, 20)), col=(128, 136, 142), name=f"tower{i}")
# port cranes far right (Muara Baru / Sunda Kelapa side)
for k, x in enumerate((210, 245, 280)):
    J.gantry_crane((x, 300 + k * 10, -1.3), rot=math.radians(80))
# palms along the wall
try:
    pal = [gltf_collection("island_tree_01"), gltf_collection("island_tree_02")]
    for k in range(26):
        x = rnd.uniform(-150, 150)
        y = 34 + rnd.uniform(0, 50)
        if abs(x) < 9:
            continue
        instance(pal[k % 2], (x, y, -1.3), rnd.uniform(0, 6.28), rnd.uniform(1.4, 2.0))
except Exception as e:
    print("no palms", e)
# moored fishing boats along the sea face of the wall
for k, (x, rot, col) in enumerate([(-46, 0.05, (40, 92, 120)), (-31, -0.04, (150, 60, 44)), (28, 0.06, (52, 110, 80)), (47, 0.12, (40, 80, 130))]):
    J.boat((x, 19.8 if x < 0 else 20.8, 0.0), rot=rot, col=col, seed=k)

cam = C.camera(lens=float(o.get("lens", 26)))
cam.location = (-13, -30, 12.5)
C.look_at(cam, (2.0, 6, 1.0))
sc.cycles.max_bounces = 4
C.render(o, "hook", 1, 1, stills=[1])
