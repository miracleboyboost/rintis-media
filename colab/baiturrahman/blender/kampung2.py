"""Close-range Jakarta riverside kampung houses (Kampung Pulo / Bukit Duri before 2015, from real photos):
2-3 storey brick + plaster, faded paint, rusty corrugated or clay-tile roofs with overhang, small windows with
wooden/aluminium frames, laundry on lines, water tanks (toren), AC units, satellite dishes, stilts over the water."""
import math, random
import bpy
from env_ph import pbr
import jkt_lib as J

_M = {}


def plaster():
    if "pl" in _M:
        return _M["pl"]
    m = pbr("k_plaster", "damaged_plaster", scale=2.5, macro=0.3, box=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket
    oi = N.new("ShaderNodeObjectInfo")
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
    pal = [(0.0, (190, 178, 150)), (0.16, (150, 176, 168)), (0.30, (196, 160, 150)), (0.42, (168, 180, 196)),
           (0.54, (200, 186, 126)), (0.66, (176, 170, 160)), (0.78, (150, 160, 128)), (0.9, (184, 150, 120))]
    el = rp.color_ramp.elements
    el[0].position, el[0].color = pal[0][0], (*J.lin(pal[0][1]), 1)
    el[1].position, el[1].color = pal[1][0], (*J.lin(pal[1][1]), 1)
    for p, c in pal[2:]:
        e = el.new(p); e.color = (*J.lin(c), 1)
    L.new(oi.outputs["Random"], rp.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
    L.new(src, mx.inputs[6]); L.new(rp.outputs["Color"], mx.inputs[7])
    # water stains / grime rising from the bottom (flood marks)
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.8; L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(sp.outputs["Z"], ad.inputs[2])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 1.6
    mr.inputs["To Min"].default_value = 0.5; mr.inputs["To Max"].default_value = 1.0; L.new(ad.outputs[0], mr.inputs["Value"])
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs["Factor"].default_value = 1
    L.new(mx.outputs[2], mx2.inputs[6])
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L.new(mr.outputs["Result"], cc.inputs[i])
    L.new(cc.outputs[0], mx2.inputs[7])
    L.new(mx2.outputs[2], b.inputs["Base Color"])
    _M["pl"] = m
    return m


def roof_mat(kind):
    key = "roof_" + kind
    if key in _M:
        return _M[key]
    if kind == "rust":
        m = pbr("k_roof_rust", "corrugated_iron_02", scale=1.6, tint=(0.62, 0.40, 0.28), macro=0.45, bump=True)
    elif kind == "zinc":
        m = pbr("k_roof_zinc", "corrugated_iron_02", scale=1.6, tint=(0.62, 0.62, 0.6), macro=0.35, bump=True)
    else:
        m = pbr("k_roof_tile", "corrugated_iron_02", scale=1.6, tint=(0.66, 0.34, 0.22), macro=0.35, bump=True)   # no box-profile normals on flat tops (no UVs)
    _M[key] = m
    return m


def flat(name, rgb, rough=0.6, metal=0.0):
    if name not in _M:
        _M[name] = J.flat(name, rgb, rough, metal)
    return _M[name]


def house(x, y, w, d, floors, rnd, face=-1, z=0.0, stilt=0.0, coll=None):
    """w along x (toward/away from river), d along y. face = +1/-1: the facade normal along x (river side)."""
    h = floors * 2.9 + rnd.uniform(-0.2, 0.3)
    objs = []
    body = J.box("k_body", (x, y, z + h / 2), (w, d, h), plaster()); objs.append(body)
    # upper floor sometimes cantilevers toward the river
    if floors >= 2 and rnd.random() < 0.5:
        ov = rnd.uniform(0.4, 1.0)
        objs.append(J.box("k_up", (x + face * ov / 2, y, z + 2.9 + (h - 2.9) / 2 + 0.03), (w + ov, d + 0.1, h - 2.9 + 0.06), plaster()))
    # roof: overhanging slab or single slope
    kind = rnd.choice(("rust", "rust", "zinc", "tile"))
    rf = J.box("k_roof", (x, y, z + h + 0.12), (w + 1.0, d + 0.6, 0.08), roof_mat(kind))
    rf.rotation_euler = (0, face * rnd.uniform(0.06, 0.16), 0); objs.append(rf)
    # windows + door on the river facade
    fx = x + face * (w / 2 + (1.0 if False else 0.0))
    frame = flat("k_frame", rnd.choice([(60, 44, 30), (120, 120, 116), (40, 60, 70)]), 0.6)
    glass = flat("k_glass", (26, 30, 32), 0.15)
    for f in range(floors):
        zz = z + f * 2.9 + 1.5
        n = max(1, int(d / 2.2))
        for k in range(n):
            if rnd.random() < 0.25:
                continue
            yy = y - d / 2 + (k + 0.5) * d / n
            ww = rnd.uniform(0.6, 1.1); hh = rnd.uniform(0.8, 1.2)
            objs.append(J.box("k_win", (fx + face * 0.03, yy, zz), (0.06, ww, hh), glass))
            objs.append(J.box("k_wf", (fx + face * 0.05, yy, zz - hh / 2 - 0.04), (0.1, ww + 0.1, 0.06), frame))
            objs.append(J.box("k_wf", (fx + face * 0.05, yy, zz + hh / 2 + 0.04), (0.1, ww + 0.1, 0.06), frame))
    # clutter: AC unit, water tank, dish, laundry line
    if rnd.random() < 0.4:
        objs.append(J.box("k_ac", (fx + face * 0.25, y + rnd.uniform(-d / 3, d / 3), z + rnd.choice([2.2, 5.1])), (0.4, 0.8, 0.55), flat("k_acm", (170, 168, 160), 0.5)))
    if rnd.random() < 0.55:
        tc = rnd.choice([(40, 80, 140), (40, 80, 140), (170, 100, 40), (60, 60, 64)])
        objs.append(J.cyl("k_tank", (x - face * w / 4, y + rnd.uniform(-d / 4, d / 4), z + h + 0.75), 0.55, 1.2, flat("k_tank%d" % tc[0], tc, 0.5), 16))
    if rnd.random() < 0.15:
        dish = J.cyl("k_dish", (x, y, z + h + 0.9), 0.45, 0.05, flat("k_dishm", (150, 150, 146), 0.5), 16)
        dish.rotation_euler = (0.6, 0.3, 0); objs.append(dish)
    if rnd.random() < 0.6:
        lz = z + rnd.choice([2.2, 5.0]) if floors > 1 else z + 2.0
        lx = fx + face * 0.6
        objs.append(J.box("k_line", (lx, y, lz), (0.01, d * 0.9, 0.01), flat("k_linem", (30, 30, 30), 0.5)))
        cols = [(150, 40, 40), (40, 70, 140), (190, 170, 60), (60, 120, 70), (200, 196, 186), (120, 60, 120), (30, 30, 34), (190, 110, 60)]
        k = -d * 0.42
        while k < d * 0.42:
            cw = rnd.uniform(0.3, 0.6)
            objs.append(J.box("k_cloth", (lx, y + k + cw / 2, lz - 0.3), (0.02, cw, rnd.uniform(0.4, 0.7)), flat("k_c%d" % (int(k * 10) % 8), rnd.choice(cols), 0.9)))
            k += cw + rnd.uniform(0.05, 0.2)
    if stilt > 0:
        wood = flat("k_stilt", (70, 56, 42), 0.85)
        for px in (x + face * (w / 2 - 0.3), x + face * (w / 2 - 1.6)):
            for py in (y - d / 2 + 0.3, y + d / 2 - 0.3):
                objs.append(J.box("k_pile", (px, py, z - stilt / 2), (0.14, 0.14, stilt + 0.2), wood))
    if coll:
        for o in objs:
            for c in o.users_collection:
                c.objects.unlink(o)
            coll.objects.link(o)
    return objs


def row(x_edge, face, y0, y1, rnd, depth_rows=4, over=0.0, z=0.0, stilt=0.0, gaps=()):
    """houses along a river bank: first row facing the river (face), more rows behind it. x_edge = bank line.
    gaps: list of (row, ya, yb) left open. Returns [(row, y_center, [objects])]."""
    out = []
    for r in range(depth_rows):
        y = y0
        while y < y1:
            d = rnd.uniform(3.2, 5.5); w = rnd.uniform(6.9, 7.3)
            fl = rnd.choice((1, 2, 2, 2, 3, 3)) if r == 0 else rnd.choice((1, 2, 2, 3))
            xc = x_edge - face * (w / 2 + r * 7.25) + (face * over if r == 0 else 0)
            st = stilt if (r == 0 and over > 0) else 0.0
            if not any(gr == r and ya - d < y < yb for gr, ya, yb in gaps):
                objs = house(xc, y + d / 2, w, d - 0.15, fl, rnd, face=face, z=z, stilt=st)
                out.append((r, y + d / 2, xc, objs))
            y += d + rnd.uniform(0.0, 0.6)
    return out
