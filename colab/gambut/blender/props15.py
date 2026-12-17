"""#15 Gambut props: water-bombing helicopter + bucket, canal block (sekat kanal), sumur bor (pipe, pump, hoses,
jet) and the crew."""
import math, random
import bpy, bmesh, mathutils
import jkt_lib as J
import tl15 as T
from world15 import flat, lin, rgba, key_series, vis_keys, to_col, _attach, NB

fr = T.fr


def _ell(name, c, s, mat, seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new(name, me)); o.location = c; o.scale = s
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _cone(name, a, b, r1, r2, mat, seg=16):
    a, b = mathutils.Vector(a), mathutils.Vector(b)
    d = b - a
    o = J.cyl(name, (a + b) / 2, 1.0, 1.0, mat, seg)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=d.length)
    bm.to_mesh(o.data); bm.free()
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def helicopter(col):
    """medium transport helicopter (generic, olive drab), nose +x; 5-blade main rotor; orange bucket on a long line."""
    body_m = flat("heli_body", (78, 84, 64), 0.5)
    dark = flat("heli_dark", (30, 32, 30), 0.45)
    glass = flat("heli_glass", (18, 22, 26), 0.08)
    stripe = flat("heli_stripe", (150, 60, 30), 0.5)
    root = bpy.data.objects.new("heli", None); bpy.context.scene.collection.objects.link(root)
    parts = []
    parts.append(_ell("h_body", (0, 0, 0), (6.4, 1.35, 1.45), body_m))
    parts.append(_ell("h_nose", (5.2, 0, -0.15), (1.9, 1.15, 1.1), body_m))
    parts.append(_ell("h_glass", (6.1, 0, 0.25), (1.05, 1.0, 0.6), glass))
    parts.append(_ell("h_engine", (0.6, 0, 1.35), (3.4, 0.9, 0.55), body_m))
    parts.append(_cone("h_boom", (-5.4, 0, 0.35), (-13.4, 0, 1.0), 0.75, 0.28, body_m))
    parts.append(J.box("h_fin", (-13.5, 0, 2.2), (1.6, 0.16, 2.6), body_m))
    parts.append(J.box("h_stab", (-12.4, 0, 0.9), (0.9, 2.6, 0.1), body_m))
    parts.append(J.box("h_stripe", (1.5, 0, -0.55), (9.0, 2.74, 0.22), stripe))
    for sx in (-1, 1):
        parts.append(_ell(f"h_window{sx}", (2.0, sx * 1.28, 0.25), (2.4, 0.08, 0.35), glass))
        parts.append(_cone(f"h_gear{sx}", (3.0, sx * 1.0, -1.1), (3.0, sx * 1.6, -2.0), 0.08, 0.08, dark))
        parts.append(_ell(f"h_wheel{sx}", (3.0, sx * 1.6, -2.1), (0.36, 0.18, 0.36), dark))
        parts.append(_cone(f"h_mgear{sx}", (-1.6, sx * 1.1, -1.1), (-1.6, sx * 1.9, -2.0), 0.09, 0.09, dark))
        parts.append(_ell(f"h_mwheel{sx}", (-1.6, sx * 1.9, -2.1), (0.42, 0.2, 0.42), dark))
    parts.append(_cone("h_mast", (0.4, 0, 1.8), (0.4, 0, 2.6), 0.18, 0.14, dark))
    rotor = bpy.data.objects.new("h_rotor", None); bpy.context.scene.collection.objects.link(rotor)
    rotor.location = (0.4, 0, 2.6)
    for k in range(5):
        a = 2 * math.pi * k / 5
        bl = J.box(f"h_blade{k}", (math.cos(a) * 5.6, math.sin(a) * 5.6, 0), (10.6, 0.5, 0.06), dark, rot_z=a)
        _attach(bl, rotor)
        parts.append(bl)
    trot = bpy.data.objects.new("h_trotor", None); bpy.context.scene.collection.objects.link(trot)
    trot.location = (-13.6, 0.25, 2.4)
    for k in range(3):
        a = 2 * math.pi * k / 3
        bl = J.box(f"h_tblade{k}", (-13.6 + math.cos(a) * 0.9, 0.25, 2.4 + math.sin(a) * 0.9), (0.2, 0.04, 1.8), dark)
        bl.rotation_euler = (0, a, 0)
        _attach(bl, trot)
        parts.append(bl)
    for o in parts:
        if o.parent is None:
            _attach(o, root)
    _attach(rotor, root); _attach(trot, root)
    # rotor spin: 67 deg per frame reads as a slow turn at 24 fps (5 blades)
    rotor.rotation_euler = (0, 0, 0); rotor.keyframe_insert("rotation_euler", index=2, frame=0)
    rotor.rotation_euler = (0, 0, math.radians(67) * T.NF); rotor.keyframe_insert("rotation_euler", index=2, frame=T.NF)
    trot.rotation_euler = (0, 0, 0); trot.keyframe_insert("rotation_euler", index=1, frame=0)
    trot.rotation_euler = (0, math.radians(97) * T.NF, 0); trot.keyframe_insert("rotation_euler", index=1, frame=T.NF)
    for ob in (rotor, trot):
        for fc in J.fcurves(ob.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    # bucket on a 19 m line (hangs straight down, world-aligned child of a non-rotating empty)
    bucket_m = flat("bucket", (196, 86, 26), 0.6)
    hang = bpy.data.objects.new("h_hang", None); bpy.context.scene.collection.objects.link(hang)
    line = _cone("h_line", (0, 0, -1.4), (0, 0, -19.0), 0.03, 0.03, dark, 6)
    bk = _cone("h_bucket", (0, 0, -19.0), (0, 0, -21.0), 1.25, 0.9, bucket_m, 20)
    _attach(line, hang); _attach(bk, hang)
    # flight path (x, y, z, heading deg)
    hx, hy = T.HELI_DROP
    path = [(T.T_HELI[0], (260, 150, 95, 192)), (55.6, (hx + 14, hy + 2, 50, 185)), (56.6, (hx, hy, 47, 182)),
            (59.8, (hx - 1, hy + 1, 47, 182)), (61.2, (hx - 12, hy + 8, 52, 170)), (T.T_HELI[1], (-260, 230, 100, 150))]
    for t, (x, y, z, hd) in path:
        root.location = (x, y, z); root.rotation_euler = (0, 0, math.radians(hd))
        root.keyframe_insert("location", frame=fr(t)); root.keyframe_insert("rotation_euler", frame=fr(t))
        hang.location = (x, y, z); hang.keyframe_insert("location", frame=fr(t))
    for ob in (root, hang):
        for fc in J.fcurves(ob.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    allp = [root, hang, rotor, trot] + parts + [line, bk]
    for o in allp:
        if o.type == "MESH":
            vis_keys(o, [T.T_HELI])
    to_col(allp, col)
    return root


def dam(col):
    """sekat kanal: double row of vertical planks with wales and a sandbag cap, rises into place during T_DAM."""
    wood = flat("dam_wood", (104, 84, 60), 0.85)
    bag = flat("sandbag", (136, 120, 92), 0.95)
    root = bpy.data.objects.new("dam", None); bpy.context.scene.collection.objects.link(root)
    parts = []
    half = T.CANAL_W / 2 + 1.6
    rnd = random.Random(9)
    for row, dy in enumerate((-0.6, 0.6)):
        x = T.CANAL_X - half
        while x < T.CANAL_X + half:
            w = rnd.uniform(0.18, 0.24)
            top = 0.75 + rnd.uniform(-0.08, 0.08)
            parts.append(J.box(f"plank{row}_{x:.1f}", (x + w / 2, T.DAM_Y + dy, (top - 4.2) / 2), (w - 0.012, 0.07, top + 4.2), wood))
            x += w
        for z in (-0.4, 0.35):
            parts.append(J.box(f"wale{row}{z}", (T.CANAL_X, T.DAM_Y + dy * 1.12, z), (2 * half, 0.12, 0.16), wood))
    for i in range(int(2 * half / 0.62)):
        x = T.CANAL_X - half + 0.31 + i * 0.62
        for dy in (-0.32, 0.32):
            o = _ell(f"bag{i}{dy}", (x, T.DAM_Y + dy, 0.92), (0.33, 0.24, 0.13), bag, 12)
            parts.append(o)
    for o in parts:
        _attach(o, root)
    key_series(root, "location", [(0, -5.0), (T.T_DAM[0], -5.0), (T.T_DAM[1], 0.0)], index=2, interp="BEZIER")
    for o in parts:
        vis_keys(o, [(T.T_DAM[0] - 0.2, T.END + 1)])
    to_col([root] + parts, col)
    return root


def _tube(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for p, c in zip(sp.bezier_points, pts):
        p.co = c; p.handle_left_type = p.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu); o.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o)
    return o


def worker(name, seed, col, shirt=(0.62, 0.44, 0.06)):
    import mh_human as H
    rnd = random.Random(seed)
    arm, parts = H.build_person(name, age=rnd.randint(24, 45), weight=rnd.uniform(0.35, 0.55), muscle=0.7,
                                tone=(0.28 + rnd.uniform(-0.03, 0.02), 0.16, 0.095), height=rnd.uniform(1.62, 1.72),
                                outfit="shirt", shirt_color=shirt, trouser_color=(0.09, 0.11, 0.08), tie=False,
                                hair="black", peci=False, cap=(0.55, 0.30, 0.05), collection=col)
    return arm, parts


def crew_and_well(col):
    """sumur bor: galvanised pipe driven into the peat at the wall (the section shows it going down), a portable
    pump drawing from the canal, a hose to the pipe and a nozzle crew spraying the burnt ground."""
    import people as P, mh_human as H
    wx, wy = T.WELL
    pipe_m = flat("pipe", (118, 120, 120), 0.4, 0.6)
    hose_m = flat("hose", (34, 34, 32), 0.6)
    pump_m = flat("pump", (150, 40, 28), 0.45)
    eng_m = flat("engine", (40, 40, 40), 0.5, 0.3)
    jet_m = flat("jet", (150, 166, 170), 0.15)
    out = []
    pipe = J.cyl("well_pipe", (wx, wy, -3.2), 0.07, 7.8, pipe_m, 16)
    key_series(pipe, "location", [(0, 6.0), (T.T_WELL[0], 6.0), (T.T_WELL[0] + 3.0, -3.2)], index=2, interp="BEZIER")
    vis_keys(pipe, [T.T_WELL])
    out.append(pipe)
    px, py = wx + 3.0, wy + 3.2
    pump = J.box("pump", (px, py, 0.32), (0.8, 0.55, 0.5), pump_m)
    eng = J.cyl("pump_eng", (px - 0.15, py, 0.72), 0.22, 0.4, eng_m, 16)
    frame = J.box("pump_frame", (px, py, 0.06), (0.95, 0.65, 0.08), eng_m)
    suction = _tube("hose_suction", [(px - 0.4, py, 0.3), (px - 4.0, py + 0.6, 0.12), (T.CANAL_X + 3.4, py + 1.0, -0.4),
                                     (T.CANAL_X + 1.5, py + 1.2, -2.9)], 0.05, hose_m)
    to_pipe = _tube("hose_pipe", [(px - 0.2, py - 0.3, 0.3), (wx + 1.2, wy + 1.4, 0.08), (wx, wy + 0.1, 0.62)], 0.04, hose_m)
    nx, ny = wx + 6.8, wy + 6.0
    to_noz = _tube("hose_nozzle", [(px + 0.4, py, 0.3), (px + 2.2, py + 1.6, 0.05), (nx - 0.6, ny - 0.5, 0.08), (nx, ny, 1.05)], 0.04, hose_m)
    for o in (pump, eng, frame, suction, to_pipe, to_noz):
        vis_keys(o, [T.T_WELL]); out.append(o)
    # jet: parabola from the nozzle to the burnt ground north-east
    tx, ty = nx + 9.0, ny + 10.0
    pts = []
    for i in range(7):
        u = i / 6
        x = nx + (tx - nx) * u; y = ny + (ty - ny) * u
        z = 1.2 + 4.2 * u * (1 - u) * 2 - 1.2 * u
        pts.append((x, y, z))
    jet = _tube("jet", pts, 0.045, jet_m)
    vis_keys(jet, [T.T_SPRAY]); out.append(jet)
    # crew: frozen posed people (yellow shirts, helmets)
    lib = []
    specs = [("cw0", 501, (wx + 0.7, wy + 0.9), 200), ("cw1", 502, (px + 0.6, py + 0.7), 230),
             ("cw2", 503, (nx - 0.35, ny - 0.45), 40), ("cw3", 504, (nx - 1.2, ny - 1.4), 50)]
    tmp = bpy.data.collections.new("crew_src"); bpy.context.scene.collection.children.link(tmp)
    for name, seed, (x, y), rz in specs:
        arm, parts = worker(name, seed, tmp)
        H.relax_arms(arm)
        arm.location = (x, y, 0.0); arm.rotation_euler = (0, 0, math.radians(rz))
        if name == "cw2":
            bpy.context.view_layer.update()
            P.reach(arm, "R", (nx, ny, 1.15)); P.reach(arm, "L", (nx - 0.25, ny - 0.3, 1.0))
        if name == "cw0":
            bpy.context.view_layer.update()
            P.reach(arm, "R", (wx + 0.1, wy + 0.25, 1.1)); P.reach(arm, "L", (wx + 0.05, wy + 0.3, 0.9))
        bpy.context.view_layer.update()
        c = P.freeze(parts, name + "_st")
        e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = c
        col.objects.link(e)
        vis_keys(e, [T.T_WELL])
        out.append(e)
    bpy.context.view_layer.layer_collection.children[tmp.name].exclude = True
    to_col([o for o in out if o.type != "EMPTY"], col)
    return out
