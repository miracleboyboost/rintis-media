import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C, env_ph as E, n250 as A
o = C.args(); C.reset(o)
E.hdri_world("qwantani_mid_morning_puresky", sun_az=150, light=1.0, sun=3.2)
bpy.ops.mesh.primitive_plane_add(size=400); g = bpy.context.active_object
g.data.materials.append(E.pbr("apron", "asphalt_02", 6.0, box=False))
P = A.build_n250()
cam = C.camera("Cam", float(o.get("lens", 30)))
v = o.get("view", "q")
if v == "q":   # 3/4 front left like the museum photo
    C.look_at(cam, (0,0,0)); cam.location = (24, 17, 3.2); C.look_at(cam, (0.5, 0, 3.0))
elif v == "r":   # same spot as the museum reference photo
    cam.location = (21, 15.5, 1.7); C.look_at(cam, (1.5, 0, 3.4)); cam.data.lens = 20
elif v == "txt":
    cam.location = (5.4, 9, 2.4); C.look_at(cam, (5.4, 0, 2.2)); cam.data.lens = 40
elif v == "s":
    cam.location = (0, 40, 3.5); C.look_at(cam, (0, 0, 3.3)); cam.data.lens = 22
elif v == "f":
    cam.location = (38, 0, 4); C.look_at(cam, (0, 0, 3.6))
elif v == "t":
    cam.location = (-22, -16, 6); C.look_at(cam, (-2, 0, 4))
elif v == "a":   # air view: gear up, from below-side
    cam.location = (14, 22, 9); C.look_at(cam, (0, 0, 3))
C.render(o, "test_n250_" + v, 1, 1, stills=[1])
