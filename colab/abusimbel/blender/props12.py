"""#12 Abu Simbel: rescue-operation props (cross-section, cofferdam, excavation, saw crew, crane + face block,
new-site dome cutaway, info lines). Temple-local coordinates as in world12 (facade at y=0 facing -Y)."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import world12 as W
import env_ph as E
from world12 import box, mesh_ob, FW, FH, POD, NEW, WATER0, MATS


def flat(name, c, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


ORANGE = (0.80, 0.26, 0.03)       # info lines: painted orange, non-emissive
BLUE = (0.05, 0.22, 0.65)


# ---------------------------------------------------------------- heightfield solids
def _grid_solid(name, xs, ys, zf, zbot, col, mat):
    """closed solid: top = zf(X,Y) over the grid, flat bottom at zbot, 4 side walls."""
    X, Y = np.meshgrid(xs, ys)
    Z = zf(X, Y)
    ny, nx = Z.shape
    bm = bmesh.new()
    top = [[bm.verts.new((float(X[j, i]), float(Y[j, i]), float(Z[j, i]))) for i in range(nx)] for j in range(ny)]
    bot = [[bm.verts.new((float(X[j, i]), float(Y[j, i]), zbot)) if (i in (0, nx - 1) or j in (0, ny - 1)) else None
            for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
    ring = [(0, i) for i in range(nx)] + [(j, nx - 1) for j in range(1, ny)] + [(ny - 1, i) for i in range(nx - 2, -1, -1)] + [(j, 0) for j in range(ny - 2, 0, -1)]
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new((top[a[0]][a[1]], bot[a[0]][a[1]], bot[b[0]][b[1]], top[b[0]][b[1]]))
    bm.faces.new([bot[a][b] for a, b in ring][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.data.materials.append(mat)
    return o


def _cutter(name, col, *bounds):
    c = box(name, *bounds, col); c.hide_render = True; c.hide_viewport = True
    return c


def _bool(o, cutter, op="DIFFERENCE"):
    b = o.modifiers.new(cutter.name, "BOOLEAN"); b.object = cutter; b.operation = op; b.solver = "EXACT"
    return b


def section_old(col):
    """longitudinal cutaway along the temple axis (keeps x >= 0): rock hill with the carved rooms, river block."""
    M = W.mats()
    xs = np.linspace(0, 140, 71); ys = np.concatenate([np.linspace(-26, 8, 35), np.linspace(9, 200, 96)])
    secm = bpy.data.materials.get("section_rock") or E.pbr("section_rock", "cliff_side", scale=26.0, tint=(1.0, 0.84, 0.68), macro=0.3, box=True)
    hill = _grid_solid("sec_hill", xs, ys, lambda X, Y: np.maximum(W.height(X, Y), -9.0), -60.0, col, secm)
    vols = W.room_volumes(col)
    for v in vols:
        v.hide_render = True; v.hide_viewport = True
        _bool(hill, v)
    # the facade block region is a separate object (with its door); carve it out of the hill too
    _bool(hill, _cutter("sec_fac", col, -FW, FW, -0.01, 8.0, -0.01, FH + 0.3))
    riv = box("sec_river", 0, 400, -260, -26.0, -60.0, WATER0, col, M["water"])
    bed = _grid_solid("sec_bed", np.linspace(0, 400, 21), np.linspace(-260, -26, 30), lambda X, Y: np.maximum(W.height(X, Y), -9.5), -60.2, col, M["sand"])
    return [hill, riv, bed]


def trim_terrain(t, keep):
    """delete terrain faces where keep(x, y) is False (all verts tested)."""
    import bmesh as _bm
    bm = _bm.new(); bm.from_mesh(t.data)
    kill = [f for f in bm.faces if not any(keep(v.co.x, v.co.y) for v in f.verts)]
    _bm.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(t.data); bm.free()


def cut_half(objs, col, x0=0.0):
    """boolean away x < x0 from the given mesh objects (cross-section look)."""
    c = _cutter("half_cut", col, -500, x0, -500, 500, -60, 200)
    for o in objs:
        if o.type == "MESH":
            _bool(o, c)
    return c


# ---------------------------------------------------------------- cofferdam + ring water
CD_C, CD_R = Vector((0.0, -12.0)), 78.0


def cofferdam(col, crest=9.0):
    """curved rock-fill cofferdam in the river in front of the temple (1964)."""
    M = W.mats()
    a0, a1 = math.radians(196), math.radians(344)
    n = 90
    rings = []
    prof = [(-17, -11.0), (-5, crest), (5, crest), (17, -11.0)]   # (radial offset, z)
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        d = Vector((math.cos(a), math.sin(a)))
        rings.append([(CD_C.x + d.x * (CD_R + r), CD_C.y + d.y * (CD_R + r), z) for r, z in prof])
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    for A, B in zip(vs, vs[1:]):
        for i in range(3):
            bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("cofferdam"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("cofferdam", me); col.objects.link(o)
    o.data.materials.append(W.terrain_mat())
    # crest road (sand/gravel) + steel sheet-pile line on the river side
    sp = flat("sheetpile", (0.10, 0.09, 0.08), 0.6, 0.6)
    pts = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        d = Vector((math.cos(a), math.sin(a)))
        pts.append(d)
    bm = bmesh.new()
    lo = [bm.verts.new((CD_C.x + d.x * (CD_R + 4.6), CD_C.y + d.y * (CD_R + 4.6), crest - 3.0)) for d in pts]
    hi = [bm.verts.new((CD_C.x + d.x * (CD_R + 4.6), CD_C.y + d.y * (CD_R + 4.6), crest + 0.8)) for d in pts]
    for k in range(n):
        bm.faces.new((lo[k], lo[k + 1], hi[k + 1], hi[k]))
    me = bpy.data.meshes.new("sheetpile"); bm.to_mesh(me); bm.free()
    s = bpy.data.objects.new("sheetpile", me); col.objects.link(s); s.data.materials.append(sp)
    so = s.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.4
    return [o, s]


def ring_water(col, z_out=5.0, z_in=WATER0 - 1.0):
    """river outside the cofferdam (raised) and a low pumped pond inside."""
    M = W.mats()
    xs = W._axis(-3000, 3000, -130, 130, 2.0, 120.0); ys = W._axis(-4000, 600, -130, 40, 2.0, 120.0)
    X, Y = np.meshgrid(xs, ys)
    ny, nx = X.shape
    inside = np.hypot(X - CD_C.x, Y - CD_C.y) < CD_R + 1.0
    verts = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    f = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    keep = ~(inside[:-1, :-1] & inside[:-1, 1:] & inside[1:, 1:] & inside[1:, :-1]).ravel()
    out = mesh_ob("water_out", [tuple(v) for v in verts], [tuple(q) for q in f[keep]], col, M["water"])
    out.location.z = z_out
    pond = mesh_ob("water_in", [(CD_C.x + CD_R * math.cos(2 * math.pi * k / 64), CD_C.y + CD_R * math.sin(2 * math.pi * k / 64), 0) for k in range(64)],
                   [tuple(range(64))], col, M["water"])
    pond.location.z = z_in
    return out, pond


# ---------------------------------------------------------------- excavation (shape keys on the old terrain)
DIG_LEVELS = [33.0, 27.5, 22.5, 18.0, POD + 13.2]


def dig_keys(terr):
    """add shape keys dig1..dig4 lowering the hill above the temple in terraces down to just above the rooms."""
    me = terr.data
    if not me.shape_keys:
        terr.shape_key_add(name="Basis")
    co = np.array([v.co[:] for v in me.vertices])
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    keys = []
    for k, L in enumerate(DIG_LEVELS[1:], 1):
        # pit: flat at level L over the temple, 1:1 benches up to the original ground around it
        lim = L + np.maximum(0, np.abs(x) - (FW + 3.0)) * 1.0 + np.maximum(0, y - 58.0) * 1.0 + np.maximum(0, 1.0 - y) * 9.0
        nz = np.where(y > -0.5, np.minimum(z, lim), z)
        sk = terr.shape_key_add(name=f"dig{k}", from_mix=False)
        flat_ = co.copy(); flat_[:, 2] = nz
        sk.data.foreach_set("co", flat_.astype(np.float32).ravel())
        keys.append(sk)
    return keys


def anim_dig(terr, f0, f1):
    """terraces go down one after another between frames f0..f1."""
    ks = [terr.data.shape_keys.key_blocks[f"dig{k}"] for k in range(1, 5)]
    seg = (f1 - f0) / 4.0
    for i, sk in enumerate(ks):
        a = f0 + i * seg
        sk.value = 0; sk.keyframe_insert("value", frame=int(a))
        sk.value = 1; sk.keyframe_insert("value", frame=int(a + seg))
        if i < 3:
            sk.value = 1; sk.keyframe_insert("value", frame=int(a + seg))
            sk.value = 0; sk.keyframe_insert("value", frame=int(a + 2 * seg))
    # cross-fade between consecutive keys keeps the surface continuous
    for sk in ks:
        for fc in (terr.data.shape_keys.animation_data.action.fcurves if hasattr(terr.data.shape_keys.animation_data.action, "fcurves") else []):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def set_dig(terr, stage):
    """static excavation state: stage 0..4."""
    for k in range(1, 5):
        terr.data.shape_keys.key_blocks[f"dig{k}"].value = 1.0 if k == stage else 0.0


# ---------------------------------------------------------------- people (1960s)
def worker(name, seed, col, **kw):
    import mh_human as H
    rnd = random.Random(seed)
    egy = rnd.random() < 0.65
    sh = rnd.choice([(0.55, 0.53, 0.48), (0.42, 0.40, 0.34), (0.30, 0.34, 0.40), (0.50, 0.44, 0.33), (0.38, 0.36, 0.30)])
    return H.build_person(name, age=rnd.randint(20, 50), weight=rnd.uniform(0.3, 0.5), muscle=0.7,
                          tone=(0.36 + rnd.uniform(-0.05, 0.03), 0.22, 0.13) if egy else (0.55, 0.38, 0.29),
                          race=None if egy else {"caucasian": 1.0}, height=rnd.uniform(1.64, 1.78),
                          outfit="shirt", shirt_color=sh, trouser_color=rnd.choice([(0.10, 0.09, 0.08), (0.22, 0.19, 0.14), (0.30, 0.27, 0.20)]),
                          tie=False, hair="black" if egy else "grey", cap=rnd.choice([(0.55, 0.53, 0.48), (0.48, 0.42, 0.30), None]),
                          collection=col, **kw)


def crowd(col, spots, seed=5):
    """frozen relaxed workers instanced at spots [(x, y, z, rot_z)]."""
    import people as P
    lib = P.crowd_lib([lambda n, c, s=s: worker(n, 100 + s, c) for s in range(6)], prefix="wk")
    rnd = random.Random(seed)
    out = []
    for x, y, z, r in spots:
        out.append(P.place(lib, (x, y, z), r, rnd, col))
    return out


def saw_crew(col, root, f0=None, f1=None, floor=-1.0):
    """two workers pulling a long two-man hand saw along a horizontal slot cut into a wall.
    Local frame of `root` (an empty at the slot mouth): the wall is at x>=0 facing -X, the saw runs along Y,
    the floor is at z=floor. Saw strokes are keyframed f0..f1."""
    import mh_human as H, people as P
    st = flat("steel_saw", (0.55, 0.55, 0.56), 0.45, 0.6); wd = flat("handle", (0.20, 0.11, 0.05), 0.7)
    def kid(o):
        o.parent = root; return o
    saw = kid(bpy.data.objects.new("saw", None)); col.objects.link(saw); saw.location = (0, 0, 0)
    blade = box("blade", -0.12, 0.10, -0.80, 0.80, -0.002, 0.002, col, st); blade.parent = saw
    for k, y in enumerate((-0.84, 0.84)):
        h = box(f"handle{k}", -0.17, -0.11, y - 0.025, y + 0.025, -0.11, 0.11, col, wd); h.parent = saw
    # the slot already sawn into the stone (drawn ~3 cm so it reads on screen)
    kid(box("slot", -0.01, 0.40, -1.05, 1.05, -0.015, 0.015, col, MATS["dark"]))
    crew = []
    for k, (dy, rz) in enumerate(((-1.38, 112), (1.38, 68))):
        arm, parts = worker(f"sawyer{k}", 7 + k, col, location=(-0.55, dy, floor), rot_z=math.radians(rz))
        kid(arm)
        grip = bpy.data.objects.new(f"grip{k}", None); col.objects.link(grip); grip.parent = saw
        grip.location = (-0.14, -0.84 if k == 0 else 0.84, 0.0)
        for side in "LR":
            t = P.reach(arm, side, (0, 0, 0)); t.parent = grip
            t.location = (0, 0, 0.05 if side == "L" else -0.05)
        P.look(arm, 0, -20)
        H.pose(arm, {"spine03": (10, 0, 0)})
        crew.append(arm)
    if f0 is not None:
        half = 15                                   # one full stroke = 1.25 s
        for i, f in enumerate(range(f0, f1 + 1, half)):
            saw.location.y = 0.24 if i % 2 else -0.24; saw.keyframe_insert("location", index=1, frame=f)
    return saw, crew


# ---------------------------------------------------------------- face block + crane
def _apply_all(o):
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def face_block(col, colossus_obj):
    """split the face of an intact colossus into a separate block (the famous lifted face of Ramses).
    The colossus gets its own mesh with the hole; returns the block object (same world placement)."""
    m = W.COLMETA
    hx, cz, fy = m["hx"], m["chin_z"], m["face_y"]
    lo = (hx - 1.95, hx + 1.95, fy - 1.5, fy + 2.9, cz - 0.55, cz + 3.4)
    colossus_obj.data = colossus_obj.data.copy()
    blk = bpy.data.objects.new("face_block", colossus_obj.data.copy()); col.objects.link(blk)
    blk.matrix_world = colossus_obj.matrix_world.copy()
    cut = box("face_cut", *lo, col)
    cut.parent = colossus_obj; cut.matrix_parent_inverse = Matrix()
    _bool(colossus_obj, cut, "DIFFERENCE"); _apply_all(colossus_obj)
    cut.parent = blk; cut.matrix_parent_inverse = Matrix()
    _bool(blk, cut, "INTERSECT"); _apply_all(blk)
    bpy.data.objects.remove(cut)
    return blk


def numbered(col, text, loc, rot, size=0.55, color=(0.48, 0.05, 0.03)):
    """painted block number (red paint)."""
    cu = bpy.data.curves.new("num", "FONT"); cu.body = text; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = 0.004
    o = bpy.data.objects.new("num_" + text, cu); col.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    o.data.materials.append(flat("paint_red", color, 0.8))
    return o


def lattice(name, p0, p1, w, col, mat, bays=None, taper=0.6):
    """square lattice boom from p0 to p1 (width w at p0, w*taper at p1): 4 chords + zig-zag lacing as thin tubes."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0); L = ax.length; ax.normalize()
    up = Vector((0, 0, 1)) if abs(ax.z) < 0.95 else Vector((1, 0, 0))
    u = ax.cross(up).normalized(); v = ax.cross(u).normalized()
    bays = bays or max(4, int(L / (w * 0.9)))
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    pts = []
    for k in range(bays + 1):
        t = k / bays; ww = w * (1 - (1 - taper) * t) / 2
        c = p0 + ax * (L * t)
        pts.append([c + u * (a * ww) + v * (b * ww) for a, b in corners])
    edges = []
    for k in range(bays):
        for i in range(4):
            edges.append((pts[k][i], pts[k + 1][i]))                       # chords
            j = (i + 1) % 4
            edges.append((pts[k][i] if k % 2 == 0 else pts[k][j], pts[k + 1][j] if k % 2 == 0 else pts[k + 1][i]))   # lacing
    for i in range(4):
        edges.append((pts[0][i], pts[0][(i + 1) % 4])); edges.append((pts[-1][i], pts[-1][(i + 1) % 4]))
    verts, ed = [], []
    for a, b in edges:
        verts += [tuple(a), tuple(b)]; ed.append((len(verts) - 2, len(verts) - 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, ed, [])
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.data.materials.append(mat)
    sk = o.modifiers.new("skin", "SKIN")
    for sv in o.data.skin_vertices[0].data:
        sv.radius = (0.07, 0.07)
    o.modifiers.new("ws", "WELD")
    return o


def crane(col, base, boom_tip, cable_len):
    """1960s crawler crane: tracks, cab, lattice boom from the cab to boom_tip, hoist cable down to a hook.
    Returns (root, hook) - hook hangs cable_len below the tip."""
    yel = flat("crane_paint", (0.55, 0.36, 0.05), 0.55); blk = flat("track", (0.04, 0.04, 0.04), 0.8)
    st = flat("cable", (0.05, 0.05, 0.05), 0.4, 1.0)
    root = bpy.data.objects.new("crane", None); col.objects.link(root); root.location = base
    bt = Vector(boom_tip) - Vector(base)
    yaw = math.atan2(bt.y, bt.x)
    root.rotation_euler.z = yaw
    R = Matrix.Rotation(-yaw, 3, "Z")
    tip = R @ bt
    obs = []
    for sy in (-1.6, 1.6):
        obs.append(box(f"track{sy}", -3.0, 3.0, sy - 0.45, sy + 0.45, 0, 1.1, col, blk))
    obs.append(box("cab", -2.4, 1.6, -1.5, 1.5, 1.1, 3.6, col, yel))
    obs.append(box("cw", -3.6, -2.2, -1.4, 1.4, 1.3, 3.2, col, yel))
    gl = flat("cab_glass", (0.02, 0.025, 0.03), 0.1)
    obs.append(box("cabwin", 1.58, 1.62, -1.2, 0.2, 2.2, 3.3, col, gl))
    foot = Vector((1.3, 0, 2.4))
    obs.append(lattice("boom", foot, tip, 1.5, col, yel, taper=0.55))
    obs.append(lattice("mast", Vector((-1.8, 0, 3.6)), Vector((-0.6, 0, 9.0)), 0.9, col, yel, taper=0.8))
    # pendant ropes mast -> tip, hoist cable tip -> hook
    for a, b in ((Vector((-0.6, 0, 9.0)), tip),):
        me = bpy.data.meshes.new("rope"); me.from_pydata([tuple(a), tuple(b)], [(0, 1)], [])
        o = bpy.data.objects.new("rope", me); col.objects.link(o); o.data.materials.append(st)
        sk = o.modifiers.new("skin", "SKIN")
        for sv in o.data.skin_vertices[0].data: sv.radius = (0.035, 0.035)
        obs.append(o)
    for o in obs:
        o.parent = root
    hook = bpy.data.objects.new("hook", None); col.objects.link(hook)
    hook.location = Vector(boom_tip) - Vector((0, 0, cable_len))
    hb = box("hookblock", -0.35, 0.35, -0.25, 0.25, -0.9, 0.0, col, yel); hb.parent = hook; hb.location = (0, 0, 0)
    hb.matrix_parent_inverse = Matrix()
    return root, hook


# ---------------------------------------------------------------- info drawn in 3D
def strip(name, p0, p1, width, col, color=ORANGE, up=(0, -1, 0)):
    """flat painted band from p0 to p1 (a measuring line / level line), facing `up`."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized(); n = Vector(up).normalized()
    s = d.cross(n).normalized() * (width / 2)
    v = [tuple(p0 - s), tuple(p1 - s), tuple(p1 + s), tuple(p0 + s)]
    o = mesh_ob(name, v, [(0, 1, 2, 3)], col, flat("info_" + name, color, 0.7))
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = width * 0.3
    return o


def arrow(name, p0, p1, width, col, color=ORANGE, up=(1, 0, 0)):
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0); L = d.length; d.normalize()
    n = Vector(up).normalized(); s = d.cross(n).normalized()
    hl = width * 3.0
    a = p1 - d * hl
    v = [p0 - s * width / 2, a - s * width / 2, a - s * width * 1.6, p1, a + s * width * 1.6, a + s * width / 2, p0 + s * width / 2]
    o = mesh_ob(name, [tuple(x) for x in v], [(0, 1, 5, 6), (1, 2, 3, 4, 5)], col, flat("info_" + name, color, 0.7))
    so = o.modifiers.new("sol", "SOLIDIFY"); so.thickness = width * 0.25
    return o


# ---------------------------------------------------------------- new site: dome cutaway
DOME_C = Vector((0.0, 236.0 - 200.0, 0.0))     # temple-local (relative to NEW)
DOME_R = (28.0, 34.0, 28.0)


def _ellipsoid(name, c, r, col, mat, seg=48):
    bm = bmesh.new()
    g = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    for v in bm.verts:
        v.co = Vector((c.x + v.co.x * r[0], c.y + v.co.y * r[1], c.z + v.co.z * r[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    if mat: o.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


def dome_section(col):
    """at the new site (temple-local around NEW): artificial hill solid (x>=0) over a concrete dome shell, void
    inside, temple rooms rebuilt below it."""
    M = W.mats()
    xs = np.linspace(0, 95, 60); ys = np.concatenate([np.linspace(-40, 8, 41), np.linspace(9, 130, 80)])
    hill = _grid_solid("sec_mound", xs, ys, lambda X, Y: W.height(X, Y + NEW.y, True) - NEW.z, -70.0, col, W.terrain_mat())
    outer = _ellipsoid("dome_out", DOME_C, tuple(r + 1.6 for r in DOME_R), col, None)
    inner = _ellipsoid("dome_in", DOME_C, DOME_R, col, None)
    for o in (outer, inner):
        o.hide_render = True; o.hide_viewport = True
    _bool(hill, outer)
    _bool(hill, _cutter("sec_fac2", col, -FW, FW, -0.01, 8.0, -0.01, FH + 0.3))
    shell = _ellipsoid("dome", DOME_C, tuple(r + 1.6 for r in DOME_R), col, M["concrete"])
    _bool(shell, inner)
    _bool(shell, _cutter("dome_floor", col, -60, 60, -60, 120, -40, 0.0))
    # rooms rebuilt as a stone shell sitting under the dome
    core = box("core_new", -12.5, 12.5, 0.5, 52.0, POD - 2.0, POD + 10.0, col, M["stone"])
    for v in W.room_volumes(col):
        v.hide_render = True; v.hide_viewport = True
        _bool(core, v)
    _bool(core, _cutter("sec_fac3", col, -FW, FW, -0.5, 8.0, -0.01, FH + 0.3))
    return [hill, shell, core]
