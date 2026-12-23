"""#21 props: limestone blocks, sledges (+ ropes), cargo boats, gnomon + shadow markers + cord, workers' town
(mud-brick houses, bakery with bread moulds, beer jars), baskets, quarry blocks being cut, stockpiles."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
import tl21 as T
import lib21 as L
import jkt_lib as J

BLOCK = (1.35, 1.0, 0.82)      # ~1.1 m3 limestone, ~2.5 t (2.3 t/m3)
_M = {}


def mats():
    if not _M:
        _M["lime"] = L.block_stone("block_lime", base=(176, 152, 114), brick_w=50.0, row_h=50.0, mortar=0.0, var=0.0, tscale=1.2)
        _M["white"] = L.smooth_stone("block_white", (170, 162, 142), tscale=1.6, macro=0.1)
        _M["granite"] = L.granite()
        _M["wood"] = L.wood("sledge_wood", (128, 96, 64))
        _M["rope"] = L.rope_mat()
        _M["mud"] = L.mud("house_mud", (150, 118, 86), scale=2.0)
        _M["plaster"] = L.tinted("house_plaster", "brown_mud_dry", (150, 120, 88), scale=2.5, macro=0.15, rough_add=0.2, box=True)
        _M["clay"] = L.clay("pot_clay", (152, 94, 62))
        _M["bread"] = L.clay("bread", (170, 120, 70))
        _M["basket"] = L.clay("basket", (150, 122, 80))
        _M["darkstone"] = J.flat("darkstone", (74, 64, 54), rough=0.85)
        _M["copper"] = J.flat("copper", (150, 88, 52), rough=0.4, metal=0.8)
        _M["wetsand"] = L.tinted("wet_sand", "coast_sand_01", (118, 96, 70), scale=1.5, macro=0.1, rough_add=-0.3)
        _M["drysand"] = L.tinted("berm_sand", "coast_sand_01", (196, 170, 130), scale=1.5, macro=0.1)
        _M["water"] = L.water((70, 92, 96))
    return _M


def block_obj(name, c, rz=0.0, kind="lime", size=BLOCK):
    m = mats()
    bm = bmesh.new()
    L.bm_box(bm, (0, 0, size[2] / 2), size)
    bev = bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.035, segments=2, affect="EDGES")
    o = L.mesh_from_bm(name, bm, m[kind])
    o.location = c; o.rotation_euler = (0, 0, rz)
    return o


def stockpile(name, c, nx, ny, nz=1, kind="lime", seed=0, gap=0.25):
    """static blocks merged into one mesh (cheap)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    for k in range(nz):
        for j in range(ny):
            for i in range(nx):
                if k and rnd.random() < 0.35:
                    continue
                x = c[0] + i * (BLOCK[0] + gap) + rnd.uniform(-0.08, 0.08)
                y = c[1] + j * (BLOCK[1] + gap) + rnd.uniform(-0.08, 0.08)
                vs = L.bm_box(bm, (x, y, c[2] + BLOCK[2] * (k + 0.5)), BLOCK, rz=rnd.uniform(-0.05, 0.05))
    o = L.mesh_from_bm(name, bm, mats()[kind])
    return o


# ------------------------------------------------------------------------------------------------ sledge
def sledge(name, kind="lime"):
    """wooden sledge (2 runners curved up at the front, cross beams) with a block lashed on; origin at the front
    centre on the ground; faces -X (hauled towards -X)."""
    m = mats()
    bm = bmesh.new()
    Ls = 2.6
    for y in (-0.42, 0.42):
        L.bm_box(bm, (Ls / 2, y, 0.11), (Ls, 0.16, 0.22))
        # curved-up nose
        L.bm_box(bm, (-0.12, y, 0.26), (0.32, 0.16, 0.18))
    for x in np.linspace(0.2, Ls - 0.2, 5):
        L.bm_box(bm, (x, 0.0, 0.25), (0.14, 1.12, 0.09))
    sl = L.mesh_from_bm(name, bm, m["wood"])
    blk = block_obj(name + "_block", (0, 0, 0), kind=kind)
    blk.parent = sl; blk.location = (Ls / 2, 0.0, 0.30)
    # lashing ropes over the block
    bm = bmesh.new()
    for x in (Ls / 2 - 0.4, Ls / 2 + 0.4):
        for (a, b) in (((x, -0.72, 0.3), (x, -0.70, 1.14)), ((x, -0.70, 1.14), (x, 0.70, 1.14)), ((x, 0.70, 1.14), (x, 0.72, 0.3))):
            d = Vector(b) - Vector(a)
            r = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.022, radius2=0.022, depth=d.length)
            q = d.to_track_quat("Z", "Y").to_matrix()
            bmesh.ops.rotate(bm, verts=r["verts"], cent=(0, 0, 0), matrix=q)
            bmesh.ops.translate(bm, vec=(Vector(a) + Vector(b)) / 2, verts=r["verts"])
    lash = L.mesh_from_bm(name + "_lash", bm, m["rope"], smooth=True)
    lash.parent = sl
    return sl


def move_linear(o, tv, path_fn):
    """tv: [(t, u)] ; path_fn(u) -> (pos, rz). keyed every 2 frames, linear."""
    ts = [a for a, _ in tv]; us = [b for _, b in tv]
    f0, f1 = T.fr(ts[0]), T.fr(ts[-1])
    for f in range(f0, f1 + 1, 2):
        u = float(np.interp(f / T.FPS, ts, us))
        p, rz = path_fn(u)
        o.location = p; o.rotation_euler = rz if isinstance(rz, tuple) else (0, 0, rz)
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    L.linear_keys(o)


# ------------------------------------------------------------------------------------------------ boats
def boat(name, length=18.0, beam=4.6, load="lime", seed=0):
    """Old Kingdom wooden cargo boat (flat bottom, raised bow/stern, steering oars, a mast lowered), loaded with blocks.
    Origin at the waterline centre, bow towards -X."""
    m = mats()
    rnd = random.Random(seed)
    bm = bmesh.new()
    nS = 16
    rings = []
    for i in range(nS + 1):
        u = i / nS; x = (u - 0.5) * length
        w = beam / 2 * math.sin(math.pi * (0.06 + 0.88 * u)) ** 0.6
        sheer = 0.9 + 1.6 * (abs(u - 0.5) * 2) ** 3       # raised ends
        keel = -0.7 * math.sin(math.pi * u) ** 0.5
        rings.append([bm.verts.new((x, -w, sheer)), bm.verts.new((x, -w * 0.82, keel * 0.6)), bm.verts.new((x, 0, keel)),
                      bm.verts.new((x, w * 0.82, keel * 0.6)), bm.verts.new((x, w, sheer))])
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
    bm.faces.new([r[0] for r in rings][::-1] + [r[4] for r in rings]) if False else None
    hull = L.mesh_from_bm(name, bm, m["wood"], smooth=True)
    sol = hull.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.12
    # deck
    dk = J.box(name + "_deck", (0, 0, 0.55), (length * 0.78, beam * 0.86, 0.12), m["wood"]); dk.parent = hull
    # cargo
    if load == "granite":
        b = block_obj(name + "_gr", (0, 0, 0), kind="granite", size=(4.2, 1.6, 1.4)); b.parent = hull; b.location = (0.0, 0.0, 0.62)
    else:
        for i in range(-2, 3):
            for j in (-1, 1):
                b = block_obj(f"{name}_b{i}{j}", (0, 0, 0), kind="white" if load == "white" else "lime"); b.parent = hull
                b.location = (i * 1.55, j * 0.65, 0.62); b.rotation_euler = (0, 0, rnd.uniform(-0.04, 0.04))
    # steering oars at the stern, lowered mast along the deck
    for s in (-1, 1):
        o = L.segment(f"{name}_oar{s}", m["wood"], r=0.07); o.parent = hull
        L.set_segment(o, (length * 0.44, s * 1.2, 2.2), (length * 0.56, s * 1.7, -0.8))
    ms = L.segment(name + "_mast", m["wood"], r=0.12); ms.parent = hull
    L.set_segment(ms, (-length * 0.35, 0.0, 1.0), (length * 0.30, 0.0, 1.25))
    return hull


# ------------------------------------------------------------------------------------------------ gnomon + markers + cord
def gnomon():
    m = mats()
    gx, gy = T.GNOMON
    po = L.segment("gnomon", m["wood"], r=0.06)
    L.set_segment(po, (gx, gy, 0.0), (gx, gy, 3.0))
    L.vis_keys(po, [(T.T_GNOMON[0], T.T_GNOMON[1])])
    return po


def sun_dir(H_deg, lat=30.0):
    """equinox sun: hour angle H (deg, + afternoon) -> unit vector towards the sun (x east, y north, z up)."""
    H_ = math.radians(H_deg); la = math.radians(lat)
    # equatorial -> horizon (declination 0)
    x = -math.sin(H_)                     # east component (morning sun in the east: H<0 -> x>0)
    y_eq = -math.cos(H_)                  # towards the south celestial meridian
    z = math.cos(H_) * math.cos(la)
    y = math.cos(H_) * (-math.sin(la))
    v = Vector((x, y, z)); v.normalize()
    return v


def shadow_markers(H0=-50.0, H1=50.0, n=7):
    """small stones placed at the shadow tip of the 3 m stick through the day (equinox: tips lie on an east-west line)."""
    m = mats()
    gx, gy = T.GNOMON
    out = []
    s0, s1 = T.T_SHADOW
    for i in range(n):
        Hh = H0 + (H1 - H0) * i / (n - 1)
        d = sun_dir(Hh)
        k = 3.0 / d.z
        tip = (gx - d.x * k, gy - d.y * k)
        st = J.cyl(f"marker{i}", (tip[0], tip[1], 0.09), 0.2, 0.18, mats()["darkstone"], verts=12)
        t_on = s0 + (s1 - s0) * i / (n - 1) + 0.05
        L.vis_keys(st, [(t_on, T.T_GNOMON[1])])
        out.append(tip)
    return out


def cord(tips):
    """east-west line through the marks, then the north-south cord at right angles through the stick, with stakes."""
    m = mats()
    gx, gy = T.GNOMON
    l0, l1 = T.T_LINE
    yew = float(np.mean([t[1] for t in tips]))
    xs = [t[0] for t in tips]
    e = L.segment("cord_ew", m["rope"], r=0.018)
    L.set_segment(e, (min(xs) - 1.5, yew, 0.12), (max(xs) + 1.5, yew, 0.12))
    L.vis_keys(e, [(l0, T.T_GNOMON[1])])
    ns = L.segment("cord_ns", m["rope"], r=0.02)
    a, b = (gx, gy - 9.0, 0.14), (gx, gy + 14.0, 0.14)
    # the cord is stretched out from the stick to the north (scale grows)
    for t, u in ((l0 + 0.6, 0.02), (l1, 1.0)):
        bb = (a[0], a[1] + (b[1] - a[1]) * u, a[2])
        L.set_segment(ns, a, bb, frame=T.fr(t))
    L.linear_keys(ns)
    L.vis_keys(ns, [(l0 + 0.6, T.T_GNOMON[1])])
    stk = []
    for p in (a, b):
        s = L.segment("stake", m["wood"], r=0.05); L.set_segment(s, (p[0], p[1], 0.0), (p[0], p[1], 0.7))
        L.vis_keys(s, [(l0 + 0.6, T.T_GNOMON[1])]); stk.append(s)
    return e, ns


# ------------------------------------------------------------------------------------------------ village
def house(bm, c, w, d, h, rz=0.0, door=True):
    L.bm_box(bm, (c[0], c[1], c[2] + h / 2), (w, d, h), rz=rz)


def village(seed=3):
    """rows of one-storey mud-brick houses along lanes, a bakery court with ovens and bread moulds, beer jars."""
    m = mats()
    rnd = random.Random(seed)
    x0, x1, y0, y1 = T.VILLAGE_BOX
    bm = bmesh.new()
    lanes_y = [y0 + 8, y0 + 22, y0 + 36]
    doors = []
    for ly in lanes_y:
        x = x0
        while x < x1 - 4:
            w = rnd.uniform(4.5, 7.0); dd = rnd.uniform(5.0, 7.0)
            for side in (-1, 1):
                if rnd.random() < 0.1:
                    continue
                hh = rnd.uniform(2.4, 3.1)
                house(bm, (x + w / 2, ly + side * (dd / 2 + 1.6), 0.0), w - 0.3, dd, hh)
                doors.append((x + w / 2 + rnd.uniform(-w / 4, w / 4), ly + side * 1.58))
            x += w
    # enclosure wall around the town
    for (a, b) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 1.3)
        s = (abs(b[0] - a[0]) + 0.8, abs(b[1] - a[1]) + 0.8, 2.6)
        L.bm_box(bm, c, (max(s[0], 0.8), max(s[1], 0.8), s[2]))
    hs = L.mesh_from_bm("village_houses", bm, m["plaster"])
    bm = bmesh.new()
    for dx, dy in doors:
        L.bm_box(bm, (dx, dy, 0.9), (0.85, 0.08, 1.8))
    dm = J.flat("door_dark", (34, 26, 20), rough=0.9)
    L.mesh_from_bm("village_doors", bm, dm)
    # bakery court (open space west of the houses, facing the camera): ovens, bread moulds, jars
    bx, by = x0 + 6.0, y1 - 8.0
    bm = bmesh.new()
    for i in range(4):
        r = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.8)
        bmesh.ops.scale(bm, vec=(1, 1, 0.8), verts=r["verts"]); bmesh.ops.translate(bm, vec=(bx + i * 2.2, by, 0.1), verts=r["verts"])
    ov = L.mesh_from_bm("ovens", bm, m["mud"], smooth=True)
    bm = bmesh.new()
    for i in range(36):
        x = bx - 1.5 + (i % 9) * 0.38; y = by - 2.2 - (i // 9) * 0.38
        L.bm_cyl(bm, (x, y, 0.22), 0.13, 0.44, seg=10, r2=0.04)
    bread = L.mesh_from_bm("bread_moulds", bm, m["clay"], smooth=True)
    jars = beer_jars((bx + 5.0, by - 2.5), 18, rnd)
    return hs, (bx, by)


def jar_mesh(bm, c, h=0.7, r=0.24):
    prof = [(0.06, 0.0), (r * 0.7, 0.08), (r, 0.35), (r * 0.9, 0.6), (r * 0.45, 0.85), (r * 0.5, 1.0)]
    segs = 12; rings = []
    for rr, zz in prof:
        rings.append([bm.verts.new((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, c[2] + zz * h))
                      for a in np.linspace(0, 6.283, segs + 1)[:-1]])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    bm.faces.new(rings[0][::-1])


def beer_jars(c, n, rnd):
    bm = bmesh.new()
    for i in range(n):
        jar_mesh(bm, (c[0] + (i % 6) * 0.6 + rnd.uniform(-0.05, 0.05), c[1] - (i // 6) * 0.6, 0.0), h=rnd.uniform(0.6, 0.75))
    return L.mesh_from_bm("beer_jars", bm, mats()["clay"], smooth=True)


def basket(name):
    bm = bmesh.new()
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.2, radius2=0.3, depth=0.22)
    o = L.mesh_from_bm(name, bm, mats()["basket"], smooth=True)
    return o


# ------------------------------------------------------------------------------------------------ quarry details
def quarry_blocks(seed=11):
    """blocks half cut out of the quarry floor (channels around them) + finished blocks waiting."""
    rnd = random.Random(seed)
    x0, x1, y0, y1 = T.QUARRY_BOX
    out = []
    bm = bmesh.new()
    for j in range(3):
        for i in range(6):
            x = T.QUARRY[0] + 14 + i * 2.2; y = T.QUARRY[1] + 4 + j * 1.6
            L.bm_box(bm, (x, y, T.QUARRY_Z + 0.36), (BLOCK[0], BLOCK[1], 0.72))
    cut = L.mesh_from_bm("quarry_cut", bm, mats()["lime"])
    sp = stockpile("quarry_stock", (T.QUARRY[0] + 32, T.QUARRY[1] - 8, T.QUARRY_Z), 6, 3, 2, seed=4)
    return [cut, sp]
