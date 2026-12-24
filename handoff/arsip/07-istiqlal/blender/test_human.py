import bpy, sys, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_human as H
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
args0 = dict(a.split("=") for a in sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else {}
who = args0.get("who","soekarno")
if who=="soekarno":
    arm, parts = H.build_person("soekarno", age=54, weight=0.55, tone=(0.30, 0.175, 0.105), height=1.72, peci=True, outfit="suit", suit_color=(0.34,0.31,0.24), shirt_color=(0.6,0.59,0.56), tie=True)
elif who=="soeharto":
    arm, parts = H.build_person("soeharto", age=57, weight=0.6, tone=(0.30, 0.18, 0.11), height=1.70, peci=True, outfit="suit", suit_color=(0.03,0.03,0.035), shirt_color=(0.6,0.6,0.58), tie=True)
else:
    arm, parts = H.build_person("silaban", age=43, weight=0.5, tone=(0.28, 0.165, 0.10), height=1.68, hair="black", glasses=True, outfit="checked", shirt_color=(0.33,0.32,0.29), trouser_color=(0.05,0.05,0.055))
H.relax_arms(arm)
print("axes", arm.get("arm_axes_L"), arm.get("arm_axes_R"))
print("parts", [p.name for p in parts])
for b in ("upperarm01.L","upperarm01.R","lowerarm01.L","clavicle.L"):
    pb=arm.data.bones[b]; print(b, tuple(round(x,3) for x in pb.head_local), tuple(round(x,3) for x in pb.tail_local))
args = dict(a.split("=") for a in sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else {}
ua = float(args.get("ua", 0)); ax = args.get("ax","z")
rot = {"x":(ua,0,0),"y":(0,ua,0),"z":(0,0,ua)}[ax]
neg = tuple(-r for r in rot) if ax!="x" else rot

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.55,0.62,0.75,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun","SUN")); sc.collection.objects.link(sun)
sun.data.energy=3.5; sun.rotation_euler=(math.radians(50),0,math.radians(30))
bpy.ops.mesh.primitive_plane_add(size=20); fl=bpy.context.object; m=bpy.data.materials.new("fl"); m.use_nodes=True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.25,0.24,0.22,1); fl.data.materials.append(m)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
view = args.get("view","full")
if view=="full":
    cam.location=(1.3,-4.2,1.1); cam.data.lens=50
    tgt=Vector((0,0,0.9))
else:
    cam.location=(float(args.get("cx",0.35)),-1.1,1.6); cam.data.lens=60; tgt=Vector((0,0,1.58))
d=tgt-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
sc.render.engine="CYCLES"; sc.cycles.samples=int(args.get("spp",24)); sc.cycles.use_denoising=True
sc.render.resolution_x=540; sc.render.resolution_y=960; sc.render.resolution_percentage=100
sc.view_settings.view_transform="AgX"
sc.render.filepath=args.get("out","/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/h_test.png")
bpy.ops.render.render(write_still=True)
