"""#16 Bantargebang props: garbage trucks (instanced loop + the hero truck), the house of the story with the
red bag, the collector, sorting bins + ibu, deck machinery (dump truck that tips, excavators, dozer, waste pickers),
methane vents, debris patches for close-ups, the RDF plant."""
import math, random
import bpy, mathutils
import numpy as np
import jkt_lib as J
from env_ph import pbr
import tl16 as T
import world16 as W
from util16 import flat, rgba, coll, to_col, key_series, vis_keys, fr

HIDE_WIN = (T.T_REWIND[0] - 0.1, T.T_GROW[1] + 0.4)       # site machinery hidden while the mounds rewind / grow


def _excl(col):
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True


def _new_coll(name, hide=True):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def _put(objs, col):
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)


# ------------------------------------------------------------------ garbage truck
def load_mat():
    m = bpy.data.materials.get("trash_M")
    return m


def truck_parts(name, bed_pivot=False):
    """Indonesian city garbage dump truck (~7 m): orange cab, open steel dump body with a heaped load.
    Origin on the ground under the rear axle, driving +x. Returns (root, parts, bed_root)."""
    cab_m = flat("truck_cab", (196, 92, 24), 0.45)
    body_m = flat("truck_body", (150, 66, 22), 0.6, 0.2)
    dark = flat("truck_dark", (26, 26, 26), 0.6)
    tyre = flat("tyre", (22, 22, 22), 0.85)
    glass = flat("truck_glass", (28, 34, 38), 0.12)
    rim = flat("truck_rim", (120, 120, 116), 0.4, 0.6)
    lamp = flat("truck_lamp", (170, 150, 110), 0.3)
    root = bpy.data.objects.new(name, None); J.link(root)
    parts = []

    def add(o, parent=root):
        o.parent = parent; parts.append(o); return o
    add(J.box(name + "_chassis", (1.4, 0, 0.75), (6.8, 1.0, 0.3), dark))
    add(J.box(name + "_cab", (4.35, 0, 1.75), (1.6, 2.15, 1.9), cab_m))
    add(J.box(name + "_cabroof", (4.3, 0, 2.75), (1.7, 2.2, 0.12), cab_m))
    add(J.box(name + "_ws", (5.16, 0, 2.05), (0.04, 1.9, 0.85), glass))
    for s in (-1, 1):
        add(J.box(name + "_sw", (4.45, s * 1.08, 2.1), (0.9, 0.03, 0.7), glass))
        add(J.box(name + "_mir", (5.3, s * 1.2, 2.2), (0.06, 0.1, 0.3), dark))
        add(J.box(name + "_hl", (5.17, s * 0.8, 1.05), (0.04, 0.3, 0.18), lamp))
    add(J.box(name + "_grille", (5.16, 0, 1.15), (0.06, 1.4, 0.45), dark))
    add(J.box(name + "_bump", (5.25, 0, 0.62), (0.2, 2.2, 0.28), dark))
    add(J.box(name + "_tank", (2.6, -0.9, 0.75), (1.0, 0.45, 0.5), rim))
    for k, x in enumerate((4.4, 0.0, -1.2)):
        for s in (-1, 1):
            w = add(J.cyl(f"{name}_w{k}{s}", (x, s * 0.92, 0.48), 0.48, 0.32 if k == 0 else 0.55, tyre, 16, (math.pi / 2, 0, 0)))
            add(J.cyl(f"{name}_r{k}{s}", (x, s * (1.09 if k == 0 else 1.2), 0.48), 0.24, 0.02, rim, 12, (math.pi / 2, 0, 0)))
    # dump body pivots at the rear (x = -2.1, z = 1.0)
    bed = bpy.data.objects.new(name + "_bed", None); J.link(bed); bed.parent = root; bed.location = (-2.1, 0, 1.0)
    L, Wd, H = 5.3, 2.25, 1.25
    add(J.box(name + "_floor", (L / 2, 0, 0.08), (L, Wd, 0.16), body_m), bed)
    for s in (-1, 1):
        add(J.box(name + "_side", (L / 2, s * Wd / 2, H / 2 + 0.1), (L, 0.07, H), body_m), bed)
        for k in range(5):   # vertical ribs
            add(J.box(name + "_rib", (0.4 + k * 1.15, s * (Wd / 2 + 0.05), H / 2 + 0.1), (0.1, 0.06, H), dark), bed)
    add(J.box(name + "_front", (L - 0.04, 0, H / 2 + 0.25), (0.08, Wd, H + 0.3), body_m), bed)
    add(J.box(name + "_tail", (0.04, 0, H / 2 + 0.1), (0.08, Wd, H), body_m), bed)
    # heaped load (lumpy) inside the body
    me = bpy.data.meshes.new(name + "_load")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=6, size=1.0)
    rnd = random.Random(hash(name) & 0xffff)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co.x = (x + 1) / 2 * (L - 0.2) + 0.1
        v.co.y = y * (Wd / 2 - 0.08)
        edge = min(1 - abs(x), 1 - abs(y))
        v.co.z = H * 0.85 + 0.35 * min(1.0, edge * 3) + rnd.uniform(-0.12, 0.12)
    bm.to_mesh(me); bm.free()
    ld = bpy.data.objects.new(name + "_load", me); J.link(ld); ld.data.materials.append(load_mat())
    add(ld, bed)
    if bed_pivot:
        return root, parts, bed
    return root, parts, bed


def truck_lib():
    c = _new_coll("truck_lib")
    root, parts, bed = truck_parts("tlib")
    _put([root, bed] + parts, c)
    _excl(c)
    return c


def truck_loop():
    """closed lane loop (left-hand traffic): northbound on the west side of the road, up the ramp, around on the deck,
    down again and south; U-turn far south. Returns (pts Nx3 at 1 m, length)."""
    C, _ = W.centerline()
    d = np.gradient(C[:, :2], axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    left = np.stack([-d[:, 1], d[:, 0]], 1)
    off = 2.3
    up = C.copy(); up[:, :2] += left * off
    dn = C[::-1].copy(); dn[:, :2] -= left[::-1] * off
    # deck turnaround (circle beyond the end) + far south turnaround
    def arc(center, r, a0, a1, z, n=10):
        return [(center[0] + r * math.cos(a), center[1] + r * math.sin(a), z) for a in np.linspace(a0, a1, n)]
    e = C[-1]; de = d[-1]
    ang = math.atan2(de[1], de[0])
    top = arc(e[:2] + de * 10.0, 9.0, ang + math.pi * 0.75, ang - math.pi * 0.75, e[2], 14)
    s0 = C[0]; ds = d[0]
    a2 = math.atan2(-ds[1], -ds[0])
    bot = arc(s0[:2] - ds * 10.0, 9.0, a2 + math.pi * 0.75, a2 - math.pi * 0.75, 0.0, 14)
    pts = np.vstack([up[::3], np.array(top), dn[::3], np.array(bot)])
    pts = W._smooth(pts, 3)
    P, S = W._resample(pts, 1.0, closed=True)
    return P, S[-1]


def _heading(P, i, n):
    a = P[(i - 3) % n]; b = P[(i + 3) % n]
    d = b - a
    yaw = math.atan2(d[1], d[0])
    pitch = -math.atan2(d[2], max(math.hypot(d[0], d[1]), 1e-6))
    return yaw, pitch


def _bulk_keys(obj, frames, locs, rots, hide=None):
    obj.location = locs[0]; obj.rotation_euler = rots[0]
    obj.keyframe_insert("location", frame=frames[0]); obj.keyframe_insert("rotation_euler", frame=frames[0])
    fcs = {(fc.data_path, fc.array_index): fc for fc in J.fcurves(obj.animation_data.action)}
    n = len(frames)
    for path, arr in (("location", locs), ("rotation_euler", rots)):
        for i in range(3):
            fc = fcs[(path, i)]
            fc.keyframe_points.add(n - 1)
            co = np.empty(2 * n); co[0::2] = frames; co[1::2] = arr[:, i]
            fc.keyframe_points.foreach_set("co", co)
            fc.keyframe_points.foreach_set("interpolation", [2] * n)        # LINEAR
            fc.update()
    if hide is not None:
        prev = None
        for f, h in zip(frames, hide):
            if h != prev:
                obj.hide_render = bool(h); obj.keyframe_insert("hide_render", frame=int(f)); prev = h
        for fc in J.fcurves(obj.animation_data.action):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"


SPEED = 4.0
GAP = 46.0
LOOP = {}


def pick_s(P):
    d = np.hypot(P[:, 0] - T.PICK[0], P[:, 1] - T.PICK[1]) + (P[:, 2] > 0.5) * 1e6
    # northbound lane only (x < ROAD_X)
    d = d + (P[:, 0] > T.ROAD_X) * 1e6
    return int(np.argmin(d))


def trucks(col):
    """the loop traffic (collection instances) + the hero truck (real object, carries the red bag)."""
    lib = truck_lib()
    P, L = truck_loop()
    n = len(P)
    LOOP.update(P=P, L=L)
    i_pick = pick_s(P)
    N = int(L // GAP)
    frames = np.arange(0, T.NF + 12, 12)
    ts = frames / T.FPS
    out = []
    hero = None
    for k in range(N):
        s = (i_pick + k * GAP + SPEED * (ts - T.T_TRUCK_GO))
        if k == 0:
            s = np.where(ts < T.T_TRUCK_GO, i_pick, s)
        idx = np.mod(np.round(s).astype(int), n)
        locs = P[idx].copy()
        yaws, pitches = [], []
        for i in idx:
            y, p = _heading(P, i, n); yaws.append(y); pitches.append(p)
        yaws = np.unwrap(np.array(yaws))
        rots = np.stack([np.zeros_like(yaws), np.array(pitches), yaws], 1)
        on_site = locs[:, 1] > T.GATE_Y + 4
        hide = (on_site & (ts > HIDE_WIN[0]) & (ts < HIDE_WIN[1])).astype(int)
        if k == 0:
            root, parts, bed = truck_parts("hero_truck")
            to_col([root, bed] + parts, col)
            hide = np.maximum(hide, (ts < 11.0).astype(int))
            _bulk_keys(root, frames, locs, rots, None)
            for p in parts:
                vis_keys(p, _ranges(ts, hide))
            hero = (root, bed)
        else:
            e = bpy.data.objects.new(f"truck{k}", None); e.instance_type = "COLLECTION"; e.instance_collection = lib
            e.rotation_mode = "XYZ"
            col.objects.link(e)
            _bulk_keys(e, frames, locs, rots, hide)
            out.append(e)
    print("loop trucks", N, "loop length", round(L))
    return hero, out


def _ranges(ts, hide):
    r = []; start = None
    for t, h in zip(ts, hide):
        if not h and start is None:
            start = t
        if h and start is not None:
            r.append((start, t)); start = None
    if start is not None:
        r.append((start, T.END + 1))
    return r


# ------------------------------------------------------------------ the house of the story
def _paint(name, rgb):
    """painted plaster: flat colour, soft grime from the ground up, faint mottling (no brick/stone look)."""
    from util16 import new_mat
    m, nb = new_mat(name)
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    n = nb.mr(nb.noise(P, 1.2, 4), 0.3, 0.7, 0.9, 1.05)
    grime = nb.mr(nb.math("ADD", Z, nb.mr(nb.noise(P, 2.0, 3), 0, 1, -0.3, 0.3)), 0.1, 0.9, 0.62, 1.0)
    k = nb.math("MULTIPLY", n, grime)
    nb.set(b.inputs["Base Color"], nb.mix(1.0, rgba(rgb), nb.vec(k, k, k), "MULTIPLY"))
    b.inputs["Roughness"].default_value = 0.85
    return m


def _tiles(name):
    """clay roof tiles: terracotta rows (wave across, steps down the slope), weathered dark patches."""
    from util16 import new_mat
    m, nb = new_mat(name)
    b = nb.bsdf()
    tc = nb.N.new("ShaderNodeTexCoord")
    sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], tc.outputs["Object"])
    X, Y = sp.outputs[0], sp.outputs[1]
    rows = nb.math("FRACT", nb.math("MULTIPLY", Y, 3.0))
    wave = nb.math("SINE", nb.math("MULTIPLY", X, 26.0))
    h = nb.math("ADD", nb.math("MULTIPLY", rows, 0.6), nb.math("MULTIPLY", wave, 0.25))
    base = nb.mix(nb.mr(nb.noise(tc.outputs["Object"], 0.8, 4), 0.3, 0.7), rgba((134, 60, 36)), rgba((110, 50, 32)))
    base = nb.mix(nb.math("MULTIPLY", nb.mr(nb.noise(tc.outputs["Object"], 0.25, 3), 0.55, 0.7), 0.7), base, rgba((56, 40, 32)))
    nb.set(b.inputs["Base Color"], nb.mix(1.0, base, nb.vec(*(nb.mr(rows, 0.0, 1.0, 0.75, 1.0),) * 3), "MULTIPLY"))
    b.inputs["Roughness"].default_value = 0.75
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.04
    nb.set(bp.inputs["Height"], h); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m


def house_set(col, hero):
    """small kampung house (plastered, tiled gable roof, terrace, low fence) facing the road, neighbours, the red
    kresek bag at the kerb, the collector who lifts it into the hero truck, later the sorting bins + ibu."""
    hx, hy = T.HOUSE
    rnd = random.Random(16)
    out = []
    pl = _paint("h_paint1", (150, 172, 140))      # pale green
    pl2 = _paint("h_paint2", (176, 158, 124))     # cream
    pl3 = _paint("h_paint3", (140, 156, 172))     # pale blue
    roof = _tiles("h_roof")
    floor_m = pbr("h_floor", "floor_tiles_06", scale=1.2, tint=(0.75, 0.72, 0.68), macro=0.2)
    dark = flat("h_dark", (24, 26, 28), 0.15)
    wood = pbr("h_wood", "dark_wood", scale=1.0, tint=(0.8, 0.7, 0.6), macro=0.1)
    frame_m = flat("h_frame", (150, 146, 136), 0.5)
    fence_m = flat("h_fence", (54, 70, 60), 0.5, 0.4)

    def house(cx, cy, w, d, h, wall, face=1):
        """w along x (depth from the road), d along y (frontage). face=+1: front at +x."""
        o = []
        o.append(J.box("hs_body", (cx, cy, h / 2), (w, d, h), wall))
        fx = cx + face * w / 2
        # door + 2 windows on the front, frames
        o.append(J.box("hs_door", (fx + face * 0.02, cy - d * 0.18, 1.05), (0.06, 0.95, 2.1), wood))
        for wy in (cy + d * 0.18, cy + d * 0.38):
            o.append(J.box("hs_winf", (fx + face * 0.025, wy, 1.45), (0.05, 1.0, 1.2), frame_m))
            o.append(J.box("hs_win", (fx + face * 0.05, wy, 1.45), (0.05, 0.85, 1.05), dark))
        # terrace slab + roof overhang (gable along x)
        o.append(J.box("hs_terr", (fx + face * 1.1, cy, 0.12), (2.2, d, 0.24), floor_m))
        rh = 1.6
        for s in (-1, 1):
            r = J.box("hs_roof", (cx + face * 0.6, cy + s * (d / 4 + 0.15), h + rh / 2), (w + 2.4, d / 2 + 0.9, 0.08), roof)
            r.rotation_euler = (-s * math.atan2(rh, d / 2 + 0.3), 0, 0)
            o.append(r)
        g = J.mesh_obj("hs_gable", [(cx - w / 2, cy - d / 2, h), (cx - w / 2, cy + d / 2, h), (cx - w / 2, cy, h + rh),
                                    (cx + w / 2, cy - d / 2, h), (cx + w / 2, cy + d / 2, h), (cx + w / 2, cy, h + rh)],
                       [(0, 1, 2), (3, 5, 4)], wall)
        o.append(g)
        # terrace posts
        for s in (-1, 1):
            o.append(J.box("hs_post", (fx + face * 2.1, cy + s * (d / 2 - 0.3), h / 2), (0.18, 0.18, h), frame_m))
        return o
    # the house + neighbours along the road (west side), small gaps
    specs = [(hx, hy, 8.0, 7.0, 3.3, pl), (hx - 0.5, hy + 8.2, 9.0, 7.6, 3.1, pl2), (hx + 0.4, hy - 8.0, 8.0, 7.2, 3.4, pl3),
             (hx - 0.8, hy + 16.6, 9.0, 7.4, 3.2, pl3), (hx, hy - 16.0, 8.4, 7.0, 3.0, pl2),
             (hx - 13, hy + 4, 9.0, 8.0, 3.2, pl2), (hx - 13, hy - 6, 9.0, 8.0, 3.0, pl)]
    for (cx, cy, w, d, h, m) in specs:
        out += house(cx, cy, w, d, h, m)
    # low fence wall + gate in front of the story house; kerb + gutter
    fx = hx + 4.0 + 2.6
    out.append(J.box("fence_wall", (fx, hy - 2.2, 0.35), (0.25, 2.6, 0.7), pl))
    out.append(J.box("fence_wall", (fx, hy + 2.6, 0.35), (0.25, 1.8, 0.7), pl))
    for k in range(10):
        out.append(J.box("fence_bar", (fx, hy - 3.4 + k * 0.28, 1.05), (0.04, 0.04, 0.7), fence_m))
    out.append(J.box("kerb", (T.ROAD_X - 4.6, hy, 0.1), (1.2, 60.0, 0.2), flat("kerb", (120, 118, 110), 0.8)))
    out.append(J.box("gutter", (T.ROAD_X - 5.5, hy, 0.02), (0.6, 60.0, 0.04), flat("gutter", (30, 28, 24), 0.7)))
    # potted plants + motorbike silhouette for life
    pot = flat("pot", (110, 70, 50), 0.7); leaf = flat("leaf", (40, 70, 34), 0.7)
    for k, (px, py) in enumerate(((fx - 0.7, hy + 3.3), (fx - 0.7, hy - 3.6), (hx + 4.6, hy + 2.8))):
        out.append(J.cyl("pot", (px, py, 0.2), 0.22, 0.4, pot, 12))
        b = J.cyl("plant", (px, py, 0.7), 0.35, 0.7, leaf, 8); out.append(b)
    to_col(out, col)
    # ---- red kresek bag: kerb -> lifted -> into the bed (then rides along as a child of the bed)
    root, bed = hero
    bag_m = flat("kresek", (150, 28, 24), 0.45)
    knot_m = flat("kresek_k", (120, 22, 20), 0.5)

    def bag(name):
        import bmesh
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.28)
        r = random.Random(3)
        for v in bm.verts:
            v.co.z *= 1.15 if v.co.z > 0 else 0.85
            v.co *= 1 + r.uniform(-0.07, 0.07)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); J.link(o); o.data.materials.append(bag_m)
        me.shade_smooth()
        k = J.cyl(name + "_knot", (0, 0, 0.36), 0.06, 0.16, knot_m, 8); k.parent = o
        for s in (-1, 1):
            e = J.cyl(name + "_ear", (s * 0.07, 0, 0.47), 0.03, 0.14, knot_m, 6); e.rotation_euler = (0, s * 0.5, 0); e.parent = o
        return o
    b1 = bag("bag_kerb")
    kx, ky = T.ROAD_X - 5.4, T.PICK[1] - 2.6        # on the kerb, behind the parked truck
    a, b_ = T.T_PICK
    bedw = mathutils.Vector((T.PICK[0] - 2.1 + 2.0, T.PICK[1], 1.0 + 1.6))     # above the body, mid length (hero faces +y)
    # hero truck drives north: its local +x is world +y, so the body behind the cab is south of PICK
    by = T.PICK[1] - 2.1 + 2.0 * 0 - 1.5
    px_, py_ = T.PICK
    keys = [(0.0, (kx, ky, 0.32)), (a, (kx, ky, 0.32)), (a + 0.4, (kx + 0.4, ky + 0.3, 0.95)), (a + 1.1, (px_ - 1.0, py_ - 0.9, 3.0)),
            (b_ - 0.2, (px_ - 0.1, py_ - 0.5, 2.55))]
    for t, p in keys:
        b1.location = p; b1.keyframe_insert("location", frame=fr(t))
    vis_keys(b1, [(0.0, b_)])
    for o in [b1] + list(b1.children):
        if o is not b1:
            vis_keys(o, [(0.0, b_)])
    b2 = bag("bag_bed")
    b2.parent = bed
    b2.location = (1.6, 0.1, 1.55)
    vis_keys(b2, [(b_ - 0.2, T.END + 1)])
    for o in b2.children:
        vis_keys(o, [(b_ - 0.2, T.END + 1)])
    to_col([b1, b2] + list(b1.children) + list(b2.children), col)
    collector(col, (kx, ky), by)
    bins_and_ibu(col)
    return b1


def collector(col, kerb, by):
    """petugas kebersihan (orange uniform, cap) lifting the bag over the side of the truck body (live IK)."""
    import mh_human as H, people as P
    kx, ky = kerb
    arm, parts = H.build_person("petugas", age=34, weight=0.45, muscle=0.7, tone=(0.27, 0.15, 0.09), height=1.66,
                                outfit="shirt", shirt_color=(0.62, 0.20, 0.03), trouser_color=(0.55, 0.18, 0.03), tie=False,
                                hair="black", peci=False, cap=(0.55, 0.17, 0.03), collection=col)
    H.relax_arms(arm)
    arm.location = (kx + 0.75, ky + 0.15, 0.0)
    arm.rotation_euler = (0, 0, math.radians(90))          # faces the road (+x)
    bpy.context.view_layer.update()
    tR = P.reach(arm, "R", (kx + 0.6, ky - 0.1, 0.9)); tL = P.reach(arm, "L", (kx + 0.6, ky + 0.25, 0.9))
    bag = bpy.data.objects["bag_kerb"]
    a, b_ = T.T_PICK
    for t in (0.0, a - 0.6, a + 0.4, a + 1.1, b_ - 0.2, b_ + 0.6, T.END):
        bl = bag.location.copy()
        # hands follow the bag while it is held; afterwards they drop back down
        if t <= a - 0.6:
            pR, pL = (kx + 1.05, ky - 0.15, 0.85), (kx + 1.05, ky + 0.35, 0.85)
        elif t >= b_ + 0.6:
            pR, pL = (kx + 1.1, ky - 0.2, 0.9), (kx + 1.1, ky + 0.4, 0.9)
        else:
            bpy.context.scene.frame_set(fr(t)); bl = bag.matrix_world.translation.copy()
            pR, pL = (bl.x - 0.05, bl.y - 0.18, bl.z + 0.32), (bl.x - 0.05, bl.y + 0.18, bl.z + 0.32)
        tR.location = pR; tR.keyframe_insert("location", frame=fr(t))
        tL.location = pL; tL.keyframe_insert("location", frame=fr(t))
    for o in [arm] + parts + [tR, tL]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    for o in parts:
        vis_keys(o, [(11.0, 34.0)])


def bins_and_ibu(col):
    """three sorting bins (organik hijau, anorganik kuning, residu merah) at the house gate + ibu with a bag."""
    import mh_human as H, people as P
    hx, hy = T.HOUSE
    fx = hx + 4.0 + 2.6
    cols = [("bin_org", (40, 104, 52)), ("bin_anorg", (186, 150, 30)), ("bin_res", (150, 40, 34))]
    out = []
    a, b_ = T.T_SORT
    for k, (nm, c) in enumerate(cols):
        m = flat(nm, c, 0.45)
        x, y = fx + 0.75, hy - 1.2 + k * 0.95
        body = J.box(nm, (x, y, 0.5), (0.62, 0.72, 1.0), m)
        lid = J.box(nm + "_lid", (x, y, 1.04), (0.7, 0.8, 0.08), m)
        for w in (body, lid):
            t0 = a + k * 0.35
            key_series(w, "scale", [(0, 0.001), (t0, 0.001), (t0 + 0.6, 1.0)], index=2, interp="BEZIER")
            vis_keys(w, [(t0, T.END + 1)])
        out += [body, lid]
    to_col(out, col)
    ibu, parts = H.build_person("ibu_rumah", age=40, weight=0.55, gender=0.0, tone=(0.31, 0.18, 0.11), height=1.55,
                                outfit="shirt", shirt_color=(0.30, 0.22, 0.34), trouser_color=(0.12, 0.10, 0.12),
                                tie=False, hair="black", peci=False, collection=col)
    H.relax_arms(ibu)
    ibu.location = (fx - 0.2, hy + 1.9, 0.0); ibu.rotation_euler = (0, 0, math.radians(-60))
    bpy.context.view_layer.update()
    P.reach(ibu, "R", (fx + 0.45, hy + 1.0, 1.1))
    bpy.context.view_layer.update()
    st = P.freeze(parts, "ibu_st")
    e = bpy.data.objects.new("ibu", None); e.instance_type = "COLLECTION"; e.instance_collection = st
    col.objects.link(e)
    vis_keys(e, [(a + 0.2, T.END + 1)])
    for o in [ibu] + parts:
        o.hide_render = True
    return out


# ------------------------------------------------------------------ deck: dump, push, cover; machinery; pickers
def excavator(name="excavator"):
    yel = flat("exc_yellow", (196, 150, 30), 0.45)
    dark = flat("exc_dark", (30, 30, 30), 0.6)
    steel = flat("exc_steel", (90, 90, 88), 0.4, 0.6)
    r = bpy.data.objects.new(name, None); J.link(r)
    parts = []
    for sx in (-1.2, 1.2):
        parts.append(J.box("trk", (sx, 0, 0.45), (0.7, 4.2, 0.9), dark))
    turret = bpy.data.objects.new(name + "_turret", None); J.link(turret); turret.parent = r; turret.location = (0, 0, 1.0)
    for p in (J.box("cab", (-0.55, -0.3, 0.9), (1.0, 1.4, 1.6), yel), J.box("cabwin", (-0.55, -1.02, 1.1), (0.85, 0.04, 1.0), flat("exc_glass", (30, 36, 40), 0.1)),
              J.box("body", (0.6, 0.5, 0.65), (1.6, 2.6, 1.2), yel), J.box("cw", (0.2, 1.75, 0.6), (2.4, 0.8, 1.0), dark)):
        p.parent = turret; parts.append(p)
    boom = bpy.data.objects.new(name + "_boom", None); J.link(boom); boom.parent = turret; boom.location = (0.5, -0.9, 0.9)
    b1 = J.box("boom1", (0, -2.6, 0.6), (0.5, 5.6, 0.6), yel); b1.rotation_euler = (math.radians(-22), 0, 0); b1.parent = boom
    stick = bpy.data.objects.new(name + "_stick", None); J.link(stick); stick.parent = boom; stick.location = (0, -5.2, 2.6)
    s1 = J.box("stick1", (0, 0, -1.8), (0.38, 0.38, 3.8), yel); s1.parent = stick
    bk = J.box("bucket", (0, -0.35, -3.9), (1.0, 0.9, 0.8), steel); bk.parent = stick
    parts += [b1, s1, bk]
    for p in parts[:2]:
        p.parent = r
    return r, turret, boom, stick, parts + [turret, boom, stick]


def dozer(name="dozer"):
    yel = flat("exc_yellow", (196, 150, 30), 0.45)
    dark = flat("exc_dark", (30, 30, 30), 0.6)
    r = bpy.data.objects.new(name, None); J.link(r)
    parts = [J.box("dz_trk", (0, s * 1.3, 0.5), (4.2, 0.7, 1.0), dark) for s in (-1, 1)]
    parts += [J.box("dz_body", (-0.3, 0, 1.4), (3.2, 2.0, 1.2), yel), J.box("dz_cab", (-0.9, 0, 2.6), (1.4, 1.6, 1.3), yel),
              J.box("dz_win", (-0.18, 0, 2.7), (0.04, 1.4, 0.9), flat("exc_glass", (30, 36, 40), 0.1)),
              J.box("dz_blade", (2.6, 0, 0.75), (0.3, 3.6, 1.5), dark)]
    for p in parts:
        p.parent = r
    return r, parts


def _ground_z(x, y):
    return float(W.mound_height("M", np.array([x]), np.array([y]))[0])


def deck(col):
    """top deck of M: the dump truck tips the load (red bag on top) at DECK_DUMP, the dozer pushes it flat, the next
    load covers it; excavators, waste pickers, scattered heaps."""
    dx, dy = T.DECK_DUMP
    z0 = T.LAYER_H * 8
    out = []
    # dump truck: rear towards the tipping face (north-west), parked
    root, parts, bed = truck_parts("dump_truck")
    zt = _ground_z(dx + 6, dy - 2)
    root.location = (dx + 7.0, dy - 1.5, min(zt, z0 + 1.2)); root.rotation_euler = (0, 0, math.radians(15))
    a, b_ = T.T_DUMP
    key_series(bed, "rotation_euler", [(0, 0.0), (a, 0.0), (b_, math.radians(-48)), (b_ + 1.4, math.radians(-48)), (b_ + 3.0, 0.0)],
               index=1, interp="BEZIER")
    out += [root, bed] + parts
    # the dumped heap (grows as the body tips) + the red bag sliding out onto it
    import bmesh

    def heap(name, r, h, seed):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
        rr = random.Random(seed)
        for v in bm.verts:
            v.co.z = max(v.co.z, -0.05)
            k = 1 + rr.uniform(-0.12, 0.12)
            v.co.x *= r * k; v.co.y *= r * 0.8 * k; v.co.z *= h * k
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); J.link(o); o.data.materials.append(bpy.data.materials["trash_M"])
        me.shade_smooth()
        return o
    hx_, hy_ = dx + 1.0, dy - 2.4
    hz = min(_ground_z(hx_, hy_), z0 + 1.0) - 0.15
    h1 = heap("dump_heap", 3.2, 1.5, 1); h1.location = (hx_, hy_, hz)
    key_series(h1, "scale", [(0, 0.001), (a + 0.3, 0.001), (b_ + 0.3, 1.0), (T.T_PUSH[0], 1.0), (T.T_PUSH[1], 1.0)], index=2, interp="BEZIER")
    key_series(h1, "scale", [(0, 0.3), (a + 0.3, 0.3), (b_ + 0.3, 1.0), (T.T_PUSH[0], 1.0), (T.T_PUSH[1], 1.45)], index=0, interp="BEZIER")
    vis_keys(h1, [(a + 0.3, HIDE_WIN[0])])
    out.append(h1)
    bag = bpy.data.objects["bag_bed"].copy(); bag.data = bpy.data.objects["bag_bed"].data
    bag.name = "bag_deck"; bag.parent = None; col.objects.link(bag)
    for ch in bpy.data.objects["bag_bed"].children:
        c2 = ch.copy(); c2.parent = bag; col.objects.link(c2); c2.animation_data_clear(); out.append(c2)
    bag.animation_data_clear()
    p_bed = (dx + 4.2, dy - 0.8, hz + 2.6)
    p_top = (hx_ + 0.6, hy_ + 0.2, hz + 1.5 + 0.2)
    for t, p in ((0, p_bed), (a + 0.8, p_bed), (b_ - 0.2, (hx_ + 1.6, hy_ + 0.4, hz + 1.9)), (b_ + 0.3, p_top),
                 (T.T_PUSH[0], p_top), (T.T_PUSH[1], (hx_ + 0.2, hy_ + 0.3, hz + 1.2))):
        bag.location = p; bag.keyframe_insert("location", frame=fr(t))
    key_series(bag, "rotation_euler", [(0, 0.0), (a + 0.8, 0.0), (b_ + 0.3, 1.2)], index=0, interp="BEZIER")
    vis_keys(bag, [(a + 0.8, T.T_COVER[1])])
    for ch in bag.children:
        vis_keys(ch, [(a + 0.8, T.T_COVER[1])])
    out.append(bag)
    # dozer pushes over the heap
    dz, dzp = dozer("dozer")
    p0 = (hx_ - 9.0, hy_ - 1.0, hz + 0.1)
    key_series(dz, "location", [(0, p0[0]), (T.T_PUSH[0], p0[0]), (T.T_PUSH[1], hx_ - 4.0), (T.T_PUSH[1] + 1.5, hx_ - 6.0)], index=0, interp="BEZIER")
    dz.location.y = p0[1]; dz.location.z = p0[2]
    out += [dz] + dzp
    # next load lands on top: a fresh heap covering the bag
    h2 = heap("cover_heap", 3.6, 1.9, 2); h2.location = (hx_ + 0.3, hy_ + 0.3, hz + 0.6)
    c0, c1 = T.T_COVER
    key_series(h2, "scale", [(0, 0.001), (c0, 0.001), (c1, 1.0)], index=2, interp="BEZIER")
    key_series(h2, "scale", [(0, 0.4), (c0, 0.4), (c1, 1.0)], index=0, interp="BEZIER")
    key_series(h2, "scale", [(0, 0.4), (c0, 0.4), (c1, 1.0)], index=1, interp="BEZIER")
    vis_keys(h2, [(c0, HIDE_WIN[0])])
    out.append(h2)
    # excavators + pickers on the deck
    for k, (x, y, rz) in enumerate(((dx - 22, dy + 8, 30), (dx + 18, dy + 22, -60), (-45, -12, 100))):
        r, tu, bo, st, pp = excavator(f"exc{k}")
        r.location = (x, y, min(_ground_z(x, y), z0 + 0.8)); r.rotation_euler = (0, 0, math.radians(rz))
        key_series(tu, "rotation_euler", [(0, 0.0), (T.END, math.radians(25 * (1 if k % 2 else -1)))], index=2, interp="BEZIER")
        out += [r] + pp
    out += pickers(col)
    for o in out:
        if o.type == "MESH" or o.instance_type == "COLLECTION":
            if not (o.animation_data and o.animation_data.action and any(fc.data_path == "hide_render" for fc in J.fcurves(o.animation_data.action))):
                vis_keys(o, [(0.0, HIDE_WIN[0]), (HIDE_WIN[1], T.END + 1)])
    to_col([o for o in out if o.name in bpy.data.objects], col)
    return out


def pickers(col):
    """waste pickers (pemulung) with sacks and hooks near the fresh dump: frozen MakeHuman figures."""
    import mh_human as H
    dx, dy = T.DECK_DUMP
    tmp = bpy.data.collections.new("pick_src"); bpy.context.scene.collection.children.link(tmp)
    out = []
    specs = [(dx - 6.0, dy - 7.0, 40, 701), (dx + 3.5, dy - 9.0, -20, 702), (dx - 9.5, dy + 2.0, 160, 703)]
    sack = flat("sack", (150, 146, 128), 0.8)
    for i, (x, y, rz, seed) in enumerate(specs):
        rnd = random.Random(seed)
        arm, parts = H.build_person(f"pem{i}", age=rnd.randint(25, 55), weight=rnd.uniform(0.3, 0.5), muscle=0.6,
                                    tone=(0.27, 0.155, 0.09), height=rnd.uniform(1.55, 1.68), outfit="shirt",
                                    shirt_color=rnd.choice([(0.20, 0.22, 0.26), (0.30, 0.10, 0.08), (0.24, 0.24, 0.20)]),
                                    trouser_color=(0.10, 0.10, 0.10), tie=False, hair="black", peci=False,
                                    cap=rnd.choice([(0.15, 0.15, 0.15), (0.40, 0.32, 0.20)]), collection=tmp)
        H.relax_arms(arm)
        bpy.context.view_layer.update()
        import people as P
        st = P.freeze(parts, f"pem{i}_st")
        z = min(_ground_z(x, y), T.LAYER_H * 8 + 1.0)
        e = bpy.data.objects.new(f"pem{i}", None); e.instance_type = "COLLECTION"; e.instance_collection = st
        e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rz)); col.objects.link(e)
        s = J.cyl(f"sack{i}", (0, 0, 0), 0.32, 0.9, sack, 10); s.parent = e; s.location = (-0.15, 0.32, 1.15)
        s.rotation_euler = (0.3, 0, 0)
        out += [e, s]
    _excl(tmp)
    return out


# ------------------------------------------------------------------ methane vents
def vents(col):
    """gas vent pipes (perforated PVC/steel with a cap) on M's top deck and benches."""
    m = flat("vent", (96, 98, 96), 0.5, 0.4)
    cap_m = flat("vent_cap", (60, 60, 58), 0.5, 0.4)
    rnd = random.Random(9)
    pts = []
    for k in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.15, 0.9)
        pts.append((r * 60 * math.cos(a), r * 30 * math.sin(a)))
    # on the west benches (near the slide)
    pts += [(-118.0, -30.0), (-118.0, 18.0), (-106.0, 40.0), (-130.0, -2.0)]
    out = []
    for (x, y) in pts:
        z = _ground_z(x, y) if abs(x) > 70 else min(_ground_z(x, y), T.LAYER_H * 8 + 0.8)
        p = J.cyl("vent", (x, y, z + 1.0), 0.16, 2.6, m, 12)
        c = J.cyl("vent_c", (x, y, z + 2.4), 0.3, 0.12, cap_m, 12)
        for o in (p, c):
            vis_keys(o, [(0.0, HIDE_WIN[0]), (HIDE_WIN[1], T.END + 1)])
        out += [p, c]
    to_col(out, col)
    return pts


# ------------------------------------------------------------------ debris close to the camera
def debris_lib():
    """loose waste for close-ups: knotted bags, torn film, cartons, bottles. The flat axis is local X (hair particles
    align X with the surface normal)."""
    import bmesh
    c = _new_coll("debris_lib")
    rnd = random.Random(4)
    pal = [(24, 24, 24), (30, 30, 32), (24, 24, 24), (140, 138, 130), (46, 66, 110), (120, 38, 32), (56, 92, 52),
           (150, 128, 56), (112, 86, 60), (66, 64, 60), (140, 100, 108), (104, 128, 152), (36, 36, 36), (128, 126, 118)]
    for i, rgb in enumerate(pal):
        me = bpy.data.meshes.new(f"deb{i}"); bm = bmesh.new()
        kind = (0, 0, 1, 0, 1, 0, 1, 2, 2, 0, 1, 0, 1, 3)[i]
        if kind == 0:     # knotted bag
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.22, 0.38))
            for v in bm.verts:
                v.co *= 1 + rnd.uniform(-0.18, 0.12); v.co.z *= 0.75
        elif kind == 1:   # film
            bmesh.ops.create_grid(bm, x_segments=5, y_segments=5, size=rnd.uniform(0.35, 0.6))
            for v in bm.verts:
                v.co.z = rnd.uniform(-0.05, 0.07)
        elif kind == 2:   # carton
            bmesh.ops.create_cube(bm, size=0.35)
            for v in bm.verts:
                v.co.x *= 1.3; v.co.z *= 0.45
        else:             # bottle
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.05, radius2=0.05, depth=0.26)
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.pi / 2, 3, "X"))
        # z (flat axis) -> x (normal)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.pi / 2, 3, "Y"))
        bm.to_mesh(me); bm.free()
        me.shade_smooth()
        o = bpy.data.objects.new(f"deb{i}", me); c.objects.link(o)
        o.data.materials.append(flat(f"deb_m{i}", rgb, 0.5 if kind in (0, 1) else 0.75))
    _excl(c)
    return c


def debris_patch(col, lib, name, cx, cy, rx, ry, count, zcap=None, seed=0):
    def z(X, Y):
        h = W.mound_height("M", X, Y)
        if zcap is not None:
            h = np.minimum(h, zcap)
        return np.maximum(h, 0.0) + 0.06
    o = W.grid_mesh(name, cx - rx, cx + rx, cy - ry, cy + ry, 1.0, z)
    vg = o.vertex_groups.new(name="dens")
    co = np.array([v.co[:] for v in o.data.vertices])
    r = np.hypot((co[:, 0] - cx) / rx, (co[:, 1] - cy) / ry)
    w = np.clip((1 - r) * 1.6, 0, 1) * np.clip((W.NZ.fbm(co[:, 0], co[:, 1], 6.0, 3) - 0.3) * 2.5, 0, 1)
    for i, wi in enumerate(w):
        vg.add([i], float(wi), "REPLACE")
    ps = o.modifiers.new("ps", "PARTICLE_SYSTEM").particle_system
    ps.vertex_group_density = "dens"
    st = ps.settings
    st.type = "HAIR"; st.use_advanced_hair = True; st.count = count; st.hair_length = 1.0
    st.render_type = "COLLECTION"; st.instance_collection = lib; st.use_collection_pick_random = True
    st.particle_size = 0.55; st.size_random = 0.5
    st.use_rotations = True; st.rotation_mode = "NOR"; st.phase_factor_random = 2.0; st.rotation_factor_random = 0.08
    o.show_instancer_for_render = False
    ps.seed = seed
    vis_keys(o, [(0.0, HIDE_WIN[0]), (HIDE_WIN[1], T.END + 1)])
    to_col([o], col)
    return o


# ------------------------------------------------------------------ RDF plant
def rdf_plant(col):
    """refuse-derived fuel plant: steel portal shed (corrugated sheeting), feed conveyor from the tipping hall,
    shredder house, stockpile of shredded RDF, wheel loader, a waiting truck."""
    rx, ry = T.RDF
    wall = pbr("rdf_wall", "corrugated_iron_02", scale=1.4, tint=(0.70, 0.76, 0.80), macro=0.2)
    roof = pbr("rdf_roof", "corrugated_iron_02", scale=1.6, tint=(0.55, 0.56, 0.56), macro=0.3)
    steel = flat("rdf_steel", (70, 96, 120), 0.45, 0.4)
    belt = flat("rdf_belt", (30, 30, 30), 0.7)
    conc = pbr("rdf_conc", "concrete_floor_02", scale=4.0, tint=(0.68, 0.66, 0.62), macro=0.3)
    dark = flat("rdf_dark", (20, 22, 24), 0.6)
    out = []
    Lx, Ly, H = 72.0, 34.0, 12.0
    out.append(J.box("rdf_slab", (rx, ry, 0.1), (Lx + 30, Ly + 40, 0.2), conc))
    out.append(J.box("rdf_shed", (rx, ry, H / 2), (Lx, Ly, H), wall))
    for s in (-1, 1):
        r = J.box("rdf_roof", (rx, ry + s * Ly / 4, H + 1.6), (Lx + 1.5, Ly / 2 + 1.2, 0.15), roof)
        r.rotation_euler = (-s * math.atan2(3.2, Ly / 2), 0, 0); out.append(r)
    g = J.mesh_obj("rdf_gable", [(rx - Lx / 2, ry - Ly / 2, H), (rx - Lx / 2, ry + Ly / 2, H), (rx - Lx / 2, ry, H + 3.2),
                                 (rx + Lx / 2, ry - Ly / 2, H), (rx + Lx / 2, ry + Ly / 2, H), (rx + Lx / 2, ry, H + 3.2)],
                   [(0, 1, 2), (3, 5, 4)], wall)
    out.append(g)
    # open tipping bays on the east side (towards the road) + louvres
    for k in range(3):
        out.append(J.box("rdf_bay", (rx + Lx / 2 + 0.05, ry - 10 + k * 10, 3.5), (0.1, 7.0, 7.0), dark))
    for k in range(8):
        out.append(J.box("rdf_louvre", (rx - Lx / 2 + 6 + k * 8.5, ry - Ly / 2 - 0.05, H - 1.8), (5.0, 0.1, 1.2), dark))
    # shredder house + inclined conveyor to the stockpile (south-west)
    out.append(J.box("rdf_shred", (rx - Lx / 2 - 6, ry - 6, 5.0), (12.0, 10.0, 10.0), wall))
    x0, y0, z0 = rx - Lx / 2 - 10, ry - 10, 8.0
    x1, y1, z1 = rx - Lx / 2 - 38, ry - 34, 14.0
    L = math.dist((x0, y0, z0), (x1, y1, z1))
    cv = J.box("rdf_conv", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (L, 1.6, 0.5), steel)
    cv.rotation_mode = "QUATERNION"
    d = mathutils.Vector((x1 - x0, y1 - y0, z1 - z0)).normalized()
    cv.rotation_quaternion = d.to_track_quat("X", "Z")
    out.append(cv)
    for k in range(5):
        u = (k + 0.5) / 5
        px, py, pz = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u
        out.append(J.box("rdf_leg", (px, py, pz / 2), (0.4, 0.4, pz), steel))
    # stockpile of shredded RDF (beige/brown flakes with coloured bits)
    pm, nb = _rdf_mat()

    def pile(X, Y):
        d_ = np.hypot((X - x1) / 22.0, (Y - y1) / 16.0)
        return np.clip(1 - d_, 0, 1) ** 0.9 * 12.0 + (W.NZ.fbm(X, Y, 3.0, 3) - 0.5) * 0.8 - 0.3
    po = W.grid_mesh("rdf_pile", x1 - 26, x1 + 26, y1 - 20, y1 + 20, 0.8, pile, keep=lambda X, Y, Z: Z > 0.0, mat=pm)
    out.append(po)
    # wheel loader + truck at the pile
    r, parts, bed = truck_parts("rdf_truck")
    r.location = (x1 + 22, y1 + 4, 0.0); r.rotation_euler = (0, 0, math.radians(200))
    out += [r, bed] + parts
    dz, dzp = dozer("loader"); dz.location = (x1 + 14, y1 - 10, 0.0); dz.rotation_euler = (0, 0, math.radians(150))
    key_series(dz, "location", [(0, x1 + 14), (T.T_RDF[0], x1 + 14), (T.T_RDF[1], x1 + 9)], index=0, interp="BEZIER")
    out += [dz] + dzp
    to_col(out, col)
    return out


def _rdf_mat():
    from util16 import new_mat
    m, nb = new_mat("rdf_flakes")
    b = nb.bsdf()
    P, X, Y, Z = nb.pos()
    v = nb.N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 9.0; nb.set(v.inputs["Vector"], P)
    sep = nb.N.new("ShaderNodeSeparateColor"); nb.set(sep.inputs[0], v.outputs["Color"])
    rp = nb.N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.0, rgba((120, 98, 72))
    el[1].position, el[1].color = 0.3, rgba((150, 130, 100))
    for p, c in ((0.55, (96, 80, 60)), (0.7, (60, 80, 110)), (0.78, (140, 60, 50)), (0.86, (170, 160, 140)), (0.93, (70, 70, 66))):
        e = el.new(p); e.color = rgba(c)
    nb.set(rp.inputs["Fac"], sep.outputs[0])
    nb.set(b.inputs["Base Color"], rp.outputs["Color"])
    b.inputs["Roughness"].default_value = 0.85
    bp = nb.N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.05
    nb.set(bp.inputs["Height"], v.outputs["Distance"]); nb.set(b.inputs["Normal"], bp.outputs["Normal"])
    return m, nb
