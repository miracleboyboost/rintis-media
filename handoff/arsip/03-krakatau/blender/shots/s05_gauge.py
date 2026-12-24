"""S5 (18.53-27.35 s): Batavia gasworks, 160 km away. A brass pressure gauge on an iron pipe; at 'loncat' (23.57 s)
the needle slams to the stop and shudders. Units: metres."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, gauge

SHOT = "s05_gauge"
F0, F1 = 1, 214
T0 = 18.53
fr_at = lambda t: int(round(1 + (t - T0) * 24))
JUMP = fr_at(23.57)
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=128, samples_preview=24, vol_step=1.0)
w = sc.world or bpy.data.worlds.new("World"); sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.03, 0.025, 0.02, 1); bg.inputs["Strength"].default_value = 1.0

piv, parts = gauge.build(os.path.join(lib.HERE, "data", "dial.png"))
gauge.brick_wall(size=(3.0, 2.2), y=0.16)

# window light from upper left (warm daylight), dim cool fill from right, rim from behind-top
def area(name, loc, rot, size, energy, color):
    L = bpy.data.lights.new(name, "AREA"); L.size = size; L.energy = energy; L.color = color
    o = bpy.data.objects.new(name, L); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return o
key = area("Key", (-1.3, -0.9, 0.9), (math.radians(55), 0, math.radians(-55)), 1.8, 120, (1.0, 0.88, 0.72))
fill = area("Fill", (0.9, -0.8, 0.0), (math.radians(80), 0, math.radians(48)), 1.2, 14, (0.75, 0.85, 1.0))
rim = area("Rim", (0.25, 0.05, 0.6), (math.radians(-30), 0, 0), 0.3, 20, (1.0, 0.9, 0.8))

# needle motion
rnd = random.Random(4)
gauge.set_needle(piv, F0, 0.18)
for f in range(F0 + 6, JUMP - 10, 6):
    gauge.set_needle(piv, f, 0.18 + rnd.uniform(-0.004, 0.004))
gauge.set_needle(piv, JUMP - 2, 0.185)
seq = [(0, 0.19), (2, 0.86), (3, 1.0), (5, 0.93), (7, 0.99), (9, 0.95), (12, 0.98), (16, 0.955), (22, 0.97), (30, 0.92),
       (44, 0.78), (60, 0.55), (76, 0.38), (92, 0.29)]
for df, v in seq:
    if JUMP + df <= F1:
        gauge.set_needle(piv, JUMP + df, v)
for fc in lib.fcurves(piv.animation_data.action):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

cam, tgt = lib.camera(lens=50, clip_end=50)
c0, c1 = (0.12, -0.78, 0.06), (0.05, -0.47, 0.02)
keys = [(F0, c0), (JUMP - 1, (0.08, -0.6, 0.04))]
# shake after the jump
for i, df in enumerate(range(0, 14, 2)):
    a = 0.012 * (1 - i / 7)
    keys.append((JUMP + df, (0.08 + rnd.uniform(-a, a), -0.6 + rnd.uniform(-a, a) * 0.5, 0.04 + rnd.uniform(-a, a))))
keys.append((F1, c1))
lib.key_path(cam, keys)
lib.key_path(tgt, [(F0, (0.0, 0, -0.02)), (F1, (0.0, 0, 0.0))])
cam.data.dof.use_dof = False
cam.data.dof.focus_object = piv
cam.data.dof.aperture_fstop = 8.0   # mild, background bricks stay readable

if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
