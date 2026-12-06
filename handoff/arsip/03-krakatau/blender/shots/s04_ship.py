"""S4 (11.88-18.53 s): an 1880s steamer at sea, ~64 km from Krakatau. The eruption column stands on the horizon;
the blast front arrives: a dark gust line races across the water, the ship shudders. Units: metres."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, lib, ship, islands

SHOT = "s04_ship"
F0, F1 = 1, 161
T0 = 11.88
fr_at = lambda t: int(round(1 + (t - T0) * 24))
HIT = fr_at(14.1)
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=96, samples_preview=16, vol_step=2.0)
lib.sky(sc, elev=34, rot=140, strength=0.11, aerosol=1.3)
lib.sun(elev=34, rot=140, energy=2.8, color=(1, 0.9, 0.8))
sea = lib.ocean("Sea", 600, 300, res=12, choppy=1.2, wave_scale=1.4, f0=F0, f1=F1, wind=11, repeat=4)
sea.location = (-600, -600, 0)
sm = lib.sea_material(deep=(0.006, 0.03, 0.045), wave_scale=0.9, bump=0.18)
lib.link(sea, sm)
far = lib.plane("FarSea", 400000, -0.3); lib.link(far, lib.principled("FarSeaMat", (0.006, 0.03, 0.045), rough=0.24))
s = ship.build(loc=(0, 0, 0), rot_z=math.radians(200))
# gentle pitch/roll, then a shudder when the blast passes
rnd = random.Random(1)
for f in range(F0, F1 + 1, 3):
    t = f / 24
    sh = 0.0
    if HIT <= f < HIT + 30:
        sh = 0.012 * (1 - (f - HIT) / 30) * (1 if (f // 3) % 2 else -1)
    s.rotation_euler = (0.03 * math.sin(t * 0.9) + sh, 0.012 * math.sin(t * 0.7 + 1), math.radians(200))
    s.location = (math.cos(math.radians(200)) * f * 0.25, math.sin(math.radians(200)) * f * 0.25, 0.35 * math.sin(t * 0.8))
    s.keyframe_insert("rotation_euler", frame=f); s.keyframe_insert("location", frame=f)
lib.smooth(s)
# Krakatau column on the horizon, ~60 km away, towering (it reached 30+ km)
col = lib.puff_material("FarColumn", color=(0.42, 0.39, 0.35), density=0.0022, noise_scale=1.8, edge=0.45, f0=F0, f1=F1, churn=0.06)
CX, CY = 64000 * math.cos(math.radians(35)) - 150, 64000 * math.sin(math.radians(35)) - 150
for i in range(16):
    t = i / 15
    lib.puff(f"fc{i}", (CX + rnd.uniform(-1200, 1200), CY + rnd.uniform(-1200, 1200), 400 + t * 21000),
             3000 + t * 3800 + rnd.uniform(-500, 500), col)
# umbrella spreading at ~25 km
for i in range(9):
    a = i / 9 * 2 * math.pi
    lib.puff(f"fu{i}", (CX + 7000 * math.cos(a), CY + 7000 * math.sin(a), 24500 + rnd.uniform(-1500, 1500)),
             6500 + rnd.uniform(-800, 800), col)
islands.haze(sc, density=0.0000035, color=(0.75, 0.75, 0.72), size=300000, height=30000)
# blast gust line: a band of roughened, darker water racing toward the ship
nt = sm.node_tree; n, l = nt.nodes, nt.links
tc = n.new("ShaderNodeTexCoord")
geo = n.new("ShaderNodeNewGeometry")
dirv = n.new("ShaderNodeVectorMath"); dirv.operation = "DOT_PRODUCT"; dirv.inputs[1].default_value = (0.87, 0.5, 0)
l.new(geo.outputs["Position"], dirv.inputs[0])
off = n.new("ShaderNodeMath"); off.operation = "SUBTRACT"; l.new(dirv.outputs["Value"], off.inputs[0])
lib.key_value(off.inputs[1], [(F0, -2600.0), (HIT, 0.0), (F1, 1600.0)], interp="LINEAR")
band = n.new("ShaderNodeMapRange"); band.interpolation_type = "SMOOTHSTEP"
band.inputs[1].default_value = -60; band.inputs[2].default_value = 0; band.inputs[3].default_value = 0; band.inputs[4].default_value = 1
l.new(off.outputs[0], band.inputs[0])
band2 = n.new("ShaderNodeMapRange"); band2.inputs[1].default_value = 0; band2.inputs[2].default_value = 220; band2.inputs[3].default_value = 1; band2.inputs[4].default_value = 0.3
l.new(off.outputs[0], band2.inputs[0])
g = n.new("ShaderNodeMath"); g.operation = "MULTIPLY"; l.new(band.outputs[0], g.inputs[0]); l.new(band2.outputs[0], g.inputs[1])
b = n["Principled BSDF"]
rough = n.new("ShaderNodeMapRange"); rough.inputs[3].default_value = 0.17; rough.inputs[4].default_value = 0.45
l.new(g.outputs[0], rough.inputs[0]); l.new(rough.outputs[0], b.inputs["Roughness"])
cam, tgt = lib.camera(lens=32, clip_end=400000)
cam.data.clip_start = 0.5
lib.key_path(cam, [(F0, (-108, -108, 10)), (HIT, (-104, -101, 10)), (F1, (-108, -90, 11))])
keys = [(F0, (1, -19, 26)), (HIT, (-1, -20, 26))]
for i, df in enumerate(range(1, 16, 2)):
    a = 0.8 * (1 - i / 8)
    keys.append((HIT + df, (-1 + rnd.uniform(-a, a), -20 + rnd.uniform(-a, a), 26 + rnd.uniform(-a, a))))
keys.append((F1, (-5, -22, 27)))
lib.key_path(tgt, keys)
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
