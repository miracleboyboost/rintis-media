import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C, env_ph as E, n250 as A, bandung as B
o = C.args(); C.reset(o)
E.hdri_world("qwantani_mid_morning_puresky", sun_az=float(o.get("az", 230)), light=1.0, sun=3.2)
B.build(o, city=o.get("city", "1") == "1", trees=o.get("trees", "1") == "1")
P = A.build_n250(); P["root"].location = (0, 215, 0); P["root"].rotation_euler = (0, 0, -math.pi / 2)
cam = C.camera("Cam", 24)
v = o.get("view", "crane")
V = {"crane": ((-40, 150, 30), (0, 250, 8), 24), "low": ((-12, 184, 2.0), (-1, 206, 3.2), 24),
     "air": ((-600, -900, 420), (0, 300, 0), 30), "in": ((-30, 262, 4), (20, 320, 6), 18)}
p, t, lens = V[v]
cam.location = p; C.look_at(cam, t); cam.data.lens = lens
C.render(o, "set_" + v, 1, 1, stills=[1])
