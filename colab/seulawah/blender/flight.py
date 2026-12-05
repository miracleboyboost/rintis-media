"""Air-to-air shots over the Aceh coast (real SRTM-type DEM), F1/F2 hook, F3 ending.  usage: python flight.py -- shot=F1"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, mathutils
import numpy as np
import common as C
import dc3, env_ph as P

o = C.args()
SHOT = o.get("shot", "F1")
SHOTS = {
    "F1": dict(n=78),    # 0.0-3.0 s chase from behind-left: coast + Seulawah Agam ahead
    "F2": dict(n=85),    # 3.0-6.3 s side flyby, slightly below: plane against sky + coast
    "F3": dict(n=119),   # 64.5-69.2 s plane flies away toward the coast
}
S = SHOTS[SHOT]
sc = C.reset(o)
sc.view_settings.exposure = float(o.get("exposure", 0))
sc.frame_start, sc.frame_end = 1, S["n"]
sc.render.motion_blur_shutter = 0.8
try:
    sc.eevee.motion_blur_steps = 4
except Exception:
    pass
lite = o["res"] < 0.6 and o["engine"].upper() == "EEVEE"
HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = math.radians(-30)                    # flying ESE toward Seulawah Agam
FWD = mathutils.Vector((math.cos(HEAD), math.sin(HEAD), 0))
sun_az = math.degrees(HEAD) + 180 - 35       # sun behind-left of the chase camera
P.hdri_world("kloofendal_43d_clear_puresky", sun_az=sun_az, light=float(o.get("light", 0.8)), sun=float(o.get("sun", 2.6)), cam_gradient=((48, 98, 170), (122, 160, 204)))

# ---- terrain from the DEM (100 m grid, x east / y north, Banda Aceh at origin), earth curvature drop
H = np.load(os.path.join(HERE, "..", "data", "aceh_dem.npy"))
step = 2 if lite else 1
H = H[::step, ::step]
xs = np.arange(-45000, 55001, 100.0)[::step]; ys = np.arange(-35000, 30001, 100.0)[::step]
X, Y = np.meshgrid(xs, ys)
R = 6371000.0
Z = np.where(H < 0.5, -25.0, H)   # sea floor pushed down: avoids depth fighting with the sea plane at long range
ny, nx = Z.shape
verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
idx = np.arange(nx * ny).reshape(ny, nx)
faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
me = bpy.data.meshes.new("terrain")
me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", (np.arange(len(faces)) * 4).astype(np.int32)); me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
me.update(); me.validate()
me.shade_smooth()
ter = bpy.data.objects.new("terrain", me); sc.collection.objects.link(ter)

def terrain_mat():
    m = bpy.data.materials.new("terrain"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    # slope from normal z
    sn = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sn.inputs[0])
    hr = N.new("ShaderNodeMapRange"); hr.inputs["From Min"].default_value = 3; hr.inputs["From Max"].default_value = 200
    L.new(sep.outputs["Z"], hr.inputs["Value"])
    ramp = N.new("ShaderNodeValToRGB")   # lowland paddies/villages -> forest
    e = ramp.color_ramp.elements
    e[0].color = (0.055, 0.085, 0.025, 1); e[0].position = 0.0
    e[1].color = (0.022, 0.045, 0.018, 1); e[1].position = 1.0
    L.new(hr.outputs["Result"], ramp.inputs["Fac"])
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0012; nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.7
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = N.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.6, 0.62, 0.55, 1); vr.color_ramp.elements[1].color = (1.35, 1.25, 1.05, 1)
    L.new(nz.outputs["Fac"], vr.inputs["Fac"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    L.new(ramp.outputs["Color"], mul.inputs[6]); L.new(vr.outputs["Color"], mul.inputs[7])
    # beach: thin sand band near sea level
    br = N.new("ShaderNodeMapRange"); br.inputs["From Min"].default_value = 0.4; br.inputs["From Max"].default_value = 1.0
    L.new(sep.outputs["Z"], br.inputs["Value"])
    beach = N.new("ShaderNodeMix"); beach.data_type = "RGBA"
    L.new(br.outputs["Result"], beach.inputs["Factor"])
    beach.inputs[6].default_value = (0.22, 0.19, 0.13, 1); L.new(mul.outputs[2], beach.inputs[7])
    # aerial perspective toward a blue haze (not white)
    cd = N.new("ShaderNodeCameraData")
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = -1 / 70000.0
    L.new(cd.outputs["View Distance"], k.inputs[0])
    ex = N.new("ShaderNodeMath"); ex.operation = "EXPONENT"; L.new(k.outputs[0], ex.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(ex.outputs[0], inv.inputs[1])
    haze = N.new("ShaderNodeMix"); haze.data_type = "RGBA"
    L.new(inv.outputs[0], haze.inputs["Factor"]); L.new(beach.outputs[2], haze.inputs[6]); haze.inputs[7].default_value = (0.06, 0.10, 0.17, 1)
    L.new(haze.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    try: b.inputs["Specular IOR Level"].default_value = 0.15
    except Exception: pass
    return m
ter.data.materials.append(terrain_mat())

# ---- sea: flat plane, wave normals, deep tropical blue
bpy.ops.mesh.primitive_plane_add(size=300000, location=(0, 0, 0.3))
sea = bpy.context.object; sea.name = "sea"
m = bpy.data.materials.new("sea"); m.use_nodes = True
N, L = m.node_tree.nodes, m.node_tree.links
b = N["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.004, 0.032, 0.062, 1)
b.inputs["Roughness"].default_value = 0.3
b.inputs["IOR"].default_value = 1.33
try: b.inputs["Specular IOR Level"].default_value = 0.0
except Exception: pass
# sky reflection done by hand: Fresnel x clear-sky blue (the HDRI horizon is pale and made the sea milky)
fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.33
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.11, 0.22, 0.44, 1)
L.new(fr.outputs["Fac"], em.inputs["Strength"])
add = N.new("ShaderNodeAddShader"); L.new(b.outputs[0], add.inputs[0]); L.new(em.outputs[0], add.inputs[1])
L.new(add.outputs[0], N["Material Output"].inputs["Surface"])
tc = N.new("ShaderNodeTexCoord")
w1 = N.new("ShaderNodeTexNoise"); w1.inputs["Scale"].default_value = 0.08; w1.inputs["Detail"].default_value = 12
L.new(tc.outputs["Object"], w1.inputs["Vector"])
w2 = N.new("ShaderNodeTexNoise"); w2.inputs["Scale"].default_value = 1.6; w2.inputs["Detail"].default_value = 6
L.new(tc.outputs["Object"], w2.inputs["Vector"])
wa = N.new("ShaderNodeMath"); wa.operation = "MULTIPLY_ADD"; L.new(w2.outputs["Fac"], wa.inputs[0]); wa.inputs[1].default_value = 0.35; L.new(w1.outputs["Fac"], wa.inputs[2])
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.6
L.new(wa.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
# shallow-water tint near the coast is approximated by distance from the camera-independent coast mask: skip (deep bay)
sea.data.materials.append(m)

# ---- aircraft in flight
plane = dc3.build(gear_down=False, prop_pitch=3.0)
props = [bpy.data.objects[n] for n in ("propL", "propR")]
if SHOT == "F3":
    # seen from above-behind in full sun the bare metal clipped to flat white in Cycles: darker, rougher alu
    done = set()
    for ob in plane.children_recursive:
        for ms in getattr(ob, "material_slots", []):
            m = ms.material
            if not m or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            nt = m.node_tree
            for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
                bc = b.inputs["Base Color"]
                if bc.is_linked:
                    src = bc.links[0].from_socket
                    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
                    mx.inputs["Factor"].default_value = 1.0; mx.inputs[7].default_value = (0.48, 0.48, 0.48, 1)
                    nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bc)
                else:
                    c = bc.default_value; bc.default_value = (c[0] * 0.48, c[1] * 0.48, c[2] * 0.48, 1)
                r = b.inputs["Roughness"]
                for lk in list(r.links):
                    nt.links.remove(lk)
                r.default_value = max(r.default_value, 0.55)
                # grazing view on the wing tops mirrored the bright horizon sky -> flat white: less metal, less specular
                mt = b.inputs["Metallic"]
                for lk in list(mt.links):
                    nt.links.remove(lk)
                mt.default_value = min(mt.default_value, 0.35) if mt.default_value else 0.35
                try: b.inputs["Specular IOR Level"].default_value = 0.25
                except Exception: pass
for ob in plane.children_recursive:
    ob.visible_shadow = False   # 650 m up: no hard aircraft shadow printed on the sea
ALT, V = 650.0, 75.0
P0 = mathutils.Vector((-6000, 12500, ALT))
def pos(f):
    return P0 + FWD * (V * (f - 1) / 24.0)
for f in (1, S["n"]):
    plane.location = pos(f)
    plane.rotation_euler = (math.radians(4 if SHOT != "F3" else 0), math.radians(-1.5), HEAD)
    plane.keyframe_insert("location", frame=f); plane.keyframe_insert("rotation_euler", frame=f)
for pr in props:
    for f in (1, S["n"]):
        pr.rotation_euler.x = 2.3 * f + (0.7 if pr.name == "propR" else 0)
        pr.keyframe_insert("rotation_euler", index=0, frame=f)
C.set_linear(plane, *props)

cam = C.camera(lens=35)
cam.data.clip_start = 2.0
RIGHT = mathutils.Vector((math.cos(HEAD - math.pi / 2), math.sin(HEAD - math.pi / 2), 0))
UP = mathutils.Vector((0, 0, 1))
def rel(f, back, side, up):
    return pos(f) - FWD * back + RIGHT * side + UP * up
if SHOT == "F1":
    keys = [(1, rel(1, 52, -30, 14)), (S["n"], rel(S["n"], 46, -24, 11))]
    C.key_fit(cam, [plane], keys, margin=0.16, look_bias=(0, 0, 0))
    # tilt the view slightly up so the coast + mountain sit above the aircraft
elif SHOT == "F2":
    keys = [(1, rel(1, -12, 44, -6)), (S["n"], rel(S["n"], 10, 40, -4))]
    C.key_fit(cam, [plane], keys, margin=0.08)
elif SHOT == "F3":
    # flying away: camera above and behind, looking slightly down (sea not at a grazing angle -> no milky glare),
    # lens fitted on frame 1, then only a gentle zoom so the aircraft really shrinks into the distance
    sc.view_settings.exposure = float(o.get("exposure", -0.6))
    c0 = rel(1, 120, 12, 34)
    sc.frame_set(1); cam.location = c0
    _, L0 = C.aim_fit(cam, [plane], None, margin=0.14, look_bias=(0, 0, 6))
    for f in (1, S["n"] // 2, S["n"]):
        cam.location = c0 + FWD * (V * 0.55 * (f - 1) / 24.0)
        C.look_at(cam, pos(f) + mathutils.Vector((0, 0, 6)))
        cam.data.lens = L0 * (1 + 0.35 * (f - 1) / S["n"])
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
C.set_linear(cam, cam.data)

C.bounds_in_view(cam, [plane], [1, S["n"] // 2, S["n"]])
C.render(o, SHOT, 1, S["n"])
