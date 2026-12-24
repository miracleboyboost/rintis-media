"""Masjid Istiqlal (Jakarta) + Gereja Katedral, rebuilt from reference photos (refs/ext_*.jpg, court_a, cath_*, stamp1962).

Layout (metres, origin = centre of the main prayer hall at ground, +Y = towards Monas):
  main prayer hall 100 x 100 m, roof slab ~30 m, 45 m dome on top (apex ~ 62 m)
  entrance block with the small cupola at the front-left corner of the hall
  courtyard (140 x 100 m) to the left (-X) ringed by a two-storey arcade; minaret at its far-left corner
  river along the front (y ~ -78), Katedral across it, front-left.
Marble albedo is kept <= 0.46 linear (rule 42: no blown white).
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

MARBLE = (0.43, 0.415, 0.38)
SHADE = (0.05, 0.05, 0.055)


def mat(name, color, rough=0.5, metal=0.0, spec=0.5, emit=None, noise=0.0, noise_scale=6.0, bump=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = noise_scale; nz.inputs["Detail"].default_value = 10
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if noise:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
            mx.inputs["A"].default_value = (color[0] * (1 - noise), color[1] * (1 - noise), color[2] * (1 - noise), 1)
            mx.inputs["B"].default_value = (*color, 1)
            nt.links.new(nz.outputs["Fac"], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        if bump:
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if emit:
        col_, strength = emit
        b.inputs["Emission Color"].default_value = (*col_, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


class Builder:
    def __init__(self, name, col=None):
        self.bm = {}
        self.name = name
        self.col = col or bpy.context.scene.collection

    def _bm(self, m):
        if m.name not in self.bm:
            self.bm[m.name] = (m, bmesh.new())
        return self.bm[m.name][1]

    def box(self, m, x0, y0, z0, x1, y1, z1):
        # direct vertex/face creation: bmesh.ops scale with the whole mesh (quadratic for thousands of boxes)
        bm = self._bm(m)
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in f])

    def cyl(self, m, x, y, z0, z1, r, seg=24, r_top=None):
        bm = self._bm(m)
        rt = r if r_top is None else r_top
        lo = [bm.verts.new((x + r * math.cos(2 * math.pi * i / seg), y + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        hi = [bm.verts.new((x + rt * math.cos(2 * math.pi * i / seg), y + rt * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bm.faces.new(list(reversed(lo)))
        if rt > 1e-6:
            bm.faces.new(hi)

    def mesh_raw(self, m, verts, faces):
        bm = self._bm(m)
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass

    def finish(self, smooth_names=()):
        obs = []
        for mn, (m, bm) in self.bm.items():
            me = bpy.data.meshes.new(f"{self.name}_{mn}")
            bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f"{self.name}_{mn}", me)
            ob.data.materials.append(m)
            if mn in smooth_names:
                for p in me.polygons:
                    p.use_smooth = True
            self.col.objects.link(ob)
            obs.append(ob)
        self.bm = {}
        return obs


def dome_mesh(b, m, cx, cy, z0, R, seg=96, rings=40, squash=1.0):
    verts, faces = [], []
    for j in range(rings + 1):
        th = (math.pi / 2) * j / rings
        for i in range(seg):
            ph = 2 * math.pi * i / seg
            verts.append((cx + R * math.cos(th) * math.cos(ph), cy + R * math.cos(th) * math.sin(ph), z0 + R * squash * math.sin(th)))
    for j in range(rings):
        for i in range(seg):
            a, c = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, c, c + seg, a + seg))
    b.mesh_raw(m, verts, faces)


def dome_steel():
    """Stainless dome skin: grey (not white), meridian + ring panel seams, faint streaky weathering (ext_a/ext_d)."""
    m = bpy.data.materials.get("ist_dome_steel")
    if m:
        return m
    m = bpy.data.materials.new("ist_dome_steel"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    at = nt.nodes.new("ShaderNodeMath"); at.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Y"], at.inputs[0]); nt.links.new(sep.outputs["X"], at.inputs[1])
    k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 48 / (2 * math.pi)
    nt.links.new(at.outputs[0], k.inputs[0])
    def seam(src, width):
        fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(src, fr.inputs[0])
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[1].default_value = 0.5; nt.links.new(fr.outputs[0], d.inputs[0])
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; nt.links.new(d.outputs[0], a.inputs[0])
        g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.5 - width
        nt.links.new(a.outputs[0], g.inputs[0])
        return g.outputs[0]
    zr = nt.nodes.new("ShaderNodeMath"); zr.operation = "DIVIDE"; zr.inputs[1].default_value = 2.4
    nt.links.new(sep.outputs["Z"], zr.inputs[0])
    s1, s2 = seam(k.outputs[0], 0.025), seam(zr.outputs[0], 0.02)
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; nt.links.new(s1, mx.inputs[0]); nt.links.new(s2, mx.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.8; nz.inputs["Detail"].default_value = 6
    st = nt.nodes.new("ShaderNodeMapping"); st.inputs["Scale"].default_value = (6.0, 6.0, 0.25)
    nt.links.new(tc.outputs["Object"], st.inputs[0]); nt.links.new(st.outputs[0], nz.inputs["Vector"])
    base = nt.nodes.new("ShaderNodeMix"); base.data_type = "RGBA"
    base.inputs["A"].default_value = (0.25, 0.255, 0.255, 1); base.inputs["B"].default_value = (0.36, 0.365, 0.36, 1)
    nt.links.new(nz.outputs["Fac"], base.inputs["Factor"])
    col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"
    nt.links.new(mx.outputs[0], col.inputs["Factor"]); nt.links.new(base.outputs["Result"], col.inputs["A"])
    col.inputs["B"].default_value = (0.19, 0.19, 0.19, 1)
    nt.links.new(col.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.35
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.40; rr.inputs["To Max"].default_value = 0.55
    nt.links.new(nz.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.invert = True
    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def build_istiqlal(col=None, era="modern", lit=False, seed=3):
    """era: 'modern' (after 2019 renovation, green vine curtains), '1978' (fresh, no vines), 'frame' (construction)."""
    random.seed(seed)
    marble = mat("ist_marble", MARBLE, rough=0.42, spec=0.35, noise=0.10, noise_scale=3.0, bump=0.05)
    marble_dk = mat("ist_marble_shadow", (0.30, 0.29, 0.27), rough=0.5, spec=0.3, noise=0.08)
    glass = mat("ist_glass", (0.035, 0.04, 0.045), rough=0.12, spec=0.6,
                emit=((1.0, 0.72, 0.38), 2.2) if lit else None)
    grille = mat("ist_grille", (0.20, 0.19, 0.175), rough=0.55, spec=0.3, emit=((1.0, 0.75, 0.42), 1.2) if lit else None)
    steel = dome_steel()
    roof = mat("ist_roof", (0.22, 0.215, 0.205), rough=0.8, spec=0.2, noise=0.15, noise_scale=0.6)
    floor = mat("ist_court_tile", (0.21, 0.085, 0.055), rough=0.78, spec=0.25, noise=0.12, noise_scale=1.2)
    tile_line = mat("ist_court_line", (0.30, 0.25, 0.20), rough=0.6, spec=0.3)
    vine = mat("ist_vine", (0.045, 0.085, 0.02), rough=0.8, spec=0.2, noise=0.45, noise_scale=55, bump=0.6)
    gold = mat("ist_finial", (0.55, 0.45, 0.25), rough=0.25, metal=1.0)
    b = Builder("istiqlal", col)
    frame = era == "frame"
    if frame:
        # 1960s-70s: raw concrete skeleton, open dark floors, no marble cladding yet (hist_merged.jpg)
        conc = mat("ist_concrete_raw", (0.27, 0.26, 0.24), rough=0.92, noise=0.25, noise_scale=0.7, bump=0.1)
        conc_dk = mat("ist_concrete_dk", (0.19, 0.18, 0.17), rough=0.95, noise=0.25, noise_scale=0.7)
        void = mat("ist_void", (0.015, 0.015, 0.015), rough=0.95)
        marble, marble_dk, glass, grille, roof = conc, conc_dk, void, conc_dk, conc_dk

    # ---------------- main prayer hall ----------------
    X0, X1, Y0, Y1 = -50.0, 50.0, -50.0, 50.0
    ROOF = 30.0
    base_h = 3.0  # podium
    b.box(marble_dk, X0 - 4, Y0 - 4, 0, X1 + 4, Y1 + 4, base_h)
    # recessed dark core (glass / interior)
    b.box(glass, X0 + 2.5, Y0 + 2.5, base_h, X1 - 2.5, Y1 - 2.5, ROOF - 1.5)
    # floor slabs (balconies) visible behind the fins
    for zf in (9.0, 14.5, 20.0, 25.0):
        b.box(marble, X0 + 1.4, Y0 + 1.4, zf - 0.55, X1 - 1.4, Y1 - 1.4, zf)
        b.box(grille, X0 + 1.9, Y0 + 1.9, zf, X1 - 1.9, Y1 - 1.9, zf + 1.4)  # perforated parapet screens
    # slender vertical fins all round (the facade rhythm in the photos)
    step = 3.6
    n = int((X1 - X0) / step)
    for k in range(n + 1):
        t = X0 + k * step
        for (x0, y0, x1, y1) in ((t - 0.45, Y0 - 0.2, t + 0.45, Y0 + 1.6), (t - 0.45, Y1 - 1.6, t + 0.45, Y1 + 0.2),
                                 (X0 - 0.2, t - 0.45, X0 + 1.6, t + 0.45), (X1 - 1.6, t - 0.45, X1 + 0.2, t + 0.45)):
            b.box(marble, x0, y0, base_h, x1, y1, ROOF)
    # corner piers
    for cx, cy in ((X0, Y0), (X0, Y1), (X1, Y0), (X1, Y1)):
        b.box(marble, cx - 3, cy - 3, base_h, cx + 3, cy + 3, ROOF + 0.6)
    # roof: thin overhanging slab + raised square platform for the dome
    b.box(marble, X0 - 3.0, Y0 - 3.0, ROOF, X1 + 3.0, Y1 + 3.0, ROOF + 1.4)
    b.box(roof, X0 - 1.5, Y0 - 1.5, ROOF + 1.4, X1 + 1.5, Y1 + 1.5, ROOF + 1.6)
    b.box(marble, -31, -31, ROOF + 1.4, 31, 31, ROOF + 5.5)
    b.box(marble, -32.5, -32.5, ROOF + 5.5, 32.5, 32.5, ROOF + 6.6)
    b.box(roof, -30, -30, ROOF + 6.6, 30, 30, ROOF + 6.8)
    # dome: drum ring + spherical shell (45 m) + finial
    DZ = ROOF + 6.8
    b.cyl(marble, 0, 0, DZ, DZ + 2.4, 23.4, seg=96)
    if not frame:
        dome_mesh(b, steel, 0, 0, DZ + 2.4, 22.5, squash=1.02)
        b.cyl(steel, 0, 0, DZ + 2.4 + 22.9, DZ + 2.4 + 24.2, 1.2, seg=24, r_top=0.6)
        b.cyl(gold, 0, 0, DZ + 26.5, DZ + 33.0, 0.25, seg=12, r_top=0.12)
        # crescent + star (simple)
        for k in range(20):
            a = math.radians(-60 + 300 * k / 19)
            b.box(gold, 1.6 * math.cos(a) - 0.18, -0.12, DZ + 33.6 + 1.6 * math.sin(a) - 0.18,
                  1.6 * math.cos(a) + 0.18, 0.12, DZ + 33.6 + 1.6 * math.sin(a) + 0.18)
    else:
        # steel space-frame ribs of the dome under construction
        rib = mat("ist_rib", (0.12, 0.12, 0.13), rough=0.5, metal=0.7)
        for i in range(24):
            ph = 2 * math.pi * i / 24
            for j in range(16):
                th0, th1 = (math.pi / 2) * j / 16, (math.pi / 2) * (j + 1) / 16
                p0 = Vector((22.5 * math.cos(th0) * math.cos(ph), 22.5 * math.cos(th0) * math.sin(ph), DZ + 2.4 + 22.5 * math.sin(th0)))
                p1 = Vector((22.5 * math.cos(th1) * math.cos(ph), 22.5 * math.cos(th1) * math.sin(ph), DZ + 2.4 + 22.5 * math.sin(th1)))
                strut(b, rib, p0, p1, 0.35)
        for j in range(1, 16, 2):
            th = (math.pi / 2) * j / 16
            rr = 22.5 * math.cos(th)
            for i in range(48):
                a0, a1 = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
                strut(b, rib, Vector((rr * math.cos(a0), rr * math.sin(a0), DZ + 2.4 + 22.5 * math.sin(th))),
                      Vector((rr * math.cos(a1), rr * math.sin(a1), DZ + 2.4 + 22.5 * math.sin(th))), 0.25)

    # side wing (low annex) along the back
    b.box(marble, X0, Y1, 0, X1, Y1 + 14, 9)
    b.box(roof, X0, Y1, 9, X1, Y1 + 14, 9.3)
    # front steps
    for k in range(6):
        b.box(marble_dk, -22, Y0 - 4 - 1.2 * (k + 1), 0, 22, Y0 - 4 - 1.2 * k, base_h * (1 - k / 6))

    # ---------------- entrance block with small cupola ----------------
    EX0, EX1, EY0, EY1 = -78.0, -50.0, -50.0, -26.0
    EH = 33.0
    b.box(glass, EX0 + 1.5, EY0 + 1.5, base_h, EX1, EY1 - 1.5, EH - 1)
    for zf in (9.0, 14.5, 20.0, 25.0):
        b.box(marble, EX0 + 1.0, EY0 + 1.0, zf - 0.55, EX1, EY1 - 1.0, zf)
    for k in range(9):
        t = EX0 + 1.5 + k * (EX1 - EX0 - 3) / 8
        b.box(marble, t - 0.5, EY0 - 0.2, base_h, t + 0.5, EY0 + 1.4, EH)
    for k in range(8):
        t = EY0 + 1.5 + k * (EY1 - EY0 - 3) / 7
        b.box(marble, EX0 - 0.2, t - 0.5, base_h, EX0 + 1.4, t + 0.5, EH)
    b.box(marble, EX0 - 1.5, EY0 - 1.5, EH, EX1 + 1.0, EY1 + 1.0, EH + 1.3)
    b.box(marble_dk, EX0 - 2, EY0 - 2, 0, EX1, EY1 + 2, base_h)
    ccx, ccy = (EX0 + EX1) / 2, (EY0 + EY1) / 2
    # cupola on 12 columns
    b.cyl(marble, ccx, ccy, EH + 1.3, EH + 2.3, 6.2, seg=48)
    for k in range(12):
        a = 2 * math.pi * k / 12
        b.cyl(marble, ccx + 5.3 * math.cos(a), ccy + 5.3 * math.sin(a), EH + 2.3, EH + 9.0, 0.42, seg=12)
    b.cyl(marble, ccx, ccy, EH + 9.0, EH + 10.0, 6.0, seg=48)
    if not frame:
        dome_mesh(b, steel, ccx, ccy, EH + 10.0, 4.6, seg=48, rings=16, squash=1.1)
        b.cyl(gold, ccx, ccy, EH + 14.9, EH + 18.0, 0.12, seg=8)

    # ---------------- courtyard + arcade ----------------
    CX0, CX1, CY0, CY1 = -200.0, -78.0, -50.0, 50.0
    W, AH = 11.0, 11.5
    if not frame:
        b.box(floor, CX0 + W, CY0 + W, 0, CX1, CY1 - W, 1.2)
        # light grid lines in the paving
        for k in range(1, 12):
            x = CX0 + W + k * (CX1 - CX0 - W) / 12
            b.box(tile_line, x - 0.25, CY0 + W, 1.2, x + 0.25, CY1 - W, 1.22)
        for k in range(1, 8):
            y = CY0 + W + k * (CY1 - CY0 - 2 * W) / 8
            b.box(tile_line, CX0 + W, y - 0.25, 1.2, CX1, y + 0.25, 1.22)
    # arcade ring (left, front, back)
    segs = [(CX0, CY0, CX0 + W, CY1), (CX0, CY0, CX1, CY0 + W), (CX0, CY1 - W, CX1, CY1)]
    for (x0, y0, x1, y1) in segs:
        b.box(marble_dk, x0, y0, 0, x1, y1, 1.2)
        b.box(marble, x0, y0, AH, x1, y1, AH + 1.4)          # roof slab
        b.box(marble, x0, y0, 6.0, x1, y1, 6.6)               # mid floor
        b.box(roof, x0 + 0.5, y0 + 0.5, AH + 1.4, x1 - 0.5, y1 - 0.5, AH + 1.55)
        horiz = (x1 - x0) > (y1 - y0)
        L = (x1 - x0) if horiz else (y1 - y0)
        nc = int(L / 6.0)
        for k in range(nc + 1):
            t = (x0 if horiz else y0) + k * L / nc
            for off in (0.6, (y1 - y0 if horiz else x1 - x0) - 0.6):
                if horiz:
                    b.box(marble, t - 0.55, y0 + off - 0.55, 1.2, t + 0.55, y0 + off + 0.55, AH)
                else:
                    b.box(marble, x0 + off - 0.55, t - 0.55, 1.2, x0 + off + 0.55, t + 0.55, AH)
        if era == "modern":
            # green vine curtains hanging from the outer arcade roof (2019 renovation look, ref court_a / ext_d)
            for k in range(nc):
                t0 = (x0 if horiz else y0) + k * L / nc + 0.9
                t1 = t0 + L / nc - 1.8
                if horiz:
                    yy = y0 + 0.05 if y0 < 0 else y1 - 0.05
                    b.box(vine, t0, yy - 0.25, AH - 7.5 - random.random() * 1.5, t1, yy + 0.25, AH)
                else:
                    b.box(vine, x0 + 0.05 - 0.25, t0, AH - 7.5 - random.random() * 1.5, x0 + 0.3, t1, AH)
    # ---------------- minaret ----------------
    MX, MY = CX0 + 5.5, CY1 - 5.5
    b.cyl(marble, MX, MY, 0, 12, 3.4, seg=32)
    if not frame:
        b.cyl(grille, MX, MY, 12, 64, 2.55, seg=32, r_top=2.3)
        for k in range(16):
            a = 2 * math.pi * k / 16
            b.box(marble, MX + 2.6 * math.cos(a) - 0.18, MY + 2.6 * math.sin(a) - 0.18, 12,
                  MX + 2.6 * math.cos(a) + 0.18, MY + 2.6 * math.sin(a) + 0.18, 64)
        b.cyl(marble, MX, MY, 64, 66.7, 3.1, seg=32)
        b.cyl(steel, MX, MY, 66.7, 96.7, 0.9, seg=16, r_top=0.08)
    obs = b.finish(smooth_names=("ist_dome_steel",))
    return obs, dict(hall=(X0, X1, Y0, Y1, ROOF), dome_z=DZ + 2.4, dome_r=22.5, cupola=(ccx, ccy, EH),
                     court=(CX0, CX1, CY0, CY1), minaret=(MX, MY))


def strut(b, m, p0, p1, r):
    bm = b._bm(m)
    d = p1 - p0
    L = d.length
    if L < 1e-4:
        return
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r, depth=L)
    q = d.to_track_quat("Z", "Y")
    M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    for v in res["verts"]:
        v.co = M @ v.co


def build_cathedral(col=None, at=(-150.0, -150.0), rot=0.0):
    """Neo-gothic Jakarta Cathedral: grey-brown stone body, two front towers with open-work iron spires, central spire.
    Front faces -Y before rotation."""
    stone = mat("cat_stone", (0.25, 0.24, 0.22), rough=0.85, spec=0.2, noise=0.3, noise_scale=1.5, bump=0.2)
    trim = mat("cat_trim", (0.31, 0.30, 0.28), rough=0.7, spec=0.25, noise=0.15)
    roof = mat("cat_roof", (0.085, 0.17, 0.14), rough=0.6, spec=0.3, noise=0.25, noise_scale=0.8)   # verdigris copper (cath_b)
    iron = mat("cat_iron", (0.40, 0.40, 0.39), rough=0.5, metal=0.5)
    dark = mat("cat_window", (0.02, 0.022, 0.026), rough=0.2, spec=0.5)
    b = Builder("katedral", col)
    L, Wd, H = 58.0, 22.0, 18.0
    b.box(stone, -Wd / 2, 0, 0, Wd / 2, L, H)
    # buttresses + lancet windows
    for k in range(9):
        y = 6 + k * 6.2
        for sx in (-1, 1):
            b.box(trim, sx * Wd / 2 - 1.0, y - 0.6, 0, sx * Wd / 2 + 1.2, y + 0.6, H - 1)
            if k < 8:
                b.box(dark, sx * Wd / 2 - 0.1 if sx > 0 else -Wd / 2 - 0.1, y + 1.6, 4.5, sx * Wd / 2 + 0.1 if sx > 0 else -Wd / 2 + 0.1, y + 3.4, 13.5)
    # pitched roof
    b.mesh_raw(roof, [(-Wd / 2 - 0.8, 0, H), (Wd / 2 + 0.8, 0, H), (0, 0, H + 11), (-Wd / 2 - 0.8, L, H), (Wd / 2 + 0.8, L, H), (0, L, H + 11)],
               [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (0, 2, 1), (3, 4, 5)])
    # facade gable + rose window + portal
    b.mesh_raw(stone, [(-7, -0.6, H), (7, -0.6, H), (0, -0.6, H + 12)], [(0, 1, 2)])
    b.cyl(dark, 0, -0.7, 0, 0, 3.2, seg=32)
    rose = mat("cat_rose", (0.03, 0.03, 0.04), rough=0.2)
    bm = b._bm(rose)
    r_ = bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=3.4)
    for v in r_["verts"]:
        v.co = Vector((v.co.x, -0.65, v.co.y + 21.0))
    b.box(dark, -2.4, -0.7, 0, 2.4, -0.4, 8.5)
    # gable pinnacles + cross
    for gx, gz in ((-7, H), (7, H), (0, H + 12)):
        b.cyl(trim, gx, -0.8, gz, gz + 5.5, 0.5, seg=8, r_top=0.02)
    b.box(iron, -0.1, -0.9, H + 17.5, 0.1, -0.7, H + 21); b.box(iron, -1.0, -0.9, H + 19.6, 1.0, -0.7, H + 19.9)
    # front towers
    for sx in (-1, 1):
        tx = sx * (Wd / 2 - 1)
        b.box(stone, tx - 4, -4, 0, tx + 4, 4, 34)
        b.box(trim, tx - 4.4, -4.4, 34, tx + 4.4, 4.4, 35.2)
        for zz in (8, 18, 27):
            b.box(dark, tx - 1.2, -4.1, zz, tx + 1.2, -3.9, zz + 5.5)
        # open-work spire: 8 ribs + rings
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            strut(b, iron, Vector((tx + 3.6 * math.cos(a), 3.6 * math.sin(a), 35.2)), Vector((tx, 0, 62.0)), 0.18)
        for j in range(1, 9):
            f = j / 9
            rr = 3.6 * (1 - f)
            z = 35.2 + (62 - 35.2) * f
            for k in range(8):
                a0, a1 = 2 * math.pi * k / 8 + math.pi / 8, 2 * math.pi * (k + 1) / 8 + math.pi / 8
                strut(b, iron, Vector((tx + rr * math.cos(a0), rr * math.sin(a0), z)), Vector((tx + rr * math.cos(a1), rr * math.sin(a1), z)), 0.1)
        for k in range(4):
            a = 2 * math.pi * k / 4 + math.pi / 4
            b.cyl(iron, tx + 3.9 * math.cos(a), 3.9 * math.sin(a), 35.2, 41, 0.25, seg=6, r_top=0.03)
        b.cyl(iron, tx, 0, 62, 64.5, 0.1, seg=6)
        # denser open-work: extra rings + diagonal lacing (cath_a/b read as a pale lattice)
        for j in range(1, 18):
            f = j / 18
            rr = 3.6 * (1 - f); z = 35.2 + (62 - 35.2) * f
            for k in range(8):
                a0, a1 = 2 * math.pi * k / 8 + math.pi / 8, 2 * math.pi * (k + 1) / 8 + math.pi / 8
                f2 = (j + 1) / 18; r2 = 3.6 * (1 - f2); z2 = 35.2 + (62 - 35.2) * f2
                strut(b, iron, Vector((tx + rr * math.cos(a0), rr * math.sin(a0), z)), Vector((tx + r2 * math.cos(a1), r2 * math.sin(a1), z2)), 0.06)
        # corner pinnacles on the tower (two levels)
        for zb, hh in ((35.2, 7.0), (22.0, 4.5)):
            for cx_, cy_ in ((-4, -4), (4, -4), (4, 4), (-4, 4)):
                b.box(stone, tx + cx_ - 0.7, cy_ - 0.7, zb - 2.5, tx + cx_ + 0.7, cy_ + 0.7, zb)
                b.cyl(trim, tx + cx_, cy_, zb, zb + hh, 0.7, seg=8, r_top=0.02)
        for zz in (8, 18, 27):
            for sy in (-1, 1):
                b.box(dark, tx + 3.9 if sx > 0 else tx - 4.1, sy * 1.6 - 0.6, zz, tx + 4.1 if sx > 0 else tx - 3.9, sy * 1.6 + 0.6, zz + 5.0)
    # central spire over crossing
    for k in range(6):
        a = 2 * math.pi * k / 6
        strut(b, iron, Vector((2.2 * math.cos(a), L * 0.55 + 2.2 * math.sin(a), H + 10)), Vector((0, L * 0.55, 45)), 0.12)
    obs = b.finish()
    root = bpy.data.objects.new("katedral_root", None)
    (col or bpy.context.scene.collection).objects.link(root)
    for o in obs:
        o.parent = root
    root.location = (at[0], at[1], 0)
    root.rotation_euler = (0, 0, rot)
    return root, obs


def build_monas(col=None, at=(-420.0, 900.0)):
    marble = mat("monas_white", (0.42, 0.41, 0.39), rough=0.5, spec=0.3)
    gold = mat("monas_gold", (0.6, 0.45, 0.18), rough=0.3, metal=1.0)
    b = Builder("monas", col)
    x, y = at
    b.box(marble, x - 22.5, y - 22.5, 0, x + 22.5, y + 22.5, 17)
    b.cyl(marble, x, y, 17, 132, 4.2, seg=4, r_top=2.6)
    b.box(marble, x - 4.5, y - 4.5, 115, x + 4.5, y + 4.5, 117)
    b.cyl(gold, x, y, 117, 132, 2.6, seg=24, r_top=0.8)
    return b.finish()
