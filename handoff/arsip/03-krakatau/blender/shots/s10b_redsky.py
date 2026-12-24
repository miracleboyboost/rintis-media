"""S10b (61.10-68.71 s): November 1883, an American town at dusk. The western sky glows a deep, unnatural red
(Krakatau aerosols). A steam fire engine stands ready outside the firehouse; its boiler smokes. Units: metres."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, lib, village, gauge

SHOT = "s10b_redsky"
F0, F1 = 1, 184
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=128, samples_preview=24, vol_step=1.0)
rnd = random.Random(3)

# ---------------- sky: Nishita just after sunset, heavy aerosol, then pushed into deep red
w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
nt = w.node_tree; n, l = nt.nodes, nt.links
sky = n.new("ShaderNodeTexSky")
for k in ("NISHITA", "MULTIPLE_SCATTERING"):
    try:
        sky.sky_type = k; break
    except Exception:
        pass
sky.sun_elevation = math.radians(-1.5); sky.sun_rotation = math.radians(90)
for a, v in (("aerosol_density", 8.0), ("dust_density", 8.0), ("air_density", 1.6), ("ozone_density", 0.3)):
    if hasattr(sky, a):
        setattr(sky, a, v)
if hasattr(sky, "sun_disc"):
    sky.sun_disc = False
# height gradient: red near horizon, dark purple-grey above
tc = n.new("ShaderNodeTexCoord")
sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sep.inputs[0])
ramp = n.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.9, 0.12, 0.02, 1)
e = ramp.color_ramp.elements.new(0.12); e.color = (0.55, 0.06, 0.03, 1)
e = ramp.color_ramp.elements.new(0.35); e.color = (0.12, 0.03, 0.04, 1)
ramp.color_ramp.elements[1].position = 1.0; ramp.color_ramp.elements[1].color = (0.02, 0.015, 0.03, 1)
l.new(sep.outputs[2], ramp.inputs[0])
# brighter towards the west (+Y here)
dirn = n.new("ShaderNodeVectorMath"); dirn.operation = "DOT_PRODUCT"; dirn.inputs[1].default_value = (0, 1, 0)
l.new(tc.outputs["Generated"], dirn.inputs[0])
wm = n.new("ShaderNodeMapRange"); wm.inputs[1].default_value = -0.5; wm.inputs[2].default_value = 1.0; wm.inputs[3].default_value = 0.25; wm.inputs[4].default_value = 1.4
l.new(dirn.outputs["Value"], wm.inputs[0])
mul = n.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
l.new(ramp.outputs[0], mul.inputs[6]); l.new(sky.outputs[0], mul.inputs[7])
bright = n.new("ShaderNodeVectorMath"); bright.operation = "SCALE"
l.new(mul.outputs[2], bright.inputs[0]); l.new(wm.outputs[0], bright.inputs["Scale"])
# stratiform cloud streaks lit from below
cn = n.new("ShaderNodeTexNoise"); cn.inputs["Scale"].default_value = 3.0; cn.inputs["Detail"].default_value = 10; cn.inputs["Roughness"].default_value = 0.6
mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.6, 1.0, 9.0)
l.new(tc.outputs["Generated"], mp.inputs["Vector"]); l.new(mp.outputs[0], cn.inputs["Vector"])
cr = n.new("ShaderNodeMapRange"); cr.inputs[1].default_value = 0.52; cr.inputs[2].default_value = 0.66
l.new(cn.outputs["Fac"], cr.inputs[0])
band = n.new("ShaderNodeMapRange"); band.inputs[1].default_value = 0.04; band.inputs[2].default_value = 0.3; band.inputs[3].default_value = 1; band.inputs[4].default_value = 0
l.new(sep.outputs[2], band.inputs[0])
cm = n.new("ShaderNodeMath"); cm.operation = "MULTIPLY"; l.new(cr.outputs[0], cm.inputs[0]); l.new(band.outputs[0], cm.inputs[1])
cmix = n.new("ShaderNodeMix"); cmix.data_type = "RGBA"
l.new(cm.outputs[0], cmix.inputs[0]); l.new(bright.outputs[0], cmix.inputs[6]); cmix.inputs[7].default_value = (1.4, 0.32, 0.06, 1)
bg = n["Background"]; l.new(cmix.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
# low red key light from the west (scattered afterglow)
sun = lib.sun(elev=2, rot=90, energy=0.6, color=(1.0, 0.25, 0.06), angle=8)

# ---------------- street
stone, sn, sl = lib.mat("Cobbles")
sb = sn["Principled BSDF"]; sb.inputs["Roughness"].default_value = 0.55
stc = sn.new("ShaderNodeTexCoord")
vor = sn.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 5.5; vor.feature = "DISTANCE_TO_EDGE"
mpc = sn.new("ShaderNodeMapping"); mpc.inputs["Scale"].default_value = (1.0, 1.8, 1)
sl.new(stc.outputs["Object"], mpc.inputs["Vector"]); sl.new(mpc.outputs[0], vor.inputs["Vector"])
vr = sn.new("ShaderNodeMapRange"); vr.inputs[1].default_value = 0.0; vr.inputs[2].default_value = 0.08
sl.new(vor.outputs["Distance"], vr.inputs[0])
cc = sn.new("ShaderNodeMix"); cc.data_type = "RGBA"; cc.inputs[6].default_value = (0.01, 0.009, 0.008, 1); cc.inputs[7].default_value = (0.06, 0.055, 0.05, 1)
sl.new(vr.outputs[0], cc.inputs[0]); sl.new(cc.outputs[2], sb.inputs["Base Color"])
bp = sn.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.03
sl.new(vr.outputs[0], bp.inputs["Height"]); sl.new(bp.outputs[0], sb.inputs["Normal"])
st = lib.plane("Street", 1, 0); st.scale = (12, 400, 1); lib.link(st, stone)
side = lib.principled("Sidewalk", (0.05, 0.048, 0.045), rough=0.8)
for sx in (-1, 1):
    village.box(f"walk{sx}", (3.0, 400, 0.18), (sx * 7.5, 0, 0.09), side)

# ---------------- buildings: brick row houses with lit windows, cornices, chimneys
brick, bn, bl = lib.mat("FacadeBrick")
bb = bn["Principled BSDF"]; bb.inputs["Roughness"].default_value = 0.85
btc = bn.new("ShaderNodeTexCoord")
br = bn.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 14
br.inputs["Color1"].default_value = (0.12, 0.04, 0.025, 1); br.inputs["Color2"].default_value = (0.09, 0.035, 0.02, 1); br.inputs["Mortar"].default_value = (0.05, 0.045, 0.04, 1)
br.inputs["Mortar Size"].default_value = 0.012
geo = bn.new("ShaderNodeNewGeometry")
bl.new(geo.outputs["Position"], br.inputs["Vector"])
bl.new(br.outputs["Color"], bb.inputs["Base Color"])
bbp = bn.new("ShaderNodeBump"); bbp.inputs["Strength"].default_value = 0.4; bbp.inputs["Distance"].default_value = 0.01
bl.new(br.outputs["Fac"], bbp.inputs["Height"]); bl.new(bbp.outputs[0], bb.inputs["Normal"])
trim = lib.principled("Trim", (0.09, 0.085, 0.075), rough=0.7)
lit = lib.mat("LitWindow")[0]
ln_ = lit.node_tree.nodes["Principled BSDF"]
ln_.inputs["Base Color"].default_value = (0.05, 0.03, 0.01, 1)
ln_.inputs["Emission Color"].default_value = (1.0, 0.42, 0.12, 1); ln_.inputs["Emission Strength"].default_value = 0.55
dark = lib.principled("DarkWindow", (0.008, 0.008, 0.01), rough=0.08)
for sx in (-1, 1):
    y = -30.0
    while y < 260:
        wdt = rnd.uniform(7, 11); flo = rnd.choice([3, 3, 4, 4, 5]); fh = 3.6
        H = flo * fh + 0.8
        x = sx * (9 + 3.5)
        village.box(f"bld{sx}_{y:.0f}", (7, wdt - 0.1, H), (x, y + wdt / 2, H / 2), brick)
        village.box(f"cor{sx}_{y:.0f}", (7.6, wdt, 0.5), (x, y + wdt / 2, H + 0.1), trim, bevel=0.05)
        for c in range(rnd.randint(1, 2)):
            village.box(f"chim{sx}_{y:.0f}_{c}", (0.8, 1.2, 2.2), (x + rnd.uniform(-2, 2), y + rnd.uniform(1, wdt - 1), H + 1.1), brick)
        nwin = max(2, int(wdt / 2.6))
        for fl in range(flo):
            for k in range(nwin):
                wy = y + (k + 0.5) * wdt / nwin
                wz = 1.6 + fl * fh + (0.4 if fl else 0)
                face = x - sx * 3.5
                m = lit if rnd.random() < 0.35 else dark
                village.box(f"win{sx}_{y:.0f}_{fl}_{k}", (0.1, 1.05, 1.9), (face - sx * 0.02, wy, wz), m)
                village.box(f"sill{sx}_{y:.0f}_{fl}_{k}", (0.25, 1.35, 0.12), (face - sx * 0.08, wy, wz - 1.0), trim)
                village.box(f"lint{sx}_{y:.0f}_{fl}_{k}", (0.2, 1.35, 0.25), (face - sx * 0.06, wy, wz + 1.07), trim)
                # sash bars: one vertical, two horizontal (real 6-over-6 look), slightly proud of the glass
                village.box(f"mv{sx}_{y:.0f}_{fl}_{k}", (0.06, 0.05, 1.9), (face - sx * 0.08, wy, wz), trim)
                for hz in (-0.32, 0.32):
                    village.box(f"mh{sx}_{y:.0f}_{fl}_{k}_{hz}", (0.06, 1.05, 0.05), (face - sx * 0.08, wy, wz + hz), trim)
        y += wdt
# church spire far down the street
village.box("church", (14, 22, 14), (0, 300, 7), brick)
bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=3.2, depth=26, location=(0, 292, 14 + 13 + 8))
sp = bpy.context.object; lib.link(sp, trim)
village.box("tower", (6.5, 6.5, 16), (0, 292, 14 + 8), brick)

# ---------------- gas street lamps
lampglass = lib.mat("LampGlass")[0]
lg = lampglass.node_tree.nodes["Principled BSDF"]
lg.inputs["Base Color"].default_value = (0.2, 0.15, 0.08, 1); lg.inputs["Emission Color"].default_value = (1.0, 0.45, 0.12, 1); lg.inputs["Emission Strength"].default_value = 0.8
iron = gauge.iron("LampIron", rust=0.2)
for k in range(7):
    for sx in (-1, 1):
        ly = 4 + k * 22 + (11 if sx > 0 else 0)
        lx = sx * 6.3
        gauge.cyl(f"lpost{k}{sx}", 0.07, 3.2, (lx, ly, 1.6), iron, verts=16)
        village.box(f"lhead{k}{sx}", (0.45, 0.45, 0.6), (lx, ly, 3.5), lampglass)
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.42, depth=0.35, location=(lx, ly, 3.98), rotation=(0, 0, math.pi / 4))
        lib.link(bpy.context.object, iron)
        L = bpy.data.lights.new(f"gas{k}{sx}", "POINT"); L.energy = 60; L.color = (1.0, 0.6, 0.25); L.shadow_soft_size = 0.2
        o = bpy.data.objects.new(f"gas{k}{sx}", L); sc.collection.objects.link(o); o.location = (lx, ly, 3.5)

# ---------------- steam fire engine (c. 1880): vertical boiler, flared stack, big rear wheels, pump, lamps
eng = bpy.data.objects.new("Engine", None); sc.collection.objects.link(eng); eng.location = (2.2, 12, 0); eng.rotation_euler = (0, 0, math.radians(-8))
nickel = lib.principled("Nickel", (0.55, 0.55, 0.52), rough=0.18, metal=1.0)
brass = gauge.brass()
red = lib.principled("EngineRed", (0.28, 0.015, 0.01), rough=0.3)
red.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.6
blk = lib.principled("Black", (0.01, 0.01, 0.01), rough=0.5)


def part(o):
    o.parent = eng
    return o


def wheel(name, r, x, y, spokes=14):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.04, major_segments=64, minor_segments=10, location=(x, y, r), rotation=(0, math.radians(90), 0))
    t = bpy.context.object; lib.link(t, red); part(t)
    gauge.cyl(name + "tyre", r + 0.035, 0.07, (x, y, r), iron, (0, math.radians(90), 0), verts=64); part(bpy.context.object)
    gauge.cyl(name + "hub", 0.1, 0.22, (x, y, r), brass, (0, math.radians(90), 0), verts=24); part(bpy.context.object)
    for s in range(spokes):
        a = s / spokes * math.tau
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.022, depth=r * 0.95, location=(x, y + math.cos(a) * r * 0.5, r + math.sin(a) * r * 0.5), rotation=(a + math.pi / 2, 0, 0))
        lib.link(bpy.context.object, red); part(bpy.context.object)


for sxw in (-1, 1):
    wheel(f"rw{sxw}", 0.78, sxw * 0.85, -1.0)
    wheel(f"fw{sxw}", 0.55, sxw * 0.8, 1.4)
village.box("frame", (1.2, 3.6, 0.14), (0, 0.2, 0.95), red).parent = eng
gauge.cyl("axleR", 0.04, 1.8, (0, -1.0, 0.78), iron, (0, math.radians(90), 0)); part(bpy.context.object)
gauge.cyl("axleF", 0.04, 1.7, (0, 1.4, 0.55), iron, (0, math.radians(90), 0)); part(bpy.context.object)
gauge.cyl("boiler", 0.42, 1.7, (0, -1.25, 1.85), nickel, verts=64, bevel=0.01); part(bpy.context.object)
for zz in (1.15, 1.6, 2.1, 2.62):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.025, location=(0, -1.25, zz)); lib.link(bpy.context.object, brass); part(bpy.context.object)
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.42, radius2=0.18, depth=0.35, location=(0, -1.25, 2.88)); lib.link(bpy.context.object, nickel); part(bpy.context.object)
gauge.cyl("stack", 0.16, 0.6, (0, -1.25, 3.3), blk, verts=32); part(bpy.context.object)
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.16, radius2=0.3, depth=0.25, location=(0, -1.25, 3.72)); lib.link(bpy.context.object, brass); part(bpy.context.object)
for sxp in (-1, 1):
    gauge.cyl(f"pump{sxp}", 0.16, 0.7, (sxp * 0.32, 0.2, 1.4), brass, verts=32, bevel=0.01); part(bpy.context.object)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(0, 0.25, 1.95)); bpy.context.object.scale = (1, 1, 1.4); lib.link(bpy.context.object, brass); part(bpy.context.object)
village.box("seat", (1.0, 0.6, 0.12), (0, 1.35, 1.9), blk).parent = eng
village.box("seatback", (1.0, 0.1, 0.5), (0, 1.62, 2.15), blk).parent = eng
gauge.cyl("reel", 0.38, 0.9, (0, 0.95, 1.4), red, (0, math.radians(90), 0), verts=48); part(bpy.context.object)
gauge.cyl("hose", 0.33, 0.84, (0, 0.95, 1.4), lib.principled("Hose", (0.1, 0.08, 0.05), rough=0.8), (0, math.radians(90), 0), verts=48); part(bpy.context.object)
for sxl in (-1, 1):
    village.box(f"lamp{sxl}", (0.22, 0.22, 0.3), (sxl * 0.55, 1.6, 2.3), lampglass).parent = eng
gauge.cyl("pole", 0.04, 2.6, (0, 3.0, 1.0), lib.principled("Pole", (0.12, 0.07, 0.03), rough=0.6), (math.radians(80), 0, 0)); part(bpy.context.object)
# smoke from the stack (puffs drifting downwind)
# (no stack smoke: at this angle it drifted into the sky as a dark smudge)
# firehouse door frame behind the engine (left side building ground floor opening, lit inside)
village.box("firehouse_glow", (0.2, 4.2, 4.0), (-8.9, 10, 2.0), lit)

cam, tgt = lib.camera(lens=28, clip_end=3000)
cam.data.clip_start = 0.1
lib.key_path(cam, [(F0, (3.8, 2.0, 1.3)), (F1, (3.2, 3.2, 1.6))])
lib.key_path(tgt, [(F0, (1.8, 14, 2.2)), (90, (1.2, 40, 5.0)), (F1, (0.5, 120, 14))])
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
