"""#13 Baiturrahman: per-shot scene setup. States: 'pagi' (26 Dec 2004 before the wave), 'banjir' (water around the
mosque), 'sesudah' (mud + ruins), 'kini' (today: rebuilt city, umbrellas, siren, evacuation building).
Mosque front faces -Y; sea far at +X (north); morning sun from the ESE."""
import math, random
import bpy
from mathutils import Vector
import common as C
import jkt_lib as J
import kampung2 as K
import world13 as W
import props13 as P

WL = 1.4                 # flood level at the mosque (water reaches the top step; silt line on the walls)
EVAC = Vector((-150.0, -150.0, 0.0))
SIREN = Vector((40.0, -84.0, 0.0))


def _sun(elev=22.0, rot=-113.0, energy=4.4):
    sun = C.sky(sun_elev=elev, sun_rot=rot, sun_energy=energy, cam_sky=((70, 118, 186), (160, 188, 214)))
    # glossy rays (water, domes) see the camera sky gradient, not the bright Nishita horizon (no white glare)
    nt = bpy.context.scene.world.node_tree
    lp = [n for n in nt.nodes if n.type == "LIGHT_PATH"][0]
    mix = [n for n in nt.nodes if n.type == "MIX_SHADER"][0]
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])
    return sun


def _cam(pos, tgt, lens):
    cam = C.camera(lens=lens)
    cam.location = pos; C.look_at(cam, tgt)
    cam.data.clip_end = 12000
    return cam


def _move(cam, f0, f1, p0, t0, p1, t1, lens=None):
    C.key_cam(cam, [(f0, p0, t0), (f1, p1, t1)])
    C.set_linear(cam)
    if lens:
        cam.data.lens = lens


# ------------------------------------------------------------------ states
def pagi(col, people=None, city=True, radius=300, tower_tilt=0.0, hills=True):
    _sun()
    mq = W.mosque(col)
    W.courtyard(col); W.palms(col)
    if city:
        W.city(col, radius=radius)
    if hills:
        W.hills(col)
    if tower_tilt:
        mq["tower_root"].rotation_euler = (math.radians(tower_tilt * 0.35), math.radians(tower_tilt), 0)
    if people:
        P.crowd(col, people)
    return mq


def _muddy_yard():
    mud = P.mud_mat("yard_mud", wet=0.4)
    for o in bpy.data.objects:
        if o.name.startswith(("yard_grass", "pool_walk", "path_ring", "tower_path", "gate_path")):
            o.data.materials.clear(); o.data.materials.append(mud)
        if o.name.startswith("pool_w"):
            o.data.materials.clear(); o.data.materials.append(P.flood_mat("pool_mud", None, (52, 44, 32)))


def sesudah(col, radius=420, tents=False, debris_yard=True):
    """after the wave: mosque standing with a silt line, ruins and mud all round."""
    _sun()
    mq = W.mosque(col, waterline=WL + 0.9)
    mq["tower_root"].rotation_euler = (math.radians(0.9), math.radians(2.6), 0)
    W.courtyard(col, waterline=WL + 0.9)
    _muddy_yard()
    W.hills(col)
    x0, x1, y0, y1 = W.FENCE
    P.aftermath(col, radius=radius, keep=[(x0 - 2, x1 + 2, y0 - 2, y1 + 2)])
    P.fallen_trees(col, [(-50, -20), (50, 16), (-62, -84), (40, -92)])
    rnd = random.Random(9)
    if debris_yard:
        P.debris(col, 70, (x0 + 4, x1 - 4, y0 + 4, POR_FRONT - 6), seed=12, level=0.0, kinds=("plank", "sheet", "beam", "plank", "trunk"), z=0.08)
        P.debris(col, 26, (x0 + 4, x1 - 4, y0 + 2, y0 + 10), seed=13, level=0.0, kinds=("plank", "sheet", "car", "trunk"), z=0.1)
        import env_ph as E
        libs = P._M["wreck_libs"]
        rr = random.Random(14)
        k = 0
        while k < 46:
            x, y = rr.uniform(x0 + 4, x1 - 4), rr.uniform(y0 + 4, y1 - 4)
            if (-33 < x < 33 and W.POR_Y - 6 < y < 22) or (abs(x) < 10 and -72 < y < -31):
                continue
            k += 1
            W.to_col([E.instance(rr.choice(libs), (x, y, 0.02), rr.uniform(0, 6.28), rr.uniform(0.6, 1.0))], col)
    if tents:
        P.tents(col, (-60, 60, -95, -36), 26, seed=4)
    return mq


POR_FRONT = W.POR_Y - 3.0


def kini(col, radius=320, people=None):
    _sun()
    mq = W.mosque(col, today=True)
    W.courtyard(col, today=True)
    W.palms(col, seed=6)
    W.city(col, radius=radius, seed=21)
    W.hills(col)
    P.umbrellas(col)
    P.siren(col, SIREN)
    P.evac_building(col, EVAC)
    if people:
        P.crowd(col, people)
    return mq


def _people_ring(n, area, seed, z=0.0, face=None):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        r = face if face is not None else rnd.uniform(-math.pi, math.pi)
        out.append((x, y, z, r + rnd.uniform(-0.4, 0.4)))
    return out


def _cracks(root, f0=None, f1=None):
    """dark jagged cracks on the tower shaft (local coords of the tower); grow between f0..f1 if given."""
    m = J.flat("crack", (18, 16, 14), 0.9)
    rnd = random.Random(4)
    out = []
    for c in range(3):
        a0 = math.radians(-120 + c * 50)
        z = 9.5 + c * 3.0
        a = a0
        for k in range(22):
            da = rnd.uniform(-0.05, 0.09); dz = rnd.uniform(0.25, 0.6)
            p = Vector((math.cos(a) * 2.13, math.sin(a) * 2.13, z))
            q = Vector((math.cos(a + da) * 2.13, math.sin(a + da) * 2.13, z + dz))
            mid = (p + q) / 2; L = (q - p).length
            s = J.box("crack", mid, (0.05 + rnd.uniform(0, 0.04), 0.03, L), m)
            s.rotation_mode = "QUATERNION"
            s.rotation_quaternion = (q - p).to_track_quat("Z", "X")
            s.parent = root; s.location = mid
            if f0 is not None:
                fk = f0 + int((f1 - f0) * (c * 0.15 + k / 22 * 0.6))
                s.scale = (1, 1, 0.001); s.keyframe_insert("scale", frame=f0)
                s.keyframe_insert("scale", frame=fk)
                s.scale = (1, 1, 1); s.keyframe_insert("scale", frame=fk + 3)
            out.append(s)
            a += da; z += dz
    for o in out:
        for cc in list(o.users_collection):
            cc.objects.unlink(o)
        bpy.context.scene.collection.objects.link(o)
    return out


def build(name, spec, opts):
    sc = bpy.context.scene
    f0, f1 = spec["f"]
    cam = globals()["shot_" + name](sc.collection, f0, f1, spec)
    sc.camera = cam
    return cam


# ------------------------------------------------------------------ MASALAH (hook, intro, quake)
def shot_A(col, f0, f1, spec):
    sesudah(col)
    return _cam((-150, -250, 72), (0, -12, 6), 34)


def shot_B(col, f0, f1, spec):
    sesudah(col)
    return _cam((16, -90, 2.6), (0, -22, 10.5), 26)


def shot_C(col, f0, f1, spec):
    pagi(col, people=_people_ring(10, (-20, 20, -92, -30), 3))
    spec["proj"] = {"masjid": "0,0,30"}
    return _cam((21, -95, 3.2), (0, -12, 12.5), 24)


def shot_D(col, f0, f1, spec):
    pagi(col, people=_people_ring(6, (-12, 12, -40, -30), 4))
    spec["proj"] = {"portal": f"0,{W.POR_Y},{W.PL + 13}"}
    return _cam((-14, -64, 2.4), (0, -22, 13), 30)


def shot_D2(col, f0, f1, spec):
    pagi(col)
    return _cam((64, -62, 5.5), (8, -2, 14), 30)


def shot_E(col, f0, f1, spec):
    pagi(col, people=_people_ring(14, (-14, 14, -72, -30), 5))
    return _cam((-15, -92, 2.0), (-2, -44, 6), 30)


def shot_F(col, f0, f1, spec):
    pagi(col, people=_people_ring(6, (-10, 10, -96, -84), 6))
    return _cam((8, -96, 1.7), (0, -80, 17), 22)


def shot_F2(col, f0, f1, spec):
    pagi(col, radius=420)
    return _cam((-72, -128, 40), (0, -22, 6), 28)


def shot_G(col, f0, f1, spec):
    mq = pagi(col, people=_people_ring(5, (-12, 12, -100, -90), 7))
    r = mq["tower_root"]
    r.rotation_euler = (0, 0, 0); r.keyframe_insert("rotation_euler", frame=f0 + 10)
    r.rotation_euler = (math.radians(0.9), math.radians(2.6), 0); r.keyframe_insert("rotation_euler", frame=f1 - 16)
    _cracks(r, f0 + 6, f1 - 20)
    return _cam((15, -99, 1.7), (0, -80, 18), 26)


def shot_H(col, f0, f1, spec):
    mq = pagi(col, tower_tilt=2.6)
    _cracks(mq["tower_root"])
    return _cam((-10, -96, 1.6), (0, -62, 14), 22)


def shot_I(col, f0, f1, spec):
    """street outside the front fence: people gathered after the quake; no warning siren anywhere."""
    pagi(col, people=_people_ring(16, (-52, -28, -110, -100), 8), tower_tilt=2.6)
    return _cam((-62, -106, 2.0), (10, -88, 7), 26)


def shot_J(col, f0, f1, spec):
    """the coast (Ulee Lheue, ~3 km north): the sea draws back, exposing the sea floor; people walk out to look."""
    _sun()
    import coast13 as CO
    CO.coast(col, f0, f1)
    return _cam((CO.X0 + 8, -34, 3.2), (CO.X0 + 95, 8, -0.6), 28)


def shot_K(col, f0, f1, spec):
    """black water full of debris enters the city: the tongue comes down the front street toward the camera."""
    pagi(col, people=None, radius=220)
    xs, xe = 52.0, -4.0
    P.front_wave(col, (-118, -96), xs, xe, f0, f1, h=1.9)
    v = (xe - xs) / ((f1 - f0) / 24.0)
    P.debris(col, 46, (xs + 0.5, xs + 60, -116, -98), seed=21, level=1.85, f0=f0, f1=f1, drift=(v, 0.0),
             kinds=("plank", "sheet", "beam", "trunk", "plank", "sheet", "car"))
    return _cam((-22, -104, 2.4), (20, -104, 2.6), 26)


def shot_L(col, f0, f1, spec):
    """aerial: the whole lowland under water from the coast to the mosque and beyond (3-4 km)."""
    pagi(col, radius=420)
    import coast13 as CO
    CO.far_city(col)
    P.flood(col, area=(-900, 3200, -2400, 2400), level=1.6, res=12.0, waves=0.2)
    spec["proj"] = {"coast": f"{CO.X0},-200,2", "inland": "-700,-200,2", "masjid": "0,0,30"}
    return _cam((-1100, -1500, 420), (600, 80, 0), 26)


# ------------------------------------------------------------------ PENANGANAN (shelter, strength, the flood)
def shot_M(col, f0, f1, spec):
    pagi(col, radius=200)
    paths = []
    rnd = random.Random(2)
    for i in range(9):
        x = rnd.uniform(-12, 14); y = rnd.uniform(-70, -48)
        paths.append([(x, y), (x * 0.5 + rnd.uniform(-2, 2), -32), (x * 0.3, W.POR_Y - 0.5)])
    P.runners(col, paths, f0, f1)
    P.crowd(col, _people_ring(8, (-12, 12, W.POR_Y + 1, W.POR_Y + 5), 9, z=W.PL, face=math.pi))
    return _cam((17, -58, 2.2), (0, -26, 3.5), 26)


def shot_N(col, f0, f1, spec):
    """hundreds go in: people on the steps and the porch, entering through the arches."""
    pagi(col, radius=200)
    spots = []
    rnd = random.Random(11)
    for i in range(40):
        spots.append((rnd.uniform(-24, 24), rnd.uniform(W.POR_Y + 0.8, W.HALL[2] - 0.8), W.PL + 0.05, rnd.uniform(-0.6, 0.6) + math.pi))
    for i in range(30):
        k = rnd.randint(0, 4)
        y = W.POR_Y - 2.0 - k * 0.42
        spots.append((rnd.uniform(-14, 14), y + rnd.uniform(-0.1, 0.1), W.PL * (5 - k) / 5 - 0.05, math.pi + rnd.uniform(-0.3, 0.3)))
    for i in range(18):
        spots.append((rnd.uniform(-12, 12), rnd.uniform(-33, W.POR_Y - 3.6), 0.05, math.pi + rnd.uniform(-0.3, 0.3)))
    P.crowd(col, spots)
    return _cam((15, -44, 3.6), (3, -24, 3.2), 26)


def shot_O(col, f0, f1, spec):
    """mosque side wall vs a timber/plaster house outside the south fence (labels in Remotion)."""
    pagi(col, radius=200)
    spec["proj"] = {"rumah": "-62,-119,11", "masjid": "-28,-10,10"}
    return _cam((-74, -134, 27), (-22, -30, 6), 26)


def shot_P(col, f0, f1, spec):
    """cutaway illustration: the mosque's deep footing and thick brick wall next to a house's thin wall."""
    _sun()
    import coast13 as CO
    CO.cutaway(col)
    spec["proj"] = {"fondasi": f"{CO.CUT.x},{CO.CUT.y},{CO.CUT.z - 2.0}", "dinding": f"{CO.CUT.x},{CO.CUT.y},{CO.CUT.z + 4.0}",
                    "rumah": f"{CO.CUT.x + 9.0},{CO.CUT.y},{CO.CUT.z + 1.6}"}
    return _cam(CO.CUT + Vector((4.6, -30.0, 1.0)), CO.CUT + Vector((4.6, 0, 0.6)), 36)


def _flood_state(col, f0=None, f1=None, z0=None, level=WL, radius=260, flow=(-3.0, 0.0)):
    pagi(col, radius=radius)
    w = P.flood(col, area=(-500, 500, -500, 500), level=level, res=1.2, f0=f0, f1=f1, z0=z0, flow=flow)
    return w


def shot_Q(col, f0, f1, spec):
    _flood_state(col, f0, f1, z0=0.25, level=WL)
    lv = lambda f: 0.25 + (WL - 0.25) * (f - f0) / (f1 - f0)
    P.debris(col, 60, (-70, 70, -110, 40), seed=31, level=lv, f0=f0, f1=f1, drift=(-2.5, 0.2))
    return _cam((-72, -112, 24), (0, -20, 4), 30)


def shot_R(col, f0, f1, spec):
    """debris carried by the flow slams into the mosque's north (+X) wall and piles against it."""
    _flood_state(col, level=WL)
    rnd = random.Random(41)
    out = []
    for i in range(40):
        k = "car" if i < 3 else rnd.choice(("plank", "sheet", "beam", "trunk", "plank", "sheet"))
        o = {"plank": P._plank, "sheet": P._sheet, "beam": P._beam, "trunk": P._trunk, "car": P.car}[k](rnd)
        y = rnd.uniform(-20, 4); xs = rnd.uniform(34, 62)
        stop = 29.0 + rnd.uniform(0.3, 1.8)
        sp = rnd.uniform(3.0, 5.0)
        rz = rnd.uniform(0, 6.28)
        for f in range(f0, f1 + 1, 2):
            t = (f - f0) / 24.0
            x = max(stop, xs - sp * t)
            hit = x <= stop + 0.01
            o.location = (x, y + 0.2 * t, WL + (0.02 if k != "car" else -0.7) + 0.06 * math.sin(t * 3 + i))
            o.rotation_euler = (0.05 * math.sin(t * 2 + i), 0.3 if (hit and k in ("sheet", "plank")) else 0.0, rz + (0.0 if hit else 0.2 * t))
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        out.append(o)
    return _cam((52, -34, 3.6), (29, -2, 3.2), 30)


def shot_S(col, f0, f1, spec):
    """from the porch roof: houses beyond the north-east fence lift off and drift away one by one."""
    _flood_state(col, level=WL, radius=200)
    # the block the houses drift through: clear the static town there (they are the houses being carried away)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.startswith(("blk", "k_", "r_")) and 60 < o.location.x < 230 and -260 < o.location.y < -112:
            bpy.data.objects.remove(o, do_unlink=True)
    rnd = random.Random(51)
    for i in range(7):
        x = rnd.uniform(112, 168); y = rnd.uniform(-190, -142)
        a = f0 + i * 8
        P.drifting_house(col, x, y, rnd, a, f1, WL, drift=(-2.6, 0.8), tilt=0.2 + rnd.uniform(0, 0.15), collapse=i % 3 == 2)
    P.debris(col, 40, (90, 170, -200, -135), seed=52, level=WL, f0=f0, f1=f1, drift=(-2.8, 0.6))
    return _cam((70, -118, 6.0), (140, -172, 1.5), 30)


def shot_T(col, f0, f1, spec):
    _flood_state(col, level=WL)
    P.debris(col, 70, (-70, 70, -150, 40), seed=61, level=WL)
    return _cam((-30, -90, 2.6), (0, -18, 9), 24)


def shot_U(col, f0, f1, spec):
    _flood_state(col, level=WL, radius=150)
    spots = []
    rnd = random.Random(71)
    for i in range(40):
        spots.append((rnd.uniform(-24, 24), rnd.uniform(W.POR_Y + 0.6, W.HALL[2] - 0.6), W.PL + 0.05, math.pi + rnd.uniform(-0.5, 0.5)))
    P.crowd(col, spots)
    P.debris(col, 26, (-30, 30, -60, -30), seed=72, level=WL)
    return _cam((-6, -40, 2.4), (-10, -21, 3.2), 30)


def shot_V(col, f0, f1, spec):
    """the water drains away, leaving mud and ruins; the mosque is still there (160 thousand in Remotion)."""
    sesudah(col, debris_yard=True)
    w = P.flood(col, area=(-500, 500, -500, 500), level=-0.3, res=1.5, f0=f0 + 10, f1=f1 - 20, z0=WL, flow=(-1.5, 0))
    return _cam((-140, -220, 55), (0, -12, 5), 32)


def shot_W(col, f0, f1, spec):
    sesudah(col, tents=True, debris_yard=False)
    P.crowd(col, _people_ring(22, (-50, 50, -95, -40), 81))
    return _cam((42, -118, 7.0), (0, -52, 3.5), 28)


def shot_X(col, f0, f1, spec):
    """first prayers again, in rows on the porch facing the hall (qibla)."""
    sesudah(col, debris_yard=False)
    spots = []
    for r in range(3):
        for k in range(18):
            spots.append((-23 + k * 2.7, -29.6 - r * 1.5, 0.05, math.pi))
    P.crowd(col, spots, seed=91)
    return _cam((10, -52, 3.2), (0, -26, 3.2), 26)


# ------------------------------------------------------------------ SOLUSI (today)
def shot_Y(col, f0, f1, spec):
    kini(col, radius=420)
    return _cam((-180, -262, 90), (0, -24, 5), 32)


def shot_Z(col, f0, f1, spec):
    kini(col, radius=200)
    spec["proj"] = {"sirene": f"{SIREN.x},{SIREN.y},13.5"}
    return _cam(SIREN + Vector((7, -13, 1.7)), SIREN + Vector((-1, 0, 10.0)), 24)


def _clear_view(eye, target, width=14.0):
    """remove town blocks standing on the camera's sight line (a block landed on the AA camera after the grid change)."""
    ex, ey = eye[0], eye[1]; dx, dy = target[0] - ex, target[1] - ey
    L2 = dx * dx + dy * dy
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.name.startswith(("blk", "k_", "r_")):
            continue
        px, py = o.location.x - ex, o.location.y - ey
        t = max(0.0, min(0.8, (px * dx + py * dy) / L2))
        if math.hypot(px - t * dx, py - t * dy) < width + max(o.dimensions.x, o.dimensions.y) / 2:
            bpy.data.objects.remove(o, do_unlink=True)


def shot_AA(col, f0, f1, spec):
    """illustration: water flows under the evacuation building's open ground floor, people safe on the roof."""
    kini(col, radius=220)
    P.flood(col, area=(-400, 200, -400, 100), level=2.6, res=1.0, f0=f0, f1=f1 - 40, z0=-0.2, flow=(-3.0, 0.0))
    lv = lambda f: -0.2 + 2.8 * min(1.0, max(0.0, (f - f0) / (f1 - 40 - f0)))
    P.debris(col, 30, (EVAC.x - 40, EVAC.x + 60, EVAC.y - 30, EVAC.y + 30), seed=101, level=lv, f0=f0, f1=f1, drift=(-3.0, 0.0),
             kinds=("plank", "sheet", "beam", "trunk"))
    P.crowd(col, _people_ring(26, (EVAC.x - 14, EVAC.x + 14, EVAC.y - 9, EVAC.y + 9), 102, z=4 * 4.2 + 0.2))
    spec["proj"] = {"lantai": f"{EVAC.x},{EVAC.y - 12},2.0", "atap": f"{EVAC.x},{EVAC.y},18"}
    eye, tgt = EVAC + Vector((62, -70, 20.0)), EVAC + Vector((3, 0, 8.0))   # above the roof line: people on the roof, water under the open floor
    _clear_view(eye, tgt)
    return _cam(eye, tgt, 24)


def shot_AB(col, f0, f1, spec):
    kini(col, radius=260)
    spec["proj"] = {"evak": f"{EVAC.x},{EVAC.y},19", "masjid": "0,0,30"}
    return _cam((-205, -235, 24), (-60, -60, 10), 26)


def shot_AC(col, f0, f1, spec):
    sesudah(col)
    return _cam((150, -230, 62), (0, -12, 6), 32)


def shot_AD(col, f0, f1, spec):
    kini(col, radius=260, people=_people_ring(18, (-22, 22, -90, -32), 111))
    return _cam((0, -60, 2.2), (0, -14, 11), 22)


def shot_AE(col, f0, f1, spec):
    kini(col, radius=420, people=_people_ring(18, (-22, 22, -90, -32), 112))
    cam = _cam((0, -150, 6), (0, -20, 12), 28)
    _move(cam, f0, f1, (0, -150, 6), (0, -20, 12), (0, -232, 28), (0, -20, 10))
    return cam
