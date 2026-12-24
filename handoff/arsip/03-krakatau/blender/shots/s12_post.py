"""S12 (75.62-83.08 s): the Pasauran observation post today. A helicorder drum slowly turns, its pen writing
tremors line after line; a monitor shows live traces; through the window, Anak Krakatau on the horizon. Metres."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, lib, gauge, village, islands

SHOT = "s12_post"
F0, F1 = 1, 180
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=128, samples_preview=24, vol_step=2.0)
lib.sky(sc, elev=25, rot=200, strength=0.16, aerosol=1.6)
lib.sun(elev=25, rot=200, energy=3.0)
D = os.path.join(lib.HERE, "data")


def seismo_paper(path, W=4096, H=2048, lines=40, seed=1):
    from PIL import Image, ImageDraw
    rs = np.random.RandomState(seed)
    im = Image.new("RGB", (W, H), (238, 236, 228)); d = ImageDraw.Draw(im)
    for i in range(lines):
        y0 = 70 + i * (H - 140) / lines
        n = rs.randn(W) * 5.0
        n = np.convolve(n, np.ones(3) / 3, mode="same")
        # a few local events (volcanic tremor / VA quakes)
        for _ in range(rs.randint(0, 3)):
            c = rs.randint(200, W - 200); a = rs.uniform(14, 30)
            env = np.exp(-np.maximum(np.arange(W) - c, 0) / rs.uniform(30, 90)) * (np.arange(W) >= c)
            n += env * a * np.sin(np.arange(W) * rs.uniform(0.6, 1.2))
        pts = [(x, y0 + n[x]) for x in range(0, W, 2)]
        d.line(pts, fill=(25, 30, 80) if i % 4 else (120, 20, 20), width=4)
    for x in range(0, W, W // 30):
        d.line([(x, 40), (x, 52)], fill=(90, 90, 90), width=2)
    im.save(path)


def screen_tex(path, W=1600, H=1000, seed=3):
    from PIL import Image, ImageDraw, ImageFont
    rs = np.random.RandomState(seed)
    im = Image.new("RGB", (W, H), (8, 10, 14)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 22)
    names = ["AKKR  BHZ", "AKSI  EHZ", "AKRK  EHZ", "AKLP  EHZ", "AKSL  BHZ", "PSRN  EHZ"]
    for i, nm in enumerate(names):
        y0 = 90 + i * 150
        d.line([(160, y0), (W - 20, y0)], fill=(30, 40, 50), width=1)
        n = rs.randn(W) * 3
        n = np.convolve(n, np.ones(4) / 4, mode="same")
        c = 1000 + i * 15
        n += np.exp(-np.maximum(np.arange(W) - c, 0) / 60) * (np.arange(W) >= c) * 40 * np.sin(np.arange(W) * 0.9)
        d.line([(x, y0 + n[x]) for x in range(160, W - 20)], fill=(90, 220, 120), width=2)
        d.text((14, y0 - 12), nm, fill=(170, 180, 190), font=f)
    d.text((14, 18), "SEISMIK  LIVE  |  UTC+7", fill=(200, 205, 210), font=f)
    im.save(path)


paper = os.path.join(D, "helicorder.png"); seismo_paper(paper)
scr = os.path.join(D, "screen.png"); screen_tex(scr)

# room: walls (painted plaster), floor, a window opening
plaster, pn, pl = lib.mat("Plaster")
pb = pn["Principled BSDF"]; pb.inputs["Roughness"].default_value = 0.9
ptc = pn.new("ShaderNodeTexCoord"); pnz = pn.new("ShaderNodeTexNoise"); pnz.inputs["Scale"].default_value = 3; pnz.inputs["Detail"].default_value = 10
pl.new(ptc.outputs["Object"], pnz.inputs["Vector"])
pvr = pn.new("ShaderNodeValToRGB"); pvr.color_ramp.elements[0].color = (0.32, 0.33, 0.3, 1); pvr.color_ramp.elements[1].color = (0.42, 0.43, 0.4, 1)
pl.new(pnz.outputs["Fac"], pvr.inputs[0]); pl.new(pvr.outputs[0], pb.inputs["Base Color"])
# back wall with window hole (built from 4 boxes)
WX0, WX1, WZ0, WZ1 = -0.9, 0.9, 1.05, 2.25
village.box("wallL", (2.0, 0.2, 3.0), (WX0 - 1.0, 2.0, 1.5), plaster)
village.box("wallR", (2.0, 0.2, 3.0), (WX1 + 1.0, 2.0, 1.5), plaster)
village.box("wallB", (WX1 - WX0, 0.2, WZ0), (0, 2.0, WZ0 / 2), plaster)
village.box("wallT", (WX1 - WX0, 0.2, 3.0 - WZ1), (0, 2.0, (3.0 + WZ1) / 2), plaster)
frame = lib.principled("WinFrame", (0.6, 0.6, 0.58), rough=0.4)
for x in (WX0, 0, WX1):
    village.box(f"wf{x}", (0.05, 0.08, WZ1 - WZ0), (x, 1.92, (WZ0 + WZ1) / 2), frame)
for z in (WZ0, WZ1):
    village.box(f"wh{z}", (WX1 - WX0, 0.08, 0.05), (0, 1.92, z), frame)
floor = lib.principled("Floor", (0.12, 0.11, 0.1), rough=0.5)
village.box("floor", (6, 6, 0.05), (0, 0, -0.025), floor)
village.box("ceil", (6, 6, 0.05), (0, 0, 3.0), plaster)
village.box("wallSide", (0.2, 6, 3), (-2.9, 0, 1.5), plaster)
# desk
wood = village.wood_mat("Desk", (0.12, 0.075, 0.04), world=True)
village.box("desk", (2.4, 0.9, 0.05), (0, 1.2, 0.76), wood, bevel=0.01)
for x in (-1.1, 1.1):
    village.box(f"leg{x}", (0.06, 0.8, 0.74), (x, 1.2, 0.37), wood)
# helicorder: drum (axis X) on a metal base
H_R, H_L = 0.1, 0.48
pm, n, l = lib.mat("Paper")
b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.75
tex = n.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(paper)
tc = n.new("ShaderNodeTexCoord"); l.new(tc.outputs["UV"], tex.inputs["Vector"]); l.new(tex.outputs["Color"], b.inputs["Base Color"])
drum = gauge.cyl("HeliDrum", H_R, H_L, (-0.35, 1.25, 0.95), pm, (0, math.radians(90), 0), verts=128)
me = drum.data
for poly in me.polygons:
    for li in poly.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        u = (math.atan2(co.y, co.x) / math.tau) % 1.0
        me.uv_layers.active.data[li].uv = (u, co.z / H_L + 0.5)
steel = lib.principled("Steel", (0.5, 0.5, 0.52), rough=0.3, metal=1.0)
grey = lib.principled("Housing", (0.08, 0.09, 0.1), rough=0.45)
village.box("heliBase", (0.7, 0.32, 0.12), (-0.35, 1.25, 0.84), grey, bevel=0.01)
for sx in (-1, 1):
    village.box(f"heliEnd{sx}", (0.03, 0.12, 0.2), (-0.35 + sx * (H_L / 2 + 0.03), 1.25, 0.92), grey)
gauge.cyl("rail", 0.008, 0.62, (-0.35, 1.14, 1.07), steel, (0, math.radians(90), 0), verts=16)
bpy.ops.object.empty_add(location=(-0.35, 1.14, 1.07)); car = bpy.context.object; car.name = "PenCarriage"
village.box("carriage", (0.035, 0.03, 0.03), (0, 0, 0), grey, car)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.002, depth=0.06, location=(0, 0.02, -0.03), rotation=(math.radians(50), 0, 0))
pen = bpy.context.object; lib.link(pen, steel); pen.parent = car
drum.rotation_euler = (0, math.radians(90), 0)
drum.keyframe_insert("rotation_euler", frame=F0)
drum.rotation_euler = (math.radians(-40), math.radians(90), 0)
drum.keyframe_insert("rotation_euler", frame=F1)
lib.linear(drum)
rnd = random.Random(5)
for f in range(F0, F1 + 1, 2):
    car.location = (-0.35 + 0.04 * f / F1 + 0.0, 1.14, 1.07)
    pen.location = (0, 0.02 + 0.004 * math.sin(f * 1.7) * (3 if 110 < f < 140 else 1), -0.03)
    pen.keyframe_insert("location", frame=f); car.keyframe_insert("location", frame=f)
# monitor
village.box("monStand", (0.08, 0.08, 0.25), (0.55, 1.35, 0.9), grey)
village.box("monitor", (0.62, 0.04, 0.38), (0.55, 1.33, 1.15), grey, bevel=0.005)
sm, sn, sl = lib.mat("Screen")
sb = sn["Principled BSDF"]; sb.inputs["Base Color"].default_value = (0, 0, 0, 1); sb.inputs["Roughness"].default_value = 0.15
st = sn.new("ShaderNodeTexImage"); st.image = bpy.data.images.load(scr)
stc = sn.new("ShaderNodeTexCoord"); smp = sn.new("ShaderNodeMapping")
sl.new(stc.outputs["UV"], smp.inputs["Vector"]); sl.new(smp.outputs[0], st.inputs["Vector"])
lib.key_value(smp.inputs["Location"], [(F0, (0, 0, 0)), (F1, (0.25, 0, 0))], interp="LINEAR") if False else None
smp.inputs["Location"].default_value = (0, 0, 0); smp.inputs["Location"].keyframe_insert("default_value", frame=F0)
smp.inputs["Location"].default_value = (0.25, 0, 0); smp.inputs["Location"].keyframe_insert("default_value", frame=F1)
sl.new(st.outputs["Color"], sb.inputs["Emission Color"]); sb.inputs["Emission Strength"].default_value = 1.2
me2 = bpy.data.meshes.new("scr"); me2.from_pydata([(-0.29, 0, -0.17), (0.29, 0, -0.17), (0.29, 0, 0.17), (-0.29, 0, 0.17)], [], [(0, 1, 2, 3)]); me2.update()
uv = me2.uv_layers.new()
for i, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
    uv.data[i].uv = (u, v)
scro = bpy.data.objects.new("ScreenFace", me2); sc.collection.objects.link(scro); scro.location = (0.55, 1.309, 1.15); lib.link(scro, sm)
# outside: sea and Anak Krakatau ~40 km away (real terrain, scaled to metres)
sea = lib.plane("SeaOut", 400000, 0); sea.location = (0, 150000, 0)
lib.link(sea, lib.principled("SeaOutMat", (0.01, 0.035, 0.05), rough=0.12))
isl = islands.build(keys=("anak",), nx=420)
isl.data.shape_keys.key_blocks["anak"].value = 1.0
isl.scale = (10, 10, 10); isl.location = (-1500 * 10 * 0 - (islands.ANAK[0] * 10) + 3000, 40000 - islands.ANAK[1] * 10, -2)
plume = lib.puff_material("FarPlume", color=(0.5, 0.48, 0.45), density=0.004, noise_scale=2, edge=0.45, f0=F0, f1=F1, churn=0.1)
for i in range(5):
    lib.puff(f"fp{i}", (3000 + i * 260, 40000 + i * 80, 450 + i * 200), 260 + i * 90, plume)
islands.haze(sc, density=0.0000045, color=(0.75, 0.8, 0.9), size=200000, height=3000, center=(0, 40000))
# interior light: soft daylight through the window + a desk lamp
L = bpy.data.lights.new("Window", "AREA"); L.size = 1.8; L.energy = 45; L.color = (0.9, 0.95, 1.0)
o = bpy.data.objects.new("Window", L); sc.collection.objects.link(o); o.location = (0, 1.85, 1.65); o.rotation_euler = (math.radians(-90), 0, 0)
L2 = bpy.data.lights.new("Fill", "AREA"); L2.size = 2.5; L2.energy = 25; L2.color = (1.0, 0.92, 0.82)
o2 = bpy.data.objects.new("Fill", L2); sc.collection.objects.link(o2); o2.location = (0.5, -1.2, 2.6); o2.rotation_euler = (math.radians(35), 0, 0)
cam, tgt = lib.camera(lens=24, clip_end=200000)
cam.data.clip_start = 0.05
lib.key_path(cam, [(F0, (-0.85, -0.25, 1.42)), (F1, (-0.65, -0.1, 1.4))])
lib.key_path(tgt, [(F0, (-0.05, 1.3, 1.05)), (100, (0.05, 1.5, 1.15)), (F1, (0.15, 2.5, 1.45))])
cam.data.dof.use_dof = False; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 11
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
