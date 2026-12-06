"""S7b (41.85-44.35 s): a Victorian barograph: brass drum wrapped in a printed chart, ink pen on a long arm traces
the pressure line; the Krakatau spike appears. Mahogany base with glass cover. Units: metres."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, numpy as np, lib, gauge

SHOT = "s07b_barograph"
F0, F1 = 1, 62
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=128, samples_preview=24, vol_step=1.0)
w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.045, 0.04, 1)

DR, DH = 0.045, 0.09        # drum radius / height
SPIKE_U = 0.62              # chart position (0..1 around the drum) of the spike


def trace(u):
    """pressure line in chart units 0..1 (vertical) for chart coordinate u."""
    base = 0.45 + 0.04 * math.sin(u * 9) + 0.015 * math.sin(u * 37)
    d = u - SPIKE_U
    spike = 0.32 * math.exp(-(d / 0.004) ** 2) - 0.18 * math.exp(-((d - 0.009) / 0.005) ** 2) + 0.06 * math.exp(-((d - 0.02) / 0.006) ** 2)
    return base + spike


def chart(path, size=(4096, 1024)):
    from PIL import Image, ImageDraw, ImageFont
    W, H = size
    im = Image.new("RGB", size, (232, 226, 205))
    d = ImageDraw.Draw(im)
    for i in range(0, 41):
        y = int(H * (0.08 + 0.84 * i / 40))
        d.line([0, y, W, y], fill=(176, 120, 110) if i % 5 else (150, 80, 72), width=2 if i % 5 else 3)
    for i in range(0, 7 * 12 + 1):
        x = int(W * i / 84)
        # curved time lines like real barograph charts (pen arc)
        pts = [(x + int(40 * (1 - ((j / 20) - 0.5) ** 2 * 4) * 0.25), int(H * (0.08 + 0.84 * j / 20))) for j in range(21)]
        d.line(pts, fill=(176, 120, 110) if i % 12 else (130, 70, 62), width=2 if i % 12 else 4)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", 34)
    for i, dname in enumerate(["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY"]):
        d.text((int(W * (i + 0.5) / 7) - 60, int(H * 0.015)), dname, fill=(120, 60, 52), font=f)
    for i in range(9):
        d.text((10, int(H * (0.08 + 0.84 * i / 8)) - 18), f"{31 - i * 0.25:.2f}"[:5], fill=(120, 60, 52), font=f)
    im.save(path)


chart_path = os.path.join(lib.HERE, "data", "barochart.png")
chart(chart_path)

# mahogany base: dark red-brown polished wood with real grain (not a shiny copper slab)
import village
wood = village.wood_mat("Mahogany", (0.065, 0.032, 0.018), weather=0.0, world=True)
wb = wood.node_tree.nodes["Principled BSDF"]; wb.inputs["Roughness"].default_value = 0.45
wb.inputs["Coat Weight"].default_value = 0.05; wb.inputs["Coat Roughness"].default_value = 0.25
wood.node_tree.nodes["Mapping"].inputs["Scale"].default_value = (2, 40, 2)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.03, 0, -0.025))
base = bpy.context.object; base.scale = (0.36, 0.2, 0.05)
bv = base.modifiers.new("bv", "BEVEL"); bv.width = 0.008; bv.segments = 5
lib.link(base, wood)
# table under it
tab = lib.principled("Table", (0.03, 0.022, 0.014), rough=0.7)
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.05)); lib.link(bpy.context.object, tab)

B = gauge.brass(); B2 = gauge.brass("BrassDark", 0.75, 0.3)
# drum with chart
cm, cn, cl = lib.mat("Chart")
cb = cn["Principled BSDF"]; cb.inputs["Roughness"].default_value = 0.7
ctex = cn.new("ShaderNodeTexImage"); ctex.image = bpy.data.images.load(chart_path)
# ink trace painted procedurally over the chart: drawn up to the current pen position
ctc = cn.new("ShaderNodeTexCoord"); cl.new(ctc.outputs["UV"], ctex.inputs["Vector"])
drum = gauge.cyl("Drum", DR, DH, (-0.06, 0, DH / 2 + 0.002), cm, verts=128)
# UV: cylinder side u around, v up
me = drum.data
for poly in me.polygons:
    for li in poly.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        u = (math.atan2(co.y, co.x) / math.tau) % 1.0
        me.uv_layers.active.data[li].uv = (u, co.z / DH + 0.5)
cl.new(ctex.outputs["Color"], cb.inputs["Base Color"])
gauge.cyl("DrumTop", DR * 1.02, 0.004, (-0.06, 0, DH + 0.004), B, verts=128, bevel=0.001)
gauge.cyl("DrumBot", DR * 1.04, 0.006, (-0.06, 0, 0.003), B2, verts=128, bevel=0.001)
# aneroid stack (vacuum chambers) on the right
for i in range(7):
    gauge.cyl(f"Aneroid{i}", 0.032, 0.006, (0.175, 0, 0.012 + i * 0.0075), B, verts=96, bevel=0.0015)
gauge.cyl("Post", 0.004, 0.07, (0.109, 0.0, 0.035), B2)
gauge.cyl("Link", 0.002, 0.07, (0.142, 0.0, 0.07), B2, (0, math.radians(90), 0))
# pen arm: long thin brass arm from pivot near the aneroids to the drum surface
bpy.ops.object.empty_add(location=(0.109, 0.0, 0.07))
piv = bpy.context.object; piv.name = "ArmPivot"
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.0, 0, 0))
arm = bpy.context.object; arm.scale = (0.125, 0.0018, 0.0012); arm.location = (-0.0625, -0.0, 0)
lib.link(arm, B); arm.parent = piv
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.003, radius2=0.0008, depth=0.012, location=(-0.124, -0.003, -0.004), rotation=(math.radians(180), 0, 0))
pen = bpy.context.object; lib.link(pen, lib.principled("Ink", (0.15, 0.02, 0.25), rough=0.2, metal=0.5)); pen.parent = piv

# glass cover (open on the camera side would be odd; keep a bevelled glass box, thin)
gm = lib.principled("CoverGlass", (1, 1, 1), rough=0.02)
gm.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.03, 0, 0.075))
cov = bpy.context.object; cov.scale = (0.34, 0.18, 0.15)
sol = cov.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.002
lib.link(cov, gm)
cov.hide_render = True  # cover lifted off (as in most photos): no messy reflections

# animation: drum rotates so the chart moves under the pen; pen height follows the trace (spike at the end)
u_pen0, u_pen1 = SPIKE_U - 0.08, SPIKE_U + 0.03
for f in range(F0, F1 + 1):
    t = (f - F0) / (F1 - F0)
    u = u_pen0 + (u_pen1 - u_pen0) * t
    drum.rotation_euler = (0, 0, -(u * math.tau))   # pen touches the drum on its +X side
    drum.keyframe_insert("rotation_euler", frame=f)
    v = trace(u)
    z_pen = 0.002 + DH * (0.08 + 0.84 * v)
    piv.rotation_euler = (0, math.asin((z_pen - 0.07) / 0.124), 0)
    piv.keyframe_insert("rotation_euler", frame=f)
for o in (drum, piv):
    lib.linear(o)

# ink: draw the trace as a thin curve mesh glued to the drum surface (parented, only the part already written)
pts = []
NS = 900
for i in range(NS + 1):
    u = (u_pen0 - 0.45) + (u_pen1 - u_pen0 + 0.45) * i / NS
    v = trace(u)
    ang = u * math.tau
    pts.append((u, (DR + 0.0004) * math.cos(ang), (DR + 0.0004) * math.sin(ang), 0.002 + DH * (0.08 + 0.84 * v) - DH / 2))
cu = bpy.data.curves.new("InkLine", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.00035
sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
for i, (u, x, y, z) in enumerate(pts):
    sp.points[i].co = (x, y, z, 1)
ink = bpy.data.objects.new("Ink", cu); sc.collection.objects.link(ink)
ink.parent = drum
lib.link(ink, lib.principled("InkLine", (0.12, 0.02, 0.22), rough=0.4))
# reveal: bevel factor end follows the pen
cu.bevel_factor_mapping_end = "SPLINE"
for f in range(F0, F1 + 1):
    t = (f - F0) / (F1 - F0)
    u = u_pen0 + (u_pen1 - u_pen0) * t
    cu.bevel_factor_end = (u - (u_pen0 - 0.45)) / (u_pen1 - u_pen0 + 0.45)
    cu.keyframe_insert("bevel_factor_end", frame=f)

def area(name, loc, size, energy, color):
    L = bpy.data.lights.new(name, "AREA"); L.size = size; L.energy = energy; L.color = color
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o); o.location = loc
    tt = o.constraints.new("TRACK_TO"); tt.target = drum; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"
area("Key", (-0.5, -0.6, 0.6), 0.8, 110, (1.0, 0.88, 0.72))
area("Fill", (0.6, -0.5, 0.2), 0.8, 30, (0.75, 0.85, 1.0))
area("Back", (0.3, 0.6, 0.5), 0.6, 40, (1.0, 0.9, 0.8))

cam, tgt = lib.camera(lens=32, clip_end=20)
cam.data.clip_start = 0.02
lib.key_path(cam, [(F0, (0.3, -0.56, 0.3)), (F1, (0.06, -0.24, 0.11))])
lib.key_path(tgt, [(F0, (0.05, 0, 0.035)), (F1, (-0.035, -0.01, 0.05))])
cam.data.dof.use_dof = False; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 11
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
