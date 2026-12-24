"""Main prayer hall interior (refs int_a, int_b, dome_in):
45 m stainless lattice dome on a calligraphy ring, 12 fluted stainless columns, dark coffered ceiling with point lights,
four balcony tiers of cream marble with dark grilles, red carpet with saf lines, hanging lattice lantern."""
import bpy, bmesh, math
from mathutils import Vector
import istiqlal_set as S

R_DOME = 22.5
RING_Z = 34.0          # top of the columns / bottom of the calligraphy ring
DOME_Z = 37.5          # springing of the dome
COL_R = 22.0           # circle of the 12 columns
HALF = 50.0            # half width of the hall
VOID = 31.0            # balconies stop at |x| or |y| = VOID


def _nodes(m):
    nt = m.node_tree
    return nt, nt.nodes["Principled BSDF"]


def lattice_mat():
    """Diamond lattice of steel bars over dark green-grey panels; brighter, denser towards the crown (dome_in.jpg)."""
    m = bpy.data.materials.new("dome_lattice"); m.use_nodes = True
    nt, b = _nodes(m)
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sep.inputs[0])

    def line(sign):
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD" if sign > 0 else "SUBTRACT"
        nt.links.new(sep.outputs["X"], ad.inputs[0]); nt.links.new(sep.outputs["Y"], ad.inputs[1])
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(ad.outputs[0], fr.inputs[0])
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = 0.5
        nt.links.new(fr.outputs[0], d.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(d.outputs[0], ab.inputs[0])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.45
        nt.links.new(ab.outputs[0], st.inputs[0])
        return st
    l1, l2 = line(1), line(-1)
    # horizontal rings too (dome_in shows concentric rings)
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], mul.inputs[0]); nt.links.new(mul.outputs[0], fr.inputs[0])
    d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = 0.5; nt.links.new(fr.outputs[0], d.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(d.outputs[0], ab.inputs[0])
    l3 = nt.nodes.new("ShaderNodeMath"); l3.operation = "GREATER_THAN"; l3.inputs[1].default_value = 0.47
    nt.links.new(ab.outputs[0], l3.inputs[0])
    mx1 = nt.nodes.new("ShaderNodeMath"); mx1.operation = "MAXIMUM"; nt.links.new(l1.outputs[0], mx1.inputs[0]); nt.links.new(l2.outputs[0], mx1.inputs[1])
    mx2 = nt.nodes.new("ShaderNodeMath"); mx2.operation = "MAXIMUM"; nt.links.new(mx1.outputs[0], mx2.inputs[0]); nt.links.new(l3.outputs[0], mx2.inputs[1])
    # crown glow: v (Y) is large near the top
    crown = nt.nodes.new("ShaderNodeMapRange")
    crown.inputs["From Min"].default_value = 22; crown.inputs["From Max"].default_value = 50
    nt.links.new(sep.outputs["Y"], crown.inputs["Value"])
    panel = nt.nodes.new("ShaderNodeMix"); panel.data_type = "RGBA"
    panel.inputs["A"].default_value = (0.055, 0.075, 0.07, 1)
    panel.inputs["B"].default_value = (0.30, 0.32, 0.31, 1)
    nt.links.new(crown.outputs[0], panel.inputs["Factor"])
    fade = nt.nodes.new("ShaderNodeMapRange")       # lines fade out only very near the crown (no dark ring)
    fade.inputs["From Min"].default_value = 46; fade.inputs["From Max"].default_value = 62
    nt.links.new(sep.outputs["Y"], fade.inputs["Value"])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    nt.links.new(fade.outputs[0], inv.inputs[1])
    lines = nt.nodes.new("ShaderNodeMath"); lines.operation = "MULTIPLY"
    nt.links.new(mx2.outputs[0], lines.inputs[0]); nt.links.new(inv.outputs[0], lines.inputs[1])
    col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"
    nt.links.new(lines.outputs[0], col.inputs["Factor"])
    nt.links.new(panel.outputs["Result"], col.inputs["A"])
    col.inputs["B"].default_value = (0.36, 0.38, 0.37, 1)
    nt.links.new(col.outputs["Result"], b.inputs["Base Color"])
    met = nt.nodes.new("ShaderNodeMath"); met.operation = "MULTIPLY"; met.inputs[1].default_value = 0.5
    nt.links.new(lines.outputs[0], met.inputs[0]); nt.links.new(met.outputs[0], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = 0.38
    # soft daylight coming through the crown
    em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.28
    nt.links.new(crown.outputs[0], em.inputs[0])
    b.inputs["Emission Color"].default_value = (0.75, 0.80, 0.78, 1)
    nt.links.new(em.outputs[0], b.inputs["Emission Strength"])
    return m


def coffer_mat():
    """Dark ceiling grid with one small warm light per coffer (int_a)."""
    m = bpy.data.materials.new("coffer"); m.use_nodes = True
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 1 / 1.6
    nt.links.new(tc.outputs["Object"], sc.inputs[0])
    fr = nt.nodes.new("ShaderNodeVectorMath"); fr.operation = "FRACTION"; nt.links.new(sc.outputs[0], fr.inputs[0])
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    nt.links.new(fr.outputs[0], sub.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(sub.outputs[0], sep.inputs[0])
    # grid ribs
    ax = nt.nodes.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; nt.links.new(sep.outputs["X"], ax.inputs[0])
    ay = nt.nodes.new("ShaderNodeMath"); ay.operation = "ABSOLUTE"; nt.links.new(sep.outputs["Y"], ay.inputs[0])
    mxx = nt.nodes.new("ShaderNodeMath"); mxx.operation = "MAXIMUM"; nt.links.new(ax.outputs[0], mxx.inputs[0]); nt.links.new(ay.outputs[0], mxx.inputs[1])
    rib = nt.nodes.new("ShaderNodeMath"); rib.operation = "GREATER_THAN"; rib.inputs[1].default_value = 0.42
    nt.links.new(mxx.outputs[0], rib.inputs[0])
    colm = nt.nodes.new("ShaderNodeMix"); colm.data_type = "RGBA"
    colm.inputs["A"].default_value = (0.018, 0.017, 0.016, 1); colm.inputs["B"].default_value = (0.16, 0.13, 0.10, 1)
    nt.links.new(rib.outputs[0], colm.inputs["Factor"]); nt.links.new(colm.outputs["Result"], b.inputs["Base Color"])
    # point light at each coffer centre
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    xy = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["X"], xy.inputs[0]); nt.links.new(sep.outputs["Y"], xy.inputs[1])
    nt.links.new(xy.outputs[0], ln.inputs[0])
    dot = nt.nodes.new("ShaderNodeMath"); dot.operation = "LESS_THAN"; dot.inputs[1].default_value = 0.06
    nt.links.new(ln.outputs["Value"], dot.inputs[0])
    es = nt.nodes.new("ShaderNodeMath"); es.operation = "MULTIPLY"; es.inputs[1].default_value = 9.0
    nt.links.new(dot.outputs[0], es.inputs[0])
    b.inputs["Emission Color"].default_value = (1.0, 0.86, 0.62, 1)
    nt.links.new(es.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.6
    return m


def carpet_mat():
    """Red carpet with lighter saf (prayer row) lines every 1.25 m along X."""
    m = bpy.data.materials.new("carpet"); m.use_nodes = True
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    dv = nt.nodes.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 1.25
    nt.links.new(sep.outputs["X"], dv.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(dv.outputs[0], fr.inputs[0])
    ln = nt.nodes.new("ShaderNodeMath"); ln.operation = "LESS_THAN"; ln.inputs[1].default_value = 0.05
    nt.links.new(fr.outputs[0], ln.inputs[0])
    rp = nt.nodes.new("ShaderNodeMix"); rp.data_type = "RGBA"
    rp.inputs["A"].default_value = (0.25, 0.022, 0.02, 1); rp.inputs["B"].default_value = (0.36, 0.14, 0.07, 1)
    nt.links.new(ln.outputs[0], rp.inputs["Factor"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 300
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(rp.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    try:
        b.inputs["Sheen Weight"].default_value = 0.4
    except KeyError:
        pass
    return m


def calligraphy_mat():
    """Ring band: dark green-grey with pale relief strokes (pseudo-script read at distance)."""
    m = bpy.data.materials.new("calligraphy"); m.use_nodes = True
    nt, b = _nodes(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 2.2
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Color"], vo.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    rp.color_ramp.elements[0].color = (0.34, 0.37, 0.34, 1); rp.color_ramp.elements[1].position = 0.04
    rp.color_ramp.elements[1].color = (0.06, 0.085, 0.075, 1)
    nt.links.new(vo.outputs["Distance"], rp.inputs[0]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = 0.6; b.inputs["Roughness"].default_value = 0.45
    return m


def _uv_dome(name, cx, cy, z0, R, seg=192, rings=72, col=None):
    bm = bmesh.new()
    vs = []
    for j in range(rings + 1):
        th = (math.pi / 2) * min(j, rings - 0.02) / rings
        row = []
        for i in range(seg):
            ph = 2 * math.pi * i / seg
            row.append(bm.verts.new((cx + R * math.cos(th) * math.cos(ph), cy + R * math.cos(th) * math.sin(ph), z0 + R * math.sin(th))))
        vs.append(row)
    uvl = bm.loops.layers.uv.new("UVMap")
    NU = 48.0
    for j in range(rings):
        for i in range(seg):
            f = bm.faces.new((vs[j][i], vs[j][(i + 1) % seg], vs[j + 1][(i + 1) % seg], vs[j + 1][i]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                th = (math.pi / 2) * jj / rings
                # v grows like a loxodrome so the diamonds stay roughly square and converge at the crown
                v = NU / (2 * math.pi) * math.log(1 / math.tan((math.pi / 2 - min(th, 1.553)) / 2) + 1e-6) * 2.0
                lp[uvl].uv = (NU * ii / seg, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def _fluted(b, m, x, y, z0, z1, r, flutes=28, seg=112):
    verts, faces = [], []
    for k, z in enumerate((z0, z1)):
        for i in range(seg):
            ph = 2 * math.pi * i / seg
            rr = r * (1 + 0.035 * math.cos(flutes * ph))
            verts.append((x + rr * math.cos(ph), y + rr * math.sin(ph), z))
    for i in range(seg):
        faces.append((i, (i + 1) % seg, seg + (i + 1) % seg, seg + i))
    b.mesh_raw(m, verts, faces)


def build_interior(col=None, people=False):
    col = col or bpy.context.scene.collection
    marble = S.mat("in_marble", (0.42, 0.40, 0.36), rough=0.3, spec=0.4, noise=0.12, noise_scale=2.5)
    grille = S.mat("in_grille", (0.035, 0.032, 0.03), rough=0.5, emit=((1.0, 0.8, 0.55), 0.35))
    steel = S.mat("in_col_steel", (0.62, 0.63, 0.63), rough=0.22, metal=1.0)
    base_red = S.mat("in_base_red", (0.18, 0.045, 0.035), rough=0.5, spec=0.4)
    base_grille = S.mat("in_base_grille", (0.40, 0.40, 0.39), rough=0.3, metal=1.0)
    wall = S.mat("in_wall", (0.30, 0.28, 0.25), rough=0.5, noise=0.1)
    under = S.mat("in_under", (0.05, 0.045, 0.04), rough=0.6, emit=((1.0, 0.85, 0.6), 0.0))
    ring_m = calligraphy_mat()
    coffer = coffer_mat()
    carpet = carpet_mat()
    b = S.Builder("interior", col)

    # floor + carpet
    b.box(carpet, -HALF, -HALF, -0.1, HALF, HALF, 0.0)
    # outer walls (dark glass / screens behind the balconies)
    for sx in (-1, 1):
        b.box(wall, sx * HALF, -HALF, 0, sx * (HALF + 1), HALF, RING_Z)
        b.box(wall, -HALF, sx * HALF, 0, HALF, sx * (HALF + 1), RING_Z)
    # balcony tiers: square ring between VOID and the walls
    tiers = (6.5, 11.0, 15.5, 20.0, 24.5)
    for z in tiers:
        for (x0, y0, x1, y1) in ((-HALF, -HALF, HALF, -VOID), (-HALF, VOID, HALF, HALF),
                                 (-HALF, -VOID, -VOID, VOID), (VOID, -VOID, HALF, VOID)):
            b.box(under, x0, y0, z - 0.6, x1, y1, z)          # slab soffit
            b.box(marble, x0, y0, z, x1, y1, z + 0.12)         # floor
        # front fascia (cream marble) + dark grille parapet
        for s in (-1, 1):
            b.box(marble, -VOID - 0.3, s * VOID - 0.3, z - 1.6, VOID + 0.3, s * VOID + 0.3, z)
            b.box(marble, s * VOID - 0.3, -VOID - 0.3, z - 1.6, s * VOID + 0.3, VOID + 0.3, z)
            b.box(grille, -VOID, s * VOID - 0.08, z, VOID, s * VOID + 0.08, z + 1.05)
            b.box(grille, s * VOID - 0.08, -VOID, z, s * VOID + 0.08, VOID, z + 1.05)
        # marble piers carrying the balconies
        for k in range(-4, 5):
            t = k * (VOID / 4)
            for s in (-1, 1):
                b.box(marble, t - 0.5, s * VOID - 0.5, 0 if z == tiers[0] else z - 4.5, t + 0.5, s * VOID + 0.5, z - 1.6)
                b.box(marble, s * VOID - 0.5, t - 0.5, 0 if z == tiers[0] else z - 4.5, s * VOID + 0.5, t + 0.5, z - 1.6)
    # ceiling (coffers) with the round opening for the dome ring
    verts, faces = [], []
    seg = 96
    for i in range(seg):
        ph = 2 * math.pi * i / seg
        # outer square point along the same ray
        c, s_ = math.cos(ph), math.sin(ph)
        k = HALF / max(abs(c), abs(s_))
        verts.append((COL_R * 1.05 * c, COL_R * 1.05 * s_, RING_Z + 3.4))
        verts.append((k * c, k * s_, RING_Z + 3.4))
    for i in range(seg):
        a, bb, c2, d = 2 * i, 2 * i + 1, 2 * ((i + 1) % seg) + 1, 2 * ((i + 1) % seg)
        faces.append((a, d, c2, bb))
    b.mesh_raw(coffer, verts, faces)
    # 12 fluted stainless columns with lattice bases (int_b)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        x, y = COL_R * math.cos(a), COL_R * math.sin(a)
        _fluted(b, steel, x, y, 6.2, RING_Z, 1.25)
        b.cyl(base_red, x, y, 0, 1.4, 2.25, seg=8)
        b.cyl(base_grille, x, y, 1.4, 5.6, 2.15, seg=8)
        b.cyl(steel, x, y, 5.6, 6.2, 1.7, seg=48, r_top=1.32)
    # calligraphy ring
    b.cyl(ring_m, 0, 0, RING_Z, RING_Z + 3.5, COL_R * 1.07, seg=192)
    obs = b.finish(smooth_names=("in_col_steel",))
    # hollow ring: delete its caps so we see through to the dome
    for ob in obs:
        if ob.name.endswith("calligraphy"):
            me = ob.data
            bm = bmesh.new(); bm.from_mesh(me)
            caps = [f for f in bm.faces if abs(f.normal.z) > 0.9]
            bmesh.ops.delete(bm, geom=caps, context="FACES")
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.to_mesh(me); bm.free()
    dome = _uv_dome("dome_inner", 0, 0, DOME_Z, R_DOME * 1.04, col=col)
    dome.data.materials.append(lattice_mat())
    sol = dome.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.3
    # drum between ring and dome
    b2 = S.Builder("drum", col)
    b2.cyl(S.mat("in_drum", (0.10, 0.12, 0.11), rough=0.5, metal=0.5), 0, 0, RING_Z + 3.5, DOME_Z + 0.2, R_DOME * 1.05, seg=192)
    dr = b2.finish()
    for ob in dr:
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.9], context="FACES")
        bm.to_mesh(me); bm.free()
    # hanging lattice lantern (int_a)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=2.6, location=(0, 0, 15.5))
    lan = bpy.context.active_object; lan.name = "lantern"
    for c in lan.users_collection:
        c.objects.unlink(lan)
    col.objects.link(lan)
    w = lan.modifiers.new("w", "WIREFRAME"); w.thickness = 0.06
    lan.data.materials.append(S.mat("in_lantern", (0.30, 0.26, 0.20), rough=0.35, metal=1.0))
    L = bpy.data.objects.new("lantern_l", bpy.data.lights.new("lantern_l", "POINT"))
    L.data.energy = 400; L.data.color = (1.0, 0.82, 0.55); L.data.shadow_soft_size = 1.0; L.location = (0, 0, 15.5)
    col.objects.link(L)
    bpy.ops.object.select_all(action="DESELECT") if bpy.context.mode == "OBJECT" else None
    # lighting: daylight through the crown + warm downlights under each balcony + soft fill
    top = bpy.data.objects.new("crown", bpy.data.lights.new("crown", "AREA"))
    top.data.shape = "DISK"; top.data.size = 16; top.data.energy = 1.2e4; top.data.color = (0.92, 0.96, 1.0)
    top.location = (0, 0, DOME_Z + R_DOME * 1.02 - 1.5); col.objects.link(top); top.visible_camera = False
    for z in (6.5, 11.0, 15.5, 20.0, 24.5, RING_Z + 3.2):
        for s in (-1, 1):
            for ax in (0, 1):
                L = bpy.data.objects.new("down", bpy.data.lights.new("down", "AREA"))
                L.data.shape = "RECTANGLE"; L.data.size = 2 * VOID if z < RING_Z else 80; L.data.size_y = 4
                L.data.energy = 700 if z < RING_Z else 2500; L.data.color = (1.0, 0.84, 0.62)
                d = (VOID + 3) if z < RING_Z else 36
                L.location = (s * d, 0, z - 0.7) if ax else (0, s * d, z - 0.7)
                L.rotation_euler = (0, 0, math.pi / 2 if ax else 0)
                col.objects.link(L)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
    fill.data.size = 60; fill.data.energy = 6000; fill.data.color = (1.0, 0.9, 0.78)
    fill.location = (0, 0, 30); col.objects.link(fill)
    return dict(col_r=COL_R, ring_z=RING_Z, dome_z=DOME_Z)
