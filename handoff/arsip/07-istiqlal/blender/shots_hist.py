"""Historical + people-on-site shots.
C1 Citadel Prins Frederik (1950s) | C2 demolition | K1 Soekarno on the cleared site facing the Katedral
G1 groundbreaking 24 Aug 1961 | CO1 construction aerial | SW Soekarno at dusk before the unfinished frame
R2 inauguration 1978 wide | R1 Soeharto at the plaque | T1A tunnel pavilion | T1B tunnel cutaway | E1 Eid crowd"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, ist_site as SI, istiqlal_set as S, props_hist as PH, people as P, mh_human as H, trees as T
from mathutils import Vector

FR = {"C1": 71, "C2": 60, "K1": 100, "G1": 129, "CO1": 77, "SW": 66, "R2": 72, "R1": 53, "T1A": 72, "T1B": 72, "E1": 104}
o = C.args()
SHOT = o.get("shot", "C1")
n = FR[SHOT]
sc = C.reset(o)
cam = C.camera(lens=28)
rnd = random.Random(7)


def day(el=40, az=230, energy=5.0, warm=False):
    col = (1.0, 0.88, 0.72) if warm else (1.0, 0.96, 0.9)
    C.sky(sun_elev=el, sun_rot=az, strength=0.24, sun_energy=energy, sun_color=col,
          cam_sky=((70, 118, 186), (170, 192, 214)) if not warm else ((86, 112, 160), (214, 180, 150)))


def crowd(kinds, pts, name):
    """pts: (x, y, rotz). Frozen people instanced with Geometry Nodes."""
    lib = P.crowd_lib(kinds, prefix=name)
    T.gn_scatter(name, lib, [(x, y, 0.0, r, 1.0, rnd.randrange(len(lib))) for (x, y, r) in pts])


def officials(k=4):
    return [lambda nm, c, s=s: P.official(nm, seed=s, collection=c) for s in range(k)]


def workers(k=3):
    return [lambda nm, c, s=s: P.worker(nm, seed=s + 20, collection=c) for s in range(k)]


def keys(a, b, ta, tb):
    C.key_cam(cam, [(1, a, ta), (n, b, tb)]); C.set_linear(cam, cam.data)


def dirt_site(x0, x1, y0, y1):
    m = S.mat("dirt", (0.20, 0.14, 0.09), rough=0.95, noise=0.3, noise_scale=0.15, bump=0.3)
    SI.plane("site_dirt", x0, y0, x1, y1, 0.05, m)


if SHOT in ("C1", "C2"):
    day(el=35, az=220)
    SI.build_site(era="1950", mosque=False, towers=False, monas=False, clear=(-150, 30, -85, 95))
    PH.citadel(at=(-60.0, 5.0), demolished=0.0 if SHOT == "C1" else 0.6)
    if SHOT == "C1":
        cam.data.lens = 26
        keys((140, -300, 120), (115, -265, 100), (-60, 0, 0), (-62, 5, 0))
    else:
        dirt_site(-150, 30, -85, 95)
        PH.ruin_wall(None, -60, -30, -33.0, h=5.0, seed=3)
        PH.rubble(None, (-46, -35.0), 5, n=240, seed=9, mounds=0)
        dz = PH.bulldozer(None, (-43, -43.5, 0.05), rot=math.radians(95))
        dz.keyframe_insert("location", frame=1); dz.location.y += 2.5; dz.keyframe_insert("location", frame=n)
        crowd(workers(3), [(-37.5, -41.5, math.radians(200)), (-48.5, -40.0, math.radians(150)), (-36.0, -45.0, math.radians(175))], "wk")
        cam.data.lens = 30
        keys((-31.5, -59.0, 3.0), (-32.5, -57.0, 2.8), (-43.6, -42.6, 2.0), (-43.6, -40.2, 2.0))
        C.set_linear(cam, cam.data, dz)

elif SHOT in ("K1",):
    day(el=38, az=240)
    SI.build_site(era="1950", mosque=False, towers=False, monas=False, clear=(-200, 60, -76, 80))
    dirt_site(-200, 60, -76, 80)
    PH.rubble(None, (-40, 10), 55, n=150, seed=4)
    # Soekarno 5 m in front of the camera, turned 3/4 towards us, head turned to the Katedral across the canal
    a, _ = P.soekarno(location=(-139.6, -69.0, 0), rot_z=math.radians(95))
    H.relax_arms(a); P.look(a, yaw=-40)
    for k, (dx, dy, r) in enumerate(((-2.6, -1.4, 10), (2.3, -2.2, -30))):
        j, _ = P.official(f"of{k}", seed=k + 5, location=(-139.6 + dx, -69.0 + dy, 0), rot_z=math.radians(r))
        H.relax_arms(j)
    cam.data.lens = 30
    keys((-138.4, -63.0, 1.75), (-138.6, -64.0, 1.72), (-150, -150, 14), (-150, -150, 15))
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 6.0; cam.data.dof.aperture_fstop = 8

elif SHOT == "G1":
    day(el=45, az=200)
    SI.build_site(era="1950", mosque=False, towers=False, monas=False, clear=(-200, 60, -76, 80))
    dirt_site(-200, 60, -76, 80)
    PH.pile_driver(None, (-10.0, 0.0), h=16)
    for k in range(6):
        PH.flag(None, (-22 + k * 4.6, -9.5), h=7.5, seed=k)
    # tribune with red-white cloth
    tb = S.Builder("tribune"); tb.box(S.mat("flag_red", (0.33, 0.015, 0.02), rough=0.8), -26, 14, 0, -6, 18, 0.9)
    tb.box(S.mat("flag_white", (0.42, 0.41, 0.39), rough=0.8), -26, 13.95, 0.9, -6, 18, 1.3); tb.finish()
    a, _ = P.soekarno(location=(-7.4, -4.2, 0), rot_z=math.radians(-20))
    H.relax_arms(a)
    pts = []
    for row in range(3):
        for k in range(22):
            ang = math.radians(15 + k * 7.0)          # north half-ring around the pile, open towards the camera
            r = 9.0 + row * 1.1
            x, y = -10 + r * math.cos(ang) * 1.25, 0 + r * math.sin(ang)
            pts.append((x + rnd.uniform(-0.25, 0.25), y + rnd.uniform(-0.25, 0.25), math.atan2(-y, -10 - x) + math.pi / 2 + rnd.uniform(-0.3, 0.3)))
    crowd(officials(3) + workers(2), pts, "g1c")
    cam.data.lens = 24
    keys((-1.5, -19.0, 2.3), (-3.0, -15.5, 2.1), (-9.0, 1.0, 3.6), (-9.0, 0.5, 3.2))

elif SHOT in ("CO1", "SW"):
    if SHOT == "CO1":
        day(el=40, az=210)
    else:
        C.sky(sun_elev=1.5, sun_rot=262, strength=0.12, sun_energy=0.8, sun_color=(1.0, 0.6, 0.35),
              cam_sky=((36, 52, 92), (210, 130, 90)), cam_sky_strength=0.9)
    SI.build_site(era="frame", mosque=True, towers=False, monas=SHOT == "CO1", clear=(-215, 65, -76, 80))
    dirt_site(-215, 65, -76, 80)
    PH.tower_crane(None, (60.0, -40.0), h=72, jib=55, rot=math.radians(150))
    PH.tower_crane(None, (-70.0, 55.0), h=60, jib=45, rot=math.radians(-40))
    if SHOT == "CO1":
        cam.data.lens = 24
        keys((260, -330, 170), (215, -300, 150), (-40, 0, 10), (-40, 0, 14))
    else:
        a, _ = P.soekarno(location=(-117.5, -108.5, 0), rot_z=math.radians(150))   # across the street, facing the frame
        H.relax_arms(a); P.look(a, pitch=10)
        cam.data.lens = 26
        keys((-122.5, -116.0, 1.4), (-122.0, -115.0, 1.45), (-45, 0, 22), (-45, 0, 23))
        cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 9.0; cam.data.dof.aperture_fstop = 5.6

elif SHOT == "R2":
    day(el=35, az=110)
    SI.build_site(era="1978", towers=False, monas=True)
    for k in range(10):
        PH.flag(None, (-200 + k * 20, -60), h=10, seed=k, scale=1.3)
    pts = [(x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.3, 0.3), math.radians(180) + rnd.uniform(-0.4, 0.4))
           for x in [-160 + i * 0.9 for i in range(150)] for y in [-62 - j * 1.1 for j in range(18)]]
    crowd(officials(4) + workers(3), pts, "r2c")
    cam.data.lens = 26
    keys((40, -180, 45), (30, -165, 40), (-80, -20, 12), (-80, -20, 14))

elif SHOT == "R1":
    # plaque on a marble pillar at the As-Salaam door: dark coffered ceiling, marble floor (prasasti.jpg)
    import interior as IN
    floor = S.mat("r1_floor", (0.30, 0.28, 0.25), rough=0.25, noise=0.12)
    b = S.Builder("r1"); b.box(floor, -10, -10, -0.05, 10, 10, 0)
    b.mesh_raw(IN.coffer_mat(), [(-10, -10, 5.0), (10, -10, 5.0), (10, 10, 5.0), (-10, 10, 5.0)], [(3, 2, 1, 0)])
    b.box(IN.carpet_mat(), -10, 1.2, 0.0, 10, 10, 0.02)
    b.finish()
    PH.prasasti_pillar(None, at=(0.0, 0.0), draped=True)
    s_, _ = P.soeharto(location=(-1.35, -0.75, 0), rot_z=math.radians(-35))
    H.relax_arms(s_)
    P.reach(s_, "L", (-0.93, -0.12, 1.55), pole=(-2.0, -1.2, 0.8))   # holding the drape cord
    for k, (x, y, r) in enumerate(((1.8, -1.6, 20), (2.6, -1.0, 30), (-2.6, -2.2, -40))):
        j, _ = P.official(f"r1o{k}", seed=k + 11, location=(x, y, 0), rot_z=math.radians(r))
        H.relax_arms(j)
    for x in (-3, 0, 3):
        L = bpy.data.objects.new("r1l", bpy.data.lights.new("r1l", "AREA")); L.data.size = 2.0; L.data.energy = 220
        L.data.color = (1.0, 0.86, 0.66); L.location = (x, -3, 4.8); sc.collection.objects.link(L)
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.5, 0.45, 0.4, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.2
    cam.data.lens = 32
    cam.data.lens = 26
    keys((-0.9, -6.4, 1.6), (-0.8, -5.6, 1.6), (-0.6, 0, 1.4), (-0.6, 0, 1.45))
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 5.6; cam.data.dof.aperture_fstop = 5.6

elif SHOT in ("T1A", "T1B"):
    day(el=40, az=210)
    info = SI.build_site(era="modern", clear=(-180, -120, -140, -100) if SHOT == "T1A" else None)
    PH.tunnel_pavilion(None, at=(-150.0, -125.0))
    if SHOT == "T1A":
        pts = [(-150 + rnd.uniform(-14, 14), -133 + rnd.uniform(-4, 2), rnd.uniform(0, 6.28)) for _ in range(14)]
        crowd(officials(2) + workers(3), pts, "t1c")
        cam.data.lens = 24
        keys((-141, -150, 1.7), (-143, -146, 1.7), (-150, -125, 3.0), (-150, -125, 3.2))
    else:
        PH.tunnel_cutaway(None, p0=(-150.0, -60.0), p1=(-150.0, -120.0), depth=6.0)
        # open the ground over the passage
        cut = bpy.data.objects.new("cut", bpy.data.meshes.new("cut"))
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((-150 + v.co.x * 12, -90 + v.co.y * 60, v.co.z * 20))
        bm.to_mesh(cut.data); bm.free()
        sc.collection.objects.link(cut); cut.hide_render = True; cut.hide_viewport = True
        for ob in list(sc.objects):
            if ob.type == "MESH" and ob.name.split(".")[0] in ("ground_s", "ground_n", "road_front", "canal", "plaza", "canalwalls_canal_wall", "pavilion_planter"):
                md = ob.modifiers.new("cut", "BOOLEAN"); md.object = cut; md.operation = "DIFFERENCE"; md.solver = "EXACT"
        pts = [(-150 + rnd.uniform(-2.5, 2.5), -60 - rnd.uniform(2, 58), rnd.choice((0.0, math.pi))) for _ in range(10)]
        lib = P.crowd_lib(officials(2) + workers(2), prefix="t1b")
        T.gn_scatter("t1bc", lib, [(x, y, -6.0 + 0.15, r, 1.0, rnd.randrange(len(lib))) for (x, y, r) in pts])
        cam.data.lens = 28
        cam.data.lens = 22
        keys((-128, -78, 7.5), (-131, -81, 6.0), (-150, -96, -4.5), (-150, -97, -4.5))

elif SHOT == "E1":
    day(el=30, az=110)
    info = SI.build_site(era="modern")
    geo = info["geo"]
    CX0, CX1, CY0, CY1 = geo["court"]
    kinds = [lambda nm, c, cl=cl, h=h, k=k: H.build_person(nm, age=30 + 9 * k, outfit="checked", shirt_color=cl, trouser_color=cl,
                                                         height=h, hair="black", peci=True, tie=False, collection=c)
             for k, (cl, h) in enumerate((((0.40, 0.395, 0.37), 1.68), ((0.36, 0.35, 0.33), 1.62), ((0.12, 0.12, 0.13), 1.72),
                                          ((0.30, 0.33, 0.36), 1.66)))]
    pts = []
    x = CX0 + 13                      # saf (rows) run north-south, shoulder to shoulder; rows step along X
    while x < CX1 - 1:
        y = CY0 + 12
        while y < CY1 - 12:
            if rnd.random() < 0.96:
                pts.append((x, y + rnd.uniform(-0.05, 0.05), -math.pi / 2 + rnd.uniform(-0.08, 0.08)))   # facing qibla (west)
            y += 0.62
        x += 1.25
    lib = P.crowd_lib(kinds, prefix="e1")
    T.gn_scatter("e1c", lib, [(x, y, 1.22, r, 1.0, rnd.randrange(len(lib))) for (x, y, r) in pts])
    cam.data.lens = 26
    keys((-60, -200, 160), (-70, -185, 150), (-125, 0, 0), (-128, 2, 0))

C.render(o, SHOT, 1, n)
