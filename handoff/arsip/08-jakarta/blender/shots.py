"""#08 Jakarta tenggelam: all shots. run: python shots.py -- shot=A1 engine=CYCLES res=0.5 samples=16 still=1,70
Shots (24 fps, frames counted from 1):
 A1 hook fly-in over the bay to the drowned mosque      A2 orbit + label (present day)
 B1 1996: dry land, intact mosque, port workers walking   C1 time-lapse: water rises, roof gone, seawall rises
 D1 tide staff in the sea (+3-4 mm)                      D2 land pole sinks (-20 cm)       G3 sinking slows (3,9 cm)
 E1 underground cross-section: wells suck groundwater     E2 clay layer squeezed, city drops
 F1 aerial North Jakarta, glowing seawall, low zone       G2 aerial: clean-water pipes spread (82%)
 G1 woman opens the kitchen tap                           H1 golden hour pull-back from the mosque (ending)
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, mathutils
import common as C
from env_ph import hdri_world, gltf_collection, instance, pbr
import jkt_lib as J

FR = {"A1": 142, "A2": 98, "B1": 108, "C1": 170, "D1": 127, "D2": 190, "E1": 182, "E2": 101, "F1": 170,
      "G1": 86, "G2": 70, "G3": 156, "H1": 296}
o = C.args()
SHOT = o.get("shot", "A1")
N = FR[SHOT]
sc = C.reset(o)
sc.frame_start, sc.frame_end = 1, N
sc.cycles.max_bounces = 4
sc.render.use_persistent_data = True
try:
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
except Exception:
    pass
rnd = random.Random(7)
DAY = "kloofendal_48d_partly_cloudy_puresky"
GOLD = "qwantani_late_afternoon_puresky"
WALL = [(-260, 30), (-120, 27), (-40, 24), (0, 23), (40, 24.5), (110, 28), (260, 36)]
C.PROJ = {}


def proj(**kw):
    C.PROJ.update({k: ",".join(str(round(x, 2)) for x in v) for k, v in kw.items()})


def world(kind="day", **kw):
    if kind == "gold":
        sc.view_settings.exposure = float(o.get("exposure", -0.45))
        return hdri_world(GOLD, sun_az=kw.get("sun_az", 200), light=0.9, sun=kw.get("sun", 3.2), backplate=True,
                          bg_gain=kw.get("bg", 0.7), sun_color=(1.0, 0.78, 0.52))
    sc.view_settings.exposure = float(o.get("exposure", -0.55))
    return hdri_world(DAY, sun_az=kw.get("sun_az", 160), light=0.9, sun=kw.get("sun", 3.6), backplate=True, bg_gain=kw.get("bg", 0.62))


def behind_wall(x, y):
    for (x0, y0), (x1, y1) in zip(WALL, WALL[1:]):
        if x0 <= x <= x1:
            return y < y0 + (y1 - y0) * (x - x0) / (x1 - x0) + 4.0
    return True


def city_behind(z=-1.3, palms=True, near=True):
    """Muara Baru behind the seawall: kampung, rusunawa, Pluit towers, port cranes, palms."""
    J.mesh_obj("land", [(-900, 25, z), (900, 25, z), (900, 1500, z), (-900, 1500, z)], [(0, 1, 2, 3)], J.flat("land", (92, 88, 78), 0.95))
    if near:
        J.kampung((-220, 220, 26, 160), z, 4000, seed=4, size=(3.2, 5.0), storeys=(1, 3), avoid=behind_wall, grid=(5.2, 7.4))
    J.kampung((-300, 300, 160, 520), z, 5000, seed=5, size=(4.0, 7.0), storeys=(2, 4), grid=(7, 9.5), name="kampung2")
    J.kampung((-700, 700, 520, 1100), z, 6000, seed=6, size=(5.0, 9.0), storeys=(2, 4), grid=(11, 13), name="kampung3")
    r = random.Random(2)
    for i, (x, y) in enumerate([(-70, 95), (-35, 100), (40, 110), (75, 104), (-120, 130), (120, 140)]):
        J.flats_block((x, y, z), 34, 12, 5, rot=math.radians(r.uniform(-6, 6)), name=f"rusun{i}")
    for i, (x, y, f) in enumerate([(-180, 420, 32), (-140, 470, 40), (150, 450, 28), (200, 520, 36), (60, 600, 45), (-40, 640, 30),
                                   (-320, 560, 38), (330, 700, 50), (-420, 800, 44), (0, 900, 55)]):
        J.flats_block((x, y, z), 28, 28, f, rot=math.radians(r.uniform(-20, 20)), col=(128, 136, 142), name=f"tower{i}")
    for k, x in enumerate((210, 245, 280)):
        J.gantry_crane((x, 300 + k * 10, z), rot=math.radians(80))
    if palms:
        try:
            pal = [gltf_collection("island_tree_01"), gltf_collection("island_tree_02")]
            for k in range(30):
                x = r.uniform(-150, 150); y = 34 + r.uniform(0, 50)
                if abs(x) < 9:
                    continue
                instance(pal[k % 2], (x, y, z), r.uniform(0, 6.28), r.uniform(1.4, 2.0))
        except Exception as e:
            print("no palms", e)


def set_sea(gold=False):
    world("gold" if gold else "day", sun_az=235 if gold else 160)
    J.sea_water()
    J.mosque_ruin(0, 0, rot=math.radians(-8))
    J.seawall(WALL, top=2.7, bottom=-3.5, thick=1.8)
    city_behind()
    for k, (x, rot, col) in enumerate([(-46, 0.05, (40, 92, 120)), (-31, -0.04, (150, 60, 44)), (28, 0.06, (52, 110, 80)), (47, 0.12, (40, 80, 130))]):
        J.boat((x, 19.8 if x < 0 else 20.8, 0.0), rot=rot, col=col, seed=k)
    # a couple of boats out in the bay
    J.boat((-60, -120, 0.0), rot=0.6, col=(150, 60, 44), seed=7)
    J.boat((80, -200, 0.0), rot=-0.3, col=(40, 92, 120), seed=8)


def cam_keys(cam, keys):
    C.key_cam(cam, keys)
    C.linear_all()


# ------------------------------------------------------------------ shots
cam = C.camera(lens=26)

if SHOT in ("A1", "A2", "H1"):
    set_sea(gold=SHOT == "H1")
    proj(mosque=(0, 0, 4.2), wall=(30, 24, 2.7))
    if SHOT == "A1":
        # low drone over the water, rising slightly, pushing in to the mosque
        cam_keys(cam, [(1, (-17, -56, 3.0), (0, 0, 2.5)), (N, (-12, -32, 9.5), (1.5, 4, 1.2))])
    elif SHOT == "A2":
        cam.data.lens = 28
        cam_keys(cam, [(1, (-14, -30, 11.0), (1.5, 4, 1.2)), (N, (12, -29, 10.0), (0, 4, 1.4))])
    else:
        # ending: close on the ruin, slow pull-back + rise until seawall and city fill the frame; holds ~4 s at the end
        cam.data.lens = 30
        cam_keys(cam, [(1, (15, -56, 6.4), (-1.2, 0, 2.6)), (200, (16, -60, 16.0), (0, 18, 3.0)), (N, (18, -80, 21.0), (0, 26, 4.0))])

elif SHOT in ("B1", "C1"):
    # 1996: the same corner is dry land. ground at the mosque floor level (z=-1.6), no seawall yet; sea further out (-y)
    world("day", sun_az=160)
    gz = -1.6
    asph = pbr("ground96", "brown_mud_dry", scale=6.0, macro=0.35, tint=(0.75, 0.72, 0.66))
    J.mesh_obj("ground96", [(-600, -70, gz), (600, -70, gz), (600, 1500, gz), (-600, 1500, gz)], [(0, 1, 2, 3)], asph)
    road = pbr("road96", "asphalt_02", scale=5.0, macro=0.3, tint=(0.8, 0.8, 0.8))
    J.mesh_obj("road96", [(-600, -22, gz + 0.02), (600, -22, gz + 0.02), (600, -14, gz + 0.02), (-600, -14, gz + 0.02)], [(0, 1, 2, 3)], road)
    sea = J.sea_water()
    sea.data.vertices[2].co.y = 23.0; sea.data.vertices[3].co.y = 23.0  # sea side of the (future) wall line only
    sea.location.z = -2.4  # the bay, 70 m out
    J.mosque_ruin(0, 0, rot=math.radians(-8), intact=True, waterline=-50)
    intact = dict(J.LAST)
    # behind: the same kampung (no wall yet), houses one storey lower on the land
    J.mesh_obj("land", [(-900, 25, -1.3), (900, 25, -1.3), (900, 1500, -1.3), (-900, 1500, -1.3)], [(0, 1, 2, 3)], J.flat("land", (92, 88, 78), 0.95))
    J.kampung((-220, 220, 27, 160), -1.3, 4000, seed=4, size=(3.2, 5.0), storeys=(1, 3), avoid=behind_wall, grid=(5.2, 7.4))
    J.kampung((-300, 300, 160, 520), gz, 5000, seed=5, size=(4.0, 7.0), storeys=(1, 3), grid=(7, 9.5), name="kampung2")
    J.kampung((-260, 260, -68, -44), gz, 400, seed=9, size=(6.0, 12.0), storeys=(1, 2), grid=(14, 16), name="gudang")  # port warehouses
    for k, x in enumerate((210, 245)):
        J.gantry_crane((x, 300 + k * 10, gz), rot=math.radians(80))
    for k in range(6):
        J.boat((-120 + k * 45, -82 - (k % 2) * 6, -2.4), rot=0.1 * k, col=[(40, 92, 120), (150, 60, 44), (52, 110, 80)][k % 3], seed=20 + k)
    proj(mosque=(0, 0, 6.5))
    import people08 as P8
    import mh_human as H
    walkers = []
    paths = [[(-26, -18), (-4, -9)], [(-30, -19.5), (-6, -10)], [(24, -17), (5, -9)], [(-40, -16), (-14, -12)], [(30, -21), (9, -10)]]
    nw = 5 if SHOT == "B1" else 4
    for i in range(nw):
        arm, parts = P8.port_worker(f"w{i}", 30 + i, location=(paths[i][0][0], paths[i][0][1], gz))
        H.relax_arms(arm)
        p = paths[i] if SHOT == "B1" else paths[i][::-1]
        if SHOT == "C1":
            p = [(-6 + i * 4, -9), (-40 + i * 25, -40)]
        f0 = 1 + i * 6
        f1 = N if SHOT == "B1" else 70
        P8.walk(arm, p, f0, f1)
        walkers.append((arm, parts))
    if SHOT == "B1":
        cam.data.lens = 30
        cam.data.lens = 24
        cam_keys(cam, [(1, (-17, -37, 1.8), (0, 0, 2.8)), (N, (-12, -34, 2.0), (0, 0, 2.8))])
    else:
        # time-lapse: locked-off drone, water rises past the floor, windows/roof go, seawall rises at the end
        cam.data.lens = 26
        cam.location = (-13, -30, 12.5); C.look_at(cam, (2.0, 6, 1.0))
        sea.location.z = -2.4; sea.keyframe_insert("location", frame=1)
        sea.location.z = -1.75; sea.keyframe_insert("location", frame=40)
        sea.location.z = 0.0; sea.keyframe_insert("location", frame=150)
        J.interp(sea)
        J.mosque_ruin(0, 0, rot=math.radians(-8))  # ruin version, shown from frame 95
        ruin = dict(J.LAST)
        ruin_root = bpy.data.objects["Mosque.001"]
        int_root = bpy.data.objects["Mosque"]

        def vis(objs, f_on, f_off):
            for ob in objs:
                for f, h in ((1, f_on > 1), (f_on, False), (f_off, True)):
                    if f < 1:
                        continue
                    ob.hide_render = h; ob.hide_viewport = h
                    ob.keyframe_insert("hide_render", frame=f); ob.keyframe_insert("hide_viewport", frame=f)
        allint = [c for c in int_root.children]
        allruin = [c for c in ruin_root.children]
        vis(intact["win"], 1, 60)
        vis([c for c in allint if c not in intact["win"] and c not in intact["roof"]], 1, 95)
        vis(intact["roof"], 1, 80)
        vis(allruin, 95, 10 ** 6)
        wall = J.seawall(WALL, top=2.7, bottom=-3.5, thick=1.8)
        wall.scale.z = 0.0; wall.keyframe_insert("scale", frame=120)
        wall.scale.z = 1.0; wall.keyframe_insert("scale", frame=160)
        # clouds race: rotate the panorama
        mp = [n for n in sc.world.node_tree.nodes if n.type == "MAPPING"][0]
        r0 = mp.inputs["Rotation"].default_value[2]
        mp.inputs["Rotation"].default_value[2] = r0; mp.inputs["Rotation"].keyframe_insert("default_value", frame=1)
        mp.inputs["Rotation"].default_value[2] = r0 + 0.9; mp.inputs["Rotation"].keyframe_insert("default_value", frame=N)

elif SHOT in ("D1", "D2", "G3"):
    # two tide staffs at the shore: one in the sea, one on land. The land block (with houses) sinks.
    world("day", sun_az=150, sun=3.0)
    J.sea_water()
    land = bpy.data.objects.new("landblock", None); J.link(land)
    gmat = pbr("shore", "brown_mud_dry", scale=5.0, macro=0.3, tint=(0.72, 0.68, 0.6))
    blk = J.box("shoreblk", (0, 60, -3.0), (400, 100, 6.0), gmat); blk.location.z = -2.3; blk.parent = land  # top at z=+0.7
    rip = J.stained_plaster("riprap", base=(120, 118, 110), waterline=0.0, tid="concrete_wall_008")
    J.box("edge", (0, 10.2, -1.3), (400, 0.6, 4.0), rip).parent = land
    kp = J.kampung((-120, 120, 26, 110), 0.7, 900, seed=11, size=(3.2, 5.0), storeys=(1, 2), grid=(5.5, 7.5), name="kampungD")
    kp.parent = land
    staff_m = bpy.data.materials.new("staff"); staff_m.use_nodes = True
    nt = staff_m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    wv = nt.nodes.new("ShaderNodeMath"); wv.operation = "MULTIPLY"; wv.inputs[1].default_value = 10.0; nt.links.new(sep.outputs["Z"], wv.inputs[0])
    fr_ = nt.nodes.new("ShaderNodeMath"); fr_.operation = "FRACT"; nt.links.new(wv.outputs[0], fr_.inputs[0])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; nt.links.new(fr_.outputs[0], gt.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*J.lin((200, 170, 30)), 1); mx.inputs[7].default_value = (*J.lin((24, 24, 24)), 1)
    nt.links.new(gt.outputs[0], mx.inputs["Factor"]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    s1 = J.box("staff_sea", (-6, 4, 1.0), (0.32, 0.06, 4.0), staff_m)
    J.cyl("post_sea", (-6, 4.1, 0.5), 0.09, 5.0, J.flat("post", (90, 90, 88), 0.6), 10)
    s2 = J.box("staff_land", (6, 13.5, 2.7), (0.32, 0.06, 4.0), staff_m); s2.parent = land
    J.cyl("post_land", (6, 13.6, 2.2), 0.09, 4.0, J.flat("post", (90, 90, 88), 0.6), 10).parent = land
    # 3D arrows (info in the world): cyan small up (sea), red big down (land)
    def arrow(name, pos, length, col, up=True):
        m = J.flat(name, (10, 10, 10), 0.5, emit=col, emit_str=4.0)
        shaft = J.cyl(name + "s", (0, 0, length / 2), 0.07, length, m, 12)
        head = J.cyl(name + "h", (0, 0, length + 0.15), 0.2, 0.3, m, 16)
        bpy.context.view_layer.objects.active = head
        hd = head.data
        for v in hd.vertices:
            if v.co.z > 0:
                v.co.x *= 0.01; v.co.y *= 0.01
        root = bpy.data.objects.new(name, None); J.link(root)
        shaft.parent = root; head.parent = root
        root.location = pos
        root.rotation_euler = (0, 0, 0) if up else (math.pi, 0, 0)
        return root
    if SHOT == "D1":
        a = arrow("arrow_sea", (-5.4, 4.0, 0.05), 0.5, (40, 220, 255))
        a.scale = (1, 1, 0.01); a.keyframe_insert("scale", frame=20)
        a.scale = (1, 1, 1); a.keyframe_insert("scale", frame=60)
        proj(sea=(-5.4, 4.0, 0.9))
        cam.data.lens = 32
        cam_keys(cam, [(1, (-11, -9, 1.6), (-6, 4, 0.8)), (N, (-9, -7.5, 1.4), (-5.5, 4, 0.8))])
    else:
        drop = 1.1 if SHOT == "D2" else 0.35
        f_a, f_b = (25, N - 20) if SHOT == "D2" else (10, N)
        land.location.z = 0.0; land.keyframe_insert("location", frame=f_a)
        land.location.z = -drop; land.keyframe_insert("location", frame=f_b)
        J.interp(land, "BEZIER")
        a = arrow("arrow_land", (6.8, 13.4, 4.4), 2.2 if SHOT == "D2" else 0.8, (255, 60, 50), up=False)
        a.scale = (1, 1, 0.01); a.keyframe_insert("scale", frame=f_a)
        a.scale = (1, 1, 1); a.keyframe_insert("scale", frame=f_a + 40)
        proj(land=(6.8, 13.4, 3.2))
        cam.data.lens = 30
        if SHOT == "D2":
            cam_keys(cam, [(1, (-7, -9, 2.0), (-1, 8, 1.6)), (N, (2, -8, 2.6), (6, 12, 1.8))])
        else:
            cam_keys(cam, [(1, (2, -6, 2.6), (6, 12, 1.8)), (N, (3, -5, 2.4), (6, 12, 1.6))])

elif SHOT in ("E1", "E2"):
    import xsec
    xsec.build(sc, cam, SHOT, N, proj)

elif SHOT in ("F1", "G2"):
    import aerial
    aerial.build(sc, cam, SHOT, N, proj, world)

elif SHOT == "G1":
    import kitchen
    kitchen.build(sc, cam, N, proj)

C.render(o, SHOT, 1, N)
