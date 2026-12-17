"""#15 Gambut effects (Cycles volumes): fire front flames + smoke, smouldering wisps, far plumes, the bucket's
water column + splash + steam. Colours kept off-white (rule 42): smoke grey-brown, flames orange (no white core)."""
import math, random
import bpy
import jkt_lib as J
import tl15 as T
from world15 import NB, lin, rgba, key_series, vis_keys, socket_keys, to_col

fr = T.fr


def vol_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED":
            N.remove(n)
    nb = NB(m)
    pv = N.new("ShaderNodeVolumePrincipled")
    m.node_tree.links.new(pv.outputs[0], nb.out().inputs["Volume"])
    return m, nb, pv


def plume_mat(name, color, dens, rise=0.12, scale=2.6, glow=0.0, lean=0.0, seed=0.0, top=0.55):
    """cylinder domain (object space -1..1): widening column, soft edge, fading at the top; optional orange glow
    at the base (fire below). Noise scrolls upward (rise, object units per second)."""
    m, nb, pv = vol_mat(name)
    pv.inputs["Color"].default_value = rgba(color)
    tc = nb.N.new("ShaderNodeTexCoord")
    o = tc.outputs["Object"]
    sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], o)
    X, Y, Z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    t = nb.value(name + "_t", [(0, seed), (T.END, seed + T.END)])
    v = nb.vec(X, Y, nb.math("SUBTRACT", Z, nb.math("MULTIPLY", t, rise)))
    n = nb.noise(v, scale, 6, 0.55, nb.math("MULTIPLY", t, 0.08))
    h = nb.mr(Z, -1, 1)                                   # 0 bottom .. 1 top
    xs = nb.math("SUBTRACT", X, nb.math("MULTIPLY", h, lean))
    rr = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", xs, xs), nb.math("MULTIPLY", Y, Y)))
    allow = nb.mr(h, 0, 1, 0.22, 0.95)
    soft = nb.mr(nb.math("DIVIDE", rr, allow), 1.0, 0.35)
    dn = nb.mr(n, 0.36, 0.7)
    topf = nb.mr(h, 1.0, top)
    bot = nb.mr(h, 0.0, 0.05)
    d = nb.math("MULTIPLY", nb.math("MULTIPLY", dn, soft), nb.math("MULTIPLY", topf, bot))
    dk = nb.value(name + "_k", [(0, dens)])
    nb.set(pv.inputs["Density"], nb.math("MULTIPLY", d, dk))
    if glow:
        low = nb.mr(h, 0.14, 0.0)
        g = nb.math("MULTIPLY", nb.math("MULTIPLY", low, dn), glow)
        pv.inputs["Emission Color"].default_value = rgba((240, 110, 30))
        nb.set(pv.inputs["Emission Strength"], g)
    return m, dk


def plume(col, name, loc, r, h, color=(96, 90, 82), dens=0.08, glow=0.0, lean=0.0, rise=0.1, scale=2.6, top=0.55,
          tilt=(0.0, 0.0)):
    m, dk = plume_mat(name, color, dens, rise=rise, scale=scale, glow=glow, lean=lean, seed=random.random() * 50, top=top)
    o = J.cyl(name, (loc[0], loc[1], loc[2] + h / 2), 1.0, 2.0, m, 24)
    o.scale = (r, r, h / 2); o.rotation_euler = (tilt[0], tilt[1], 0)
    to_col([o], col)
    return o, dk


def flame_mat():
    """one billowing flame per cylinder domain (object space -1..1): wide burning base, licking tongues that rise and
    break off, turbulence animated (4D noise, per-object seed). Orange-yellow at the base, deep orange at the tips,
    a little dark soot on top. Never white."""
    m, nb, pv = vol_mat("flame")
    tc = nb.N.new("ShaderNodeTexCoord")
    sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], tc.outputs["Object"])
    X, Y, Z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    oi = nb.N.new("ShaderNodeObjectInfo")
    seed = nb.math("MULTIPLY", oi.outputs["Random"], 100.0)
    t = nb.value("fl_t", [(0, 0.0), (T.END, T.END)])
    h = nb.mr(Z, -1, 1)                                               # 0 base .. 1 top
    w = nb.math("ADD", nb.math("MULTIPLY", t, 0.9), seed)
    # sideways sway growing with height
    sw = nb.mr(nb.noise(nb.vec(0.0, 0.0, nb.math("SUBTRACT", Z, nb.math("MULTIPLY", t, 1.2))), 1.2, 2, 0.5, w), 0.3, 0.7, -0.35, 0.35)
    xs = nb.math("ADD", X, nb.math("MULTIPLY", sw, h))
    # rising turbulence (scrolls upward fast)
    v = nb.vec(nb.math("MULTIPLY", xs, 1.3), nb.math("MULTIPLY", Y, 1.3), nb.math("SUBTRACT", nb.math("MULTIPLY", Z, 0.8), nb.math("MULTIPLY", t, 2.6)))
    n = nb.noise(v, 1.7, 7, 0.62, w)
    # body: wide at the base, narrowing with height, edge broken by the noise
    rr = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", xs, xs), nb.math("MULTIPLY", Y, Y)))
    allow = nb.math("ADD", nb.mr(h, 0.0, 1.0, 0.92, 0.12), nb.mr(n, 0.3, 0.7, -0.25, 0.25))
    body = nb.mr(nb.math("SUBTRACT", rr, allow), 0.08, -0.2)
    # tongues: threshold rises with height, so the top breaks into separate licks
    thr = nb.math("ADD", 0.34, nb.math("MULTIPLY", h, 0.42))
    tong = nb.math("MULTIPLY", nb.math("SUBTRACT", n, thr), 5.0, clamp=True)
    f = nb.math("MULTIPLY", nb.math("MULTIPLY", body, tong), nb.mr(h, 0.0, 0.04))
    # per-flame flicker of the whole flame
    flk = nb.mr(nb.noise(nb.vec(seed, 0.0, 0.0), 1.0, 1, 0.5, nb.math("MULTIPLY", t, 3.0)), 0.3, 0.7, 0.7, 1.15)
    on = nb.value("fl_on", [(0, 1.0), (T.T_DROP[0] + 0.8, 1.0), (T.T_DROP[1], 0.0)])
    fe = nb.math("MULTIPLY", nb.math("MULTIPLY", f, flk), on)
    ramp = nb.N.new("ShaderNodeValToRGB")
    E = ramp.color_ramp.elements
    E[0].position = 0.0; E[0].color = rgba((170, 34, 6))
    E[1].position = 0.55; E[1].color = rgba((232, 84, 16))
    e2 = E.new(1.0); e2.color = rgba((250, 128, 34))
    heat = nb.math("MULTIPLY", f, nb.mr(h, 0.85, 0.05))
    nb.set(ramp.inputs["Fac"], heat)
    nb.set(pv.inputs["Emission Color"], ramp.outputs["Color"])
    nb.set(pv.inputs["Emission Strength"], nb.math("MULTIPLY", fe, 6.0))
    # soot just above the tongues
    soot = nb.math("MULTIPLY", nb.math("MULTIPLY", nb.mr(h, 0.55, 0.95), nb.mr(n, 0.5, 0.7)), nb.mr(rr, 0.9, 0.3))
    pv.inputs["Color"].default_value = rgba((30, 26, 22))
    nb.set(pv.inputs["Density"], nb.math("MULTIPLY", nb.math("ADD", nb.math("MULTIPLY", fe, 0.4), nb.math("MULTIPLY", soot, nb.math("MULTIPLY", on, 0.25))), 1.0))
    return m


def front_flames(col):
    """'kobaran': many separate billowing flames of different sizes scattered in a band behind the fire front
    (burning ferns/shrubs 2-5 m, burning snags up to ~10 m), all moving with the front; out after the water drop."""
    m = flame_mat()
    rnd = random.Random(31)
    out = []
    x = -250.0
    while x < T.FOREST_X - 4:
        x += rnd.uniform(3.0, 7.0)
        if abs(x - T.CANAL_X) < 6.0:
            continue
        near = -70 < x < 20                                   # denser + bigger where the camera is (hook + site)
        for _ in range(rnd.randint(1, 3) if near else 1):
            r = rnd.random()
            if r < 0.6:
                hgt = rnd.uniform(1.8, 3.6); rad = hgt * rnd.uniform(0.45, 0.65)
            elif r < 0.9:
                hgt = rnd.uniform(3.8, 6.0); rad = hgt * rnd.uniform(0.38, 0.5)
            else:
                hgt = rnd.uniform(7.0, 11.0); rad = hgt * rnd.uniform(0.28, 0.36)
            dy = rnd.uniform(0.0, 4.0) if rnd.random() < 0.6 else rnd.uniform(4.0, 16.0)
            xx = x + rnd.uniform(-2.0, 2.0)
            o = J.cyl("flame", (xx, 0.0, hgt / 2 - 0.3), 1.0, 2.0, m, 16)
            o.scale = (rad, rad, hgt / 2)
            o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
            key_series(o, "location", [(t_, max(y, 0.8) + dy) for t_, y in T.FRONT_KEYS], index=1)
            vis_keys(o, [(0, T.T_DROP[1] + 0.2)])
            out.append(o)
    # the fire reaching the wall right above the ignition point (seen from the trench)
    for k in range(7):
        hgt = rnd.uniform(2.4, 5.0); rad = hgt * rnd.uniform(0.4, 0.55)
        xx = T.IGN_X - 7.0 + k * 2.2 + rnd.uniform(-0.6, 0.6); dy = rnd.uniform(1.2, 5.0)
        o = J.cyl("flame_edge", (xx, 0.0, hgt / 2 - 0.3), 1.0, 2.0, m, 16)
        o.scale = (rad, rad, hgt / 2); o.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
        key_series(o, "location", [(t_, max(y, 0.8) + dy) for t_, y in T.FRONT_KEYS], index=1)
        vis_keys(o, [(0, T.T_DROP[1] + 0.2)])
        out.append(o)
    # warm light from the fire onto smoke, ground and the trench wall (moves with the front)
    for i, x in enumerate([-70, -46, -15, 10, 34]):
        ld = bpy.data.lights.new(f"firel{i}", "POINT"); ld.energy = 700.0; ld.color = (1.0, 0.45, 0.14)
        ld.shadow_soft_size = 3.0
        try:
            ld.volume_factor = 0.0
        except Exception:
            pass
        lo = bpy.data.objects.new(f"firel{i}", ld); lo.location = (x, 0, 2.5)
        bpy.context.scene.collection.objects.link(lo)
        key_series(lo, "location", [(t_, y + 4.0) for t_, y in T.FRONT_KEYS], index=1)
        key_series(ld, "energy", [(0, 700.0), (T.T_DROP[0] + 0.8, 700.0), (T.T_DROP[1], 0.0)])
        out.append(lo)
    to_col(out, col)
    print("flames", len(out), flush=True)
    return out


def front_smoke(col):
    """smoke columns along the front (moving with it), leaning north with the wind; dense low, thinning upward.
    Separate cylinders (no box edges). Thinned after the water drop."""
    rnd = random.Random(12)
    out = []
    xs = [x for x in range(-250, -70, 24)] + [x for x in range(-70, 44, 11)]
    xs = [x for x in xs if abs(x - T.CANAL_X) > 8]
    for i, x in enumerate(xs):
        x2 = x + rnd.uniform(-5, 5)
        h = rnd.uniform(40, 70); r = rnd.uniform(9, 15)
        o, dk = plume(col, f"fsm{i}", (x2, 0, -1.0), r, h, color=(70, 66, 60), dens=0.14, glow=0.0, lean=0.9,
                      rise=0.16, scale=2.2, top=0.45)
        dy = rnd.uniform(14.0, 30.0)
        key_series(o, "location", [(t_, max(y, 0.8) + dy) for t_, y in T.FRONT_KEYS], index=1)
        o.rotation_euler = (0, math.radians(12), math.radians(90))      # object +x (lean) -> world +y (north)
        socket_keys(dk, [(0, 0.14), (T.T_DROP[1], 0.14), (T.T_DROP[1] + 5, 0.0)])
        out.append(o)
    return out


def smoulder(col):
    """thin smoke wisps rising from the burnt peat (appear after the front passes); the 'smoke elsewhere' wisp."""
    rnd = random.Random(33)
    out = []
    spots = [(rnd.uniform(-180, 40), rnd.uniform(40, 300)) for _ in range(16)]
    spots += [(-60, 232), (-30, 250), (-8, 238), (-95, 260), (-45, 270), (8, 262)]       # hook / months later
    for i, (x, y) in enumerate(spots):
        if abs(x - T.CANAL_X) < 7:
            continue
        o, dk = plume(col, f"wisp{i}", (x, y, -0.5), rnd.uniform(1.6, 3.2), rnd.uniform(10, 18), color=(104, 98, 90),
                      dens=0.10, rise=0.12, scale=1.8, lean=rnd.uniform(0.0, 0.5), top=0.4)
        tb = T.front_time(y) or 0.0
        vis_keys(o, [(tb + 2.0, T.END + 1)])
        out.append(o)
    o, dk = plume(col, "smoke2", (T.SMOKE2[0], T.SMOKE2[1], -0.4), 2.2, 16, color=(104, 98, 90), dens=0.0, rise=0.14,
                  scale=1.8, lean=0.3, top=0.4)
    socket_keys(dk, [(0, 0.0), (T.T_SMOKE2[0], 0.0), (T.T_SMOKE2[0] + 2.5, 0.13), (T.T_REWET[0], 0.13), (T.T_REWET[1] + 2, 0.0)])
    out.append(o)
    return out


def far_plumes(col):
    """other fires far away (2-9 km): tall leaning grey-brown plumes; bottom glow faint."""
    rnd = random.Random(44)
    out = []
    for i, (x, y) in enumerate([(-2600, 3400), (2900, 4200), (-5200, 1400), (4800, -1200), (-1800, -4300), (900, 7600),
                                (-7600, 5200), (6800, 3000)]):
        h = rnd.uniform(700, 1300)
        o, dk = plume(col, f"far{i}", (x, y, -20), rnd.uniform(120, 220), h, color=(112, 104, 94), dens=0.006,
                      glow=0.0, lean=rnd.uniform(0.6, 1.2), rise=0.02, scale=2.2, top=0.5)
        o.rotation_euler = (0, 0, math.atan2(1, 0.3))     # lean towards the north-east (wind)
        out.append(o)
    return out


def water_drop(col):
    """bucket release over HELI_DROP: a falling column that breaks up, a low splash cloud, then grey steam."""
    m, nb, pv = vol_mat("drop")
    pv.inputs["Color"].default_value = rgba((150, 160, 162))
    tc = nb.N.new("ShaderNodeTexCoord")
    sp = nb.N.new("ShaderNodeSeparateXYZ"); nb.set(sp.inputs[0], tc.outputs["Object"])
    X, Y, Z = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    t = nb.value("dr_t", [(0, 0.0), (T.END, T.END)])
    v = nb.vec(X, Y, nb.math("ADD", Z, nb.math("MULTIPLY", t, 3.0)))
    n = nb.noise(v, 3.5, 5, 0.6)
    h = nb.mr(Z, -1, 1)
    rr = nb.math("SQRT", nb.math("ADD", nb.math("MULTIPLY", X, X), nb.math("MULTIPLY", Y, Y)))
    allow = nb.mr(h, 0, 1, 1.0, 0.35)                     # spreads as it falls
    soft = nb.mr(nb.math("DIVIDE", rr, allow), 1.0, 0.5)
    d = nb.math("MULTIPLY", nb.mr(n, 0.4, 0.62), soft)
    nb.set(pv.inputs["Density"], nb.math("MULTIPLY", d, 1.2))
    x, y = T.HELI_DROP
    ztop = 26.0
    o = J.cyl("drop", (x, y, ztop), 1.0, 2.0, m, 24)
    # column grows down from the bucket, then the tail falls away
    t0, t1 = T.T_DROP
    keys_loc = [(0, ztop), (t0, ztop), (t0 + 0.9, ztop / 2), (t1, ztop / 2), (t1 + 0.9, 1.0)]
    keys_sc = [(0, 0.05), (t0, 0.05), (t0 + 0.9, ztop / 2), (t1, ztop / 2), (t1 + 0.9, 0.5)]
    key_series(o, "location", keys_loc, index=2)
    key_series(o, "scale", keys_sc, index=2)
    o.scale.x = o.scale.y = 4.5
    vis_keys(o, [(t0, t1 + 1.0)])
    splash, dk = plume(col, "splash", (x, y, -0.5), 16, 7, color=(140, 146, 146), dens=0.0, rise=0.3, scale=1.4, top=0.2)
    socket_keys(dk, [(0, 0.0), (t0 + 0.8, 0.0), (t0 + 1.4, 0.25), (t1 + 0.6, 0.18), (t1 + 2.5, 0.0)])
    steam, dk2 = plume(col, "steam", (x + 2, y + 4, -0.5), 9, 22, color=(128, 126, 120), dens=0.0, rise=0.18, scale=1.6,
                       lean=0.4, top=0.35)
    socket_keys(dk2, [(0, 0.0), (t1, 0.0), (t1 + 1.5, 0.08), (t1 + 6.0, 0.03), (t1 + 10.0, 0.0)])
    to_col([o], col)
    return o
