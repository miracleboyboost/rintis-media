"""#17 James Webb: the observatory at real size, with a deployment rig (every moving part on an empty).

Fold states are keyed from tl17 (0 = deployed, 1 = stowed):
  wings (primary mirror side columns fold back), secondary-mirror tripod (swings up over the mirror face),
  tower (telescope lowered 1.2 m), sunshield (layers slack, mid-booms in, pallets up), solar array (folded).
Primary mirror: 18 hexagonal beryllium segments (1.32 m flat to flat), gold coated, 6.5 m across, concave."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
import jkt_lib as J
import tl17 as T
from util17 import NB, new_mat, lin, rgba, coll, to_col, key_series, vis_keys, socket_keys, fr

S_HEX = 1.32 / math.sqrt(3.0)       # hex side (flat-top hexes, columns vertical)
GAP = 0.008
RNG = np.random.default_rng(17)


# ------------------------------------------------------------------ helpers
def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.5
    bpy.context.scene.collection.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc; e.rotation_euler = rot
    return e


def parent_keep(o, p):
    o.parent = p
    o.matrix_parent_inverse = p.matrix_world.inverted()


def mesh(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def bev(o, w=0.01, seg=2):
    m = o.modifiers.new("bev", "BEVEL"); m.width = w; m.segments = seg; m.limit_method = "ANGLE"
    return m


def ease_keys(idb, path, idx, pts):
    """pts: [(t, v)] with smooth (bezier, auto-clamped) interpolation"""
    key_series(idb, path, pts, index=idx, interp="BEZIER")


def fold_keys(seq):
    """seq of (t0, t1, v0, v1) -> keys [(t, v)] starting deployed (v of the first segment)"""
    ks = [(0.0, seq[0][2])]
    for a, b, v0, v1 in seq:
        ks += [(a, v0), (b, v1)]
    return ks


# ------------------------------------------------------------------ materials
def gold_mat():
    m, nb = new_mat("gold")
    b = nb.bsdf()
    b.inputs["Base Color"].default_value = rgba((255, 196, 96))
    b.inputs["Metallic"].default_value = 1.0
    _, x, y, z = nb.pos()
    n = nb.noise(nb.scale(nb.pos()[0], 1.0), 3.0, 3.0, 0.6)
    nb.set(b.inputs["Roughness"], nb.mr(n, 0.3, 0.7, 0.07, 0.12))
    return m


def black_mat(name="black", rgb=(20, 20, 22), rough=0.55):
    m, nb = new_mat(name)
    b = nb.bsdf(); b.inputs["Base Color"].default_value = rgba(rgb); b.inputs["Roughness"].default_value = rough
    return m


def foil_mat(name, rgb, rough=0.32, metal=0.9, wr=40.0, wb=0.35):
    """thin metallised film with wrinkles"""
    m, nb = new_mat(name)
    b = nb.bsdf()
    b.inputs["Base Color"].default_value = rgba(rgb); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    p = nb.pos()[0]
    n1 = nb.noise(p, wr * 0.08, 4.0, 0.55)
    n2 = nb.noise(p, wr * 0.6, 3.0, 0.5)
    h = nb.math("ADD", n1, nb.math("MULTIPLY", n2, 0.4))
    bm = nb.N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = wb; bm.inputs["Distance"].default_value = 0.02
    nb.set(bm.inputs["Height"], h); nb.set(b.inputs["Normal"], bm.outputs["Normal"])
    return m


def kapton_mat(name, rgb, tint, rough=0.42):
    """sunshield layer: aluminised Kapton (silver-violet), the sun-facing side of the two hottest layers purple"""
    m, nb = new_mat(name)
    b = nb.bsdf()
    g = nb.N.new("ShaderNodeNewGeometry")
    col = nb.mix(g.outputs["Backfacing"], rgba(rgb), rgba(tint))
    nb.set(b.inputs["Base Color"], col)
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Roughness"].default_value = rough
    p = nb.pos()[0]
    n1 = nb.noise(p, 0.9, 3.0, 0.55)
    n2 = nb.noise(nb.scale(p, 1.0), 6.0, 2.0, 0.5)
    h = nb.math("ADD", n1, nb.math("MULTIPLY", n2, 0.25))
    bm = nb.N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.3; bm.inputs["Distance"].default_value = 0.05
    nb.set(bm.inputs["Height"], h); nb.set(b.inputs["Normal"], bm.outputs["Normal"])
    return m


def solar_mat():
    m, nb = new_mat("solar")
    b = nb.bsdf()
    p, x, y, z = nb.pos()
    br = nb.N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.004; br.offset = 0.0
    br.inputs["Brick Width"].default_value = 0.08; br.inputs["Row Height"].default_value = 0.12
    br.inputs["Color1"].default_value = rgba((22, 30, 62)); br.inputs["Color2"].default_value = rgba((26, 34, 70))
    br.inputs["Mortar"].default_value = rgba((120, 120, 126))
    nb.set(br.inputs["Vector"], p)
    nb.set(b.inputs["Base Color"], br.outputs["Color"])
    b.inputs["Roughness"].default_value = 0.2; b.inputs["Metallic"].default_value = 0.3
    return m


# ------------------------------------------------------------------ mirror geometry
FOCAL = 7.95                                             # sag of the 15.9 m radius-of-curvature primary


def sag(u, v):
    return (u * u + v * v) / (4 * FOCAL)


def _hex(cu, cv, s, depth, off=(0.0, 0.0)):
    """flat-top hex segment in mirror coords (x=u, y=w along the boresight, z=v); front face (material 0, gold) follows
    the concave sag; sides and back (material 1) are the black beryllium ribs. off = (du, dw) shift of the vertices."""
    du, dw = off
    ring = [(cu + s * math.cos(math.radians(60 * k)), cv + s * math.sin(math.radians(60 * k))) for k in range(6)]
    pts = [(cu, cv)] + [(cu + 0.5 * (a - cu), cv + 0.5 * (b - cv)) for a, b in ring] + ring
    vs = [(u + du, sag(u, v) + dw, v) for u, v in pts]
    vs += [(u + du, sag(u, v) - depth + dw, v) for u, v in ring]
    c, r1, r2, bk = 0, 1, 7, 13
    faces, mi = [], []
    for k in range(6):
        k2 = (k + 1) % 6
        faces += [(c, r1 + k2, r1 + k), (r1 + k, r1 + k2, r2 + k2, r2 + k)]; mi += [0, 0]
        faces.append((r2 + k, r2 + k2, bk + k2, bk + k)); mi.append(1)
    faces.append(tuple(bk + k for k in range(6))[::-1]); mi.append(1)
    return vs, faces, mi


def seg_centres():
    """18 segment centres (u, v, column); flat-top hexes in 5 columns at u = 0, +-1.5s, +-3s (centre hole skipped)"""
    s = S_HEX + GAP / math.sqrt(3)
    h = math.sqrt(3) * s
    out = []
    for c in range(-2, 3):
        n = 5 - abs(c)
        for j in range(n):
            v = (j - (n - 1) / 2.0) * h
            if c == 0 and abs(v) < 1e-6:
                continue
            out.append((c * 1.5 * s, v, c))
    return out


def primary(mats, ote):
    """mirror frame 'pm' (child of ote): local x = u (lateral), y = w (boresight), z = v (up)"""
    pm = empty("pm", T.PM_C, ote, (math.radians(T.PM_TILT), 0, 0))
    s = S_HEX
    hinge_u = 2.25 * s
    HW = -0.42
    wings = {side: empty(f"wing{'L' if side < 0 else 'R'}", (side * hinge_u, HW, 0), pm) for side in (-1, 1)}
    segs = []
    for i, (u, v, c) in enumerate(seg_centres()):
        side = (1 if c > 0 else -1) if abs(c) == 2 else 0
        off = (-side * hinge_u, -HW) if side else (0.0, 0.0)
        vs, fs, mi = _hex(u, v, s - 0.004, 0.32, off)
        o = mesh(f"seg{i:02d}", vs, fs)
        # each segment a hair off-axis (as rendered by the real telescope's reflections): shades vary segment to segment
        cen = Vector((u + off[0], sag(u, v) + off[1], v))
        rq = Euler((RNG.uniform(-1, 1) * 0.035, 0.0, RNG.uniform(-1, 1) * 0.035)).to_matrix().to_4x4()
        o.data.transform(Matrix.Translation(cen) @ rq @ Matrix.Translation(-cen))
        o.data.materials.append(mats["gold"]); o.data.materials.append(mats["black"])
        for p, k in zip(o.data.polygons, mi):
            p.material_index = k
        o.parent = wings[side] if side else pm
        segs.append(o)
    # backplane, wing backplanes, ISIM box, aft optics (centre), fine steering mirror
    J.box("backplane", (0, -0.62, 0), (3.5, 0.5, 6.0), mats["black"]).parent = pm
    for side in (-1, 1):
        J.box(f"wingback{side}", (side * (3 * s - hinge_u), -0.15, 0), (1.2, 0.3, 3.6), mats["black"]).parent = wings[side]
    J.box("isim", (0, -1.4, -0.6), (2.2, 1.0, 2.6), mats["blackfoil"]).parent = pm
    J.cyl("aftoptics", (0, 0.25, 0), 0.34, 0.6, mats["black"], 16, (math.radians(90), 0, 0)).parent = pm
    J.cyl("aftcap", (0, 0.56, 0), 0.2, 0.03, mats["gold"], 16, (math.radians(90), 0, 0)).parent = pm
    ang = math.radians(96)
    seq = fold_keys([(T.T_FOLD[0], T.T_FOLD[1], 0.0, 1.0), (T.T_WINGS[0], T.T_WINGS[1], 1.0, 0.0)])
    for side, e in wings.items():
        ease_keys(e, "rotation_euler", 2, [(t, -side * ang * v) for t, v in seq])
    return pm, wings, segs


def stretch_strut(name, a, b, r, mat):
    """cylinder from empty a to empty b (Stretch To keeps it attached while the tripod swings)"""
    o = J.cyl(name, (0, 0, 0), r, 1.0, mat, 10)
    o.data.transform(Matrix.Translation((0, 0, 0.5)))
    o.data.transform(Matrix.Rotation(math.radians(-90), 4, "X"))     # 0..1 along +Y
    c = o.constraints.new("COPY_LOCATION"); c.target = a
    st = o.constraints.new("STRETCH_TO"); st.target = b; st.volume = "NO_VOLUME"; st.keep_axis = "PLANE_X"
    st.rest_length = 1.0
    return o


def secondary(mats, pm):
    """tripod hinged at the bottom of the primary; deployed the SM is 7.16 m out on the boresight; stowed the tripod
    swings up 60 deg so the SM sits above the folded primary (as in the launch configuration)"""
    hv = -3.35
    piv = empty("sm_pivot", (0, 0.15, hv), pm)
    sm = empty("sm", (0, 7.16, -hv), piv)
    m = J.cyl("sm_mirror", (0, -0.07, 0), 0.37, 0.05, mats["gold"], 6, (math.radians(90), 0, 0)); m.parent = sm
    J.cyl("sm_body", (0, 0.22, 0), 0.42, 0.5, mats["black"], 12, (math.radians(90), 0, 0)).parent = sm
    seq = fold_keys([(T.T_SMFOLD[0], T.T_SMFOLD[1], 0.0, 1.0), (T.T_SMDEP[0], T.T_SMDEP[1], 1.0, 0.0)])
    ease_keys(piv, "rotation_euler", 0, [(t, math.radians(60) * v) for t, v in seq])
    ends = [empty("st_bl", (-1.7, 0.1, hv + 0.3), pm), empty("st_br", (1.7, 0.1, hv + 0.3), pm),
            empty("st_t", (0, 0.1, 3.2), pm)]
    tips = [empty("tip_l", (-0.3, 0.1, -0.25), sm), empty("tip_r", (0.3, 0.1, -0.25), sm), empty("tip_t", (0, 0.1, 0.3), sm)]
    struts = [stretch_strut(f"strut{i}", e, t, 0.05, mats["black"]) for i, (e, t) in enumerate(zip(ends, tips))]
    return sm, struts


# ------------------------------------------------------------------ sunshield
SS_PTS = [(10.6, 0.0), (4.6, 7.1), (-4.6, 7.1), (-10.6, 0.0), (-4.6, -7.1), (4.6, -7.1)]
PAL_Y = {1: 0.6, -1: -3.8}            # pallet hinge y (fore, aft); pallets reach the shield tips at +-7.1


def layer_z(k, x, y):
    r = math.hypot(x / 10.6, y / 7.1)
    return 0.05 * k + (0.10 + 0.13 * k) * r ** 1.5


def _membrane(k, n_r=26, n_e=18, seed=0):
    """hexagonal membrane: centre fan + rings following the outline (clean edge), slight wrinkle waves"""
    sc = 1.0 - 0.035 * k
    P = [Vector((x * sc, y * sc, 0)) for x, y in SS_PTS]
    rim = []
    for i in range(6):
        a, b = P[i], P[(i + 1) % 6]
        for j in range(n_e):
            rim.append(a.lerp(b, j / n_e))
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 4)
    vs = [(0.0, 0.0, 0.05 * k)]
    for i in range(1, n_r + 1):
        f = i / n_r
        for q in rim:
            x, y = q.x * f, q.y * f
            w = (0.025 * math.sin(x * 1.7 + ph[0]) * math.sin(y * 2.3 + ph[1]) + 0.015 * math.sin(x * 4.1 + y * 3.3 + ph[2])) * f
            vs.append((x, y, layer_z(k, x, y) + w))
    M = len(rim)
    fs = [(0, 1 + (j + 1) % M, 1 + j) for j in range(M)]
    for i in range(n_r - 1):
        b0, b1 = 1 + i * M, 1 + (i + 1) * M
        for j in range(M):
            j2 = (j + 1) % M
            fs.append((b0 + j, b0 + j2, b1 + j2, b1 + j))
    return vs, fs, [(q.x, q.y, layer_z(k, q.x, q.y)) for q in rim]


def sunshield(mats, root):
    ss = empty("ss", (0, 0, 0), root)
    layers, hems = [], []
    rgb = [(140, 124, 156), (146, 132, 160), (150, 144, 162), (154, 148, 166), (158, 152, 170)]
    tints = [(122, 72, 140), (130, 86, 150), (150, 146, 162), (156, 152, 168), (162, 158, 172)]
    for k in range(5):
        m = kapton_mat(f"kapton{k}", rgb[k], tints[k])
        vs, fs, rim = _membrane(k, seed=k)
        o = mesh(f"layer{k}", vs, fs, m, smooth=True)
        o.parent = ss
        layers.append(o)
        cu = bpy.data.curves.new(f"hem{k}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.03
        sp = cu.splines.new("POLY"); sp.points.add(len(rim) - 1); sp.use_cyclic_u = True
        for p, q in zip(sp.points, rim):
            p.co = (*q, 1)
        h = bpy.data.objects.new(f"hem{k}", cu); bpy.context.scene.collection.objects.link(h)
        h.data.materials.append(mats["black"]); h.parent = o
        hems.append(h)
    pal = {}
    for side in (-1, 1):
        L = 7.1 - abs(PAL_Y[side])
        hinge = empty(f"pallet_h{side}", (0, PAL_Y[side], -0.25), ss)
        p = J.box(f"pallet{side}", (0, side * L / 2, 0), (1.3, L, 0.22), mats["blackfoil"]); p.parent = hinge
        bev(p, 0.03)
        pal[side] = hinge
    fl = J.box("flap", (0, -(7.1 - 3.8) - 0.45, 0.12), (1.5, 0.9, 0.03), mats["foil"]); fl.parent = pal[-1]
    booms = []
    for side in (-1, 1):
        bm = J.cyl(f"boom{side}", (0, 0, 0), 0.06, 1.0, mats["black"], 10)
        bm.data.transform(Matrix.Translation((0, 0, 0.5)))
        bm.rotation_euler = (0, side * math.radians(90), 0)
        bm.location = (side * 1.0, -1.6, 0.25); bm.parent = ss
        booms.append(bm)
    # ---------------- states: tension (layers apart), booms (width), pallets (0 down .. 1 up)
    R0, R1 = T.T_REWIND
    ten = fold_keys([(R0, R0 + 0.8, 1.0, 0.0), (T.T_TENSION[0], T.T_TENSION[1], 0.0, 1.0)])
    bmk = fold_keys([(R0 + 0.6, R0 + 1.6, 1.0, 0.0), (T.T_BOOM[0], T.T_BOOM[1], 0.0, 1.0)])
    pak = fold_keys([(R0 + 1.4, R1 - 0.2, 0.0, 1.0), (T.T_PALLET[0], T.T_PALLET[1], 1.0, 0.0)])
    for k, o in enumerate(layers):
        ease_keys(o, "scale", 2, [(t, 0.06 + 0.94 * v) for t, v in ten])
        ease_keys(o, "scale", 0, [(t, 0.13 + 0.87 * v) for t, v in bmk])
        ease_keys(o, "scale", 1, [(t, 1.0 - 0.86 * v) for t, v in pak])
        rng = [(0.0, R1 - 0.25), (T.T_PALLET[0] + 0.3, T.END + 1)]
        vis_keys(o, rng); vis_keys(hems[k], rng)
    for bm in booms:
        ease_keys(bm, "scale", 2, [(t, 0.4 + 9.2 * v) for t, v in bmk])
    for side, h in pal.items():
        ease_keys(h, "rotation_euler", 0, [(t, side * math.radians(90) * v) for t, v in pak])
    return ss, layers


# ------------------------------------------------------------------ spacecraft bus, solar array, antenna, tower
BUS_Y = -1.6                          # the stack axis (fairing centre) runs through x=0, y=BUS_Y


def bus(mats, root):
    b = J.box("bus", (0, BUS_Y, -1.35), (3.3, 3.3, 1.8), mats["bus"]); b.parent = root; bev(b, 0.03)
    J.box("bus_panel", (0, BUS_Y + 1.66, -1.35), (2.6, 0.04, 1.3), mats["foil"]).parent = root
    J.box("bus_panel2", (1.66, BUS_Y, -1.35), (0.04, 2.6, 1.3), mats["foil"]).parent = root
    J.cyl("antenna", (0.9, BUS_Y + 0.9, -2.55), 0.32, 0.06, mats["white"], 24).parent = root
    J.cyl("ant_post", (0.9, BUS_Y + 0.9, -2.35), 0.04, 0.4, mats["black"], 8).parent = root
    J.cyl("adapter", (0, BUS_Y, -2.75), 1.2, 1.0, mats["black"], 32).parent = root
    # solar array on the aft face: deployed sticks out aft, tilted 12 deg down; stowed hangs folded against the bus
    h = empty("solar_h", (0, BUS_Y - 1.68, -0.9), root)
    sa = J.box("solar", (0, -2.0, 0), (2.4, 4.0, 0.05), mats["solar"]); sa.parent = h
    J.box("solar_frame", (0, -2.0, -0.035), (2.46, 4.06, 0.025), mats["black"]).parent = h
    R0 = T.T_REWIND[0]
    seq = fold_keys([(R0 + 0.2, R0 + 1.2, 0.0, 1.0), (T.T_SOLAR[0], T.T_SOLAR[1], 1.0, 0.0)])
    ease_keys(h, "rotation_euler", 0, [(t, math.radians(12) + math.radians(78) * v) for t, v in seq])
    ease_keys(h, "scale", 1, [(t, 1.0 - 0.72 * v) for t, v in seq])
    return b


def build(col):
    mats = {
        "gold": gold_mat(),
        "black": black_mat(),
        "blackfoil": foil_mat("blackfoil", (34, 34, 38), rough=0.45, metal=0.4, wr=20.0, wb=0.25),
        "foil": foil_mat("foil", (168, 150, 110), rough=0.3, metal=0.9),
        "bus": black_mat("bus", (48, 48, 52), 0.5),
        "solar": solar_mat(),
        "white": black_mat("dishwhite", (168, 168, 164), 0.5),
    }
    root = empty("webb", (0, 0, 0))
    ote = empty("ote", (0, 0, 0), root)
    R0 = T.T_REWIND[0]
    seq = fold_keys([(R0 + 0.4, R0 + 1.6, 0.0, 1.0), (T.T_TOWER[0], T.T_TOWER[1], 1.0, 0.0)])
    ease_keys(ote, "location", 2, [(t, -T.TOWER * v) for t, v in seq])
    J.cyl("tower", (0, -2.6, 1.0), 0.3, 2.4, mats["black"], 16).parent = ote
    pm, wings, segs = primary(mats, ote)
    sm, struts = secondary(mats, pm)
    ss, layers = sunshield(mats, root)
    bus(mats, root)
    objs = [o for o in bpy.context.scene.collection.objects]
    to_col(objs, col)
    return {"root": root, "pm": pm, "sm": sm, "segs": segs, "layers": layers, "mats": mats}
