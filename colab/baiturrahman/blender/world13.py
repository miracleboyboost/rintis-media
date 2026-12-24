"""#13 Masjid Raya Baiturrahman (Banda Aceh), state of Dec 2004: white hall on a raised plinth, front arcade (serambi),
7 black ribbed onion domes (1 main, 2 side, 4 corner), 4 corner minarets, 35 m main tower at the far end of the front pool,
grass courtyard with palms, iron fence, ring road, shophouses (ruko) and houses around.
Axes: mosque front faces -Y (= east in reality), +X = north (sea ~3 km), sun from the ESE in the morning."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from env_ph import pbr
import env_ph as E
import jkt_lib as J
import kampung2 as K

PL = 1.5                 # plinth top (hall floor)
HALL = (-28.0, 28.0, -17.0, 17.0)   # x0 x1 y0 y1
WALL_H = 9.0
ROOF = PL + WALL_H
POR_Y = -24.0            # front face of the arcade
TOWER = Vector((0.0, -80.0, 0.0))
POOL = (-8.0, 8.0, -70.0, -33.0)
FENCE = (-72.0, 72.0, -98.0, 46.0)
DOMES = [  # (x, y, drum r, drum h, dome r, dome h)
    (0.0, 0.0, 7.0, 4.2, 7.4, 12.0),
    (-16.5, 0.0, 4.6, 3.0, 5.0, 8.4), (16.5, 0.0, 4.6, 3.0, 5.0, 8.4),
    (-21.5, -11.0, 3.0, 2.2, 3.3, 5.6), (21.5, -11.0, 3.0, 2.2, 3.3, 5.6),
    (-21.5, 11.0, 3.0, 2.2, 3.3, 5.6), (21.5, 11.0, 3.0, 2.2, 3.3, 5.6),
]
MINARETS = [(-29.8, -24.6, 23.0), (29.8, -24.6, 23.0), (-29.0, 17.6, 17.0), (29.0, 17.6, 17.0)]

_M = {}


def lin(c):
    return J.lin(c)


# ------------------------------------------------------------------ materials
def mats(waterline=None):
    """waterline: None = clean paint; a height (m) = mud/silt band up to that level (after the tsunami)."""
    key = f"m{waterline}"
    if key in _M:
        return _M[key]
    wl = -50.0 if waterline is None else waterline
    d = {}
    # white paint kept well under #d8d8d2 in full morning sun (rule 42)
    d["white"] = J.stained_plaster(f"bw_white{key}", base=(166, 162, 152), waterline=wl, tid="damaged_plaster", clean=0.7)
    d["trim"] = J.stained_plaster(f"bw_trim{key}", base=(158, 154, 144), waterline=wl, tid="damaged_plaster", clean=0.7)
    d["dome"] = _dome_mat()
    d["gold"] = J.flat("bw_gold", (150, 116, 52), 0.35, metal=1.0)
    d["dark"] = J.flat("bw_dark", (34, 30, 27), 0.6)
    d["glass"] = J.flat("bw_glass", (30, 34, 36), 0.18)
    d["wood"] = pbr("bw_door", "dark_wood", scale=1.5, macro=0.2)
    d["floor"] = pbr("bw_floor", "concrete_floor_02", scale=2.0, tint=(0.80, 0.77, 0.71), macro=0.15)
    d["step"] = pbr("bw_step", "brushed_concrete", scale=2.0, tint=(0.78, 0.76, 0.72), macro=0.25)
    d["pave"] = pbr("bw_pave", "concrete_floor_02", scale=3.0, tint=(0.74, 0.72, 0.68), macro=0.3)
    d["roof"] = pbr("bw_roof", "concrete_wall_008", scale=4.0, tint=(0.62, 0.61, 0.58), macro=0.4)
    d["grass"] = pbr("bw_grass", "grass_path_2", scale=4.0, tint=(0.62, 0.72, 0.50), macro=0.4)
    d["asphalt"] = pbr("bw_asph", "asphalt_02", scale=5.0, tint=(0.72, 0.72, 0.72), macro=0.3)
    d["ground"] = pbr("bw_ground", "dirty_concrete", scale=6.0, tint=(0.62, 0.60, 0.55), macro=0.4)
    d["iron"] = J.flat("bw_iron", (26, 28, 28), 0.5, metal=0.6)
    d["pool"] = _pool_mat()
    _M[key] = d
    return d


def _dome_mat():
    if "dome" in _M:
        return _M["dome"]
    m = bpy.data.materials.new("bw_dome"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    # black ceramic/shingle: dark grey with slight weathering, semi-glossy but never a white highlight
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*lin((22, 22, 24)), 1); rp.color_ramp.elements[1].color = (*lin((44, 43, 42)), 1)
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.48
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except Exception:
        pass
    # shingle rows: horizontal bands in object Z
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
    wv.inputs["Scale"].default_value = 3.2; wv.inputs["Distortion"].default_value = 0.4
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12
    L.new(wv.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _M["dome"] = m
    return m


def _pool_mat():
    if "pool" in _M:
        return _M["pool"]
    m = J.flat("bw_poolw", (44, 70, 74), 0.06)
    b = m.node_tree.nodes["Principled BSDF"]
    N, L = m.node_tree.nodes, m.node_tree.links
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 4
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    _M["pool"] = m
    return m


# ------------------------------------------------------------------ geometry helpers
def to_col(objs, col):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return objs


def pointed_arch(w, spring, apex, n=10):
    """2D outline (u, v) of a pointed (two-centred) arch, counter-clockwise from bottom-left. u across, v up."""
    rise = max(apex - spring, 1e-3)
    r = max((rise ** 2 + (w / 2) ** 2) / w, w / 2 + 1e-4)
    cl = -w / 2 + r                 # centre of the arc that starts at the left springing point
    cr = w / 2 - r                  # centre of the arc that ends at the right springing point
    pts = [(w / 2, 0.0), (w / 2, spring)]
    a0 = 0.0; a1 = math.acos(max(-1, min(1, (0 - cr) / r)))
    for i in range(1, n + 1):       # right side, going up to the apex
        a = a0 + (a1 - a0) * i / n
        pts.append((cr + r * math.cos(a), spring + r * math.sin(a)))
    b0 = math.acos(max(-1, min(1, (0 - cl) / r))); b1 = math.pi
    for i in range(1, n + 1):       # left side, coming down
        a = b0 + (b1 - b0) * i / n
        pts.append((cl + r * math.cos(a), spring + r * math.sin(a)))
    pts.append((-w / 2, 0.0))
    return pts


def prism(name, outline, depth, frame, mat=None):
    """extrude a 2D outline (u, v) by depth. frame: (origin, u axis, v axis, d axis) as Vectors."""
    o, U, Vv, D = frame
    bm = bmesh.new()
    f0 = [bm.verts.new(o + U * u + Vv * v - D * depth / 2) for u, v in outline]
    f1 = [bm.verts.new(o + U * u + Vv * v + D * depth / 2) for u, v in outline]
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((f0[i], f0[j], f1[j], f1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    return ob


def frame_x(x, y, z):
    """arch in a wall facing -Y/+Y (wall along X)."""
    return (Vector((x, y, z)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))


def frame_y(x, y, z):
    """arch in a wall facing -X/+X (wall along Y)."""
    return (Vector((x, y, z)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))


def revolve(name, prof, segs=48, rib=0.0, ribs=16, mat=None, loc=(0, 0, 0)):
    """prof: [(r, z)] bottom->top; last point r=0 closes the tip."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            rr = r * (1 + rib * math.cos(ribs * a))
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            j = (k + 1) % segs
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bm.faces.new(rings[0][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = J.link(bpy.data.objects.new(name, me)); ob.location = loc
    if mat:
        ob.data.materials.append(mat)
    return ob


def onion(name, R, H, loc, mat, rib=0.018, segs=64):
    f = [(0.0, 0.93), (0.08, 1.04), (0.2, 1.12), (0.33, 1.13), (0.46, 1.05), (0.6, 0.86), (0.73, 0.6), (0.84, 0.34),
         (0.92, 0.15), (0.97, 0.05), (1.0, 0.0)]
    prof = [(R * s, H * t) for t, s in f]
    return revolve(name, prof, segs=segs, rib=rib, ribs=24, mat=mat, loc=loc)


def finial(name, base, h, mats_):
    parts = []
    parts.append(J.cyl(name + "_rod", base + Vector((0, 0, h / 2)), 0.06 * h, h, mats_["gold"], 12))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.13 * h)
    me = bpy.data.meshes.new(name + "_ball"); bm.to_mesh(me); bm.free()
    b = J.link(bpy.data.objects.new(name + "_ball", me)); b.location = base + Vector((0, 0, h * 0.35)); b.data.materials.append(mats_["gold"])
    parts.append(b)
    # crescent (bulan sabit): torus segment facing the front
    bm = bmesh.new()
    segs = 16
    rr = 0.22 * h
    verts = []
    for i in range(segs + 1):
        a = math.radians(40 + 280 * i / segs)
        verts.append(bm.verts.new((rr * math.cos(a), 0, rr * math.sin(a))))
    for a_, b_ in zip(verts, verts[1:]):
        bm.edges.new((a_, b_))
    me = bpy.data.meshes.new(name + "_cres"); bm.to_mesh(me); bm.free()
    c = J.link(bpy.data.objects.new(name + "_cres", me)); c.location = base + Vector((0, 0, h * 0.95))
    sk = c.modifiers.new("sk", "SKIN")
    for v in c.data.skin_vertices[0].data:
        v.radius = (0.035 * h, 0.035 * h)
    c.data.materials.append(mats_["gold"]); parts.append(c)
    return parts


# ------------------------------------------------------------------ the mosque
def mosque(col, waterline=None, tower=True, today=False):
    """returns dict of parts (lists) so scenes can hide/animate pieces (tower parented to an empty at its base)."""
    m = mats(waterline)
    W, T = m["white"], m["trim"]
    out = {"all": [], "tower": [], "domes": []}
    add = out["all"].extend
    x0, x1, y0, y1 = HALL
    # plinth + steps (front: full width stair down to the courtyard)
    add([J.box("plinth", ((x0 + x1) / 2, (POR_Y - 1.6 + y1 + 1.8) / 2, PL / 2), (x1 - x0 + 4.0, y1 + 1.8 - POR_Y + 1.6, PL), m["step"])])
    for i in range(5):
        h = PL * (5 - i) / 5
        add([J.box(f"stair{i}", (0, POR_Y - 2.0 - i * 0.42, h / 2), (30.0, 0.44, h), m["step"])])
    # porch floor + hall floor
    add([J.box("porch_floor", (0, (POR_Y - 1.8 + y0) / 2, PL + 0.03), (x1 - x0 + 3.2, y0 - POR_Y + 1.8, 0.06), m["floor"])])
    # hall walls (closed boxes with dark arched windows on the sides/back)
    th = 0.8
    add([J.box("wall_back", (0, y1, PL + WALL_H / 2), (x1 - x0, th, WALL_H), W),
         J.box("wall_front", (0, y0, PL + WALL_H / 2), (x1 - x0, th, WALL_H), W),
         J.box("wall_L", (x0, 0, PL + WALL_H / 2), (th, y1 - y0, WALL_H), W),
         J.box("wall_R", (x1, 0, PL + WALL_H / 2), (th, y1 - y0, WALL_H), W)])
    add([J.box("roof", (0, 0, ROOF + 0.15), (x1 - x0 + 0.6, y1 - y0 + 0.6, 0.3), m["roof"])])
    add([J.box("hall_floor", (0, 0, PL + 0.02), (x1 - x0, y1 - y0, 0.04), m["floor"])])
    # cornice band + parapet with small merlons all round
    for nm, c, s in (("corn_f", (0, y0 - 0.55, ROOF - 0.4), (x1 - x0 + 1.6, 0.5, 0.5)), ("corn_b", (0, y1 + 0.55, ROOF - 0.4), (x1 - x0 + 1.6, 0.5, 0.5)),
                     ("corn_l", (x0 - 0.55, 0, ROOF - 0.4), (0.5, y1 - y0 + 1.6, 0.5)), ("corn_r", (x1 + 0.55, 0, ROOF - 0.4), (0.5, y1 - y0 + 1.6, 0.5))):
        add([J.box(nm, c, s, T)])
    def parapet(xa, xb, ya, yb, z, along):
        objs = []
        L = (xb - xa) if along == "x" else (yb - ya)
        n = int(L / 1.6)
        for k in range(n):
            t = (k + 0.5) / n
            if along == "x":
                objs.append(J.box("merlon", (xa + t * L, ya, z + 0.45), (0.7, 0.35, 0.9), T))
            else:
                objs.append(J.box("merlon", (xa, ya + t * L, z + 0.45), (0.35, 0.7, 0.9), T))
        return objs
    add(parapet(x0, x1, y1, y1, ROOF + 0.3, "x")); add(parapet(x0, x0, y0, y1, ROOF + 0.3, "y")); add(parapet(x1, x1, y0, y1, ROOF + 0.3, "y"))
    # side + back windows: dark recessed pointed arches with a white raised frame
    for side, xs in (("L", x0 - th / 2 - 0.02), ("R", x1 + th / 2 + 0.02)):
        for k in range(7):
            yy = y0 + 2.6 + k * (y1 - y0 - 5.2) / 6
            add([prism(f"win{side}{k}", pointed_arch(2.0, 2.6, 4.2), 0.1, frame_y(xs, yy, PL + 2.4), m["glass"]),
                 prism(f"winf{side}{k}", pointed_arch(2.6, 2.9, 4.8), 0.06, frame_y(xs + (0.03 if side == "R" else -0.03) * 0 + (-0.0), yy, PL + 2.1), T)])
            add([J.box(f"pil{side}{k}", (xs, yy + 2.15, PL + WALL_H / 2), (0.3, 0.5, WALL_H), T)])
    for k in range(10):
        xx = x0 + 3 + k * (x1 - x0 - 6) / 9
        add([prism(f"winB{k}", pointed_arch(2.0, 2.6, 4.2), 0.1, frame_x(xx, y1 + th / 2 + 0.02, PL + 2.4), m["glass"])])
    # ---------------- front arcade (serambi): 11 pointed arches + central higher portal
    ah = 7.4   # arcade height above floor
    wall = J.box("arcade", (0, POR_Y + 0.5, PL + ah / 2), (x1 - x0 + 3.2, 1.0, ah), W)
    cutters = []
    n = 11
    span = (x1 - x0 + 3.2) / n
    for k in range(n):
        xx = x0 - 1.6 + (k + 0.5) * span
        if abs(xx) < span * 0.6:
            continue
        cutters.append(prism(f"cut{k}", pointed_arch(span * 0.62, 3.6, 5.7), 2.0, frame_x(xx, POR_Y + 0.5, PL - 0.01)))
    J.boolean_diff(wall, cutters)
    add([wall])
    # arch mouldings and column capitals
    for k in range(n):
        xx = x0 - 1.6 + (k + 0.5) * span
    for k in range(n + 1):
        xx = x0 - 1.6 + k * span
        add([J.box(f"cap{k}", (xx, POR_Y - 0.1, PL + 3.5), (span * 0.42, 0.3, 0.25), T),
             J.box(f"base{k}", (xx, POR_Y - 0.08, PL + 0.25), (span * 0.42, 0.25, 0.5), T)])
    # porch roof + front parapet
    add([J.box("porch_roof", (0, (POR_Y + y0) / 2, PL + ah + 0.15), (x1 - x0 + 3.4, y0 - POR_Y + 1.2, 0.3), m["roof"])])
    add([J.box("porch_corn", (0, POR_Y - 0.25, PL + ah - 0.15), (x1 - x0 + 3.8, 0.5, 0.45), T)])
    add(parapet(x0 - 1.6, x1 + 1.6, POR_Y - 0.1, POR_Y - 0.1, PL + ah + 0.3, "x"))
    # portal: tall block with big arch, flanked by slim pinnacles
    pw, ph = 9.0, 10.4
    portal = J.box("portal", (0, POR_Y + 0.2, PL + ph / 2), (pw, 1.8, ph), W)
    # stepped arch: a shallow wider recess, then the opening
    J.boolean_diff(portal, [prism("pcut", pointed_arch(4.8, 4.6, 7.4), 3.0, frame_x(0, POR_Y + 0.2, PL - 0.01)),
                            prism("prec", pointed_arch(6.2, 4.8, 8.4), 0.6, frame_x(0, POR_Y - 0.7, PL - 0.01))])
    add([portal])
    add([J.box("portal_corn", (0, POR_Y + 0.2, PL + ph + 0.2), (pw + 0.8, 2.4, 0.4), T)])
    add(parapet(-pw / 2, pw / 2, POR_Y - 0.6, POR_Y - 0.6, PL + ph + 0.4, "x"))
    # wooden doors deep inside the portal + hall front wall doors behind the arcade
    add([prism("door_main", pointed_arch(3.6, 3.4, 5.6), 0.2, frame_x(0, y0 - 0.45, PL), m["wood"])])
    for k in range(-4, 5):
        if k == 0:
            continue
        add([prism(f"door{k}", pointed_arch(2.0, 2.4, 3.6), 0.12, frame_x(k * 5.6, y0 - 0.45, PL), m["wood"])])
    for sx in (-1, 1):
        px = sx * (pw / 2 + 0.2)
        add([J.cyl(f"pin{sx}", (px, POR_Y - 0.5, PL + ph / 2 + 1.0), 0.42, ph + 2.0, T, 8)])
        cap = onion(f"pincap{sx}", 0.62, 1.6, (px, POR_Y - 0.5, PL + ph + 2.0), m["dome"], rib=0.0, segs=24)
        add([cap]); out["domes"].append(cap)
    # ---------------- domes on drums
    for i, (dx, dy, dr, dh, R, H) in enumerate(DOMES):
        drum = J.cyl(f"drum{i}", (dx, dy, ROOF + 0.3 + dh / 2), dr, dh, W, 16)
        add([drum, J.cyl(f"drumc{i}", (dx, dy, ROOF + 0.3 + dh + 0.12), dr + 0.35, 0.24, T, 16)])
        nwin = 8 if dr > 4 else 6
        for k in range(nwin):
            a = 2 * math.pi * (k + 0.5) / nwin
            p = Vector((dx + math.cos(a) * (dr + 0.01), dy + math.sin(a) * (dr + 0.01), ROOF + 0.3 + dh * 0.18))
            U = Vector((-math.sin(a), math.cos(a), 0)); D = Vector((math.cos(a), math.sin(a), 0))
            ww = dr * 0.34
            add([prism(f"dwin{i}_{k}", pointed_arch(ww, dh * 0.42, dh * 0.66), 0.12, (p, U, Vector((0, 0, 1)), D), m["glass"])])
        d = onion(f"dome{i}", R * 0.97, H, (dx, dy, ROOF + 0.3 + dh + 0.2), m["dome"])
        add([d]); out["domes"].append(d)
        add(finial(f"fin{i}", Vector((dx, dy, ROOF + 0.3 + dh + 0.2 + H - 0.05)), 1.2 + 0.22 * H, m))
    # ---------------- corner minarets
    for i, (mx, my, h) in enumerate(MINARETS):
        add(_minaret(f"mn{i}", Vector((mx, my, PL)), h, 1.25 if h > 20 else 1.0, m))
    # ---------------- main tower (Menara Modal), parented to an empty so a scene can tilt it
    if tower:
        root = bpy.data.objects.new("tower_root", None); root.location = TOWER; J.link(root)
        tparts = _tower(m)
        for o in tparts:
            o.parent = root
        out["tower"] = tparts; out["tower_root"] = root
        add(tparts + [root])
    to_col(out["all"], col)
    return out


def _minaret(name, base, h, r, m):
    W, T = m["white"], m["trim"]
    p = []
    p.append(J.cyl(name + "_shaft", base + Vector((0, 0, h * 0.42)), r, h * 0.84, W, 8))
    p.append(J.cyl(name + "_band", base + Vector((0, 0, h * 0.45)), r + 0.12, 0.3, T, 8))
    p.append(J.cyl(name + "_balc", base + Vector((0, 0, h * 0.84)), r + 0.55, 0.35, T, 8))
    for k in range(8):
        a = 2 * math.pi * k / 8
        p.append(J.box(name + f"_bp{k}", base + Vector((math.cos(a) * (r + 0.5), math.sin(a) * (r + 0.5), h * 0.84 + 0.5)), (0.12, 0.12, 0.7), T))
    p.append(J.cyl(name + "_rail", base + Vector((0, 0, h * 0.84 + 0.85)), r + 0.55, 0.1, T, 8))
    p.append(J.cyl(name + "_top", base + Vector((0, 0, h * 0.84 + 1.1)), r * 0.78, 2.2, W, 8))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        q = base + Vector((math.cos(a) * (r * 0.78 + 0.01), math.sin(a) * (r * 0.78 + 0.01), h * 0.84 + 0.3))
        p.append(prism(name + f"_tw{k}", pointed_arch(0.4, 0.9, 1.4), 0.06, (q, Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1)), Vector((math.cos(a), math.sin(a), 0))), m["glass"]))
    cap = onion(name + "_cap", r * 0.95, 2.6, base + Vector((0, 0, h * 0.84 + 2.2)), m["dome"], segs=32)
    p.append(cap)
    p += finial(name + "_fin", base + Vector((0, 0, h * 0.84 + 4.75)), 1.3, m)
    for k in range(4):
        a = 2 * math.pi * (k + 0.5) / 8 * 2
        q = base + Vector((math.cos(a) * (r + 0.01), math.sin(a) * (r + 0.01), h * 0.18))
        p.append(prism(name + f"_sw{k}", pointed_arch(0.45, 0.8, 1.2), 0.06, (q, Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1)), Vector((math.cos(a), math.sin(a), 0))), m["glass"]))
    return p


def _tower(m):
    """35 m main tower at the far end of the pool: square base with arches, octagonal shaft, two balconies, onion top.
    Built at the origin; parent empty sits at TOWER."""
    W, T = m["white"], m["trim"]
    p = []
    b = J.box("t_base", (0, 0, 4.0), (6.4, 6.4, 8.0), W)
    J.boolean_diff(b, [prism("tbc1", pointed_arch(3.0, 3.4, 5.4), 8.0, frame_x(0, 0, -0.01)),
                       prism("tbc2", pointed_arch(3.0, 3.4, 5.4), 8.0, frame_y(0, 0, -0.01))])
    p.append(b)
    p.append(J.box("t_basefl", (0, 0, 0.15), (6.0, 6.0, 0.3), m["step"]))
    p.append(J.box("t_corn", (0, 0, 8.2), (7.0, 7.0, 0.4), T))
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(J.box("t_merl", (sx * 3.2, sy * 3.2, 8.85), (0.6, 0.6, 0.9), T))
    p.append(J.cyl("t_shaft", (0, 0, 8.4 + 8.0), 2.1, 16.0, W, 8))
    for z in (12.4, 18.6):
        p.append(J.cyl("t_band", (0, 0, z), 2.22, 0.3, T, 8))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        for z in (10.0, 15.6, 21.0):
            q = Vector((math.cos(a) * 2.03, math.sin(a) * 2.03, z))
            p.append(prism(f"t_win{k}_{z}", pointed_arch(0.6, 1.0, 1.6), 0.08, (q, Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1)), Vector((math.cos(a), math.sin(a), 0))), m["glass"]))
    p.append(J.cyl("t_balc", (0, 0, 24.6), 3.0, 0.4, T, 8))
    for k in range(16):
        a = 2 * math.pi * k / 16
        p.append(J.box(f"t_bp{k}", (math.cos(a) * 2.9, math.sin(a) * 2.9, 25.2), (0.14, 0.14, 0.9), T))
    p.append(J.cyl("t_rail", (0, 0, 25.7), 3.0, 0.12, T, 8))
    p.append(J.cyl("t_up", (0, 0, 27.2), 1.55, 4.8, W, 8))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        q = Vector((math.cos(a) * 1.57, math.sin(a) * 1.57, 25.6))
        p.append(prism(f"t_uw{k}", pointed_arch(0.7, 1.5, 2.3), 0.06, (q, Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1)), Vector((math.cos(a), math.sin(a), 0))), m["dark"]))
    p.append(J.cyl("t_upc", (0, 0, 29.7), 1.85, 0.3, T, 8))
    p.append(onion("t_cap", 1.75, 3.6, (0, 0, 29.85), m["dome"], segs=40))
    p += finial("t_fin", Vector((0, 0, 33.3)), 1.8, m)
    return p


# ------------------------------------------------------------------ courtyard
def courtyard(col, today=False, waterline=None):
    m = mats(waterline)
    o = []
    x0, x1, y0, y1 = FENCE
    o.append(J.box("yard_grass", ((x0 + x1) / 2, (y0 + y1) / 2, 0.02), (x1 - x0, y1 - y0, 0.04), m["grass"]))
    # paved paths: around the plinth, along the pool, front gate
    o.append(J.box("path_ring", (0, (POR_Y - 6 + HALL[3] + 4) / 2, 0.05), (HALL[1] - HALL[0] + 14, HALL[3] - POR_Y + 14, 0.06), m["pave"]))
    if today:
        o.append(J.box("plaza", (0, (POOL[2] + POOL[3]) / 2 - 4, 0.06), (80, POOL[3] - POOL[2] + 22, 0.08), m["pave"]))
    else:
        o.append(J.box("pool_walk", (0, (POOL[2] + POOL[3]) / 2, 0.06), (POOL[1] - POOL[0] + 8, POOL[3] - POOL[2] + 6, 0.06), m["pave"]))
        # pool: coping + water
        o.append(J.box("pool_cop", ((POOL[0] + POOL[1]) / 2, (POOL[2] + POOL[3]) / 2, 0.22), (POOL[1] - POOL[0] + 1.0, POOL[3] - POOL[2] + 1.0, 0.3), m["trim"]))
        o.append(J.box("pool_w", ((POOL[0] + POOL[1]) / 2, (POOL[2] + POOL[3]) / 2, 0.30), (POOL[1] - POOL[0], POOL[3] - POOL[2], 0.3), m["pool"]))
    o.append(J.box("tower_path", (0, TOWER.y + 2, 0.05), (16, 14, 0.06), m["pave"]))
    o.append(J.box("gate_path", (0, (y0 + TOWER.y) / 2, 0.05), (10, TOWER.y - y0 + 2, 0.06), m["pave"]))
    # fence: white pillars + black iron bars
    def fence_line(a, b):
        a, b = Vector(a), Vector(b)
        L = (b - a).length; d = (b - a).normalized()
        n = int(L / 4.0)
        objs = []
        for k in range(n + 1):
            p = a + d * (L * k / n)
            if abs(p.x) < 5 and p.y < y0 + 1:
                continue      # front gate opening
            objs.append(J.box("f_pil", (p.x, p.y, 1.1), (0.5, 0.5, 2.2), m["trim"]))
        mid = (a + b) / 2
        rot = math.atan2(d.y, d.x)
        objs.append(J.box("f_wall", (mid.x, mid.y, 0.35), (L, 0.3, 0.7), m["trim"], rot_z=rot))
        for k in range(int(L / 0.35)):
            p = a + d * (k * 0.35)
            if abs(p.x) < 5 and p.y < y0 + 1:
                continue
            objs.append(J.box("f_bar", (p.x, p.y, 1.3), (0.04, 0.04, 1.3), m["iron"]))
        objs.append(J.box("f_rail", (mid.x, mid.y, 1.92), (L, 0.06, 0.06), m["iron"], rot_z=rot))
        return objs
    o += fence_line((x0, y0), (x1, y0)) + fence_line((x0, y1), (x1, y1)) + fence_line((x0, y0), (x0, y1)) + fence_line((x1, y0), (x1, y1))
    to_col(o, col)
    return o


def palms(col, seed=4, dead=False):
    """palms / tropical trees in the courtyard (Poly Haven island trees)."""
    rnd = random.Random(seed)
    libs = [E.gltf_collection(a) for a in ("island_tree_01", "island_tree_02", "island_tree_03")]
    spots = []
    for side in (-1, 1):
        for y in (-20, -2, 16, 32):
            spots.append((side * 50, y))
        spots += [(side * 62, -58), (side * 62, -84), (side * 40, -92)]
    out = []
    for x, y in spots:
        e = E.instance(rnd.choice(libs), (x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), 0.0), rnd.uniform(0, 6.28), rnd.uniform(0.95, 1.2))
        if dead:
            e.rotation_euler = (rnd.uniform(0.9, 1.4), 0, rnd.uniform(0, 6.28))
        out.append(e)
    to_col(out, col)
    return out


# ------------------------------------------------------------------ city
def ruko(x, y, n, face, rnd, floors=3, depth=14.0, unit=4.6, z=0.0, col=None, along="x"):
    """row of Acehnese shophouses: plaster, rolling shutters, upper windows, plain signboards (no text)."""
    objs = []
    for k in range(n):
        h = floors * 3.6 + rnd.uniform(-0.2, 0.4)
        fl = floors
        h = fl * 3.6 + (0.35 if along == "y" else 0.0)   # side rows overlap the street rows at corners: no coplanar tops (black squares)
        if along == "x":
            cx, cy = x + (k + 0.5) * unit, y - face * depth / 2
            fx, fy = cx, y
            U = Vector((1, 0, 0)); Nn = Vector((0, face, 0))
            size = (unit - 0.08, depth, h)
        else:
            cx, cy = x - face * depth / 2, y + (k + 0.5) * unit
            fx, fy = x, cy
            U = Vector((0, 1, 0)); Nn = Vector((face, 0, 0))
            size = (depth, unit - 0.08, h)
        body = J.box("r_body", (cx, cy, z + h / 2), size, K.plaster()); objs.append(body)
        f = Vector((fx, fy, z)) + Nn * 0.04
        def facebox(nm, c_u, c_v, w, hh, d, mat):
            c = f + U * c_u + Vector((0, 0, c_v)) + Nn * (d / 2)
            s = (w, d, hh) if along == "x" else (d, w, hh)
            return J.box(nm, c, s, mat)
        shut = K.flat("r_shut%d" % (k % 3), rnd.choice([(118, 118, 112), (90, 96, 100), (120, 104, 80)]), 0.55, 0.4)
        objs.append(facebox("r_shutter", 0, 1.6, unit - 0.6, 3.0, 0.05, shut))
        objs.append(facebox("r_canopy", 0, 3.55, unit, 0.12, 1.4, K.roof_mat(rnd.choice(("zinc", "rust")))))
        sign = K.flat("r_sign%d" % (k % 5), rnd.choice([(150, 40, 36), (40, 70, 130), (190, 160, 50), (40, 110, 70), (180, 176, 168)]), 0.6)
        objs.append(facebox("r_sign", 0, 4.3, unit - 0.4, 0.9, 0.08, sign))
        glass = K.flat("k_glass", (26, 30, 32), 0.15)
        for fl_ in range(1, fl):
            for s in (-1, 1):
                objs.append(facebox("r_win", s * unit * 0.22, fl_ * 3.6 + 1.7, unit * 0.3, 1.5, 0.05, glass))
        objs.append(facebox("r_par", 0, h + 0.4, unit, 0.8, 0.2, K.plaster()))
    if col:
        to_col(objs, col)
    return objs


def city(col, seed=7, radius=420.0, near=True, ruined=False):
    """streets around the mosque grounds: ring road, ruko rows on the near blocks, kampung houses and low boxes beyond."""
    rnd = random.Random(seed)
    m = mats()
    o = []
    x0, x1, y0, y1 = FENCE
    o.append(J.box("ground", (0, 0, -0.02), (3000, 3000, 0.04), m["ground"]))
    rw = 14.0
    for c, s in (((0, y0 - rw / 2, 0.01), (x1 - x0 + 2 * rw + 200, rw, 0.03)), ((0, y1 + rw / 2, 0.01), (x1 - x0 + 2 * rw + 200, rw, 0.03)),
                 ((x0 - rw / 2, 0, 0.01), (rw, y1 - y0 + 2 * rw + 200, 0.03)), ((x1 + rw / 2, 0, 0.01), (rw, y1 - y0 + 2 * rw + 200, 0.03))):
        o.append(J.box("road", c, s, m["asphalt"]))
    if near:
        # ruko rows facing the mosque across the ring road
        o += ruko(x0 - 60, y0 - rw, 15, 1, rnd, col=None)                 # front (east) street: rows either side
        o += ruko(62.0, y0 - rw, 15, 1, rnd, col=None)                     # of the open square in front of the gate
        o.append(J.box("square", (0, y0 - rw - 60, 0.01), (124, 120, 0.03), m["pave"]))
        o += ruko(x0 - 60, y1 + rw, 40, -1, rnd, col=None)                  # back street
        o += ruko(x0 - rw, y0 - 30, 26, 1, rnd, col=None, along="y")       # south street
        o += ruko(x1 + rw, y0 - 30, 26, -1, rnd, col=None, along="y")      # north street
    # blocks beyond: kampung houses + 2-4 storey boxes, on a loose grid of streets
    for gx in range(-int(radius / 40), int(radius / 40) + 1):
        for gy in range(-int(radius / 40), int(radius / 40) + 1):
            cx, cy = gx * 40.0, gy * 40.0
            if x0 - 40 < cx < x1 + 40 and y0 - 40 < cy < y1 + 40:
                continue
            if abs(cx) < 80 and cy < y0:          # open square / field in front of the mosque (camera corridor)
                continue
            d = math.hypot(cx, cy)
            if d > radius:
                continue
            # one building per 20 m quadrant: overlapping boxes with coplanar roofs rendered as black squares
            quads = [(-10, -10), (10, -10), (-10, 10), (10, 10)]
            if d < 170:
                for qx, qy in quads:
                    w, dd = rnd.uniform(6, 9), rnd.uniform(5, 8)
                    jx, jy = max(0.0, (17.0 - w) / 2), max(0.0, (17.5 - dd) / 2)
                    hx = cx + qx + rnd.uniform(-jx, jx); hy = cy + qy + rnd.uniform(-jy, jy)
                    o += K.house(hx, hy, w, dd, rnd.choice((1, 2, 2, 3)), rnd, face=rnd.choice((-1, 1)))
            else:
                for qx, qy in rnd.sample(quads, 3):
                    w, dd = rnd.uniform(8, 17), rnd.uniform(8, 17)
                    h = rnd.choice((3.5, 6.5, 6.5, 9.5, 12.5))
                    hx = cx + qx + rnd.uniform(-(18.4 - w) / 2, (18.4 - w) / 2); hy = cy + qy + rnd.uniform(-(18.4 - dd) / 2, (18.4 - dd) / 2)
                    o.append(J.box("blk", (hx, hy, h / 2), (w, dd, h), K.plaster()))
                    o.append(J.box("blk_roof", (hx, hy, h + 0.1), (w + 0.6, dd + 0.6, 0.15), K.roof_mat(rnd.choice(("rust", "zinc", "tile")))))
    to_col(o, col)
    return o


def hills(col):
    """Bukit Barisan range to the south/east-southeast (low, hazy green), far behind the city."""
    m = J.flat("hill_far", (78, 96, 88), 0.95)
    bm = bmesh.new()
    nx, ny = 120, 12
    vs = []
    rnd = random.Random(3)
    ph = [rnd.uniform(0, 6) for _ in range(4)]
    for j in range(ny + 1):
        for i in range(nx + 1):
            t = i / nx
            a = math.radians(-200 + 140 * t)          # arc from W-SW through S to E
            rr = 5200 + j * 120
            h = (420 + 260 * math.sin(3 * a + ph[0]) + 160 * math.sin(7 * a + ph[1]) + 80 * math.sin(17 * a + ph[2])) * math.sin(math.pi * j / ny)
            vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), max(0, h))))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            bm.faces.new((vs[k], vs[k + 1], vs[k + nx + 2], vs[k + nx + 1]))
    me = bpy.data.meshes.new("hills"); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new("hills", me)); ob.data.materials.append(m)
    to_col([ob], col)
    return ob
