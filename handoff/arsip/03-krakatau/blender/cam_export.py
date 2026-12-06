"""Run a shot DRY and dump per-frame camera (pos, look point, vertical fov) + lights as JSON for three.js.
three coords: (x, z, -y). usage: python cam_export.py <shot.py> <out_name>"""
import sys, os, runpy, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["DRY"] = "1"
shot, out = sys.argv[1], sys.argv[2]
sys.argv = [shot, "preview", "1"]
G = runpy.run_path(os.path.join(HERE, "shots", shot), run_name="__main__")
import bpy
from mathutils import Vector
sc = bpy.context.scene
bpy.app.handlers.frame_change_pre.clear()
t3 = lambda v: [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]
cam = sc.camera
frames = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f)
    m = cam.matrix_world
    pos = m.translation
    fwd = (m.to_3x3() @ Vector((0, 0, -1))).normalized()
    up = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    d = cam.data
    fov = 2 * math.atan(d.sensor_width / 2 / d.lens)  # AUTO fit: larger (vertical) side
    frames.append({"p": t3(pos), "l": t3(pos + fwd * 10), "u": t3(up), "fov": round(math.degrees(fov), 3)})
lights = []
sc.frame_set(sc.frame_start)
for o in sc.objects:
    if o.type != "LIGHT":
        continue
    L = o.data
    dirv = (o.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
    lights.append({"name": o.name, "type": L.type, "pos": t3(o.matrix_world.translation), "dir": t3(dirv),
                   "energy": L.energy, "color": list(L.color), "size": getattr(L, "size", 0), "spot": getattr(L, "spot_size", 0)})
world = None
if sc.world and sc.world.use_nodes:
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        world = {"color": list(bg.inputs["Color"].default_value)[:3], "strength": bg.inputs["Strength"].default_value}
dst = os.path.join(os.path.dirname(HERE), "video", "public", "k3d", f"cam_{out}.json")
json.dump({"f0": sc.frame_start, "frames": frames, "lights": lights, "world": world}, open(dst, "w"))
print("wrote", dst, len(frames), "frames,", len(lights), "lights")
