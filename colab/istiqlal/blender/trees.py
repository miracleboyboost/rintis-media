"""Procedural tropical shade trees (trembesi / angsana look): dark trunk, a few limbs, a broad clumpy canopy made of
noise-displaced lobes with a leaf-cluster shader (voronoi cells, bump, translucency). Reads as dense Jakarta canopy
from the air and holds up to ~25 m from the camera."""
import bpy, bmesh, math, random
from mathutils import Vector, noise


def leaf_mat():
    m = bpy.data.materials.get("tree_leaf")
    if m:
        return m
    m = bpy.data.materials.new("tree_leaf"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2.2
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    vo2 = nt.nodes.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 11.0
    nt.links.new(tc.outputs["Object"], vo2.inputs["Vector"])
    # per-instance hue shift
    inf = nt.nodes.new("ShaderNodeObjectInfo")
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.012, 0.025, 0.007, 1)
    rp.color_ramp.elements[1].color = (0.045, 0.075, 0.020, 1)
    e = rp.color_ramp.elements.new(0.5); e.color = (0.028, 0.052, 0.014, 1)
    mixf = nt.nodes.new("ShaderNodeMath"); mixf.operation = "MULTIPLY"
    nt.links.new(vo.outputs["Distance"], mixf.inputs[0])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(mixf.outputs[0], add.inputs[0]); nt.links.new(inf.outputs["Random"], add.inputs[1])
    mixf.inputs[1].default_value = 1.2
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.6
    nt.links.new(add.outputs[0], mul.inputs[0])
    nt.links.new(mul.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    hb = nt.nodes.new("ShaderNodeMath"); hb.operation = "ADD"
    nt.links.new(vo.outputs["Distance"], hb.inputs[0]); nt.links.new(vo2.outputs["Distance"], hb.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.9; bp.inputs["Distance"].default_value = 0.6
    nt.links.new(hb.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.62
    try:
        b.inputs["Subsurface Weight"].default_value = 0.0
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Specular IOR Level"].default_value = 0.35
    except KeyError:
        pass
    return m


def card_obj(variant):
    """1.2 m leaf-cluster card with alpha (tex/leafcardN.png), kept in an excluded collection"""
    import os
    nm = f"leafcard{variant}"
    ob = bpy.data.objects.get(nm)
    if ob:
        return ob
    me = bpy.data.meshes.new(nm)
    me.from_pydata([(-0.6, -0.6, 0), (0.6, -0.6, 0), (0.6, 0.6, 0), (-0.6, 0.6, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    ob = bpy.data.objects.new(nm, me)
    m = bpy.data.materials.new(nm + "_m"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", nm + ".png"), check_existing=True)
    inf = nt.nodes.new("ShaderNodeObjectInfo")
    hue = nt.nodes.new("ShaderNodeHueSaturation")
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.75; mr.inputs["To Max"].default_value = 1.15
    nt.links.new(inf.outputs["Random"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], hue.inputs["Value"])
    nt.links.new(t.outputs["Color"], hue.inputs["Color"]); nt.links.new(hue.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    try:
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Subsurface Weight"].default_value = 0.15
        b.inputs["Subsurface Radius"].default_value = (0.02, 0.04, 0.01)
    except KeyError:
        pass
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader")
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    nt.links.new(t.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs[0], ms.inputs["Fac"]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    c = bpy.data.collections.get("leafcards") or bpy.data.collections.new("leafcards")
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    c.objects.link(ob)
    return ob


def add_cards(ob, variant, density=1.6, seed=0):
    """Geometry Nodes: leaf cards distributed over the crown lobes, roughly tangent, random spin/tilt/size."""
    ng = bpy.data.node_groups.new(ob.name + "_cards", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    dp = N.new("GeometryNodeDistributePointsOnFaces"); dp.inputs["Density"].default_value = density
    dp.inputs["Seed"].default_value = seed
    L.new(gi.outputs[0], dp.inputs["Mesh"])
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = card_obj(variant)
    iop = N.new("GeometryNodeInstanceOnPoints")
    al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"
    L.new(dp.outputs["Normal"], al.inputs["Vector"])
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"
    rv.inputs["Min"].default_value = (-0.6, -0.6, 0.0); rv.inputs["Max"].default_value = (0.6, 0.6, 6.28)
    rv.inputs["Seed"].default_value = seed + 1
    er = N.new("FunctionNodeEulerToRotation"); L.new(rv.outputs["Value"], er.inputs[0])
    rr = N.new("FunctionNodeRotateRotation"); rr.rotation_space = "LOCAL"
    L.new(al.outputs[0], rr.inputs["Rotation"]); L.new(er.outputs[0], rr.inputs["Rotate By"])
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"
    fl = [i for i in rs.inputs if i.type == "VALUE" and i.name in ("Min", "Max")]
    fl[0].default_value = 0.7; fl[1].default_value = 1.4
    rs.inputs["Seed"].default_value = seed + 2
    # push cards off the lobe surface by 0..0.6 m so the crown silhouette breaks up
    ro = N.new("FunctionNodeRandomValue"); ro.data_type = "FLOAT"
    fo = [i for i in ro.inputs if i.type == "VALUE" and i.name in ("Min", "Max")]
    fo[0].default_value = -0.1; fo[1].default_value = 0.6; ro.inputs["Seed"].default_value = seed + 3
    sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = "SCALE"
    L.new(dp.outputs["Normal"], sc_.inputs[0]); L.new([o for o in ro.outputs if o.type == "VALUE"][0], sc_.inputs["Scale"])
    sp = N.new("GeometryNodeSetPosition"); L.new(dp.outputs["Points"], sp.inputs["Geometry"]); L.new(sc_.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], iop.inputs["Points"]); L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    L.new(rr.outputs[0], iop.inputs["Rotation"]); L.new([o for o in rs.outputs if o.type == "VALUE"][0], iop.inputs["Scale"])
    rz = N.new("GeometryNodeRealizeInstances")   # one mesh per library tree -> the forest instances stay flat
    L.new(iop.outputs[0], rz.inputs[0])
    jg = N.new("GeometryNodeJoinGeometry")
    L.new(gi.outputs[0], jg.inputs[0]); L.new(rz.outputs[0], jg.inputs[0])
    L.new(jg.outputs[0], go.inputs[0])
    md = ob.modifiers.new("cards", "NODES"); md.node_group = ng


def bark_mat():
    m = bpy.data.materials.get("tree_bark")
    if m:
        return m
    import istiqlal_set as S
    return S.mat("tree_bark", (0.06, 0.05, 0.04), rough=0.9, noise=0.3, noise_scale=8, bump=0.3)


def _lobe(bm, c, r, seed, squash=0.62):
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in res["verts"]:
        d = v.co.normalized()
        n = noise.noise(d * 1.6 + Vector((seed * 3.1, seed * 1.7, 0))) * 0.32 + noise.noise(d * 5.0 + Vector((seed, 0, 0))) * 0.16 + noise.noise(d * 11.0 + Vector((0, seed, 0))) * 0.06
        rr = r * (1 + n)
        v.co = Vector((c[0] + d.x * rr, c[1] + d.y * rr, c[2] + d.z * rr * squash))


def make_tree(name, seed, height=15.0, spread=1.0, col=None):
    rnd = random.Random(seed)
    leaf, bark = leaf_mat(), bark_mat()
    bmL, bmB = bmesh.new(), bmesh.new()
    trunk_h = height * rnd.uniform(0.32, 0.42)
    res = bmesh.ops.create_cone(bmB, cap_ends=True, segments=10, radius1=0.45 * height / 15, radius2=0.28 * height / 15, depth=trunk_h)
    for v in res["verts"]:
        v.co.z += trunk_h / 2
    crown_c = Vector((0, 0, height * 0.66))
    R = height * 0.48 * spread
    nl = rnd.randint(12, 18)
    for k in range(nl):
        a = rnd.uniform(0, 2 * math.pi)
        rad = R * math.sqrt(rnd.uniform(0.05, 1.0)) * 0.72
        top = 1 - (rad / R) ** 2
        c = crown_c + Vector((rad * math.cos(a), rad * math.sin(a), (rnd.uniform(-0.25, 0.35) + 0.25 * top) * height * 0.35))
        _lobe(bmL, c, R * rnd.uniform(0.26, 0.40), seed * 10 + k, squash=rnd.uniform(0.55, 0.75))
        if k < 7:
            # limb from the trunk top towards the lobe
            p0 = Vector((0, 0, trunk_h * 0.95)); p1 = c - Vector((0, 0, R * 0.2))
            d = p1 - p0
            cr = bmesh.ops.create_cone(bmB, cap_ends=False, segments=6, radius1=0.2 * height / 15, radius2=0.07 * height / 15, depth=d.length)
            rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
            for v in cr["verts"]:
                v.co = rot @ (v.co + Vector((0, 0, d.length / 2))) + p0
    obs = []
    for bm, m, nm in ((bmL, leaf, "leaf"), (bmB, bark, "bark")):
        me = bpy.data.meshes.new(f"{name}_{nm}"); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new(f"{name}_{nm}", me); ob.data.materials.append(m)
        col.objects.link(ob); obs.append(ob)
        if nm == "leaf" and CARDS:
            add_cards(ob, seed % 2, density=CARD_DENSITY, seed=seed)
    return obs


_LIB = []
CARDS = True
CARD_DENSITY = 2.2


def library(n=6):
    if _LIB:
        return _LIB
    sc = bpy.context.scene
    for i in range(n):
        c = bpy.data.collections.new(f"treelib_{i}"); sc.collection.children.link(c)
        make_tree(f"tree{i}", seed=100 + i * 7, height=random.Random(i).uniform(13, 19), spread=random.Random(i + 50).uniform(0.9, 1.25), col=c)
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
        _LIB.append(c)
    return _LIB


def gn_scatter(name, lib, pts, col=None):
    """pts: list of (x, y, z, rot_z, scale, idx). One mesh of points + Geometry Nodes 'Instance on Points' picking
    from the children of a parent collection (fast to build and to render, unlike thousands of empties)."""
    import bpy
    col = col or bpy.context.scene.collection
    parent = bpy.data.collections.get(name + "_lib")
    if parent is None:
        parent = bpy.data.collections.new(name + "_lib")
        bpy.context.scene.collection.children.link(parent)
        for c in lib:
            parent.children.link(c)
        bpy.context.view_layer.layer_collection.children[parent.name].exclude = True
    me = bpy.data.meshes.new(name)
    me.from_pydata([p[:3] for p in pts], [], [])
    a_rot = me.attributes.new("rotz", "FLOAT", "POINT")
    a_scl = me.attributes.new("scl", "FLOAT", "POINT")
    a_idx = me.attributes.new("idx", "INT", "POINT")
    for i, p in enumerate(pts):
        a_rot.data[i].value = p[3]; a_scl.data[i].value = p[4]; a_idx.data[i].value = int(p[5])
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = parent
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    ci.transform_space = "ORIGINAL"
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    def attr(nm, dt):
        n = N.new("GeometryNodeInputNamedAttribute"); n.data_type = dt; n.inputs["Name"].default_value = nm
        return n
    ri, si, ii = attr("rotz", "FLOAT"), attr("scl", "FLOAT"), attr("idx", "INT")
    cr = N.new("ShaderNodeCombineXYZ")
    L.new(ri.outputs["Attribute"], cr.inputs["Z"])
    L.new(gi.outputs[0], iop.inputs["Points"]); L.new(ci.outputs[0], iop.inputs["Instance"])
    L.new(ii.outputs["Attribute"], iop.inputs["Instance Index"])
    L.new(cr.outputs[0], iop.inputs["Rotation"]); L.new(si.outputs["Attribute"], iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    md = ob.modifiers.new("gn", "NODES"); md.node_group = ng
    return ob


def forest(area, spacing=11.0, seed=1, avoid=None, density=None, scale=(0.75, 1.35), col=None):
    """Jittered grid of tree instances; density(x,y)->0..1 thins it (clumpy parks, tree-lined streets)."""
    lib = library()
    rnd = random.Random(seed)
    x0, x1, y0, y1 = area
    pts = []
    y = y0
    while y < y1:
        x = x0
        while x < x1:
            px, py = x + rnd.uniform(-0.45, 0.45) * spacing, y + rnd.uniform(-0.45, 0.45) * spacing
            keep = density(px, py) if density else 1.0
            if rnd.random() < keep and not (avoid and avoid(px, py)):
                pts.append((px, py, 0.0, rnd.uniform(0, 6.28), rnd.uniform(*scale), rnd.randrange(len(lib))))
            x += spacing
        y += spacing
    gn_scatter("forest", lib, pts, col)
    return len(pts)
