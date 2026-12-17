"""#14 Lapindo props: villagers (2006), workers, crawler crane + chained concrete balls (2007), gas-pipe fire (ILUSTRASI),
dredger + pipeline to Kali Porong with the grey outflow."""
import math, random
import bpy, bmesh
from mathutils import Vector
import jkt_lib as J
import tl14 as T
from world14 import flat, to_col, key_series, vis_keys, socket_keys, lin, mud_z, _attach, in_slice

fr = T.fr
TONE = (0.28, 0.16, 0.095)


# ------------------------------------------------------------------ people
def warga_man(name, seed, col, **kw):
    import mh_human as H
    rnd = random.Random(seed)
    sh = rnd.choice([(0.42, 0.40, 0.36), (0.18, 0.24, 0.34), (0.40, 0.30, 0.20), (0.22, 0.26, 0.20), (0.36, 0.14, 0.12), (0.30, 0.30, 0.30)])
    arm, parts = H.build_person(name, age=rnd.randint(18, 60), weight=rnd.uniform(0.3, 0.55), muscle=0.6,
                                tone=(TONE[0] + rnd.uniform(-0.03, 0.02), TONE[1], TONE[2]), height=rnd.uniform(1.60, 1.70),
                                outfit="checked" if rnd.random() < 0.4 else "shirt", shirt_color=sh,
                                trouser_color=rnd.choice([(0.06, 0.06, 0.06), (0.12, 0.11, 0.09), (0.08, 0.09, 0.12)]),
                                tie=False, hair="black", peci=rnd.random() < 0.4, collection=col, **kw)
    if rnd.random() < 0.4:
        import people08 as P8
        before = set(bpy.data.objects)
        P8.sarung(arm, base=rnd.choice([(0.22, 0.16, 0.30), (0.10, 0.20, 0.30), (0.30, 0.12, 0.10), (0.14, 0.22, 0.14)]))
        extra = [o for o in bpy.data.objects if o not in before]
        for e in extra:
            e.name = name + "_" + e.name
        to_col(extra, col); parts = list(parts) + extra
    return arm, parts


def warga_woman(name, seed, col, **kw):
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


def worker(name, seed, col, **kw):
    import mh_human as H
    rnd = random.Random(seed)
    return H.build_person(name, age=rnd.randint(22, 50), weight=rnd.uniform(0.35, 0.55), muscle=0.7,
                          tone=(TONE[0] + rnd.uniform(-0.03, 0.02), TONE[1], TONE[2]), height=rnd.uniform(1.62, 1.72),
                          outfit="shirt", shirt_color=rnd.choice([(0.55, 0.22, 0.06), (0.18, 0.26, 0.40), (0.50, 0.42, 0.10)]),
                          trouser_color=(0.10, 0.10, 0.12), tie=False, hair="black", peci=False,
                          cap=(0.62, 0.42, 0.06), collection=col, **kw)


_LIBS = {}


def crowd(col, kind, spots, seed=1, slice_ob=None):
    """frozen people instanced at spots [(x, y, z, rot_z)]. kind 'warga' or 'worker'."""
    import people as P
    if kind not in _LIBS:
        ks = []
        for s in range(8):
            if kind == "worker":
                ks.append(lambda n, c, s=s: worker(n, 900 + s, c))
            elif s % 3 == 1:
                ks.append(lambda n, c, s=s: warga_woman(n, 300 + s, c))
            else:
                ks.append(lambda n, c, s=s: warga_man(n, 100 + s, c))
        _LIBS[kind] = P.crowd_lib(ks, prefix=kind[:2])
    rnd = random.Random(seed)
    out = []
    for x, y, z, r in spots:
        e = P.place(_LIBS[kind], (x, y, z), r, rnd, col)
        if slice_ob is not None and in_slice(x, y):
            _attach(e, slice_ob)
        out.append(e)
    return out


# ------------------------------------------------------------------ crane + concrete balls (2007)
BOOM_TIP = None


def crane(col):
    """crawler crane on a gravel pad at the west lip of the vent; lattice boom reaching over the vent centre."""
    global BOOM_TIP
    cx, cy = T.CRANE
    z0 = 13.2
    root = bpy.data.objects.new("crane", None); bpy.context.scene.collection.objects.link(root)
    yel = flat("crane_yel", (176, 136, 40), 0.45, 0.2)
    dark = flat("crane_dark", (40, 40, 42), 0.6, 0.3)
    objs = [J.box("pad", (cx - 4, cy, z0 - 0.6), (34, 30, 1.6), flat("pad_gravel", (118, 112, 100), 0.95))]
    for s in (-1, 1):
        objs.append(J.box("track", (cx, cy + s * 2.2, z0 + 0.6), (7.0, 1.0, 1.2), dark))
    objs.append(J.box("body", (cx - 0.8, cy, z0 + 2.2), (6.0, 3.6, 2.2), yel))
    objs.append(J.box("cab", (cx + 1.6, cy - 1.2, z0 + 3.6), (1.8, 1.2, 1.6), flat("crane_glass", (40, 50, 56), 0.2)))
    objs.append(J.box("cwt", (cx - 4.2, cy, z0 + 2.6), (1.4, 3.4, 2.0), dark))
    piv = Vector((cx + 2.4, cy, z0 + 3.2))
    tip = Vector((-1.0, 0.0, 0.0))
    reach = (tip.xy - piv.xy).length
    L_ = 46.0
    tip.z = piv.z + math.sqrt(L_ * L_ - reach * reach)
    BOOM_TIP = tip
    ax = (tip - piv).normalized()
    side = ax.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(ax).normalized()
    chords = []
    for a in (-1, 1):
        for b in (-1, 1):
            off0 = side * a * 0.8 + up * b * 0.8
            off1 = side * a * 0.3 + up * b * 0.3
            p0, p1 = piv + off0, tip + off1
            o = J.cyl("chord", (p0 + p1) / 2, 0.08, (p1 - p0).length, yel, 6)
            o.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler(); chords.append(o)
    for k in range(1, 24):
        t = k / 24
        p = piv.lerp(tip, t); w = 0.8 + (0.3 - 0.8) * t
        a = p + side * w + up * w; b = p - side * w - up * w
        o = J.cyl("lace", (a + b) / 2, 0.04, (b - a).length, yel, 4)
        o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler(); chords.append(o)
    objs += chords
    for o in objs:
        _attach(o, root)
    to_col(objs + [root], col)
    return root


def balls(col):
    """3 drops of 4 chained concrete balls (70 kg ~ 0.38 m diameter) lowered from the boom tip into the vent."""
    con = flat("concrete_ball", (150, 146, 138), 0.85)
    steel = flat("chain", (60, 58, 56), 0.4, 0.8)
    cable = flat("cable", (30, 30, 30), 0.5, 0.6)
    tip = BOOM_TIP
    surf = mud_z("S4", 0.0)
    objs = []
    drops = [(39.0, 41.6), (41.0, 43.4), (42.6, 44.8)]
    for i, (a, b) in enumerate(drops):
        g = bpy.data.objects.new(f"balls{i}", None); bpy.context.scene.collection.objects.link(g)
        g.location = (tip.x + 0.0, tip.y + (i - 1) * 0.0, tip.z - 6.0)
        parts = []
        for k, (dx, dy) in enumerate(((-0.25, -0.25), (0.25, -0.25), (0.25, 0.25), (-0.25, 0.25))):
            s = J.cyl("ball", (dx, dy, -1.2), 0.19, 0.38, con, 16)
            bpy.ops.object.select_all(action="DESELECT")
            # make it a sphere: subdivide + cast
            m = s.modifiers.new("cast", "CAST"); m.factor = 1.0; m.cast_type = "SPHERE"
            sd = s.modifiers.new("sub", "SUBSURF"); sd.levels = 2; sd.render_levels = 2
            parts.append(s)
            c = J.cyl("chain", (dx / 2, dy / 2, -0.6), 0.02, 1.25, steel, 6)
            c.rotation_euler = Vector((dx, dy, 1.0)).normalized().to_track_quat("Z", "Y").to_euler()
            parts.append(c)
        hook = J.box("hook", (0, 0, 0), (0.25, 0.25, 0.35), steel); parts.append(hook)
        for p in parts:
            _attach(p, g)
        # cable from tip down to the hook: a cylinder scaled in z, kept between tip and hook
        cb = J.cyl(f"cable{i}", (tip.x, tip.y, tip.z - 3.0), 0.03, 1.0, cable, 6)
        z_hi, z_lo = tip.z - 6.0, surf - 4.0
        key_series(g, "location", [(0, z_hi), (a, z_hi), (b, z_lo)], index=2)
        for t, zz in ((0, z_hi), (a, z_hi), (b, z_lo)):
            L_ = tip.z - zz
            cb.location.z = tip.z - L_ / 2; cb.scale = (1, 1, L_)
            cb.keyframe_insert("location", index=2, frame=fr(t)); cb.keyframe_insert("scale", index=2, frame=fr(t))
        vis_keys(g, [(a - 0.6, b)]); vis_keys(cb, [(a - 0.6, b + 0.6)])
        for p in parts:
            vis_keys(p, [(a - 0.6, b)])
        objs += [g, cb] + parts
    to_col(objs, col)
    return objs


# ------------------------------------------------------------------ gas pipe fire (ILUSTRASI)
def fire(col, x=-336.0, y=-60.0):
    """burning gas on the ring dyke: one volume (dark smoke above, fire glow in its lower part), no cartoon flames."""
    z = 6.0
    sm = bpy.data.materials.new("smoke"); sm.use_nodes = True
    N, L = sm.node_tree.nodes, sm.node_tree.links
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED":
            N.remove(n)
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (*lin((44, 42, 40)), 1)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    socket_keys(mp.inputs["Location"], [(0, (0, 0, 0)), (T.END, (0.4, 0, -T.END * 0.16))])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.noise_dimensions = "4D"; nz2.inputs["Scale"].default_value = 3.0; nz2.inputs["Detail"].default_value = 6
    L.new(mp.outputs["Vector"], nz2.inputs["Vector"])
    socket_keys(nz2.inputs["W"], [(0, 0.0), (T.END, T.END * 0.6)])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cx = N.new("ShaderNodeCombineXYZ"); L.new(sep.outputs["X"], cx.inputs["X"]); L.new(sep.outputs["Y"], cx.inputs["Y"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(cx.outputs[0], ln.inputs[0])
    # allowed radius widens with height (plume), soft edge
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = -1; hz.inputs["From Max"].default_value = 1
    hz.inputs["To Min"].default_value = 0.12; hz.inputs["To Max"].default_value = 0.95
    L.new(sep.outputs["Z"], hz.inputs["Value"])
    ratio = N.new("ShaderNodeMath"); ratio.operation = "DIVIDE"; L.new(ln.outputs["Value"], ratio.inputs[0]); L.new(hz.outputs["Result"], ratio.inputs[1])
    soft = N.new("ShaderNodeMapRange"); soft.inputs["From Min"].default_value = 1.0; soft.inputs["From Max"].default_value = 0.35
    L.new(ratio.outputs[0], soft.inputs["Value"])
    d1 = N.new("ShaderNodeMapRange"); d1.inputs["From Min"].default_value = 0.38; d1.inputs["From Max"].default_value = 0.72
    L.new(nz2.outputs["Fac"], d1.inputs["Value"])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(d1.outputs["Result"], m1.inputs[0]); L.new(soft.outputs["Result"], m1.inputs[1])
    top = N.new("ShaderNodeMapRange"); top.inputs["From Min"].default_value = 1.0; top.inputs["From Max"].default_value = 0.6
    L.new(sep.outputs["Z"], top.inputs["Value"])
    m1b = N.new("ShaderNodeMath"); m1b.operation = "MULTIPLY"; L.new(m1.outputs[0], m1b.inputs[0]); L.new(top.outputs["Result"], m1b.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = 0.09; L.new(m1b.outputs[0], m2.inputs[0])
    L.new(m2.outputs[0], pv.inputs["Density"])
    # fire glow: bottom 15 % of the domain, flickering
    low = N.new("ShaderNodeMapRange"); low.inputs["From Min"].default_value = -0.72; low.inputs["From Max"].default_value = -0.95
    L.new(sep.outputs["Z"], low.inputs["Value"])
    fe = N.new("ShaderNodeMath"); fe.operation = "MULTIPLY"; L.new(low.outputs["Result"], fe.inputs[0]); L.new(m1.outputs[0], fe.inputs[1])
    fe2 = N.new("ShaderNodeMath"); fe2.operation = "MULTIPLY"; fe2.inputs[1].default_value = 14.0; L.new(fe.outputs[0], fe2.inputs[0])
    pv.inputs["Emission Color"].default_value = (*lin((240, 120, 36)), 1)
    L.new(fe2.outputs[0], pv.inputs["Emission Strength"])
    L.new(pv.outputs[0], N["Material Output"].inputs["Volume"])
    smo = J.cyl("smoke", (x - 25, y, z + 80), 1.0, 2.0, sm, 32); smo.scale = (60, 60, 82); smo.rotation_euler = (0, -0.22, 0)
    scorch = J.cyl("scorch", (x, y, z + 0.08), 18, 0.1, flat("scorch", (36, 32, 28), 0.95), 24)
    objs = [smo, scorch]
    for o in objs:
        vis_keys(o, [T.T_FIRE])
    to_col(objs, col)
    return objs


# ------------------------------------------------------------------ dredger + pipeline + outflow
def dredger(col, x=260.0, y=-960.0):
    zs = mud_z("S5", math.hypot(x, y))
    root = bpy.data.objects.new("dredger", None); bpy.context.scene.collection.objects.link(root)
    root.location = (x, y, zs)
    hull = flat("dr_hull", (150, 60, 40), 0.55, 0.2); white = flat("dr_cabin", (166, 162, 152), 0.6); dark = flat("dr_dark", (40, 40, 42), 0.5, 0.4)
    objs = [J.box("pont", (0, 0, 0.6), (9, 22, 1.6), hull), J.box("cab", (0, 4, 3.0), (5, 5, 3.2), white),
            J.box("roof", (0, 4, 4.75), (5.6, 5.6, 0.3), dark), J.box("ladder", (0, -14, 0.2), (1.6, 10, 1.0), dark),
            J.cyl("cutter", (0, -19.5, -0.4), 1.2, 2.0, flat("dr_cutter", (176, 136, 40), 0.5, 0.3), 16, (math.pi / 2, 0, 0)),
            J.box("spud", (2.5, 10, 4), (0.6, 0.6, 9), dark), J.box("spud2", (-2.5, 10, 4), (0.6, 0.6, 9), dark)]
    for o in objs:
        _attach(o, root)
    # pipeline: from the dredger stern south over the dyke crest to the river
    pipe = flat("pipe", (60, 60, 62), 0.4, 0.5)
    pts = [Vector((x, y + 12, zs + 0.8)), Vector((x, T.POND[2] + 20, zs + 0.8)), Vector((x, T.POND[2] - 6, 13.0)),
           Vector((x, T.POND[2] - 30, 2.0)), Vector((x, T.RIVER_Y + 95, 5.0)), Vector((x, T.RIVER_Y + 60, 1.0))]
    segs = []
    for a, b in zip(pts, pts[1:]):
        o = J.cyl("pipe", (a + b) / 2, 0.45, (b - a).length, pipe, 10)
        o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler(); segs.append(o)
    # grey plume on the river drifting east
    pm = bpy.data.materials.new("plume"); pm.use_nodes = True
    N, L = pm.node_tree.nodes, pm.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    socket_keys(mp.inputs["Location"], [(0, (0, 0, 0)), (T.END, (-T.END * 0.004, 0, 0))])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 4
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    fx = N.new("ShaderNodeMapRange"); fx.inputs["From Min"].default_value = -1; fx.inputs["From Max"].default_value = 1
    fx.inputs["To Min"].default_value = 1; fx.inputs["To Max"].default_value = 0.2
    L.new(sep.outputs["X"], fx.inputs["Value"])
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; L.new(nz.outputs["Fac"], mx.inputs[0]); L.new(fx.outputs["Result"], mx.inputs[1])
    cr = N.new("ShaderNodeMix"); cr.data_type = "RGBA"; L.new(mx.outputs[0], cr.inputs["Factor"])
    cr.inputs[6].default_value = (*lin((82, 80, 68)), 1); cr.inputs[7].default_value = (*lin((118, 116, 110)), 1)
    L.new(cr.outputs[2], b.inputs["Base Color"])
    plume = J.box("plume", (x + 900, T.RIVER_Y + 10, 0.15), (1900, 110, 0.02), pm)
    out = objs + segs + [root, plume]
    for o in segs + [plume] + objs:
        vis_keys(o, [(0, T.T_REWIND[0]), (T.T_DYKE[1] - 0.5, T.END + 1)])
    to_col(out, col)
    return root
