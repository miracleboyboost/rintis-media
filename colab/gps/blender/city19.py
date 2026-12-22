"""#19 GPS: the city stage. A person on the east sidewalk of Jl. MH Thamrin (Jakarta) looks at a map on their phone.
Local metres: origin = the spot (data/thamrin.npz, Overture/OSM ODbL), x east, y north. Monas 1.85 km north.
Camera A (0-10.6 s): over the shoulder into the phone screen. Camera B (127-144 s): out of the screen, up and back."""
import math, os, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import common as C
import env_ph as E
import jkt_lib as JL
import city_lib as CL
import mh_human as H
import people as PP
import tl19 as T

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
fr = T.fr
CURB_X = -2.5            # east kerb of Thamrin's northbound carriageway
SIDE_Z = 0.16            # sidewalk height
ME = Vector((2.1, 0.0, SIDE_Z))   # where the person stands, facing north (+Y)
MONAS = (440.0, 1800.0)


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def tri_mesh(name, v2, f, z, mat):
    return CL.tri_mesh(name, v2, f, z, mat)


# ------------------------------------------------------------------ ground, roads, kerb, markings
def ground(d):
    pav = E.pbr("pavers", "large_grey_tiles", scale=2.4, tint=(1.0, 1.0, 1.0), macro=0.2)
    asph = E.pbr("asphalt", "asphalt_02", scale=3.0, tint=(0.62, 0.62, 0.62), macro=0.3)
    grass = E.pbr("grass", "aerial_grass_rock", scale=6.0, tint=(0.8, 0.9, 0.7), macro=0.3)
    conc = JL.flat("ground_conc", (122, 120, 114), 0.9)
    # ground disc (between blocks), raised sidewalk slab east of the kerb
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=4500, fill_type="NGON", location=(0, 0, -0.02))
    g = bpy.context.active_object; g.name = "ground"; g.data.materials.append(conc)
    side = JL.box("sidewalk", (CURB_X + 7.0, 60, SIDE_Z / 2), (14.0, 700, SIDE_Z), pav)
    kerb = JL.box("kerb", (CURB_X + 0.12, 60, SIDE_Z / 2 + 0.01), (0.24, 700, SIDE_Z + 0.02), JL.flat("kerb", (150, 148, 140), 0.8))
    tri_mesh("road_major", d["road_major_v"], d["road_major_f"], 0.0, asph)
    tri_mesh("road_minor", d["road_minor_v"], d["road_minor_f"], 0.005, asph)
    tri_mesh("green", d["green_v"], d["green_f"], 0.03, grass)
    tri_mesh("water", d["water_v"], d["water_f"], -0.01, CL.water_mat((60, 70, 62), 0.05, 2.0, "canal"))
    # lane markings on both Thamrin carriageways (dashed lane lines + solid edge lines), off-white <= #d8d8d2
    paint = JL.flat("paint", (196, 196, 190), 0.6)
    bm = bmesh.new()
    def quad(x0, x1, y0, y1):
        vs = [bm.verts.new((x0, y0, 0.012)), bm.verts.new((x1, y0, 0.012)), bm.verts.new((x1, y1, 0.012)), bm.verts.new((x0, y1, 0.012))]
        bm.faces.new(vs)
    for ex, wx in ((CURB_X, -17.0), (-22.5, -17.5)):
        sgn = -1 if ex == CURB_X else 1
        quad(ex + sgn * 0.45 - 0.07, ex + sgn * 0.45 + 0.07, -320, 440)
        for k in (1, 2, 3, 4):
            x = ex + sgn * (0.3 + 3.4 * k)
            if abs(x - ex) > 16.5:
                continue
            for y in np.arange(-320, 440, 9.0):
                quad(x - 0.07, x + 0.07, y, y + 3.0)
    me = bpy.data.meshes.new("marks"); bm.to_mesh(me); bm.free(); me.materials.append(paint)
    JL.link(bpy.data.objects.new("marks", me))
    # median kerb
    JL.box("median", (-21.0, 60, 0.12), (3.0, 700, 0.24), JL.flat("median", (128, 126, 118), 0.85))


# ------------------------------------------------------------------ street furniture
def furniture():
    metal = JL.flat("pole", (70, 74, 78), 0.5, metal=0.6)
    for y in np.arange(-150, 400, 32.0):
        if abs(y) < 8:
            continue
        JL.cyl(f"lamp{int(y)}", (CURB_X + 0.7, y, SIDE_Z + 4.5), 0.09, 9.0, metal, 10)
        JL.box(f"lampa{int(y)}", (CURB_X - 0.4, y, SIDE_Z + 8.9), (2.4, 0.18, 0.12), metal)
    # bollards along the kerb
    bol = JL.flat("bollard", (60, 62, 66), 0.6)
    for y in np.arange(-60, 120, 2.4):
        if abs(y - 0.0) < 2.0:
            continue
        JL.cyl(f"bol{int(y * 10)}", (CURB_X + 0.45, y, SIDE_Z + 0.4), 0.07, 0.8, bol, 10)


def trees():
    col = E.gltf_collection("island_tree_01")
    rnd = random.Random(7)
    for y in np.arange(-200, 420, 13.0):
        if abs(y - 2.0) < 7:
            continue
        E.instance(col, (CURB_X + 1.3, y + rnd.uniform(-2, 2), SIDE_Z), rnd.uniform(0, 6.28), rnd.uniform(0.55, 0.7))
    for y in np.arange(-200, 420, 11.0):
        E.instance(col, (-21.0, y + rnd.uniform(-2, 2), 0.24), rnd.uniform(0, 6.28), rnd.uniform(0.5, 0.65))


def bystanders():
    """a few people further along the sidewalk (static, standing / waiting)."""
    out = []
    spots = [((4.8, 17.0), 3.0), ((6.5, 29.0), 0.4), ((3.6, 41.0), 2.2), ((7.2, -14.0), -0.6), ((5.4, 55.0), 3.4)]
    for i, ((x, y), rz) in enumerate(spots):
        rnd = random.Random(40 + i)
        arm, parts = H.build_person(f"by{i}", age=rnd.randint(20, 50), weight=rnd.uniform(0.35, 0.6), gender=rnd.choice([0.0, 1.0]),
                                    tone=(0.29 + rnd.uniform(-0.03, 0.02), 0.17, 0.10), height=rnd.uniform(1.55, 1.72),
                                    outfit=rnd.choice(["shirt", "checked"]),
                                    shirt_color=rnd.choice([(0.30, 0.34, 0.40), (0.42, 0.20, 0.16), (0.40, 0.38, 0.32), (0.16, 0.26, 0.20)]),
                                    trouser_color=(0.05, 0.05, 0.06), tie=False, location=(x, y, SIDE_Z), rot_z=rz)
        H.relax_arms(arm)
        out.append(arm)
    return out


# ------------------------------------------------------------------ the person + phone
PH_W, PH_H, PH_T = 0.074, 0.156, 0.0085


def phone_frame():
    """phone centre + axes (world): r = screen right, u = screen up, n = screen normal (towards the eyes)."""
    eye = ME + Vector((0.0, 0.07, 1.56))
    c = ME + Vector((-0.04, 0.30, 1.05))
    n = (eye - c).normalized()
    r = Vector((1, 0, 0)); r = (r - n * r.dot(n)).normalized()
    u = n.cross(r).normalized()
    return c, r, u, n


def phone():
    c, r, u, n = phone_frame()
    M = Matrix((r, u, n)).transposed().to_4x4(); M.translation = c
    body_m = JL.flat("phone_body", (26, 27, 30), 0.35, metal=0.3)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * PH_W, v.co.y * PH_H, v.co.z * PH_T - PH_T / 2))
    me = bpy.data.meshes.new("phone"); bm.to_mesh(me); bm.free(); me.materials.append(body_m)
    body = JL.link(bpy.data.objects.new("phone", me)); body.matrix_world = M
    bv = body.modifiers.new("bev", "BEVEL"); bv.width = 0.008; bv.segments = 6
    # screen: emissive map image
    sm = bpy.data.materials.new("screen"); sm.use_nodes = True
    N, L = sm.node_tree.nodes, sm.node_tree.links
    for x in list(N):
        if x.type != "OUTPUT_MATERIAL":
            N.remove(x)
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(DATA, "screen_map.png"), check_existing=True)
    t.interpolation = "Cubic"; t.extension = "EXTEND"
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 1.30
    L.new(t.outputs["Color"], e.inputs["Color"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.3; gl.inputs["Color"].default_value = (0.008, 0.008, 0.008, 1)
    ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(gl.outputs[0], ad.inputs[1])
    L.new(ad.outputs[0], N["Material Output"].inputs["Surface"])
    sw, sh = PH_W - 0.006, PH_H - 0.008
    me = bpy.data.meshes.new("screen")
    me.from_pydata([(-sw / 2, -sh / 2, 0.0004), (sw / 2, -sh / 2, 0.0004), (sw / 2, sh / 2, 0.0004), (-sw / 2, sh / 2, 0.0004)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new();
    for li, (a, b) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = (a, b)
    me.materials.append(sm)
    scr = JL.link(bpy.data.objects.new("screen", me)); scr.matrix_world = M
    return body, scr


def person():
    arm, parts = H.build_person("kamu", age=26, weight=0.45, muscle=0.5, gender=1.0, tone=(0.29, 0.17, 0.10), height=1.70,
                                outfit="shirt", shirt_color=(0.16, 0.30, 0.36), trouser_color=(0.06, 0.06, 0.07), tie=False,
                                hair="black", location=tuple(ME), rot_z=math.pi)
    H.relax_arms(arm)
    c, r, u, n = phone_frame()
    # left hand holds the phone from its left edge / behind (the camera comes over the right shoulder); right arm down
    PP.reach(arm, "L", tuple(c - r * 0.012 - u * 0.060 - n * 0.030), pole=tuple(ME + Vector((-0.45, -0.15, 0.55))))
    PP.reach(arm, "R", tuple(ME + Vector((0.23, 0.04, 0.80))), pole=tuple(ME + Vector((0.35, -0.45, 1.05))))
    PP.look(arm, 0.0, 34.0)
    curl = {}
    for f_ in (2, 3, 4, 5):
        curl[f"finger{f_}-1.L"] = (55, 0, 0); curl[f"finger{f_}-2.L"] = (60, 0, 0); curl[f"finger{f_}-3.L"] = (35, 0, 0)
    try:
        H.pose(arm, curl)
    except Exception as ex:
        print("finger pose skipped", ex)
    return arm, parts


# ------------------------------------------------------------------ cameras (local metres)
def _phone_cam(dist, side=0.0, lift=0.0, aim=0.0):
    c, r, u, n = phone_frame()
    return (tuple(c + n * dist + r * side + u * lift), tuple(c + u * aim), 28, (0, 0, 1))


_c, _r, _u, _n = phone_frame()
OS = (2.62, -0.08, 1.80)                      # over the right shoulder
OS_T = tuple(_c + Vector((0, 0.06, 0.04)))
FIN = _phone_cam(0.190, 0.040, 0.070, 0.022)   # screen fills the frame (lens 38)
UP_OS = tuple((Vector((0, 0, 1)) + _u).normalized())   # half-way between world up and screen up
K_CITY = [
    # A: behind-right of the person, the avenue ahead
    (0.0, (2.95, -3.0, 1.76), (1.3, 5.5, 1.50), 30, (0, 0, 1)),
    (0.3, (2.945, -2.96, 1.76), (1.3, 5.45, 1.50), 30, (0, 0, 1)),
    (4.6, OS, OS_T, 32, UP_OS),
    (10.6, FIN[0], FIN[1], 38, tuple(_u)),
    # B: out of the screen, over the shoulder, then up and back; settle
    (127.0, FIN[0], FIN[1], 38, tuple(_u)),
    (132.6, OS, OS_T, 32, UP_OS),
    (140.6, (6.5, -10.5, 5.6), (1.6, 6.0, 2.6), 28, (0, 0, 1)),
    (144.0, (6.75, -11.1, 5.95), (1.6, 6.0, 2.75), 28, (0, 0, 1)),
]


def proj_points():
    c, r, u, n = phone_frame()
    return {"phone": np.array(c), "screen_tl": np.array(c - r * 0.034 + u * 0.074), "screen_br": np.array(c + r * 0.034 - u * 0.074),
            "head": np.array(ME + Vector((0, 0.05, 1.62))), "monas": np.array((MONAS[0], MONAS[1], 120.0))}


def build():
    d = np.load(os.path.join(DATA, "thamrin.npz"))
    E.hdri_world("kloofendal_48d_partly_cloudy_puresky", sun_az=-128.0, light=1.0, sun=3.2, backplate=True, bg_gain=0.80)
    ground(d)
    CL.buildings(d, keep=lambda xs, ys: ~((xs > CURB_X - 0.5) & (xs < CURB_X + 12.0) & (np.abs(ys) < 340)), name="bld")
    m = CL.monas(0.0); m.location = (MONAS[0], MONAS[1], 0.0)
    furniture()
    trees()
    phone()
    person()
    bystanders()
