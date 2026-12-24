"""Jakarta city helpers copied from #10 (ahok/city.py): Overture/OSM data (ODbL), building material, Monas, trees.
data/jkt_north.npz is made by tools/osm2npz.py: water, sea, roads, green, extruded building footprints with heights."""
import math, os, random
import bpy, bmesh, mathutils
import numpy as np
from env_ph import pbr
import jkt_lib as J

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))


def tri_mesh(name, v2, f, z, mat):
    me = bpy.data.meshes.new(name)
    v = np.c_[v2, np.full(len(v2), z, np.float32)].astype(np.float32)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(f), 3, np.int32))
    me.update(); me.validate()
    o = J.link(bpy.data.objects.new(name, me)); o.data.materials.append(mat)
    return o


def _hash_rand(N, L, sock, seed):
    """per-building random 0..1 from the integer bid attribute."""
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "2D"
    cv = N.new("ShaderNodeCombineXYZ"); L.new(sock, cv.inputs[0]); cv.inputs[1].default_value = seed
    L.new(cv.outputs[0], wn.inputs["Vector"])
    return wn.outputs["Value"]


def building_mat():
    """(palettes changed for Taipei) Jakarta from above: kampung roofs = orange-red clay genteng, rusty/grey seng, some blue/green zinc; walls cream/grey;
    towers (h>30 m) = blue-grey glass + concrete bands, grey flat roofs. Max albedo kept under #d8d8d2."""
    m = bpy.data.materials.new("bld"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    bid = N.new("ShaderNodeAttribute"); bid.attribute_type = "GEOMETRY"; bid.attribute_name = "bid"
    roof = N.new("ShaderNodeAttribute"); roof.attribute_type = "GEOMETRY"; roof.attribute_name = "roof"
    hh = N.new("ShaderNodeAttribute"); hh.attribute_type = "GEOMETRY"; hh.attribute_name = "bh"
    r1 = _hash_rand(N, L, bid.outputs["Fac"], 1.3)
    r2 = _hash_rand(N, L, bid.outputs["Fac"], 7.9)
    # roof palette (from real aerial photos of Jakarta kampung)
    rr = N.new("ShaderNodeValToRGB"); rr.color_ramp.interpolation = "CONSTANT"
    # Taipei from above: grey concrete roofs, rooftop sheds (blue-grey / green sheet), water tanks; few tiles
    pal = [(0.00, (118, 116, 110)), (0.20, (100, 100, 98)), (0.36, (136, 132, 124)), (0.50, (92, 96, 100)),
           (0.62, (112, 108, 100)), (0.72, (76, 92, 104)), (0.80, (84, 100, 84)), (0.88, (126, 122, 114)), (0.94, (104, 84, 70))]
    el = rr.color_ramp.elements
    el[0].position, el[0].color = pal[0][0], (*J.lin(pal[0][1]), 1)
    el[1].position, el[1].color = pal[1][0], (*J.lin(pal[1][1]), 1)
    for p, c in pal[2:]:
        e = el.new(p); e.color = (*J.lin(c), 1)
    L.new(r1, rr.inputs["Fac"])
    # tower roofs: grey concrete
    wr = N.new("ShaderNodeValToRGB"); wr.color_ramp.elements[0].color = (*J.lin((96, 96, 94)), 1); wr.color_ramp.elements[1].color = (*J.lin((150, 148, 142)), 1)
    L.new(r2, wr.inputs["Fac"])
    tall = N.new("ShaderNodeMath"); tall.operation = "GREATER_THAN"; tall.inputs[1].default_value = 30.0; L.new(hh.outputs["Fac"], tall.inputs[0])
    roofc = N.new("ShaderNodeMix"); roofc.data_type = "RGBA"; L.new(tall.outputs[0], roofc.inputs["Factor"])
    L.new(rr.outputs["Color"], roofc.inputs[6]); L.new(wr.outputs["Color"], roofc.inputs[7])
    # walls: small houses cream/grey/pastel; towers glass with floor bands
    wl = N.new("ShaderNodeValToRGB"); wl.color_ramp.interpolation = "CONSTANT"
    # Taipei walls: grey/beige mosaic tile, concrete, a few brick-red and pale green tiles (max under #d8d8d2)
    wpal = [(0.0, (168, 162, 150)), (0.25, (142, 140, 134)), (0.45, (178, 170, 154)), (0.62, (128, 120, 110)), (0.75, (150, 156, 148)), (0.88, (140, 104, 88))]
    el = wl.color_ramp.elements
    el[0].position, el[0].color = wpal[0][0], (*J.lin(wpal[0][1]), 1)
    el[1].position, el[1].color = wpal[1][0], (*J.lin(wpal[1][1]), 1)
    for p, c in wpal[2:]:
        e = el.new(p); e.color = (*J.lin(c), 1)
    L.new(r2, wl.inputs["Fac"])
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 3.6; L.new(sp.outputs["Z"], dv.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(dv.outputs[0], fr.inputs[0])
    band = N.new("ShaderNodeMath"); band.operation = "GREATER_THAN"; band.inputs[1].default_value = 0.30; L.new(fr.outputs[0], band.inputs[0])
    glass = N.new("ShaderNodeValToRGB"); glass.color_ramp.elements[0].color = (*J.lin((40, 56, 66)), 1); glass.color_ramp.elements[1].color = (*J.lin((88, 104, 112)), 1)
    L.new(r1, glass.inputs["Fac"])
    tw = N.new("ShaderNodeMix"); tw.data_type = "RGBA"; L.new(band.outputs[0], tw.inputs["Factor"])
    tw.inputs[6].default_value = (*J.lin((150, 146, 138)), 1); L.new(glass.outputs["Color"], tw.inputs[7])
    # small-house walls: dark window/door openings
    win = N.new("ShaderNodeMath"); win.operation = "GREATER_THAN"; win.inputs[1].default_value = 0.62; L.new(fr.outputs[0], win.inputs[0])
    hw = N.new("ShaderNodeMix"); hw.data_type = "RGBA"; L.new(win.outputs[0], hw.inputs["Factor"])
    L.new(wl.outputs["Color"], hw.inputs[6]); hw.inputs[7].default_value = (*J.lin((44, 40, 36)), 1)
    wallc = N.new("ShaderNodeMix"); wallc.data_type = "RGBA"; L.new(tall.outputs[0], wallc.inputs["Factor"])
    L.new(hw.outputs[2], wallc.inputs[6]); L.new(tw.outputs[2], wallc.inputs[7])
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"; L.new(roof.outputs["Fac"], fin.inputs["Factor"])
    L.new(wallc.outputs[2], fin.inputs[6]); L.new(roofc.outputs[2], fin.inputs[7])
    # roof texture: corrugated / tile streaks + grime
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.72; mr.inputs["To Max"].default_value = 1.1
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    g = N.new("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs["Factor"].default_value = 1
    L.new(fin.outputs[2], g.inputs[6])
    gc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(mr.outputs["Result"], gc.inputs[i])
    L.new(gc.outputs[0], g.inputs[7])
    L.new(g.outputs[2], b.inputs["Base Color"])
    rg = N.new("ShaderNodeMix"); rg.data_type = "FLOAT"; L.new(tall.outputs[0], rg.inputs["Factor"])
    rg.inputs[2].default_value = 0.8; rg.inputs[3].default_value = 0.35; L.new(rg.outputs[0], b.inputs["Roughness"])
    return m


def buildings(d, keep=None, name="bld"):
    """one mesh from the extruded footprints; keep(x, y) -> bool filters buildings by their first vertex."""
    v = d["b_v"]; loops = d["b_loops"]; st = d["b_start"]; ln = d["b_len"]; bid = d["b_id"]; roof = d["b_roof"]; bh = d["b_h"]
    if keep is not None:
        first = v[loops[st[roof == 1]]]  # roof face first vertex per building (order = building order)
        try:
            ok = np.asarray(keep(first[:, 0], first[:, 1]), bool)       # vectorised keep(xs, ys)
            assert ok.shape == (len(first),)
        except Exception:
            ok = np.array([keep(x, y) for x, y, _ in first])
        fmask = ok[bid]
        st, ln, bid, roof = st[fmask], ln[fmask], bid[fmask], roof[fmask]
        nl = int(ln.sum())
        idx = np.repeat(st - np.concatenate([[0], np.cumsum(ln)[:-1]]), ln) + np.arange(nl)
        lp = loops[idx]
        used, inv = np.unique(lp, return_inverse=True)
        v = v[used]; loops = inv.astype(np.int32)
        st = np.concatenate([[0], np.cumsum(ln)[:-1]]).astype(np.int32)
        del idx, lp, used, inv
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(st)); me.polygons.foreach_set("loop_start", st); me.polygons.foreach_set("loop_total", ln)
    me.update()
    a = me.attributes.new("bid", "FLOAT", "FACE"); a.data.foreach_set("value", bid.astype(np.float32))
    a = me.attributes.new("roof", "FLOAT", "FACE"); a.data.foreach_set("value", roof.astype(np.float32))
    a = me.attributes.new("bh", "FLOAT", "FACE"); a.data.foreach_set("value", d["b_h"][bid].astype(np.float32))
    o = J.link(bpy.data.objects.new(name, me)); o.data.materials.append(building_mat())
    print(name, "faces", len(st), flush=True)
    return o


def water_mat(rgb=(70, 64, 46), wave=0.05, scale=2.0, name="water"):
    """muddy Jakarta river / bay water: dark, glossy, small ripples (no white sheen)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*J.lin(rgb), 1)
    b.inputs["Roughness"].default_value = 0.12
    try:
        b.inputs["Specular IOR Level"].default_value = 0.35
    except Exception:
        pass
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = wave
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def monas(z=0.0):
    """National Monument: 45x45 m cup terrace (cawan, 17 m), obelisk to 115 m, gilded flame to 132 m. Marble = off-white
    kept at #cfcbc0 max."""
    marble = J.flat("monas_marble", (172, 168, 158), 0.5)
    gold = J.flat("monas_gold", (170, 128, 46), 0.32, metal=1.0)
    parts = []
    # stepped plaza + cup: frustum from 45 m wide at the bottom rising to 17 m
    def frustum(name, z0, z1, w0, w1, mat):
        bm = bmesh.new()
        a = [bm.verts.new((sx * w0 / 2, sy * w0 / 2, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        c = [bm.verts.new((sx * w1 / 2, sy * w1 / 2, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bm.faces.new(a[::-1]); bm.faces.new(c)
        for i in range(4):
            j = (i + 1) % 4; bm.faces.new((a[i], a[j], c[j], c[i]))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = J.link(bpy.data.objects.new(name, me)); o.data.materials.append(mat); return o
    parts.append(frustum("m_base", z, z + 3.0, 80, 78, marble))
    parts.append(frustum("m_cup0", z + 3.0, z + 8.0, 46, 40, marble))
    parts.append(frustum("m_cup1", z + 8.0, z + 17.0, 40, 45, marble))   # cawan flares outward
    parts.append(frustum("m_cup2", z + 17.0, z + 17.6, 45, 45, marble))
    parts.append(frustum("m_shaft", z + 17.6, z + 112.0, 8.0, 5.2, marble))
    parts.append(frustum("m_top", z + 112.0, z + 114.5, 5.2, 9.0, marble))   # pelataran puncak
    parts.append(frustum("m_top2", z + 114.5, z + 117.0, 9.0, 5.0, marble))
    fl = J.cyl("m_flame", (0, 0, z + 124.0), 2.6, 14.0, gold, 24)
    for vtx in fl.data.vertices:
        t = (vtx.co.z + 7.0) / 14.0
        k = max(0.05, 1.0 - t ** 1.4)
        vtx.co.x *= k * (1 + 0.25 * math.sin(t * 9)); vtx.co.y *= k
    parts.append(fl)
    root = bpy.data.objects.new("monas", None); J.link(root)
    for p in parts:
        p.parent = root
    return root


def tree_lib():
    """low-poly canopy blob + trunk (reads as a tree from 300 m+)."""
    col = bpy.data.collections.new("treelib"); bpy.context.scene.collection.children.link(col)
    leaf = bpy.data.materials.new("leaf"); leaf.use_nodes = True
    N, L = leaf.node_tree.nodes, leaf.node_tree.links
    b = N["Principled BSDF"]
    ob = N.new("ShaderNodeObjectInfo")
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*J.lin((44, 62, 30)), 1); rp.color_ramp.elements[1].color = (*J.lin((78, 98, 44)), 1)
    L.new(ob.outputs["Random"], rp.inputs["Fac"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 6
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.55; mr.inputs["To Max"].default_value = 1.2; L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(rp.outputs["Color"], mx.inputs[6])
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(mr.outputs["Result"], cc.inputs[i])
    L.new(cc.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    rnd = random.Random(3)
    for vv in bm.verts:
        vv.co *= 1.0 + rnd.uniform(-0.18, 0.18)
        vv.co.z *= 0.7
    me = bpy.data.meshes.new("canopy"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    can = bpy.data.objects.new("canopy", me); col.objects.link(can); me.materials.append(leaf)
    col.hide_render = False
    return can


def scatter_trees(can, pts, scale_rng=(3.0, 6.0), seed=1):
    """instance canopy at points (x, y, zground) using a vertex-instancing parent (fast for 100k)."""
    rnd = random.Random(seed)
    # bake scale/rotation into separate instance objects is slow; use a mesh with per-vertex instancing via geometry nodes
    me = bpy.data.meshes.new("treepts")
    P = np.asarray(pts, np.float32)
    me.vertices.add(len(P)); me.vertices.foreach_set("co", P.ravel())
    sc = me.attributes.new("tsc", "FLOAT", "POINT"); sc.data.foreach_set("value", np.array([rnd.uniform(*scale_rng) for _ in P], np.float32))
    o = J.link(bpy.data.objects.new("trees", me))
    gn = o.modifiers.new("inst", "NODES")
    ng = bpy.data.node_groups.new("treeinst", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints"); L.new(gi.outputs[0], m2p.inputs["Mesh"])
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = can
    ip = N.new("GeometryNodeInstanceOnPoints"); L.new(m2p.outputs[0], ip.inputs["Points"]); L.new(oi.outputs["Geometry"], ip.inputs["Instance"])
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "tsc"
    L.new(na.outputs["Attribute"], ip.inputs["Scale"])
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT_VECTOR"; rv.inputs["Max"].default_value = (0, 0, 6.28)
    L.new(rv.outputs["Value"], ip.inputs["Rotation"])
    L.new(ip.outputs[0], go.inputs[0])
    gn.node_group = ng
    return o
