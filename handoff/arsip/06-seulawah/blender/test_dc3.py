import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import common as C
import dc3
o = C.args()
sc = C.reset(o)
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
C.sky(sun_elev=40, sun_rot=150, strength=0.3)
bpy.ops.mesh.primitive_plane_add(size=400)
g = bpy.context.object
g.data.materials.append(dc3.mat_simple("grass", (0.07, 0.13, 0.03), 0.95, noise=0.5, bump=0.3))
root = dc3.build(gear_down=True)
dc3.ground_pose(root)
cam = C.camera(lens=30)
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36
views = {"sideP": ((-1.5, 40, 2.0), (-1.5, 0, 2.2), 32), "front34": ((15, 13, 1.6), (0, 0, 1.8), 26), "rear34": ((-22, -16, 2.5), (-2, 0, 1.8), 28)}
sel = o.get("views")
for k, (p, t, lens) in views.items():
    if sel and k not in sel.split(","):
        continue
    cam.location = p; C.look_at(cam, t); cam.data.lens = lens
    sc.render.filepath = os.path.join(C.HERE, "out", f"t_{k}.png")
    bpy.ops.render.render(write_still=True)
print("done")
