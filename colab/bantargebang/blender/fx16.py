"""#16 Bantargebang effects (Cycles volumes, volume_biased in shots/pv): faint haze over the methane vents and
the dust cloud of the landslide. Colours grey-brown, never white (rule 42)."""
import math, random
import bpy
import jkt_lib as J
import tl16 as T
from util16 import NB, lin, rgba, key_series, vis_keys, socket_keys, to_col, fr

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




def vent_haze(col, pts, hide=None):
    """thin rising wisps over a few vents (landfill gas + smouldering), visible while methane is told."""
    out = []
    rnd = random.Random(3)
    a, b = T.T_VENT
    import props16 as Pr
    for k, (x, y) in enumerate(pts[::2]):
        z = Pr._ground_z(x, y) if abs(x) > 70 else min(Pr._ground_z(x, y), T.LAYER_H * 8 + 0.8)
        o, dk = plume(col, f"haze{k}", (x, y, z + 2.2), 1.6, 14.0, color=(118, 114, 106), dens=0.0, rise=0.5, scale=2.2,
                      top=0.4, lean=0.35)
        socket_keys(dk, [(0, 0.0), (a, 0.0), (a + 1.5, 0.09), (b, 0.09), (b + 2.0, 0.0)])
        vis_keys(o, [(a - 0.1, b + 2.1)])
        out.append(o)
    return out


def slide_dust(col):
    sx, sy = T.SLIDE
    a, b = T.T_SLIDE
    out = []
    for k, (dx, dy, r, h) in enumerate(((-34.0, 0.0, 30.0, 36.0), (-10.0, -16.0, 22.0, 30.0), (-14.0, 18.0, 22.0, 28.0))):
        o, dk = plume(col, f"dust{k}", (sx + dx, sy + dy, 0.0), r, h, color=(150, 136, 116), dens=0.0, rise=1.6, scale=1.6,
                      top=0.5, lean=-0.25)
        socket_keys(dk, [(0, 0.0), (a + 0.8, 0.0), (a + 2.2, 0.20), (b + 2.0, 0.14), (b + 7.0, 0.0)])
        vis_keys(o, [(a + 0.7, b + 7.1)])
        out.append(o)
    return out
