"""Airfield shots A1..A5 (Seulawah on the ground), photo-based world.  usage: python airfield.py -- shot=A1 [res=0.5 engine=EEVEE still=1,40]"""
import math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import common as C
import dc3, env, env_ph as P
import dc3_profile as D

o = C.args()
SHOT = o.get("shot", "A1")
SHOTS = {  # frames incl. 6-frame handles; sun azimuth chosen so the sun is behind/beside the camera
    "A1": dict(n=78, cam0=(40, 30, 1.4), cam1=(34, 36, 1.7), sun_az=95),
    "A2": dict(n=100, cam0=(46, 12, 1.7), cam1=(40, 10, 1.8), sun_az=60),
    "A3": dict(n=66, cam0=(-34, 30, 1.8), cam1=(-31, 27, 1.8), sun_az=-150, hdri="rooitou_park", sun_col=(1.0, 0.82, 0.62)),
    "A4": dict(n=100, cam0=(32, -24, 1.5), cam1=(29, -21, 1.6), sun_az=-165),
    "A5": dict(n=97, sun_az=120),
    "P1": dict(n=180, cam0=(30, -26, 1.6), cam1=(36, -12, 1.7), sun_az=-95),   # monument, Blang Padang (today)
}
S = SHOTS[SHOT]
o.setdefault("exposure", "0")
sc = C.reset(o)
sc.view_settings.exposure = float(o.get("exposure", 0))
sc.frame_start, sc.frame_end = 1, S["n"]
lite = o["res"] < 0.6 and o["engine"].upper() == "EEVEE"

sun, sun_dir = P.hdri_world(S.get("hdri", "rooitou_park"), sun_az=S["sun_az"], light=float(o.get("light", 1.0)), sun=float(o.get("sun", 3.5)), sun_color=S.get("sun_col", (1, 0.97, 0.92)))

# ground: grass everywhere (20 km so it meets the panorama horizon), asphalt runway
bpy.ops.mesh.primitive_plane_add(size=20000)
g = bpy.context.object; g.name = "ground"
g.data.materials.append(P.pbr("grass", "leafy_grass", scale=2.5, tint=(0.78, 1.0, 0.62), macro=0.3))
RW_Y = -70.0
bpy.ops.mesh.primitive_plane_add(size=1, location=(200, RW_Y, 0.015))
rw = bpy.context.object; rw.scale = (2400, 36, 1); rw.name = "runway"
rw.data.materials.append(P.pbr("asphalt", "asphalt_02", scale=4.0, tint=(0.8, 0.8, 0.8), macro=0.2))

# mid-ground trees (photo-scanned) + palms
trees = [P.gltf_collection(f"island_tree_0{i}") for i in (1, 2, 3)]
rw = bpy.data.objects["runway"]
rnd = random.Random(3)
def near_strip(x, y):
    return abs(y - RW_Y) < 40 or (abs(x) < 60 and abs(y) < 40)
for k in range(10 if lite else 28):
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(130, 320)
    x, y = r * math.cos(a), r * math.sin(a)
    if near_strip(x, y):
        continue
    P.instance(trees[k % 3], (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(0.9, 1.4))
vm = env.veg_mats()
for k in range(8 if lite else 20):
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(110, 260)
    x, y = r * math.cos(a), r * math.sin(a)
    if near_strip(x, y):
        continue
    env.palm(f"palm{k}", (x, y, 0), rnd.uniform(10, 17), (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05)), k, vm["palm"])

plane = dc3.build(gear_down=True)
dc3.ground_pose(plane, 0, 0, 0, heading=0.0)
if SHOT == "P1":
    # Blang Padang replica (ref photo): off-white painted DC-3, level, on a ~3 m pylon, light concrete plaza with steps,
    # young trees all around on lush grass
    rw.hide_render = True
    plane.rotation_euler = (0, 0, math.radians(20))
    plane.location = (0, 0, 4.6)
    PAINT = (0.42, 0.42, 0.41, 1)   # off-white paint, sRGB ~#b0b0ae before sun (rule 42)
    done = set()
    for ob in [plane] + list(plane.children_recursive):
        for slot in getattr(ob, "material_slots", []):
            m = slot.material
            if not m or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
            if not bsdf:
                continue
            if m.name.startswith(("fuselage", "wing", "fin", "alu", "nacelle", "cowl")):
                for l in list(nt.links):
                    if l.to_socket == bsdf.inputs["Metallic"]:
                        nt.links.remove(l)
                bsdf.inputs["Metallic"].default_value = 0.0
                bsdf.inputs["Roughness"].default_value = 0.42
                src = next((l.from_socket for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]), None)
                if src is None:
                    bsdf.inputs["Base Color"].default_value = PAINT
                else:   # bare-metal grey -> paint; blue stripes, black titles, flag stay as they are
                    lum = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, lum.inputs[0])
                    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.30; mr.inputs["From Max"].default_value = 0.36
                    nt.links.new(lum.outputs[0], mr.inputs["Value"])
                    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
                    nt.links.new(mr.outputs["Result"], mx.inputs[0])
                    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = PAINT
                    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    conc = P.pbr("pylon", "concrete_floor_02", scale=1.5, tint=(0.50, 0.50, 0.48), macro=0.15)
    bpy.ops.mesh.primitive_cube_add(location=(0.6, 0, 1.75)); pyl = bpy.context.object; pyl.scale = (0.75, 0.6, 1.75); pyl.data.materials.append(conc)
    bv = pyl.modifiers.new("bv", "BEVEL"); bv.width = 0.04; bv.segments = 3
    # stepped plaza: three low terraces
    for k, (sx, sy, h) in enumerate([(13, 10, 0.18), (10, 7.5, 0.36), (6, 4.5, 0.54)]):
        bpy.ops.mesh.primitive_cube_add(location=(0.6, 0, h / 2)); st = bpy.context.object; st.scale = (sx, sy, h / 2)
        st.data.materials.append(conc)
        bv = st.modifiers.new("bv", "BEVEL"); bv.width = 0.02; bv.segments = 2
    for k in range(14):
        a = k * 2 * math.pi / 14 + 0.2
        r = 17 + (k % 3) * 3.5
        x, y = 0.6 + r * math.cos(a) * 1.15, r * math.sin(a)
        if -14 < y < 0 and x > 8:   # keep the camera side open
            continue
        P.instance(trees[k % 3], (x, y, 0), a, 0.62 + 0.08 * (k % 2))
props = [bpy.data.objects[n] for n in ("propL", "propR")]
props[0].rotation_euler.x = 0.4; props[1].rotation_euler.x = 1.3

cam = C.camera(lens=30)


def world(p):
    return plane.matrix_world @ mathutils.Vector(p)


def grass_near(cx, cy, sx, sy, n):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, 0.0))
    pt = bpy.context.object; pt.name = "grass_area"; pt.scale = (sx, sy, 1)
    bpy.ops.object.transform_apply(scale=True)
    pt.data.materials.append(g.data.materials[0])
    pt.location.z = 0.002
    P.grass_particles(pt, P.gltf_collection("grass_medium_01"), n, scale=1.0, scale_rand=0.5)


if SHOT in ("A1", "A2", "A3", "A4", "P1"):
    C.key_fit(cam, [plane], [(1, S["cam0"]), (S["n"], S["cam1"])], margin=0.07, look_bias=(0, 0, 1.0))
if SHOT == "A3":
    chock = dc3.mat_simple("chock", (0.12, 0.07, 0.03), 0.9)
    for side in (1, -1):
        wp = world((D.NOSE_X - D.WING_LE_S - 0.55, side * D.NACELLE_Y, -2.0))
        for dx in (-0.75, 0.75):
            bpy.ops.mesh.primitive_cube_add(location=(wp.x + dx, wp.y, 0.13))
            c = bpy.context.object; c.scale = (0.18, 0.25, 0.13); c.data.materials.append(chock)
if SHOT == "A4":
    for pi_, pr in enumerate(props):
        ang = 0.4 + pi_ * 0.9
        for f in range(1, S["n"] + 1):
            t = max(0.0, (f - 10 - pi_ * 25) / 24.0)
            ang += min(t, 1.6) * 2.35
            pr.rotation_euler.x = ang
            pr.keyframe_insert("rotation_euler", index=0, frame=f)
if SHOT == "A5":
    # take-off roll seen by a spotter beside the runway: tail comes up, then the DC-3 rotates and climbs.
    # camera stays put and pans with the aircraft (keyed every 3 frames, linear) so it never leaves the frame.
    le_root = D.NOSE_X - D.WING_LE_S
    WX, WZ = le_root - 0.55, -2.0 - 0.58        # main-wheel contact point in aircraft space
    def pose(x, ang, z_up):
        c, s_ = math.cos(ang), math.sin(ang)
        px, pz = WX * c - WZ * s_, WX * s_ + WZ * c
        plane.rotation_mode = "XYZ"; plane.rotation_euler = (0, -ang, 0.0)
        plane.location = (x - px, RW_Y, z_up - pz)
    x, v, z, vz = -75.0, 20.0, 0.0, 0.0
    for f in range(1, S["n"] + 1):
        v += 0.30; x += v / 24.0
        tail = min(1.0, max(0.0, (f - 12) / 30.0))          # tail-down 11.5 deg -> ~1.5 deg (tail up)
        ang = math.radians(11.5 - 10.0 * tail)
        if f > 58:                                           # rotation + climb
            r = min(1.0, (f - 58) / 14.0)
            ang = math.radians(1.5 + 6.5 * r)
            vz = min(4.0, vz + 0.22); z += vz / 24.0
        pose(x, ang, z)
        plane.keyframe_insert("location", frame=f); plane.keyframe_insert("rotation_euler", frame=f)
    C.set_linear(plane)
    for pr in props:
        for f in (1, S["n"]):
            pr.rotation_euler.x = 3.9 * f
            pr.keyframe_insert("rotation_euler", index=0, frame=f)
        C.set_linear(pr)
    # asphalt: no mirror-like sun glint (Cycles showed a white streak at the start)
    for mname in ("asphalt", "grass"):
        for n_ in bpy.data.materials[mname].node_tree.nodes:
            if n_.type == "BSDF_PRINCIPLED":
                try: n_.inputs["Specular IOR Level"].default_value = 0.0
                except Exception: pass
    CAM = (-5.0, RW_Y - 58.0, 1.7)
    fr = list(range(1, S["n"] + 1, 3)) + [S["n"]]
    C.key_fit(cam, [plane], [(f, CAM) for f in fr], margin=0.10, center_box=True, safe=(0.27, 0.83))
    lens_fc = [fc for fc in C.fcurves(cam.data) if fc.data_path == "lens"][0]
    lmin = min(k.co[1] for k in lens_fc.keyframe_points)      # one focal length: widest needed anywhere
    for k in lens_fc.keyframe_points:
        k.co[1] = lmin
    C.set_linear(cam, cam.data)

C.bounds_in_view(cam, [plane], list(range(1, S["n"] + 1, 4)) + [S["n"]])
C.render(o, SHOT, 1, S["n"])
