"""#09 shots H + I (one continuous camera, split for rendering):
H  1880..2049  2020: the PA-1, taken apart, rides on low-bed trucks by road to Yogyakarta (camera from the sky down to the convoy)
I  2050..2292  Museum Dirgantara Mandala: the aircraft reassembled on its green pad (ref photo); low angle on the nose
               ("dihentikan saat sedang naik"), then a slow pull back and rise as the music fades.
The camera bridges road -> museum by tilting up into the uniform overcast sky and back down (place change hidden).
"""
import math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import common as C, env_ph as E, n250 as A, bandung as B, jkt_lib as J

o = C.args()
SHOT = o.get("shot", "H")
RANGES = {"H": (1880, 2049), "I": (2050, 2292)}
F0, F1 = RANGES[SHOT]
sc = C.reset(o)
V = Vector
E.hdri_world("kloofendal_overcast_puresky", sun_az=200, light=1.1, sun=0.6, sun_color=(1, 0.97, 0.94))


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


grass = E.pbr("grass", "aerial_grass_rock", 14.0, tint=(0.55, 0.85, 0.42), macro=0.4)
asphalt = E.pbr("road", "asphalt_02", 5.0, tint=(0.6, 0.6, 0.58), macro=0.3)
B.plane("ground", -3000, 5000, -3000, 3000, 0.0, grass)

# ------------------------------------------------------------------ H: country road with houses and trees, convoy driving +X
B.plane("road", -900, 900, -4.0, 4.0, 0.03, asphalt)
B.plane("road_line", -900, 900, -0.08, 0.08, 0.04, B.mat_paint_line())
tcols = [E.gltf_collection(t) for t in ("island_tree_01", "island_tree_02", "island_tree_03")]
rnd = random.Random(4)
for i in range(260):
    x = rnd.uniform(-900, 900); y = rnd.choice((-1, 1)) * rnd.uniform(9, 40)
    E.instance(rnd.choice(tcols), (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(2.0, 3.2))
J.ROOF_COLS[:] = [(128, 62, 40), (112, 54, 36), (140, 74, 48), (100, 56, 40), (120, 66, 46), (84, 80, 74)]
J.kampung((-900, 900, -260, 260), 0.0, 3500, seed=8, avoid=lambda x, y: abs(y) < 14, name="village")

white_cab = J.flat("cab_white", (196, 196, 190), 0.35)
blue_cab = J.flat("cab_blue", (30, 60, 130), 0.4)
chassis = J.flat("chassis", (34, 34, 36), 0.6, 0.3)
deck = E.pbr("deck", "dark_wood", 1.0, tint=(0.5, 0.42, 0.36), macro=0.1)
tyre = J.flat("tyre", (22, 22, 22), 0.85)
glass = J.flat("cab_glass", (20, 26, 30), 0.08)
tarp = J.flat("tarp_blue", (30, 70, 140), 0.7)
amber = J.flat("amber", (255, 150, 20), 0.3, 0.0, (255, 150, 20), 6.0)


def truck(name, length=16.0, cab=blue_cab):
    """tractor + low-bed trailer, origin at the ground under the front axle, driving +X"""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    def add(o_):
        o_.parent = root
        return o_
    add(J.box(name + "_cab", (0.0, 0, 2.0), (2.6, 2.5, 2.3), cab))
    add(J.box(name + "_cabtop", (-0.3, 0, 3.3), (2.0, 2.4, 0.4), cab))
    add(J.box(name + "_ws", (1.31, 0, 2.5), (0.02, 2.2, 0.9), glass))
    add(J.box(name + "_bump", (1.35, 0, 0.75), (0.2, 2.5, 0.5), chassis))
    add(J.box(name + "_frame", (-3.0, 0, 0.9), (6.0, 1.2, 0.35), chassis))
    add(J.box(name + "_beacon", (-0.3, 0, 3.6), (0.4, 0.3, 0.2), amber))
    # trailer low deck
    add(J.box(name + "_neck", (-5.0, 0, 1.3), (2.5, 2.4, 0.45), chassis))
    add(J.box(name + "_deck", (-6.3 - length / 2, 0, 1.0), (length, 2.9, 0.2), deck))
    add(J.box(name + "_deckb", (-6.3 - length / 2, 0, 0.8), (length, 2.6, 0.25), chassis))
    xs = [0.0, -3.2, -4.4] + [-6.3 - length + 1.2 + k * 1.4 for k in range(4)]
    for k, x in enumerate(xs):
        for s in (-1, 1):
            w = J.cyl(f"{name}_w{k}{s}", (x, s * 1.05, 0.52), 0.52, 0.4, tyre, 20, (math.pi / 2, 0, 0))
            add(w)
    return root


T1 = truck("truck1", 18.0)
T2 = truck("truck2", 14.0, white_cab)
# truck 1: fuselage + tail of the PA-1 (wings removed)
PF = A.build_n250("N250T", gear_down=False, with_boom=False)
for wg in PF["wings"]:
    wg.hide_render = True
    for c in wg.children_recursive:
        c.hide_render = True
PF["root"].parent = T1
PF["root"].location = (-6.3 - 9.0 + 0.2, 0, 0.05)
# truck 2: outer wings in crates under blue tarps + loose parts
for k in range(3):
    J.box(f"crate{k}", (0, 0, 0), (4.0, 2.5, 1.6 + 0.3 * k), tarp).parent = T2
    bpy.data.objects[f"crate{k}"].location = (-8.0 - k * 4.4, 0, 1.1 + (0.8 + 0.15 * k))
# escort car with a beacon
car = bpy.data.objects.new("escort", None); sc.collection.objects.link(car)
for nm, c_, s_, m_ in (("body", (0, 0, 0.75), (4.4, 1.8, 0.8), J.flat("car_white", (190, 190, 186), 0.3)),
                       ("top", (-0.3, 0, 1.35), (2.4, 1.6, 0.6), glass), ("bar", (-0.3, 0, 1.72), (0.9, 1.2, 0.12), amber)):
    J.box("car_" + nm, c_, s_, m_).parent = car
for k, x in enumerate((1.4, -1.4)):
    for s in (-1, 1):
        J.cyl(f"carw{k}{s}", (x, s * 0.85, 0.34), 0.34, 0.25, tyre, 16, (math.pi / 2, 0, 0)).parent = car

SPEED = 8.0   # m/s (~30 km/h, a wide-load convoy)


def convoy_x(f, offset):
    return -60.0 + SPEED * (f - 1880) / 24 + offset


for ob, off in ((car, 22.0), (T1, 0.0), (T2, -36.0)):
    for f in (1860, 2060):
        ob.location = (convoy_x(f, off), -1.6, 0.0); ob.keyframe_insert("location", frame=f)
    C.set_linear(ob)
    # convoy belongs to the road scene only (camera is in the sky during the switch)
    ob.hide_render = False; ob.keyframe_insert("hide_render", frame=2040)

# ------------------------------------------------------------------ I: museum lawn at x = 3000 (Yogyakarta), ref photo
MX, MY = 3000.0, 0.0
lawn_m = E.pbr("lawn", "aerial_grass_rock", 6.0, tint=(0.42, 0.78, 0.30), macro=0.3)
B.plane("lawn", MX - 120, MX + 120, MY - 120, MY + 120, 0.02, lawn_m)
# hair grass close to the camera (the low nose shot)
bpy.ops.mesh.primitive_plane_add(size=1, location=(MX + 6, MY - 14, 0.03))
gp = bpy.context.active_object; gp.scale = (44, 30, 1); bpy.ops.object.transform_apply(scale=True)
gp.data.materials.append(lawn_m)
blade = bpy.data.materials.new("blade"); blade.use_nodes = True
nb = blade.node_tree.nodes; lb = blade.node_tree.links
hi = nb.new("ShaderNodeHairInfo"); r_ = nb.new("ShaderNodeValToRGB")
r_.color_ramp.elements[0].color = (0.03, 0.07, 0.012, 1); r_.color_ramp.elements[1].color = (0.10, 0.20, 0.035, 1)
lb.new(hi.outputs["Intercept"], r_.inputs["Fac"]); lb.new(r_.outputs["Color"], nb["Principled BSDF"].inputs["Base Color"])
nb["Principled BSDF"].inputs["Roughness"].default_value = 0.7
gp.data.materials.append(blade)
ps = gp.modifiers.new("grass", "PARTICLE_SYSTEM").particle_system; st = ps.settings
st.type = "HAIR"; st.count = 300000; st.hair_length = 0.09; st.material = 2; st.root_radius = 1.0; st.tip_radius = 0.0
st.radius_scale = 0.004; st.length_random = 0.6; st.render_step = 2; st.display_step = 2
# green-painted concrete pad with a white kerb (photo)
padm = B.desat(E.pbr("pad", "concrete_floor_02", 4.0, macro=0.35), (60, 118, 104))
PAD = (MX - 20, MX + 20, MY - 17, MY + 17)
B.plane("pad", PAD[0], PAD[1], PAD[2], PAD[3], 0.12, padm)
kerb = J.flat("kerb", (200, 200, 194), 0.7)
for (cx, cy, sx, sy) in (((PAD[0] + PAD[1]) / 2, PAD[2], 40.6, 0.3), ((PAD[0] + PAD[1]) / 2, PAD[3], 40.6, 0.3),
                         (PAD[0], (PAD[2] + PAD[3]) / 2, 0.3, 34.6), (PAD[1], (PAD[2] + PAD[3]) / 2, 0.3, 34.6)):
    J.box("kerb", (cx, cy, 0.12), (sx, sy, 0.24), kerb)
# paving path with black/white kerb stones along the right
B.plane("path", MX + 24, MX + 30, MY - 60, MY + 40, 0.03, B.desat(E.pbr("paving", "floor_tiles_06", 1.0, macro=0.2), (120, 112, 100)))
for k in range(60):
    J.box(f"ks{k}", (MX + 23.8, MY - 60 + k * 1.66 + 0.4, 0.1), (0.2, 0.8, 0.2), kerb if k % 2 else J.flat("kerb_black", (24, 24, 24), 0.8))
# the aircraft (reassembled, gear down, no test boom on display? the museum aircraft keeps its red boom)
PM = A.build_n250("N250M", gear_down=True, with_boom=True)
PM["root"].location = (MX, MY, 0.12); PM["root"].rotation_euler = (0, 0, math.radians(200))
for side in (1, -1):
    PM[f"prop{side}"].animation_data_clear()
    PM[f"prop{side}"].rotation_euler = (math.radians(12 * side), 0, 0)
# museum buildings behind: white hall with blue glass, green-roof gazebo, flag pole
gl = J.flat("blue_glass", (40, 84, 120), 0.08, 0.2)
J.box("hall", (MX - 30, MY + 70, 6), (70, 24, 12), J.flat("hall_wall", (176, 178, 176), 0.7))
J.box("hall_glass", (MX - 30, MY + 57.9, 5.5), (64, 0.2, 8), gl)
J.box("hall_roof", (MX - 30, MY + 70, 12.3), (72, 26, 0.6), J.flat("hall_roof", (90, 100, 110), 0.5, 0.3))
gz = J.flat("gazebo_roof", (120, 150, 70), 0.6)
J.mesh_obj("gazebo_roof", [(MX + 36, MY + 22, 4.2), (MX + 52, MY + 22, 4.2), (MX + 52, MY + 38, 4.2), (MX + 36, MY + 38, 4.2), (MX + 44, MY + 30, 7.5)],
           [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], gz)
for (x, y) in ((MX + 37, MY + 23), (MX + 51, MY + 23), (MX + 37, MY + 37), (MX + 51, MY + 37)):
    J.cyl("gzpost", (x, y, 2.1), 0.15, 4.2, J.flat("post", (120, 100, 70), 0.6), 10)
J.cyl("flagpole", (MX - 6, MY + 40, 7.5), 0.08, 15, J.flat("pole", (190, 190, 186), 0.3, 0.7), 10)
J.box("flag_r", (MX - 5.0, MY + 40, 14.3), (1.8, 0.02, 0.6), J.flat("flag_red", (170, 22, 28), 0.8))
J.box("flag_w", (MX - 5.0, MY + 40, 13.7), (1.8, 0.02, 0.6), J.flat("flag_white", (200, 200, 194), 0.8))
for i in range(70):
    a = rnd.uniform(0, 6.28); r = rnd.uniform(48, 110)
    x, y = MX + r * math.cos(a), MY + r * math.sin(a)
    if MX - 70 < x < MX + 10 and MY + 50 < y < MY + 90:
        continue
    E.instance(rnd.choice(tcols), (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(2.2, 3.4))

# ------------------------------------------------------------------ camera
cam = C.camera("Cam", 26); cam.rotation_mode = "QUATERNION"


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def truck_c(f):
    return V((convoy_x(f, -8.0), -1.6, 2.6))


def cam_state(f):
    if f < 2050:
        # follow the convoy from above-left, slowly lowering; starts looking up (bridge from the N219 climb)
        t = ss((f - 1880) / 150)
        p = truck_c(f) + V((-30.0, -26.0, 46.0)).lerp(V((-16.0, -22.0, 16.0)), t)
        lk = truck_c(f)
        d = (lk - p).normalized()
        w_up = 1 - ss((f - 1880) / 22)
        d = d.lerp(V((0.3, 0.6, 0.75)).normalized(), w_up).normalized()
        if f > 2026:   # tilt up into the overcast sky (place change)
            d = d.lerp(V((0.4, 0.5, 0.78)).normalized(), ss((f - 2026) / 23)).normalized()
        return p, d, 24 + 4 * t
    # museum
    KEYS = [(2050, V((MX + 26, MY - 40, 14.0)), V((MX, MY, 3.5)), 26),
            (2160, V((MX - 6.0, MY - 17.0, 0.9)), V((MX - 11.0, MY - 4.0, 3.3)), 22),
            (2200, V((MX - 6.5, MY - 17.5, 1.0)), V((MX - 11.0, MY - 4.0, 3.5)), 22),
            (2292, V((MX + 18, MY - 58, 16.0)), V((MX - 1.0, MY, 3.5)), 26)]
    fk = min(f, KEYS[-1][0])
    for a, b_ in zip(KEYS, KEYS[1:]):
        if a[0] <= fk <= b_[0]:
            t = ss((fk - a[0]) / (b_[0] - a[0]))
            p = a[1].lerp(b_[1], t); lk = a[2].lerp(b_[2], t); lens = a[3] + (b_[3] - a[3]) * t
            break
    d = (lk - p).normalized()
    w_up = 1 - ss((f - 2050) / 26)
    d = d.lerp(V((0.4, 0.5, 0.78)).normalized(), w_up).normalized()
    return p, d, lens


for f in range(F0 - 2, F1 + 3):
    p, d, lens = cam_state(f)
    cam.location = p; cam.rotation_quaternion = d.to_track_quat("-Z", "Y"); cam.data.lens = lens
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
C.set_linear(cam, cam.data)

ANCH = {"truck": lambda f: V((convoy_x(f, -15.0), -1.6, 5.2)), "museum": lambda f: V((MX, MY, 9.5)),
        "yogya": lambda f: V((convoy_x(f, 30.0), -1.6, 2.0))}


def project(out):
    import json
    from bpy_extras.object_utils import world_to_camera_view
    res = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        res[f] = {k: [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), v.z > 0] for k, fn in ANCH.items()
                  for v in [world_to_camera_view(sc, sc.camera, fn(f))]}
    os.makedirs(out, exist_ok=True); json.dump(res, open(os.path.join(out, "proj.json"), "w"))


if o.get("proj"):
    project(os.path.join(o["out"], f"shot_{SHOT}"))
else:
    C.render(o, f"shot_{SHOT}", F0, F1)
