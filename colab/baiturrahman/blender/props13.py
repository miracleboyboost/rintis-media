"""#13 Baiturrahman props: tsunami water (rising, flowing, receding), floating debris, drifting houses, aftermath ruins and
mud, refugee tents, tsunami siren, evacuation building (open ground floor), courtyard umbrellas (today), people.
Coordinates as world13 (mosque front faces -Y, sea far at +X: the water flows toward -X)."""
import math, random
import bpy, bmesh
from mathutils import Vector, Euler
import jkt_lib as J
import kampung2 as K
import env_ph as E
from env_ph import pbr
import world13 as W

_M = {}


def flat(name, rgb, rough=0.7, metal=0.0):
    if name not in _M:
        _M[name] = J.flat(name, rgb, rough, metal)
    return _M[name]


def to_col(objs, col):
    return W.to_col(objs, col)


# ------------------------------------------------------------------ tsunami water
def flood_mat(name="flood", flow_ob=None, rgb=(40, 34, 24)):
    """black-brown debris-laden tsunami water: opaque, darker than mud, brown froth streaks (never white)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    if flow_ob:
        tc.object = flow_ob
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.35, 1.0, 1.0)   # streaks stretched along the flow (X)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.25; n1.inputs["Detail"].default_value = 8; n1.inputs["Roughness"].default_value = 0.6
    L.new(mp.outputs["Vector"], n1.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position = 0.45; e[0].color = (*J.lin(rgb), 1)
    e[1].position = 0.80; e[1].color = (*J.lin((74, 62, 46)), 1)
    L.new(n1.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.05; rr.inputs["To Max"].default_value = 0.30
    L.new(n1.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.35
    except Exception:
        pass
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.4; n2.inputs["Detail"].default_value = 6
    L.new(mp.outputs["Vector"], n2.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.2
    L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def flood(col, area=(-600, 600, -600, 600), level=1.4, res=1.5, f0=None, f1=None, z0=None, flow=(-3.0, 0.0), waves=0.35,
          name="flood", rgb=(40, 34, 24)):
    """water body (grid + displacement). If f0/f1 and z0 are given, the level animates z0 -> level.
    flow: m/s of the surface pattern (moving texture space)."""
    fe = bpy.data.objects.new(name + "_flow", None); J.link(fe); to_col([fe], col)
    sc = bpy.context.scene
    fs, fe_ = (f0, f1) if f0 is not None else (sc.frame_start, sc.frame_end)
    fe.location = (0, 0, 0); fe.keyframe_insert("location", frame=fs)
    dt = (fe_ - fs) / 24.0
    fe.location = (flow[0] * dt, flow[1] * dt, 0); fe.keyframe_insert("location", frame=fe_)
    J.interp(fe, "LINEAR")
    x0, x1, y0, y1 = area
    nx = max(2, int((x1 - x0) / res)); ny = max(2, int((y1 - y0) / res))
    nx = min(nx, 900); ny = min(ny, 900)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=nx, y_segments=ny, size=0.5)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, 1), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new(name, me)); ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, level)
    tx = bpy.data.textures.new(name + "_tx", "CLOUDS"); tx.noise_scale = 2.2; tx.noise_depth = 2
    d = ob.modifiers.new("waves", "DISPLACE"); d.texture = tx; d.texture_coords = "OBJECT"; d.texture_coords_object = fe
    d.strength = waves; d.mid_level = 0.5
    ob.data.materials.append(flood_mat(name + "_m", fe, rgb))
    for p in ob.data.polygons:
        p.use_smooth = True
    if f0 is not None and z0 is not None:
        ob.location.z = z0; ob.keyframe_insert("location", index=2, frame=f0)
        ob.location.z = level; ob.keyframe_insert("location", index=2, frame=f1)
    to_col([ob], col)
    return ob


def front_wave(col, y_range, x_start, x_end, f0, f1, h=2.4, name="front"):
    """leading edge of the tsunami running down a street toward -X: a rounded tongue of water, 600 m long behind it."""
    L = 600.0
    bm = bmesh.new()
    prof = [(-14.0, 0.03), (-6.0, 0.10), (0.0, 0.35), (1.2, h * 0.55), (3.0, h * 0.85), (6.0, h), (L, h)]   # thin sheet runs ahead
    ny = 40
    ya, yb = y_range
    rows = []
    rnd = random.Random(5)
    for j in range(ny + 1):
        y = ya + (yb - ya) * j / ny
        wob = 0.8 * math.sin(j * 0.9) + rnd.uniform(-0.4, 0.4)
        rows.append([bm.verts.new((x + wob * (1 if x >= 0 else 0.3), y, z * (1 + 0.06 * math.sin(j * 1.7)))) for x, z in prof])
    for a, b in zip(rows, rows[1:]):
        for i in range(len(prof) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = J.link(bpy.data.objects.new(name, me))
    fe = bpy.data.objects.new(name + "_flow", None); J.link(fe)
    fe.location = (0, 0, 0); fe.keyframe_insert("location", frame=f0)
    fe.location = (-(x_start - x_end) * 1.3, 0, 0); fe.keyframe_insert("location", frame=f1)
    J.interp(fe, "LINEAR")
    sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    tx = bpy.data.textures.new(name + "_tx", "CLOUDS"); tx.noise_scale = 3.0
    d = ob.modifiers.new("waves", "DISPLACE"); d.texture = tx; d.texture_coords = "OBJECT"; d.texture_coords_object = fe; d.strength = 0.18
    ob.data.materials.append(flood_mat(name + "_m", fe))
    ob.location = (x_start, 0, 0); ob.keyframe_insert("location", index=0, frame=f0)
    ob.location = (x_end, 0, 0); ob.keyframe_insert("location", index=0, frame=f1)
    J.interp(ob, "LINEAR")
    to_col([ob, fe], col)
    return ob


# ------------------------------------------------------------------ debris
def _plank(rnd):
    m = _M.get("plank") or _M.setdefault("plank", pbr("d_plank", "weathered_planks", scale=1.0, macro=0.3, box=True))
    return J.box("deb_plank", (0, 0, 0), (rnd.uniform(1.5, 4.0), rnd.uniform(0.15, 0.3), rnd.uniform(0.03, 0.06)), m)


def _sheet(rnd):
    m = _M.get("sheet") or _M.setdefault("sheet", pbr("d_sheet", "rusty_corrugated_iron", scale=1.2, tint=(0.95, 1.25, 1.55), macro=0.3, box=True))
    o = J.box("deb_sheet", (0, 0, 0), (rnd.uniform(1.8, 3.0), rnd.uniform(0.8, 1.0), 0.02), m)
    return o


def _beam(rnd):
    return J.box("deb_beam", (0, 0, 0), (rnd.uniform(3, 6), 0.14, 0.14), flat("d_beam", (78, 60, 42), 0.85))


def _trunk(rnd):
    m = _M.get("bark") or _M.setdefault("bark", pbr("d_bark", "dark_wood", scale=0.8, macro=0.3, box=True))
    o = J.cyl("deb_trunk", (0, 0, 0), rnd.uniform(0.15, 0.3), rnd.uniform(4, 8), m, 10)
    o.data.transform(__import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "Y"))     # lying along X
    return o


def car(rnd, name="deb_car"):
    col = rnd.choice([(120, 22, 20), (30, 40, 70), (150, 150, 146), (24, 24, 26), (176, 150, 60), (60, 80, 60)])
    body_m = flat("car_%d_%d_%d" % col, col, 0.35, 0.3)
    blk = flat("car_black", (16, 16, 17), 0.5)
    gl = flat("car_glass", (22, 26, 28), 0.12)
    root = bpy.data.objects.new(name, None); J.link(root)
    parts = [J.box("c_body", (0, 0, 0.62), (4.2, 1.7, 0.7), body_m), J.box("c_cab", (-0.2, 0, 1.22), (2.2, 1.52, 0.62), gl),
             J.box("c_roof", (-0.2, 0, 1.55), (2.0, 1.5, 0.06), body_m)]
    for sx in (-1.35, 1.35):
        for sy in (-0.82, 0.82):
            parts.append(J.cyl("c_wheel", (sx, sy, 0.33), 0.33, 0.22, blk, 16, rot=(math.pi / 2, 0, 0)))
    for p in parts:
        p.parent = root
    return root


def debris(col, n, area, seed=1, kinds=("plank", "plank", "sheet", "sheet", "beam", "trunk", "car"), level=None, f0=None, f1=None,
           drift=(-2.5, 0.0), z=None):
    """floating debris. level: callable(frame)->water z (if animated) or a float; drift in m/s along the flow."""
    rnd = random.Random(seed)
    sc = bpy.context.scene
    out = []
    mk = {"plank": _plank, "sheet": _sheet, "beam": _beam, "trunk": _trunk, "car": car}
    for i in range(n):
        k = rnd.choice(kinds)
        o = mk[k](rnd)
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        rz = rnd.uniform(0, 6.283)
        tilt = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25))
        sink = {"car": -0.75, "trunk": 0.0, "sheet": 0.02, "plank": 0.02, "beam": 0.02}[k]
        if f0 is None:
            zz = (level if level is not None else 0.0) if z is None else z
            o.location = (x, y, zz + sink); o.rotation_euler = (tilt[0], tilt[1], rz)
        else:
            sp = rnd.uniform(0.7, 1.3)
            ph = rnd.uniform(0, 6.28)
            for f in range(f0, f1 + 1, 4):
                t = (f - f0) / 24.0
                lv = level(f) if callable(level) else level
                o.location = (x + drift[0] * sp * t, y + drift[1] * sp * t + 0.3 * math.sin(t * 0.7 + ph), lv + sink + 0.08 * math.sin(t * 2.6 + ph))
                o.rotation_euler = (tilt[0] + 0.06 * math.sin(t * 1.9 + ph), tilt[1] + 0.05 * math.cos(t * 2.1 + ph), rz + 0.12 * t * (1 if ph > 3 else -1))
                o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        out.append(o)
        for c in o.children:
            out.append(c)
    to_col(out, col)
    return out


def drifting_house(col, x, y, rnd, f0, f1, level, drift=(-2.0, 0.4), tilt=0.25, sink=0.9, collapse=False):
    """a wooden/plaster house lifted off its base: parts parented to an empty that drifts, tilts and settles lower."""
    parts = K.house(0, 0, rnd.uniform(5.5, 7.0), rnd.uniform(4.5, 6.0), rnd.choice((1, 1, 2)), rnd, face=rnd.choice((-1, 1)))
    root = bpy.data.objects.new("drift_house", None); J.link(root)
    for p in parts:
        p.parent = root
    root.location = (x, y, 0.0); root.rotation_euler = (0, 0, rnd.uniform(-0.3, 0.3))
    dt = (f1 - f0) / 24.0
    for f in range(f0, f1 + 1, 4):
        t = (f - f0) / (f1 - f0)
        lv = level(f) if callable(level) else level
        root.location = (x + drift[0] * dt * t, y + drift[1] * dt * t, max(0.0, lv - sink) * min(1, t * 3))
        root.rotation_euler = (tilt * t * (0.6 + 0.4 * math.sin(t * 5)), tilt * 0.6 * t, root.rotation_euler.z + 0.002 * (f - f0))
        if collapse and t > 0.55:
            root.scale = (1.0, 1.0, max(0.25, 1 - (t - 0.55) * 1.6))
            root.keyframe_insert("scale", frame=f)
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
    to_col(parts + [root], col)
    return root


# ------------------------------------------------------------------ aftermath
def mud_mat(name="mud", wet=0.5):
    if wet > 0.6:
        m = pbr(name, "brown_mud_02", scale=3.0, tint=(1.0, 0.88, 0.70), macro=0.45)
    else:
        m = pbr(name, "brown_mud_dry", scale=3.0, tint=(0.80, 0.76, 0.70), macro=0.45)
    b = m.node_tree.nodes["Principled BSDF"]
    try:
        b.inputs["Roughness"].default_value = 0.6 - 0.3 * wet
    except Exception:
        pass
    return m


def _debris_cluster(name, seed, size=10.0, n=40):
    """one excluded collection of wreckage lying on the ground (planks, sheets, beams, a wall stub, a heap) for instancing."""
    rnd = random.Random(seed)
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    rub = _M.get("rub") or _M.setdefault("rub", pbr("rubble_m", "rubble", scale=2.0, tint=(0.58, 0.52, 0.44), macro=0.4))
    o = []
    for k in range(n):
        dob = rnd.choice((_plank, _plank, _sheet, _sheet, _beam, _plank))(rnd)
        r = rnd.uniform(0, size / 2) ** 0.8 * (size / 2) ** 0.2
        a = rnd.uniform(0, 6.283)
        dob.location = (r * math.cos(a), r * math.sin(a), 0.08 + rnd.uniform(0, 0.5) * (1 - r / size))
        dob.rotation_euler = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(0, 6.28))
        o.append(dob)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
    for v in bm.verts:
        v.co.z = max(0, v.co.z) * rnd.uniform(0.4, 0.8); v.co.x *= rnd.uniform(0.8, 1.2); v.co.y *= rnd.uniform(0.8, 1.2)
    me = bpy.data.meshes.new("heap"); bm.to_mesh(me); bm.free()
    h = J.link(bpy.data.objects.new("heap", me)); h.data.materials.append(rub)
    sz = rnd.uniform(2.0, 3.5); h.scale = (sz, sz * 0.8, rnd.uniform(0.5, 0.9)); o.append(h)
    if rnd.random() < 0.6:
        hh = rnd.uniform(0.4, 1.6)
        o.append(J.box("stub", (rnd.uniform(-3, 3), rnd.uniform(-3, 3), hh / 2), (rnd.uniform(2, 5), 0.15, hh), K.plaster(), rot_z=rnd.uniform(0, 3)))
    W.to_col(o, c)
    bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    return c


def aftermath(col, seed=2, radius=420.0, keep=(), far=1400.0):
    """flattened city: brown mud over everything, a carpet of wreckage (instanced clusters), wall stubs, a few concrete
    shells, tossed cars, a fishing boat far inland. keep: list of (x0,x1,y0,y1) left clear (mosque grounds)."""
    rnd = random.Random(seed)
    o = []
    mud = mud_mat()
    o.append(J.box("mud_ground", (0, 0, 0.0), (6000, 6000, 0.06), mud))
    libs = [_debris_cluster(f"wreck{k}", 40 + k) for k in range(8)]
    _M["wreck_libs"] = libs
    pl = K.plaster()
    conc = _M.get("conc") or _M.setdefault("conc", pbr("conc_m", "dirty_concrete", scale=2.0, tint=(0.62, 0.58, 0.52), macro=0.3))
    def kept(x, y, pad=0):
        return any(a - pad < x < b + pad and c - pad < y < d + pad for a, b, c, d in keep)
    step = 9.0
    n = int(far / step)
    for gx in range(-n, n + 1):
        for gy in range(-n, n + 1):
            cx, cy = gx * step + rnd.uniform(-3, 3), gy * step + rnd.uniform(-3, 3)
            d = math.hypot(cx, cy)
            if kept(cx, cy, 3) or d > far:
                continue
            if d > radius and rnd.random() < min(0.85, (d - radius) / 600):
                continue
            o.append(E.instance(rnd.choice(libs), (cx, cy, 0.0), rnd.uniform(0, 6.28), rnd.uniform(0.9, 1.8)))
            if d < radius and rnd.random() < 0.18:
                w, dd = rnd.uniform(5, 9), rnd.uniform(5, 8)
                rz = rnd.uniform(0, 3.14)
                o.append(J.box("slab", (cx, cy, 0.1), (w, dd, 0.16), conc, rot_z=rz))
                for k in range(rnd.randint(1, 3)):
                    hh = rnd.uniform(0.4, 2.2)
                    o.append(J.box("stub", (cx + rnd.uniform(-3, 3), cy + rnd.uniform(-3, 3), hh / 2), (rnd.uniform(1, 4), 0.15, hh), pl, rot_z=rz + rnd.choice((0, 1.5708))))
            elif 120 < d < far and rnd.random() < 0.012:
                # concrete frame that survived (ruko / office): columns, one or two slabs, broken infill
                w, dd = 9.0, 12.0
                fl = rnd.choice((1, 2, 2))
                for sx in (-1, 1):
                    for sy in (-1, 0, 1):
                        o.append(J.box("col", (cx + sx * w / 2, cy + sy * dd / 2, fl * 1.8), (0.35, 0.35, fl * 3.6), conc))
                for f in range(1, fl + 1):
                    o.append(J.box("slab2", (cx, cy, f * 3.6), (w + 0.6, dd + 0.6, 0.25), conc))
                o.append(J.box("infill", (cx - w / 2, cy, 1.0), (0.2, dd * 0.6, 2.0), pl))
    for k in range(24):
        c = car(rnd, "wreck")
        x, y = rnd.uniform(-radius * 0.8, radius * 0.8), rnd.uniform(-radius * 0.8, radius * 0.8)
        if kept(x, y, 8):
            continue
        c.location = (x, y, 0.05); c.rotation_euler = (rnd.uniform(-0.4, 0.4), rnd.choice((0, 0, math.pi)) + rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6.28))
        o += [c] + list(c.children)
    b = J.boat((150, -120, 0.4), rot=0.6, L=14.0, seed=3)
    b.rotation_euler = (0.18, -0.12, 0.6)
    o += [b] + list(b.children)
    to_col(o, col)
    return o


def fallen_trees(col, spots, seed=3):
    rnd = random.Random(seed)
    libs = [E.gltf_collection(a) for a in ("island_tree_01", "island_tree_02", "island_tree_03")]
    out = []
    for x, y in spots:
        e = E.instance(rnd.choice(libs), (x, y, 0.0), 0.0, rnd.uniform(1.2, 1.5))
        e.rotation_euler = (rnd.uniform(1.2, 1.5), 0, rnd.uniform(0, 6.28))
        out.append(e)
    to_col(out, col)
    return out


# ------------------------------------------------------------------ refugees, siren, evacuation building, umbrellas
def tents(col, area, n, seed=4):
    """emergency tents: ridge tents in blue/orange tarp and olive canvas (no bright white)."""
    rnd = random.Random(seed)
    out = []
    cols = [(40, 80, 150), (40, 80, 150), (190, 100, 40), (96, 100, 70), (120, 118, 104), (50, 110, 140)]
    k = 0
    tries = 0
    pts = []
    while k < n and tries < n * 30:
        tries += 1
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        if any(math.hypot(x - a, y - b) < 6.5 for a, b in pts):
            continue
        pts.append((x, y)); k += 1
        w, d, h = rnd.uniform(3.0, 4.0), rnd.uniform(4.0, 6.0), rnd.uniform(2.0, 2.6)
        c = rnd.choice(cols)
        m = flat("tent_%d_%d_%d" % c, c, 0.75)
        bm = bmesh.new()
        v = [bm.verts.new(p) for p in ((-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (0, -d / 2, h), (-w / 2, d / 2, 0), (w / 2, d / 2, 0), (0, d / 2, h))]
        for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)):
            bm.faces.new([v[i] for i in f])
        me = bpy.data.meshes.new("tent"); bm.to_mesh(me); bm.free()
        t = J.link(bpy.data.objects.new("tent", me)); t.data.materials.append(m)
        t.location = (x, y, 0.02); t.rotation_euler = (0, 0, rnd.choice((0, math.pi / 2)) + rnd.uniform(-0.1, 0.1))
        t.modifiers.new("sol", "SOLIDIFY").thickness = 0.03
        out.append(t)
    to_col(out, col)
    return out


def siren(col, loc, h=14.0):
    """tsunami early-warning siren: steel pole, cluster of horn speakers at the top, solar panel, control cabinet."""
    st = flat("siren_steel", (120, 122, 120), 0.45, 0.7)
    gr = flat("siren_grey", (150, 150, 144), 0.5, 0.3)
    loc = Vector(loc)
    o = [J.cyl("s_pole", loc + Vector((0, 0, h / 2)), 0.22, h, st, 16), J.box("s_cab", loc + Vector((0.5, 0, 1.2)), (0.6, 0.5, 1.4), gr),
         J.box("s_base", loc + Vector((0, 0, 0.2)), (1.4, 1.4, 0.4), flat("s_conc", (140, 138, 132), 0.8))]
    for k in range(4):
        a = k * math.pi / 2
        for z in (h - 1.4, h - 0.6):
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.12, radius2=0.55, depth=1.2)
            me = bpy.data.meshes.new("horn"); bm.to_mesh(me); bm.free()
            hn = J.link(bpy.data.objects.new("s_horn", me)); hn.data.materials.append(gr)
            hn.location = loc + Vector((math.cos(a) * 0.8, math.sin(a) * 0.8, z))
            hn.rotation_euler = (0, math.pi / 2, a)
            o.append(hn)
    sp = J.box("s_solar", loc + Vector((0, -0.6, h - 3.0)), (1.4, 1.0, 0.05), flat("solar", (20, 26, 44), 0.2, 0.2))
    sp.rotation_euler = (0.6, 0, 0); o.append(sp)
    o.append(J.cyl("s_cap", loc + Vector((0, 0, h + 0.15)), 0.35, 0.3, st, 16))
    to_col(o, col)
    return o


def evac_building(col, loc, rot=0.0, w=36.0, d=24.0, floors=4, fh=4.2):
    """tsunami evacuation building (Banda Aceh 2009 type): open ground floor on columns so water passes under,
    upper floors with balconies, ramp, flat roof refuge with parapet and helipad mark."""
    conc = pbr("evac_conc", "concrete_wall_008", scale=3.0, tint=(0.80, 0.78, 0.73), macro=0.3)
    paint = J.stained_plaster("evac_paint", base=(196, 190, 176), waterline=-50, tid="damaged_plaster", clean=0.7)
    accent = flat("evac_accent", (170, 120, 50), 0.6)
    glass = flat("k_glass", (26, 30, 32), 0.15)
    root = bpy.data.objects.new("evac", None); J.link(root)
    o = []
    for i in range(6):
        for j in range(4):
            x = -w / 2 + 1 + i * (w - 2) / 5; y = -d / 2 + 1 + j * (d - 2) / 3
            o.append(J.box("ev_col", (x, y, floors * fh / 2), (0.8, 0.8, floors * fh), conc))
    for f in range(1, floors + 1):
        z = f * fh
        o.append(J.box("ev_slab", (0, 0, z), (w + 1.2, d + 1.2, 0.4), conc))
        if f < floors:
            # walls of floors 1..3 set back, band windows
            o.append(J.box("ev_wall", (0, 0, z + fh / 2), (w - 3.0, d - 3.0, fh - 0.4), paint))
            for s in (-1, 1):
                o.append(J.box("ev_win", (0, s * (d - 3.0) / 2 + s * 0.02, z + fh * 0.55), (w - 6.0, 0.05, 1.5), glass))
                o.append(J.box("ev_rail", (0, s * (d / 2 + 0.5), z + 0.75), (w + 1.2, 0.12, 1.1), accent))
    # roof parapet + helipad ring (dark grey paint)
    z = floors * fh
    for s in (-1, 1):
        o.append(J.box("ev_par", (0, s * (d / 2 + 0.55), z + 0.7), (w + 1.2, 0.2, 1.0), paint))
        o.append(J.box("ev_par", (s * (w / 2 + 0.55), 0, z + 0.7), (0.2, d + 1.2, 1.0), paint))
    hp = J.cyl("ev_heli", (0, 0, z + 0.22), 7.0, 0.04, flat("heli", (70, 72, 70), 0.8), 48); o.append(hp)
    # external ramp along one long side (people walk up instead of only stairs)
    for f in range(floors):
        rz = f * fh
        r = J.box("ev_ramp", (0, -d / 2 - 3.2, rz + fh / 2), (w * 0.9, 2.4, 0.3), conc)
        r.rotation_euler = (0, math.atan2(fh, w * 0.9) * (1 if f % 2 == 0 else -1), 0)
        o.append(r)
    o.append(J.box("ev_ground", (0, 0, 0.05), (w + 2, d + 2, 0.1), conc))
    for p in o:
        p.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rot)
    to_col(o + [root], col)
    return root


def umbrellas(col, open_=1.0):
    """12 giant courtyard umbrellas (2015-17): grey-white steel column ~15 m, square folding canopy ~22 m wide."""
    st = flat("umb_col", (176, 174, 166), 0.45, 0.3)
    mem = J.flat("umb_mem", (196, 192, 180), 0.8)
    try:
        mem.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.0
    except Exception:
        pass
    o = []
    for sx in (-1, 1):
        for k in range(6):
            x = sx * 14.0; y = -36.0 - k * 7.8
            o.append(J.cyl("u_col", (x, y, 7.0), 0.45, 14.0, st, 16))
            o.append(J.cyl("u_base", (x, y, 0.6), 0.9, 1.2, st, 16))
            # canopy: 4 shallow pyramid petals (inverted bowl), arms visible underneath
            r = 6.0
            bm = bmesh.new()
            top = bm.verts.new((0, 0, 14.6))
            rim = []
            for i in range(16):
                a = 2 * math.pi * i / 16 + math.pi / 4
                rr = r / max(abs(math.cos(a)), abs(math.sin(a))) * 0.72
                rim.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 14.6 - 1.4 * open_)))
            for i in range(16):
                bm.faces.new((top, rim[i], rim[(i + 1) % 16]))
            me = bpy.data.meshes.new("canopy"); bm.to_mesh(me); bm.free()
            c = J.link(bpy.data.objects.new("u_canopy", me)); c.location = (x, y, 0); c.data.materials.append(mem)
            c.modifiers.new("sol", "SOLIDIFY").thickness = 0.05
            o.append(c)
            for i in range(8):
                a = 2 * math.pi * i / 8 + math.pi / 8
                arm = J.box("u_arm", (x + math.cos(a) * 2.6, y + math.sin(a) * 2.6, 13.9), (5.2, 0.12, 0.12), st, rot_z=a)
                arm.rotation_euler = (0, 0.22, a); o.append(arm)
    to_col(o, col)
    return o


# ------------------------------------------------------------------ people (Aceh 2004)
TONE = (0.28, 0.16, 0.095)


def aceh_man(name, seed, col, **kw):
    import mh_human as H
    rnd = random.Random(seed)
    sh = rnd.choice([(0.42, 0.40, 0.36), (0.18, 0.24, 0.34), (0.40, 0.30, 0.20), (0.22, 0.26, 0.20), (0.36, 0.14, 0.12), (0.30, 0.30, 0.30), (0.10, 0.18, 0.24)])
    arm, parts = H.build_person(name, age=rnd.randint(18, 60), weight=rnd.uniform(0.3, 0.55), muscle=0.6,
                                tone=(TONE[0] + rnd.uniform(-0.03, 0.02), TONE[1], TONE[2]), height=rnd.uniform(1.60, 1.70),
                                outfit="checked" if rnd.random() < 0.4 else "shirt", shirt_color=sh,
                                trouser_color=rnd.choice([(0.06, 0.06, 0.06), (0.12, 0.11, 0.09), (0.08, 0.09, 0.12)]),
                                tie=False, hair="black", peci=rnd.random() < 0.55, collection=col, **kw)
    if rnd.random() < 0.35:
        import people08 as P8
        before = set(bpy.data.objects)
        P8.sarung(arm, base=rnd.choice([(0.22, 0.16, 0.30), (0.10, 0.20, 0.30), (0.30, 0.12, 0.10), (0.14, 0.22, 0.14)]))
        extra = [o for o in bpy.data.objects if o not in before]
        for e in extra:
            e.name = name + "_" + e.name
        to_col(extra, col); parts = list(parts) + extra
    return arm, parts


def aceh_woman(name, seed, col, **kw):
    import mh_human as H, people08 as P8
    rnd = random.Random(seed)
    top = rnd.choice([(0.30, 0.16, 0.20), (0.14, 0.22, 0.30), (0.34, 0.30, 0.22), (0.16, 0.24, 0.16), (0.36, 0.20, 0.12)])
    arm, parts = H.build_person(name, age=rnd.randint(18, 55), weight=rnd.uniform(0.4, 0.65), gender=0.0,
                                tone=(TONE[0] + 0.02, TONE[1] + 0.01, TONE[2]), height=rnd.uniform(1.50, 1.58),
                                outfit="shirt", shirt_color=top, trouser_color=(0.10, 0.09, 0.10), tie=False, hair="black",
                                peci=False, collection=col, **kw)
    H.relax_arms(arm)
    hc = rnd.choice([(0.05, 0.05, 0.06), (0.20, 0.30, 0.34), (0.30, 0.12, 0.14), (0.36, 0.34, 0.30), (0.10, 0.16, 0.28)])
    sc_ = rnd.choice([(0.16, 0.12, 0.14), (0.06, 0.06, 0.07), (0.14, 0.16, 0.22), (0.24, 0.18, 0.12)])
    hj = list(P8.hijab_and_skirt(arm, hcol=hc, scol=sc_))
    for e in hj:
        e.name = name + "_" + e.name
    to_col(hj, col)
    return arm, list(parts) + hj


def crowd(col, spots, seed=5, n_kinds=10, prefix="cr"):
    """frozen relaxed men/women instanced at spots [(x, y, z, rot_z)]."""
    import people as P
    kinds = []
    for s in range(n_kinds):
        if s % 5 in (1, 3):
            kinds.append(lambda n, c, s=s: aceh_woman(n, 300 + s, c))
        else:
            kinds.append(lambda n, c, s=s: aceh_man(n, 100 + s, c))
    lib = _M.get("crowd_" + prefix) or _M.setdefault("crowd_" + prefix, P.crowd_lib(kinds, prefix=prefix))
    rnd = random.Random(seed)
    out = [P.place(lib, (x, y, z), r, rnd, col) for x, y, z, r in spots]
    return out


def runners(col, paths, f0, f1, seed=8, z=0.0):
    """animated people running along paths [(x,y),...] between frames f0..f1 (faster stride, bigger swing)."""
    import people08 as P8, mh_human as H
    out = []
    rnd = random.Random(seed)
    for i, path in enumerate(paths):
        if i % 3 == 1:
            arm, parts = aceh_woman(f"run{i}", 500 + i, col, location=(path[0][0], path[0][1], z))
        else:
            arm, parts = aceh_man(f"run{i}", 600 + i, col, location=(path[0][0], path[0][1], z))
            H.relax_arms(arm, down=40.0, elbow=40.0)
        arm.location.z = z
        a = f0 + rnd.randint(0, 6)
        P8.walk(arm, path, a, f1, stride=1.05, swing=34.0, knee=55.0)
        out.append(arm)
    return out


def labels_pole(col, name, a, b, color=(200, 60, 20)):
    """thin painted info line between two points (orange, non-emissive)."""
    a, b = Vector(a), Vector(b)
    m = flat("info_" + name, color, 0.6)
    c = (a + b) / 2; L = (b - a).length
    o = J.cyl(name, c, 0.12, L, m, 8)
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    to_col([o], col)
    return o
