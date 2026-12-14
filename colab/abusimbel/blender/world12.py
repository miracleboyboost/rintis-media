"""#12 Abu Simbel world: Great Temple facade cut into a sandstone cliff by the Nile (old site), the same temple at the
new site (65 m higher, 200 m back), terrain, water. Facade faces -Y (east). Units: metres."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
import env_ph as E
import colossus as K

FW, FH = 19.0, 28.8          # half width, height of the facade
POD = 2.5                    # podium (terrace) the colossi sit on
ZB = 23.2                    # base of the inscription band
COL_X = (-14.6, -5.6, 5.6, 14.6)
WATER0 = -4.0                # Nile level at the old site (below the forecourt)
NEW = Vector((0.0, 200.0, 65.0))
COLMETA = {}


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh_ob(name, verts, faces, col, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def box(name, x0, x1, y0, y1, z0, z1, col, mat=None):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_ob(name, v, f, col, mat)


# ---------------------------------------------------------------- materials
MATS = {}


def mats():
    if MATS:
        return MATS
    MATS["stone"] = E.pbr("stone", "worn_rock_natural_01", scale=2.5, tint=(1.0, 0.80, 0.60), macro=0.22, box=True)
    MATS["cliff"] = E.pbr("cliff", "cliff_side", scale=9.0, tint=(1.02, 0.86, 0.70), macro=0.25, box=True)
    MATS["sand"] = E.pbr("sand", "dense_sand", scale=5.0, tint=(1.18, 0.92, 0.66), macro=0.30)
    MATS["concrete"] = E.pbr("concrete", "brushed_concrete", scale=4.0, tint=(0.95, 0.93, 0.9), macro=0.15, box=True)
    MATS["dark"] = _flat("dark", (0.012, 0.010, 0.008), 0.9)
    w = bpy.data.materials.new("water"); w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.020, 0.075, 0.085, 1)    # Nile/Lake Nasser deep blue-green, opaque (rule 40)
    b.inputs["Roughness"].default_value = 0.10
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 6
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 3, 1)
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.2; bu.inputs["Distance"].default_value = 0.05
    L.new(nz.outputs["Fac"], bu.inputs["Height"]); L.new(bu.outputs["Normal"], b.inputs["Normal"])
    MATS["water"] = w
    return MATS


def _flat(name, c, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    return m


def grid_overlay(mat, blk=(3.0, 2.2, 2.0), width=0.07, color=(0.85, 0.30, 0.04)):
    """adds the saw-cut grid (block seams) to a stone material, revealed by the material's 'cut' value (0..1 wipe
    in +x); returns the Value node to keyframe. Lines are painted orange (non-emissive)."""
    N, L = mat.node_tree.nodes, mat.node_tree.links
    b = N["Principled BSDF"]
    base = b.inputs["Base Color"].links[0].from_socket
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    acc = None
    for i, size in enumerate(blk):
        m = N.new("ShaderNodeMath"); m.operation = "PINGPONG"; m.inputs[1].default_value = size / 2
        sh = N.new("ShaderNodeMath"); sh.operation = "ADD"; sh.inputs[1].default_value = size * (0.5 if i == 0 else 0.0) * ((i + 1) % 2)
        L.new(sep.outputs[i], sh.inputs[0]); L.new(sh.outputs[0], m.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = width / 2
        L.new(m.outputs[0], lt.inputs[0])
        if acc is None:
            acc = lt
        else:
            mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
            L.new(acc.outputs[0], mx.inputs[0]); L.new(lt.outputs[0], mx.inputs[1]); acc = mx
    # reveal mask: object x < -FW + cut*(2FW+2)
    val = N.new("ShaderNodeValue"); val.name = "cut"; val.outputs[0].default_value = 0.0
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = -FW - 2; mr.inputs["To Max"].default_value = FW + 2
    L.new(val.outputs[0], mr.inputs["Value"])
    wx = N.new("ShaderNodeTexCoord")
    sep2 = N.new("ShaderNodeSeparateXYZ"); L.new(wx.outputs["Object"], sep2.inputs[0])
    lt2 = N.new("ShaderNodeMath"); lt2.operation = "LESS_THAN"
    L.new(sep2.outputs[0], lt2.inputs[0]); L.new(mr.outputs["Result"], lt2.inputs[1])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    L.new(acc.outputs[0], mu.inputs[0]); L.new(lt2.outputs[0], mu.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (*color, 1)
    L.new(mu.outputs[0], mix.inputs["Factor"]); L.new(base, mix.inputs["A"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return val


# ---------------------------------------------------------------- temple pieces
def baboon_mesh():
    """seated baboon with raised forearms (the 22 adoring baboons on top of the facade), ~1.9 m tall incl. base."""
    bm = bmesh.new()
    def sph(c, r, sc=(1, 1, 1)):
        g = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=r)
        for v in g["verts"]:
            v.co = Vector((v.co.x * sc[0] + c[0], v.co.y * sc[1] + c[1], v.co.z * sc[2] + c[2]))
    sph((0, 0.05, 0.55), 0.42, (0.95, 0.85, 1.25))      # body
    sph((0, -0.05, 1.20), 0.27, (1.0, 0.95, 1.0))       # head + mane
    sph((0, -0.27, 1.13), 0.12, (0.8, 1.2, 0.8))        # muzzle
    for sx in (-1, 1):
        sph((sx * 0.30, -0.22, 0.95), 0.11, (1, 1, 2.2))  # raised forearms
        sph((sx * 0.25, -0.20, 0.25), 0.16, (1, 1.6, 0.8))  # knees
    g = bmesh.ops.create_cube(bm, size=1.0)
    for v in g["verts"]:
        v.co = Vector((v.co.x * 0.95, v.co.y * 0.9 + 0.05, v.co.z * 0.18 - 0.09))
    me = bpy.data.meshes.new("baboon"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("baboon_src", me); bpy.context.scene.collection.objects.link(o)
    rm = o.modifiers.new("rm", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.035
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    for p in me2.polygons:
        p.use_smooth = True
    return me2


def standing_figure(name, height, col, falcon=False, osiris=False, female=False):
    """stone standing figure (queen/child by the colossi, Ra-Horakhty in the niche, Osiride pillar figure)."""
    import mh_human as H
    arm, parts = H.build_person(name, age=28, weight=0.45, muscle=0.6, gender=0.0 if female else 1.0, height=1.75,
                                outfit="tunic" if female else "shirt", tie=False, hair="black")
    keep = [p for p in parts if p.name in (name + "_body", name + "_top", name + "_bottom")]
    for p in parts:
        if p not in keep:
            bpy.data.objects.remove(p, do_unlink=True)
    H.relax_arms(arm, down=62 if not osiris else 40, elbow=8)
    if osiris:
        import people as P
        pb = arm.pose.bones
        bpy.context.view_layer.update()
        c = Vector(arm.matrix_world @ pb["neck01"].head) + Vector((0, -0.17, -0.22))
        P.reach(arm, "L", c + Vector((0.07, 0, 0))); P.reach(arm, "R", c + Vector((-0.07, 0, 0)))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for p in keep:
        m = bpy.data.meshes.new_from_object(p.evaluated_get(dg)); m.transform(p.matrix_world); bm.from_mesh(m); bpy.data.meshes.remove(m)
    hd = Vector(arm.matrix_world @ arm.pose.bones["head"].head); ht = Vector(arm.matrix_world @ arm.pose.bones["head"].tail)
    if female or osiris:
        # long dress / mummiform wrap down to the ankles
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.24 if female else 0.20, radius2=0.17, depth=0.95)
        for v in r["verts"]:
            v.co = Vector((v.co.x, v.co.y * 0.75 + 0.01, v.co.z + 0.52))
    if falcon:
        g = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.13)
        for v in g["verts"]:
            v.co = Vector((v.co.x, v.co.y * 1.15, v.co.z)) + (hd + ht) / 2
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.045, radius2=0.0, depth=0.12)
        for v in g["verts"]:
            v.co = Matrix.Rotation(math.radians(110), 3, "X") @ v.co + (hd + ht) / 2 + Vector((0, -0.15, -0.01))
    if falcon or osiris:
        # sun disc (Ra-Horakhty) / double crown (Osiride pillars)
        if falcon:
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.17, radius2=0.17, depth=0.05)
            for v in g["verts"]:
                v.co = Matrix.Rotation(math.radians(90), 3, "X") @ v.co + ht + Vector((0, 0.02, 0.17))
        else:
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.10, radius2=0.03, depth=0.40)
            for v in g["verts"]:
                v.co = v.co + ht + Vector((0, 0.01, 0.17))
            g = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.02, radius2=0.017, depth=0.10)
            for v in g["verts"]:
                v.co = v.co + (hd + ht) / 2 + Vector((0, -0.08, -0.13))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    for p in keep:
        bpy.data.objects.remove(p, do_unlink=True)
    bpy.data.objects.remove(arm, do_unlink=True)
    rm = o.modifiers.new("rm", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.008
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="rm")
    s = height / max(v.co.z for v in o.data.vertices)
    for v in o.data.vertices:
        v.co *= s
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def facade(col, m, interior=True):
    """the carved front: battered slab with door, niche, cornice + uraei + inscription band, torus edges, 22 baboons."""
    v, f = [], []
    # battered front: y = 0 at the bottom, +1.6 at the top; 6 m thick block
    bat = 1.6
    o = box("facade", -FW, FW, 0, 8, 0, FH, col, m)
    for vv in o.data.vertices:
        if vv.co.y < 1 and vv.co.z > 1:
            vv.co.y += bat
    # door opening (boolean)
    door = box("door_cut", -1.55, 1.55, -2, 9, POD - 0.01, POD + 7.2, col)
    bo = o.modifiers.new("door", "BOOLEAN"); bo.object = door; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    niche = box("niche_cut", -2.1, 2.1, -2, 0.9 + bat * 0.5, POD + 9.0, POD + 16.4, col)
    bo2 = o.modifiers.new("niche", "BOOLEAN"); bo2.object = niche; bo2.operation = "DIFFERENCE"; bo2.solver = "EXACT"
    for c in (door, niche):
        c.hide_render = True; c.hide_viewport = True
    # door frame (lintel + jambs proud of the wall)
    yb = lambda z: bat * z / FH
    box("lintel", -2.3, 2.3, yb(POD + 7.6) - 0.45, yb(POD + 7.6) + 0.5, POD + 7.2, POD + 8.2, col, m)
    for sx in (-1, 1):
        box(f"jamb{sx}", sx * 1.55 - (0.75 if sx < 0 else 0), sx * 1.55 + (0.75 if sx > 0 else 0), -0.35, 0.6, POD, POD + 7.2, col, m)
    # top band: inscription band (z 26.2-27.6), uraei frieze (27.6-28.6), baboon ledge (28.6-31)
    ytop = yb(ZB)
    box("band_insc", -FW, FW, ytop - 0.35, ytop + 2, ZB, ZB + 1.5, col, m)
    # cavetto cornice line + uraei as a row of small bumps
    box("band_uraei", -FW, FW, ytop - 0.45, ytop + 2, ZB + 1.5, ZB + 2.6, col, m)
    um = bpy.data.meshes.new("uraeus"); bm = bmesh.new()
    g = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.22)
    for vv in g["verts"]:
        vv.co = Vector((vv.co.x * 0.7, vv.co.y * 0.6, vv.co.z * 1.6 + 0.3))
    bm.to_mesh(um); bm.free()
    for i in range(70):
        x = -FW + 0.3 + i * (2 * FW - 0.6) / 69
        u = bpy.data.objects.new(f"ur{i}", um); u.location = (x, ytop - 0.55, ZB + 1.6); col.objects.link(u)
        u.data.materials.append(m) if not u.data.materials else None
    box("ledge", -FW, FW, ytop - 0.2, ytop + 2, ZB + 2.6, ZB + 3.0, col, m)
    bb = baboon_mesh()
    bb.materials.append(m)
    for i in range(22):
        x = -FW + 0.9 + i * (2 * FW - 1.8) / 21
        b = bpy.data.objects.new(f"baboon{i}", bb); b.location = (x, ytop + 0.25, ZB + 3.0); col.objects.link(b)
    # torus roll along the two vertical edges
    for sx in (-1, 1):
        cy = bpy.data.meshes.new("torus_edge"); bm = bmesh.new()
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.35, radius2=0.35, depth=ZB + 2.6)
        for vv in g["verts"]:
            vv.co.z += (ZB + 2.6) / 2
            vv.co.y += bat * vv.co.z / FH
        bm.to_mesh(cy); bm.free()
        t = bpy.data.objects.new(f"torus{sx}", cy); t.location = (sx * (FW - 0.2), -0.05, 0); col.objects.link(t); cy.materials.append(m)
    # dark interior seen through the door
    box("door_dark", -1.6, 1.6, 7.9, 8.2, POD, POD + 7.2, col, MATS["dark"]) if not interior else None
    return o


def colossi(col, m, broken=1):
    """4 seated colossi of Ramses II; index `broken` (left of the door from the viewer) lost its upper half in
    antiquity; its head and torso lie at its feet."""
    src = K.build("ramses_src", height=20.0, col=col)
    src.data.materials.append(m)
    back = src["back_y"]; neck = src["neck_z"]
    COLMETA.update({k: src[k] for k in ("back_y", "neck_z", "chin_z", "face_y", "hx")})
    obs = []
    for i, x in enumerate(COL_X):
        if i == broken:
            me = K.split(src.data, (0, 0, 9.6), (0.12, 0.04, 1.0), keep_above=False)
            o = bpy.data.objects.new("colossus_broken", me)
        else:
            o = bpy.data.objects.new(f"colossus{i}", src.data)
        col.objects.link(o)
        o.location = (x, -back + 0.6, POD); o.scale = (1.16, 1.0, 1.0)
        obs.append(o)
    # fallen pieces: torso chunk and the head, lying in front of the broken statue
    x = COL_X[broken]
    head = K.split(src.data, (0, 0, neck - 0.3), (0, 0.15, 1.0), keep_above=True)
    torso = K.split(K.split(src.data, (0, 0, 9.6), (0.12, 0.04, 1.0), keep_above=True), (0, 0, neck - 0.3), (0, 0.15, 1.0), keep_above=False)
    hb = _lay(K, "fallen_head", head, col, (-95, 10, 25), (x + 2.4, -7.6), POD)
    tb = _lay(K, "fallen_torso", torso, col, (-78, -14, -28), (x - 0.5, -5.2), POD)
    obs += [hb, tb]
    bpy.data.objects.remove(src)
    return obs


def _lay(K, name, me, col, rot_deg, xy, z0=0.0):
    """rotate a fragment mesh, rest it on the ground (z=0) centred at xy."""
    R = Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    from mathutils import Euler
    me.transform(Euler([math.radians(a) for a in rot_deg]).to_matrix().to_4x4())
    co = np.array([v.co[:] for v in me.vertices])
    c = (co.min(0) + co.max(0)) / 2
    me.transform(Matrix.Translation(Vector((xy[0] - c[0], xy[1] - c[1], -co[:, 2].min() + z0 - 0.3))))
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    return o


def family(col, m):
    """small standing figures (queen Nefertari, princes) beside the legs of each colossus, ~5.5 m."""
    q = standing_figure("queen_src", 5.6, col, female=True)
    q.data.materials.append(m)
    obs = []
    for i, x in enumerate(COL_X):
        for dx in (-3.1, 0.0, 3.1):
            o = bpy.data.objects.new(f"fam{i}_{dx}", q.data); col.objects.link(o)
            o.location = (x + dx, -9.2 if dx == 0 else -8.4, POD + 0.45)
            obs.append(o)
    bpy.data.objects.remove(q)
    return obs


def niche_god(col, m):
    g = standing_figure("rahorakhty", 5.4, col, falcon=True)
    g.data.materials.append(m)
    g.location = (0, 0.25 + 1.6 * 0.5, POD + 9.1)
    return g


def temple(name, origin, col_parent=None, interior=False):
    """whole Great Temple front (facade + 4 colossi + family + baboons + niche god), rooted at `origin`."""
    M = mats()
    c = coll(name, col_parent)
    facade(c, M["stone"], interior)
    colossi(c, M["stone"])
    family(c, M["stone"])
    niche_god(c, M["stone"])
    if interior:
        globals()["interior"](c, M["stone"])
    # forecourt terrace slab
    box("forecourt", -FW - 4, FW + 4, -26, 0.5, -1.0, 0.0, c, M["sand"])
    box("podium", -FW, FW, -10.6, 0.8, -0.5, POD, c, M["stone"])
    for k in range(6):                       # stairs up to the door
        box(f"step{k}", -3.2, 3.2, -10.6 - 0.45 * (6 - k), -10.6, -0.2, POD * (k + 1) / 6.5, c, M["stone"])
    root = bpy.data.objects.new(name + "_root", None); c.objects.link(root)
    for o in c.objects:
        if o is not root and o.parent is None:
            o.parent = root
    root.location = origin
    return c, root


# ---------------------------------------------------------------- terrain + water
def _axis(lo, hi, fine_lo, fine_hi, fine, coarse):
    out, x = [], lo
    while x < hi:
        out.append(x)
        d = fine if fine_lo <= x <= fine_hi else min(coarse, fine + 0.08 * min(abs(x - fine_lo), abs(x - fine_hi)))
        x += d
    out.append(hi)
    return np.array(out)


def _sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def height(x, y, new_site=False):
    """terrain height (vectorised). Old site: forecourt z=0 at y in [-26,0] for |x|<FW+4, cliff behind the facade."""
    from mathutils import noise
    ax = np.abs(x)
    hill = np.clip(33.5 + 0.26 * np.maximum(0, y), 0, 65.0)
    hill = hill - np.minimum(24.0, np.maximum(0, ax - 60) * 0.12)   # hill lowers away from the temple
    low = np.where(y > -26, 0.0, np.maximum(-10.0, -(-26 - y) * 0.42))
    # behind the facade: rock top right above it; beside it: cut rock walls, then slopes of rock and sand
    side = _sstep(FW + 3, FW + 16, ax)
    y0 = np.where(ax < FW + 0.5, 1.5, -2.5 - 15.0 * side)
    ln = np.where(ax < FW + 0.5, 2.5, 3.5 + 62.0 * side)
    t = np.clip((y - y0) / ln, 0, 1)
    z = low + (hill - low) * t ** 0.85
    if new_site:
        # artificial hill over the concrete dome, around the relocated facade at (0, 200, 65)
        r = np.sqrt((x / 1.25) ** 2 + ((y - 236.0) / 1.0) ** 2)
        mound = 34.0 * np.clip(1 - (r / 62.0) ** 2, 0, 1) ** 0.8
        cut = (ax < FW + 0.5) & (y < 203.5)
        sp = (ax >= FW + 0.5) & (y < 203.5)
        mound = np.where(cut, 0.0, mound)
        mound = np.where(sp, mound * _sstep(-6.0, 2.0, y - 203.5 + np.minimum(9.0, (ax - FW) * 0.9)), mound)
        z = np.where(y > 120, np.maximum(z, 65.0 + mound), z)
    return z


def terrain(name, col, new_site=False):
    M = mats()
    xs = _axis(-1600, 1600, -45, 45, 0.6, 40.0)
    ys = _axis(-140, 1600, -40, 60, 0.6, 40.0)
    if new_site:
        ys = np.unique(np.concatenate([ys, _axis(150, 300, 160, 260, 0.8, 4.0)]))
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y, new_site)
    # rock roughness: fractal noise, stronger on steep parts
    from mathutils import noise
    gy, gx = np.gradient(Z, ys, xs)
    steep = np.clip(np.hypot(gx, gy) / 1.5, 0, 1)
    nz = np.array([noise.fractal(Vector((a * 0.09, b * 0.09, 0.3)), 0.55, 2.0, 5) for a, b in zip(X.ravel(), Y.ravel())]).reshape(Z.shape)
    Z = Z + nz * (0.35 + 1.8 * steep)
    ny, nx = Z.shape
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
    me.update(); me.validate()
    for p in me.polygons:
        p.use_smooth = True
    # remove the terrain inside the facade blocks (it would close the door; the facade hides that region)
    bm = bmesh.new(); bm.from_mesh(me)
    boxes = [(Vector((0, 0, 0)))] + ([NEW] if new_site else [])
    kill = []
    for f in bm.faces:
        for b in boxes:
            if all(abs(v.co.x - b.x) < FW - 0.05 and b.y - 0.2 < v.co.y < b.y + 8.0 and v.co.z < b.z + FH - 0.1 for v in f.verts):
                kill.append(f); break
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.data.materials.append(terrain_mat())
    return o


def terrain_mat():
    """rock (cliff_side) on steep faces, warm sand on flat ground (blend by the surface normal)."""
    if "terrain" not in MATS:
        mats()
        MATS["terrain"] = _merge_mats("terrain", MATS["cliff"], MATS["sand"])
    return MATS["terrain"]


def _merge_mats(name, a, b):
    """material = mix(a, b) by surface steepness (a on steep, b on flat); copies node trees."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    outs = []
    for src in (a, b):
        mp = {}
        for n in src.node_tree.nodes:
            if n.type == "OUTPUT_MATERIAL":
                continue
            c = N.new(n.bl_idname)
            for k in ("operation", "data_type", "blend_type", "projection", "projection_blend", "interpolation", "use_clamp"):
                if hasattr(n, k):
                    try: setattr(c, k, getattr(n, k))
                    except Exception: pass
            if n.type == "TEX_IMAGE":
                c.image = n.image
            if n.type == "VALTORGB":
                for i, e in enumerate(n.color_ramp.elements):
                    if i >= len(c.color_ramp.elements): c.color_ramp.elements.new(e.position)
                    c.color_ramp.elements[i].position = e.position; c.color_ramp.elements[i].color = e.color
            for i, inp in enumerate(n.inputs):
                if hasattr(inp, "default_value") and i < len(c.inputs):
                    try: c.inputs[i].default_value = inp.default_value
                    except Exception: pass
            mp[n.name] = c
        for l in src.node_tree.links:
            if l.to_node.type == "OUTPUT_MATERIAL":
                outs.append(mp[l.from_node.name].outputs[0]); continue
            fi = list(l.from_node.outputs).index(l.from_socket); ti = list(l.to_node.inputs).index(l.to_socket)
            L.new(mp[l.from_node.name].outputs[fi], mp[l.to_node.name].inputs[ti])
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.12
    L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(sep.outputs["Z"], ad.inputs[2])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.80; mr.inputs["From Max"].default_value = 0.92
    L.new(ad.outputs[0], mr.inputs["Value"])
    mix = N.new("ShaderNodeMixShader")
    L.new(mr.outputs["Result"], mix.inputs["Fac"]); L.new(outs[0], mix.inputs[1]); L.new(outs[1], mix.inputs[2])
    L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def water(name, col, z=WATER0, ymax=600):
    M = mats()
    o = mesh_ob(name, [(-3000, -4000, 0), (3000, -4000, 0), (3000, ymax, 0), (-3000, ymax, 0)], [(0, 1, 2, 3)], col, M["water"])
    o.location.z = z
    return o


def far_bank(col):
    """the opposite (east) bank: low desert hills ~2.5 km away."""
    from mathutils import noise
    xs = np.linspace(-3000, 3000, 241); ys = np.linspace(-4200, -2400, 37)
    X, Y = np.meshgrid(xs, ys)
    Z = np.array([max(0.0, 18 + 38 * noise.fractal(Vector((a * 0.0016, b * 0.0016, 2.0)), 0.6, 2.0, 5)) for a, b in zip(X.ravel(), Y.ravel())]).reshape(X.shape)
    Z = Z * _sstep(-2420, -2700, Y) + WATER0 - 1
    ny, nx = Z.shape
    verts = [tuple(v) for v in np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)]
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = [tuple(f) for f in np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)]
    o = mesh_ob("far_bank", verts, faces, col, MATS["sand"], smooth=True)
    return o


# ---------------------------------------------------------------- interior (rock-cut rooms along +Y)
ROOMS = [  # name, x half-width, y0, y1, height above the podium floor
    ("hall", 8.25, 8.0, 26.0, 8.0),
    ("hall2", 5.5, 28.0, 35.0, 6.5),
    ("vest", 5.5, 36.5, 40.0, 4.6),
    ("sanct", 2.1, 41.5, 48.0, 4.6),
]
DOORS = [(26.0, 28.0, 1.6, 4.8), (35.0, 36.5, 1.6, 4.2), (40.0, 41.5, 1.6, 3.8)]


def room_volumes(col, pad=0.0):
    """boxes of the carved space (rooms + doors), in temple-local coordinates (floor at POD)."""
    obs = []
    for n, hw, y0, y1, h in ROOMS:
        obs.append(box("vol_" + n, -hw - pad, hw + pad, y0 - pad, y1 + pad, POD - pad, POD + h + pad, col))
    obs.append(box("vol_door0", -1.57 - pad, 1.57 + pad, -0.5, 8.0 + pad, POD - 0.02 - pad, POD + 7.22 + pad, col))
    for i, (y0, y1, hw, h) in enumerate(DOORS):
        obs.append(box(f"vol_door{i + 1}", -hw - pad, hw + pad, y0 - pad, y1 + pad, POD - pad, POD + h + pad, col))
    return obs


def interior(col, m, cut_x=None):
    """walls/floor/ceiling as one solid with the rooms subtracted; Osiride pillars; 4 seated gods in the sanctuary.
    cut_x: keep only x >= cut_x (cross-section)."""
    blk = box("rockcore", -12.5, 12.5, 0.5, 52.0, POD - 2.0, POD + 12.0, col, m)
    vols = room_volumes(col)
    for v in vols:
        b = blk.modifiers.new(v.name, "BOOLEAN"); b.object = v; b.operation = "DIFFERENCE"; b.solver = "EXACT"
        v.hide_render = True; v.hide_viewport = True
    obs = [blk]
    # 8 Osiride pillars: square pillar + standing Osiris-form king facing the central aisle
    osi = standing_figure("osiride_src", 7.4, col, osiris=True)
    osi.data.materials.append(m)
    for sx in (-1, 1):
        for y in (10.6, 14.6, 18.6, 22.6):
            pl = box(f"pillar{sx}_{y}", sx * 3.4 - 0.85 + (0.85 if sx > 0 else -0.85), sx * 3.4 + 0.85 + (0.85 if sx > 0 else -0.85),
                     y - 0.85, y + 0.85, POD, POD + 8.0, col, m)
            o = bpy.data.objects.new(f"osiris{sx}_{y}", osi.data); col.objects.link(o)
            o.location = (sx * 3.4, y, POD + 0.15); o.rotation_euler = (0, 0, math.radians(-90 if sx > 0 else 90))
            obs += [pl, o]
    bpy.data.objects.remove(osi)
    for sx in (-1, 1):
        for y in (30.0, 33.0):
            obs.append(box(f"sq{sx}_{y}", sx * 2.6 - 0.6, sx * 2.6 + 0.6, y - 0.6, y + 0.6, POD, POD + 6.5, col, m))
    # sanctuary: bench + 4 seated gods (left to right as seen from the door: Ptah, Amun-Ra, Ramses II, Ra-Horakhty)
    box("bench", -2.1, 2.1, 46.6, 48.0, POD, POD + 0.9, col, m)
    god = K.build("god_src", height=3.2, col=col, voxel=0.006)
    god.data.materials.append(m)
    gods = []
    for i, x in enumerate((-1.56, -0.52, 0.52, 1.56)):
        o = bpy.data.objects.new(f"god{i}", god.data); col.objects.link(o)
        o.location = (x, 48.0 - god["back_y"] * 0.9 - 0.05, POD + 0.0); o.scale = (0.78, 0.9, 1.0)
        gods.append(o)
    bpy.data.objects.remove(god)
    obs += gods
    if cut_x is not None:
        for o in obs:
            if o.type == "MESH" and o.name.startswith(("rockcore", "pillar", "sq", "bench")):
                cb = box(o.name + "_cut", -60, cut_x, -10, 80, -20, 60, col)
                b = o.modifiers.new("cut", "BOOLEAN"); b.object = cb; b.operation = "DIFFERENCE"; b.solver = "EXACT"
                cb.hide_render = True; cb.hide_viewport = True
        for o in list(obs):
            if o.type == "MESH" and not o.name.startswith(("rockcore", "pillar", "sq", "bench")) and o.location.x < cut_x:
                o.hide_render = True
    return obs
