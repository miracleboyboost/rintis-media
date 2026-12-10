import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C, env_ph as E, mh_human as H, people09 as Q
o = C.args(); C.reset(o)
E.hdri_world("qwantani_mid_morning_puresky", sun_az=200, light=1.0, sun=3.0)
bpy.ops.mesh.primitive_plane_add(size=60)
bpy.context.active_object.data.materials.append(E.pbr("apron", "asphalt_02", 6.0))
for i, (f, x) in enumerate([(Q.habibie, -1.8), (Q.soeharto98, -0.6), (Q.camdessus, 0.6), (lambda n: Q.engineer(n, 3), 1.8)]):
    arm, parts = f(f"p{i}") if i < 3 else f(f"p{i}")
    arm.location = (x, 0, 0); arm.rotation_euler = (0, 0, 0)
    H.relax_arms(arm)
cam = C.camera("Cam", 50); cam.location = (float(o.get("cx", 0)), -4.2, 1.45); C.look_at(cam, (float(o.get("cx", 0)), 0, 1.25))
C.render(o, "test_people", 1, 1, stills=[1])
