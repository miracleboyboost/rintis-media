"""Bake volumetric ash-puff sprites for the Remotion/three.js scenes.
One sheet of 4x2 puffs (each cell 512 px), rendered 5 times with a single sun from Left/Right/Top/Front/Back
(black world, transparent film). In three.js the passes are blended by the scene's sun direction (6-way lighting),
so the Cycles-quality cauliflower shading follows any sun position.
Output: video/public/k3d/smoke_<pass>.png  (RGBA: rgb = light, a = coverage)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib

OUT = os.path.join(os.path.dirname(lib.HERE), "video", "public", "k3d")
os.makedirs(OUT, exist_ok=True)
CELL, COLS, ROWS = 1.75, 4, 2
PX = int(os.environ.get("CELLPX", "512"))
SAMPLES = int(os.environ.get("SAMPLES", "48"))

sc = lib.reset()
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
sc.cycles.volume_step_rate = 0.5
sc.cycles.volume_max_steps = 512
sc.cycles.volume_bounces = 2
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = PX * COLS, PX * ROWS
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "16"
sc.view_settings.view_transform = "Standard"
w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0

# neutral white albedo: colour is applied in three.js
m = lib.puff_material("SpriteAsh", color=(0.8, 0.8, 0.8), density=3.2, noise_scale=2.6, edge=0.65, fine=0.26, f0=1, f1=2, churn=0.0)
rnd = random.Random(5)
for i in range(COLS * ROWS):
    cx = (i % COLS - (COLS - 1) / 2) * CELL
    cz = ((ROWS - 1) / 2 - i // COLS) * CELL
    lib.puff(f"p{i}", (cx, i * 3.0, cz), 1.0, m)   # distinct depth: no puff shadows another
    o = bpy.context.object
    o.rotation_euler = (rnd.uniform(0, math.tau), rnd.uniform(0, math.tau), rnd.uniform(0, math.tau))
    o.scale = (rnd.uniform(0.95, 1.05), rnd.uniform(0.95, 1.05), rnd.uniform(0.9, 1.0))

cam_d = bpy.data.cameras.new("Cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = CELL * COLS
cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam)
cam.location = (0, -40, 0); cam_d.clip_end = 200; cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam

L = bpy.data.lights.new("Sun", "SUN"); L.energy = 3.0; L.angle = math.radians(2)
sun = bpy.data.objects.new("Sun", L); sc.collection.objects.link(sun)
# sun object points along its local -Z; set rotation so light travels FROM the named side
DIRS = {"L": (-1, 0, 0), "R": (1, 0, 0), "T": (0, 0, 1), "F": (0, -1, 0), "B": (0, 1, 0)}
import mathutils
passes = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(DIRS)
for k in passes:
    d = mathutils.Vector(DIRS[k])           # direction towards the light
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"smoke_{k}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath, flush=True)
