# Blender speed test (Eevee vs Cycles) for Kisah dari Bumi.
# usage: blender -b -P blender_test.py -- <EEVEE|CYCLES> <frames> <outdir>
import math
import sys
import time

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ENGINE = (argv[0] if argv else "EEVEE").upper()
FRAMES = int(argv[1]) if len(argv) > 1 else 48
OUT = argv[2] if len(argv) > 2 else "/content/out"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92
sc.render.filepath = OUT + "/f_"
sc.view_settings.view_transform = "AgX"

# --- render engine
if ENGINE == "CYCLES":
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                break
        except Exception:
            pass
    for d in prefs.devices:
        d.use = d.type != "CPU"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    print("CYCLES devices:", [(d.name, d.type, d.use) for d in prefs.devices])
else:
    names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in names else "BLENDER_EEVEE"
    print("EEVEE engine:", sc.render.engine)

# --- world: physical sky (blue, no white haze)
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
nt = world.node_tree
sky = nt.nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_elevation = math.radians(25)
sky.sun_rotation = math.radians(210)
sky.air_density = 1.0
sky.dust_density = 0.3
nt.links.new(sky.outputs["Color"], nt.nodes["Background"].inputs["Color"])
nt.nodes["Background"].inputs["Strength"].default_value = 0.35

# --- sun
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = math.radians(1.0)
sun.rotation_euler = (math.radians(65), 0, math.radians(210))
sc.collection.objects.link(sun)


def mat(name, color, rough=0.5, metal=0.0, noise=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if noise:
        n = m.node_tree.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 40
        r = m.node_tree.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (color[0] * (1 - noise), color[1] * (1 - noise), color[2] * (1 - noise), 1)
        r.color_ramp.elements[1].color = (*color, 1)
        m.node_tree.links.new(n.outputs["Fac"], r.inputs["Fac"])
        m.node_tree.links.new(r.outputs["Color"], b.inputs["Base Color"])
    return m


# --- ground: grass with a concrete strip
bpy.ops.mesh.primitive_plane_add(size=2000)
bpy.context.object.data.materials.append(mat("Grass", (0.16, 0.23, 0.07), 0.95, noise=0.45))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.02))
strip = bpy.context.object
strip.scale = (30, 600, 1)
strip.data.materials.append(mat("Concrete", (0.36, 0.35, 0.32), 0.9, noise=0.25))

# --- a jet-sized object cluster: fuselage, wings, tail (simple stand-in, ~48 m long)
paint = mat("Paint", (0.75, 0.75, 0.73), 0.35)
red = mat("Red", (0.45, 0.08, 0.05), 0.4)
bpy.ops.mesh.primitive_cylinder_add(radius=2.5, depth=44, location=(0, 0, 5), rotation=(math.radians(90), 0, 0), vertices=64)
bpy.context.object.data.materials.append(paint)
bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_cube_add(location=(0, 2, 3.8))
w = bpy.context.object
w.scale = (24, 4, 0.35)
w.data.materials.append(paint)
bpy.ops.mesh.primitive_cube_add(location=(0, -19, 10))
t = bpy.context.object
t.scale = (0.3, 3.5, 5)
t.data.materials.append(red)

# --- crowd + cars for scene complexity
car = mat("Car", (0.3, 0.05, 0.04), 0.3, 0.4)
for i in range(60):
    x = (-1 if i % 2 else 1) * (40 + (i * 7) % 15)
    y = -80 - i * 6
    bpy.ops.mesh.primitive_cube_add(location=(x, y, 0.8))
    c = bpy.context.object
    c.scale = (0.9, 2.3, 0.7)
    c.data.materials.append(car)
person = mat("Shirt", (0.2, 0.25, 0.5), 0.8)
for i in range(300):
    x = (-1 if i % 2 else 1) * (33 + (i * 13) % 20)
    y = -60 - (i * 37) % 380
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=1.75, location=(x, y, 0.88), vertices=10)
    bpy.context.object.data.materials.append(person)

# --- camera: portrait, slow dolly
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.lens = 35
sc.collection.objects.link(cam)
sc.camera = cam
tgt = bpy.data.objects.new("Target", None)
tgt.location = (0, 0, 4)
sc.collection.objects.link(tgt)
con = cam.constraints.new("TRACK_TO")
con.target = tgt
con.track_axis, con.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
cam.location = (-55, 70, 9)
cam.keyframe_insert("location", frame=1)
cam.location = (-48, 58, 7)
cam.keyframe_insert("location", frame=FRAMES)

t0 = time.time()
bpy.ops.render.render(animation=True)
dt = time.time() - t0
per = dt / FRAMES
print(f"RESULT {ENGINE}: {FRAMES} frames in {dt:.1f} s = {per:.2f} s/frame")
print(f"RESULT {ENGINE}: video 2 menit (2880 frame) ~ {per * 2880 / 3600:.2f} jam; 30 video/bulan ~ {per * 2880 * 30 / 3600:.0f} jam")
