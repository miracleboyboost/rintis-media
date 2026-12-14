"""Seated stone colossus of Ramses II (Abu Simbel style), built from the MakeHuman body as data.
Result: one static mesh (body+kilt+nemes+crown+beard+throne), voxel-remeshed, ~20 m tall, facing -Y."""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Vector
import mh_human as H
import people08 as P8


def _wrist(arm, s):
    bpy.context.view_layer.update()
    return np.array(arm.matrix_world @ arm.pose.bones["wrist." + s].head)


def _best_axis(arm, bone, probe, score, deg=25):
    best = None
    for ax in range(3):
        for sg in (-1, 1):
            r = [0, 0, 0]; r[ax] = sg * deg
            H.pose(arm, {bone: tuple(r)})
            v = score(probe())
            if best is None or v > best[0]:
                best = (v, ax, sg)
            H.pose(arm, {bone: (0, 0, 0)})
    return best[1], best[2]


def seated_pose(arm):
    """throne pose: thighs horizontal, shins vertical, upper arms down, forearms forward on the thighs."""
    ax, sg = P8._leg_axis(arm)
    for s in "LR":
        r = [0, 0, 0]; r[ax] = sg * 88; H.pose(arm, {"upperleg01." + s: tuple(r)})
        k = [0, 0, 0]; k[ax] = -sg * 90; H.pose(arm, {"lowerleg01." + s: tuple(k)})
    bpy.context.view_layer.update()
    import people as P
    pb = arm.pose.bones
    for s in "LR":
        kn = Vector(arm.matrix_world @ pb["lowerleg01." + s].head)
        hp = Vector(arm.matrix_world @ pb["upperleg01." + s].head)
        sh = Vector(arm.matrix_world @ pb["upperarm01." + s].head)
        # palm flat on the thigh just behind the knee (Abu Simbel colossi)
        tgt = hp.lerp(kn, 0.78) + Vector((0, 0, 0.085))
        sx = 1 if sh.x > 0 else -1
        P.reach(arm, s, tgt, pole=sh + Vector((sx * 0.15, 0.5, -0.35)))
    bpy.context.view_layer.update()


def build_body(name="ram"):
    arm, parts = H.build_person(name, age=30, weight=0.55, muscle=0.95, tone=(0.5, 0.4, 0.3), height=1.75,
                                outfit="shirt", tie=False, hair="black")
    body = [p for p in parts if p.name == name + "_body"][0]
    for p in parts:
        if p is not body:
            bpy.data.objects.remove(p, do_unlink=True)
    seated_pose(arm)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
    me.transform(body.matrix_world)
    # landmarks in world space (metres, human scale)
    pb = arm.pose.bones
    L = {}
    for k, b in (("head", "head"), ("neck", "neck01"), ("hipL", "upperleg01.L"), ("hipR", "upperleg01.R"),
                 ("kneeL", "lowerleg01.L"), ("kneeR", "lowerleg01.R"), ("footL", "foot.L"), ("footR", "foot.R"),
                 ("shL", "upperarm01.L"), ("shR", "upperarm01.R"), ("wrL", "wrist.L"), ("wrR", "wrist.R")):
        L[k] = Vector(arm.matrix_world @ pb[b].head)
    L["head_tail"] = Vector(arm.matrix_world @ pb["head"].tail)
    co = np.array([v.co[:] for v in me.vertices])
    hxx = (L["shL"].x + L["shR"].x) / 2
    hv = co[co[:, 2] > L["neck"].z + 0.05]
    L["hx"] = hxx
    L["face_y"] = float(hv[:, 1].min()); L["back_y"] = float(hv[:, 1].max())
    L["top_z"] = float(hv[:, 2].max()); L["hw"] = float(np.abs(hv[:, 0] - hxx).max())
    fr = hv[(np.abs(hv[:, 0] - hxx) < 0.025) & (hv[:, 1] < L["face_y"] + 0.05)]
    L["chin_z"] = float(fr[:, 2].min())
    ch = co[(co[:, 2] > L["neck"].z - 0.30) & (co[:, 2] < L["neck"].z - 0.08) & (np.abs(co[:, 0] - hxx) < 0.12)]
    L["chest_y"] = float(ch[:, 1].min())
    bpy.data.objects.remove(body, do_unlink=True)
    bpy.data.objects.remove(arm, do_unlink=True)
    return me, L


def _ob(name, me, col):
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o


def _loft(name, rings, col, close=True):
    """rings: list of lists of (x,y,z) with equal length; skins them into a closed tube."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if close:
        bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return _ob(name, me, col)


def _ellipse(cx, cy, z, rx, ry, n=24, front_flat=0.0):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = math.cos(a) * rx, math.sin(a) * ry
        out.append((cx + x, cy + y, z))
    return out


def regalia(L, col):
    """nemes headcloth, double crown (pschent), false beard, shendyt kilt, throne. Human-scale metres."""
    obs = []
    hx = L["hx"]; fy, by_, tz, hw, cz = L["face_y"], L["back_y"], L["top_z"], L["hw"], L["chin_z"]
    cy = (fy + by_) / 2 + 0.005
    brow = cz + 0.63 * (tz - cz)

    def ring(z, rx, yf, yb, n=32, p=2.0, clamp=None):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s_ = math.cos(a), math.sin(a)
            x = math.copysign(abs(c) ** (2 / p), c) * rx
            yy = math.copysign(abs(s_) ** (2 / p), s_)
            y = cy + yy * (cy - yf) if yy < 0 else cy + yy * (yb - cy)
            if clamp is not None and y < clamp and abs(x) < hw + 0.004:
                y = clamp
            out.append((hx + x, y, z))
        return out
    # nemes: striped royal headcloth; tight band over the brow, wide flaps behind the cheeks down to the shoulders
    sh_z = L["neck"].z - 0.07
    rings = [ring(sh_z - 0.02, 0.215, fy + 0.085, by_ + 0.03, p=3.5, clamp=fy + 0.085),
             ring(cz - 0.02, 0.165, fy + 0.07, by_ + 0.025, p=3.0, clamp=fy + 0.065),
             ring(cz + 0.45 * (brow - cz), hw + 0.03, fy + 0.05, by_ + 0.02, p=2.4, clamp=fy + 0.05),
             ring(brow - 0.005, hw + 0.02, fy + 0.03, by_ + 0.018, p=2.2, clamp=fy + 0.03),
             ring(brow + 0.012, hw + 0.02, fy + 0.012, by_ + 0.018, p=2.2),
             ring(tz - 0.02, hw - 0.005, fy + 0.035, by_ - 0.005, p=2.0),
             ring(tz + 0.012, hw * 0.45, fy + 0.07, by_ - 0.04, p=2.0)]
    obs.append(_loft("nemes", rings, col))
    # lappets hanging on the chest in front of the shoulders
    for sx in (-1, 1):
        x = hx + sx * (hw + 0.035)
        rr = []
        for z, w in ((cz + 0.02, 0.022), (sh_z - 0.02, 0.026), (sh_z - 0.15, 0.03)):
            y0 = min(L["chest_y"] - 0.012, fy + 0.07) if z < sh_z else fy + 0.06
            rr.append([(x - w, y0, z), (x + w, y0, z), (x + w, y0 + 0.05, z), (x - w, y0 + 0.05, z)])
        obs.append(_loft(f"lappet{sx}", rr, col))
    # double crown: red crown (cylinder flaring up) with the white crown bulb rising from it
    zc = tz - 0.005
    obs.append(_loft("red_crown", [ring(z, r, cy - r * 1.02, cy + r * 1.02, n=28) for z, r in
                                    ((zc - 0.01, hw * 0.75), (zc + 0.07, hw * 0.86), (zc + 0.08, hw * 0.86))], col))
    obs.append(_loft("white_crown", [ring(z, r, cy - r, cy + r, n=28) for z, r in
                                      ((zc + 0.075, hw * 0.62), (zc + 0.13, hw * 0.58), (zc + 0.19, hw * 0.46),
                                       (zc + 0.225, hw * 0.30), (zc + 0.24, hw * 0.12))], col))
    # false beard
    yb0 = fy + 0.03
    obs.append(_loft("beard", [[(hx - w, yb0 - d, z), (hx + w, yb0 - d, z), (hx + w, yb0 + 0.035, z), (hx - w, yb0 + 0.035, z)]
                               for z, w, d in ((cz + 0.015, 0.02, 0.0), (cz - 0.085, 0.019, 0.012))], col))
    # shendyt kilt: wrap from waist over the thighs
    hipz = (L["hipL"].z + L["hipR"].z) / 2
    kz = (L["kneeL"].z + L["kneeR"].z) / 2
    ky = min(L["kneeL"].y, L["kneeR"].y)
    wx = abs(L["hipL"].x - L["hipR"].x) / 2 + 0.11
    wx = abs(L["hipL"].x - L["hipR"].x) / 2 + 0.085
    rings = []
    for t in np.linspace(0, 1, 6):
        y0 = L["hipL"].y + 0.10 + (ky + 0.03 - L["hipL"].y - 0.10) * t
        w = wx * (1 - 0.10 * t)
        rings.append([(-w + L["hx"], y0, hipz - 0.10), (w + L["hx"], y0, hipz - 0.10),
                      (w + L["hx"], y0, hipz + 0.075), (-w + L["hx"], y0, hipz + 0.075)])
    obs.append(_loft("kilt", rings, col))
    # throne block behind and under the figure
    fz = min(L["footL"].z, L["footR"].z)
    by = L["hipL"].y + 0.22
    seat = hipz - 0.08
    me = bpy.data.meshes.new("throne"); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    y0, y1 = ky + 0.10, L["hipL"].y + 0.40
    for v in bm.verts:
        v.co.x *= 0.62
        v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0)
        v.co.z = fz - 0.05 + (v.co.z + 0.5) * (seat - fz + 0.05)
    bm.to_mesh(me); bm.free(); obs.append(_ob("throne", me, col))
    # footstool slab
    me = bpy.data.meshes.new("plinth"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 0.66; v.co.y = ky - 0.30 + (v.co.y + 0.5) * (L["hipL"].y + 0.45 - ky + 0.30); v.co.z = fz - 0.12 + (v.co.z + 0.5) * 0.08
    bm.to_mesh(me); bm.free(); obs.append(_ob("plinth", me, col))
    return obs


def build(name="colossus", height=20.0, voxel=0.0042, col=None, broken=False):
    """returns a single mesh object with origin at the front-centre of the plinth base, facing -Y, `height` m tall."""
    col = col or bpy.context.scene.collection
    me, L = build_body(name + "_h")
    hb = L["hipL"].y + 0.40
    body = _ob(name + "_b", me, col)
    parts = [body] + regalia(L, col)
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for p in parts:
        m2 = bpy.data.meshes.new_from_object(p.evaluated_get(dg)); m2.transform(p.matrix_world)
        bm.from_mesh(m2); bpy.data.meshes.remove(m2)
    for p in parts:
        bpy.data.objects.remove(p, do_unlink=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = _ob(name, me, col)
    # remesh into one solid stone volume (merges cloth/regalia with the body, softens fingers like weathered stone)
    rm = ob.modifiers.new("rm", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = voxel; rm.adaptivity = 0.0
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="rm")
    # scale: total height -> `height`
    zs = [v.co.z for v in ob.data.vertices]
    zmin, zmax = min(zs), max(zs)
    ys = [v.co.y for v in ob.data.vertices]
    s = height / (zmax - zmin)
    ymin = min(ys)
    for v in ob.data.vertices:
        v.co = Vector(((v.co.x) * s, (v.co.y - ymin) * s, (v.co.z - zmin) * s))
    for p in ob.data.polygons:
        p.use_smooth = True
    ob["back_y"] = (hb - ymin) * s
    ob["neck_z"] = (L["neck"].z - zmin) * s
    ob["chin_z"] = (L["chin_z"] - zmin) * s
    ob["face_y"] = (L["face_y"] - ymin) * s
    ob["hx"] = L["hx"] * s
    return ob


def split(me, plane_co, plane_no, keep_above, rough=True):
    """cut a copy of mesh `me` by a plane and cap it; keep the side above (along plane_no) or below."""
    m2 = me.copy()
    bm = bmesh.new(); bm.from_mesh(m2)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=plane_co, plane_no=plane_no,
                           clear_outer=keep_above is False, clear_inner=keep_above is True)
    edges = [e for e in bm.edges if e.is_boundary]
    if edges and not rough:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    elif edges:
        cap = bmesh.ops.holes_fill(bm, edges=edges, sides=0)["faces"]
        cap = bmesh.ops.triangulate(bm, faces=cap)["faces"]
        # break surface: subdivide the cap and push its inner vertices in and out (broken stone, not a saw cut)
        ed = list({e for f in cap for e in f.edges})
        bmesh.ops.subdivide_edges(bm, edges=ed, cuts=2, use_grid_fill=True)
        rnd = random.Random(3)
        n = Vector(plane_no).normalized()
        from mathutils import noise
        for v in bm.verts:
            if abs((v.co - Vector(plane_co)).dot(n)) < 0.02 and not v.is_boundary:
                if all(abs((f.calc_center_median() - Vector(plane_co)).dot(n)) < 0.05 for f in v.link_faces):
                    v.co += n * (0.9 * noise.noise(v.co * 0.35) + rnd.uniform(-0.15, 0.15))
    bm.to_mesh(m2); bm.free()
    return m2
