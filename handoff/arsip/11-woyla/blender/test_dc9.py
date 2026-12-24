import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import common as C, dc9
o = C.args()
sc = C.reset(o)
sc.render.use_motion_blur = False
C.sky(sun_elev=40, sun_rot=150, strength=0.35)
bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.active_object
g.data.materials.append(dc9.K.mat_basic("gnd", dc9.rgb(90, 90, 88), 0.8))
P = dc9.build()
view = o.get("view", "side")
if o.get('hidefus'):
    P['fus'].hide_render=True
if view == "cut":
    cut = dc9.add_cutter(P, 8.0, 20.0)
cam = C.camera("Cam", 35); sc.camera = cam
pos = {"close": (8, 9, 3.2), "side": (0, 75, 5), "q": (34, 26, 7), "rear": (-30, 22, 8), "cut": (-2, 14, 4.5), "front": (32, -14, 3)}[view]
tgt = {"close": (8, 0, 3.0), "side": (0, 0, 3), "q": (0, 0, 3), "rear": (-12, 0, 4), "cut": (-2, 0, 2.3), "front": (6, 0, 3)}[view]
cam.location = pos; C.look_at(cam, mathutils.Vector(tgt))
sc.frame_set(1)
for ob in bpy.data.objects:
    if "decal" in ob.name or "fus" in ob.name: print("OBJ", ob.name, len(ob.data.polygons), tuple(round(v,1) for v in ob.matrix_world.translation), [m.name for m in ob.data.materials])
sc.render.filepath = os.path.join(o["out"], f"dc9_{view}.png")
bpy.ops.render.render(write_still=True)
