"""Exterior shots of the modern Istiqlal (with Katedral, Monas).  usage: ... shots_ext.py -- shot=H1 engine=CYCLES ..."""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, ist_site as SI, istiqlal_set as S
from mathutils import Vector

FPS = 24
SHOTS = {
    # name: frames, sun elevation, sun azimuth, lit facade
    "H1": dict(n=58, el=24, az=250, lit=False),
    "H2": dict(n=65, el=24, az=250, lit=False),
    "K1": dict(n=100, el=55, az=200, lit=False),
    "D1": dict(n=121, el=40, az=230, lit=False),
    "E1": dict(n=104, el=30, az=110, lit=False),
    "F1": dict(n=146, el=10, az=255, lit=False),
    "F2": dict(n=184, el=-4, az=262, lit=True),
}
o = C.args()
SHOT = o.get("shot", "H1")
S_ = SHOTS[SHOT]
sc = C.reset(o)
CLEAR = {"F1": (-340, -230, -390, -270), "H2": (-60, -10, -135, -100)}
info = SI.build_site(era="modern", lit=S_["lit"], clear=CLEAR.get(SHOT))
geo = info["geo"]

if S_["el"] > 0:
    sun_col = (1.0, 0.86, 0.68) if S_["el"] < 15 else ((1.0, 0.93, 0.82) if S_["el"] < 30 else (1.0, 0.97, 0.92))
    cam_sky = ((70, 118, 186), (170, 192, 214)) if S_["el"] >= 15 else ((78, 110, 170), (226, 186, 150))
    C.sky(sun_elev=S_["el"], sun_rot=S_["az"], strength=0.24, sun_energy=5.2 if S_["el"] > 15 else 4.0,
          sun_color=sun_col, cam_sky=cam_sky)
else:
    # dusk: deep blue sky, warm horizon, no sun; facade lights carry the shot
    C.sky(sun_elev=2, sun_rot=S_["az"], strength=0.10, sun_energy=0.0, cam_sky=((22, 38, 78), (150, 104, 92)), cam_sky_strength=0.9)
    sc.view_settings.exposure = 0.1
    # street lights along the plaza
    for x in range(-240, 90, 24):
        L = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "POINT"))
        L.data.energy = 3500; L.data.color = (1.0, 0.78, 0.5); L.data.shadow_soft_size = 0.4
        L.location = (x, -70, 7); sc.collection.objects.link(L)
    # flood lights onto the dome and facade
    for k in range(4):
        a = math.radians(45 + 90 * k)
        L = bpy.data.objects.new("flood", bpy.data.lights.new("flood", "SPOT"))
        L.data.energy = 8.0e5; L.data.spot_size = math.radians(40); L.data.color = (1.0, 0.86, 0.7)
        L.location = (70 * math.cos(a), 70 * math.sin(a), 40)
        L.rotation_euler = (Vector((0, 0, 32)) - L.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(L)

cam = C.camera(lens=28)
n = S_["n"]
HALL_C = Vector((0, 0, 30))
DOME_C = Vector((0, 0, geo["dome_z"] + 10))


def path(keys, lens=None):
    C.key_cam(cam, keys)
    C.set_linear(cam, cam.data)


if SHOT == "H1":
    # hook: high aerial, slow descent towards the dome (ref ext_c)
    cam.data.lens = 24
    path([(1, (330, -420, 230), (-55, -5, 22)), (n, (270, -335, 160), (-50, -5, 24))])
elif SHOT == "H2":
    # low angle from the courtyard: minaret + cupola + dome
    cam.data.lens = 20
    path([(1, (-38, -118, 1.7), (-8, 0, 40)), (n, (-30, -116, 1.7), (-4, 0, 42))])
elif SHOT == "K1":
    # top-down-ish: Istiqlal and Katedral across the canal/road
    cam.data.lens = 30
    path([(1, (-80, -330, 520), (-98, -84, 0)), (n, (-82, -300, 470), (-100, -86, 0))])
elif SHOT == "D1":
    # orbit around the dome on the roof level
    cam.data.lens = 30
    keys = []
    for i, f in enumerate((1, n // 2, n)):
        a = math.radians(-120 + 40 * i / 2)
        keys.append((f, (110 * math.cos(a), 110 * math.sin(a), 52), (0, 0, geo["dome_z"] + 9)))
    path(keys)
elif SHOT == "E1":
    cam.data.lens = 26
    path([(1, (-60, -200, 160), (-125, 0, 0)), (n, (-70, -185, 150), (-128, 2, 0))])
elif SHOT == "F1":
    # Istiqlal + Katedral in one frame (golden hour), from across the street, slow push
    cam.data.lens = 26
    path([(1, (-292, -340, 46), (-90, -70, 30)), (n, (-278, -318, 42), (-90, -70, 30))])
elif SHOT == "F2":
    cam.data.lens = 24
    path([(1, (190, -260, 90), (-50, -5, 30)), (n, (300, -420, 170), (-55, -5, 28))])

# ---- Eid crowd for E1: rows of worshippers in white on the courtyard ----
if SHOT == "E1":
    import mh_human as H
    tmp = bpy.data.collections.new("crowd_src"); sc.collection.children.link(tmp)
    srcs = []
    for k, (cl, h) in enumerate((((0.40, 0.395, 0.37), 1.68), ((0.36, 0.35, 0.33), 1.62), ((0.12, 0.12, 0.13), 1.72))):
        arm, parts = H.build_person(f"cw{k}", age=35 + 10 * k, outfit="checked", shirt_color=cl, trouser_color=cl,
                                    height=h, hair="black", peci=True, collection=tmp)
        H.relax_arms(arm)
        srcs.append((arm, parts))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lib = []
    for arm, parts in srcs:
        c2 = bpy.data.collections.new(arm.name + "_static"); sc.collection.children.link(c2)
        for p in parts:
            me = bpy.data.meshes.new_from_object(p.evaluated_get(dg))
            me.transform(p.matrix_world)
            ob = bpy.data.objects.new(p.name + "_s", me); c2.objects.link(ob)
            dec = ob.modifiers.new("dec", "DECIMATE"); dec.ratio = 0.15
        bpy.context.view_layer.layer_collection.children[c2.name].exclude = True
        lib.append(c2)
    bpy.context.view_layer.layer_collection.children[tmp.name].exclude = True
    CX0, CX1, CY0, CY1 = geo["court"]
    rnd = random.Random(4)
    y = CY1 - 13
    while y > CY0 + 12:
        x = CX0 + 13
        while x < CX1 - 1:
            if rnd.random() < 0.96:
                e = bpy.data.objects.new("w", None); e.instance_type = "COLLECTION"
                e.instance_collection = lib[0] if rnd.random() < 0.55 else (lib[1] if rnd.random() < 0.8 else lib[2])
                e.location = (x + rnd.uniform(-0.1, 0.1), y, 1.22); e.rotation_euler = (0, 0, math.pi / 2 + rnd.uniform(-0.08, 0.08))
                sc.collection.objects.link(e)
            x += 0.62
        y -= 1.25

C.render(o, SHOT, 1, n)
