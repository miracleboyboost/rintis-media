"""Historical props: Citadel Prins Frederik (refs citadel_a/b), rubble, 1950s bulldozer, pile driver, tower crane,
flags, prasasti pillar, Silaturahim tunnel pavilion (refs/tunnel.jpg) and the tunnel cutaway."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import istiqlal_set as S

WHITEWASH = (0.42, 0.41, 0.38)       # rule 42: no wall brighter than this
ROOF_TILE = (0.26, 0.085, 0.05)


def _ring_offset(poly, d):
    """offset a closed 2D polygon (ccw) outward by d using vertex bisectors"""
    out = []
    n = len(poly)
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e1 = (p1 - p0).normalized(); e2 = (p2 - p1).normalized()
        n1 = Vector((e1.y, -e1.x)); n2 = Vector((e2.y, -e2.x))
        b = (n1 + n2); b = b.normalized() if b.length > 1e-6 else n1
        k = d / max(0.35, b.dot(n1))
        out.append(p1 + b * k)
    return out


def star_fort(cx, cy, half=80.0, bastion=34.0):
    """4-bastion outline (ccw)"""
    pts = []
    for k in range(4):
        a = math.radians(45 + 90 * k)
        c = Vector((math.cos(a), math.sin(a)))       # bastion tip direction
        t = Vector((-c.y, c.x))
        mid_prev = Vector((math.cos(a - math.radians(45)), math.sin(a - math.radians(45)))) * half
        tip = c * (half * 1.414 + bastion * 0.6)
        pts += [mid_prev, c * half * 1.414 - t * bastion * 0.55 - c * 6, tip, c * half * 1.414 + t * bastion * 0.55 - c * 6]
    return [(cx + p.x, cy + p.y) for p in pts]


def citadel(col=None, at=(-60.0, 5.0), demolished=0.0, seed=2):
    """demolished: 0 = intact (1950s), 1 = flattened (rubble only)."""
    import env_ph as E
    col = col or bpy.context.scene.collection
    rnd = random.Random(seed)
    grass = bpy.data.materials.get("grass") or E.pbr("grass", "leafy_grass", scale=6.0, tint=(0.62, 0.80, 0.50))
    dirt = S.mat("dirt", (0.20, 0.14, 0.09), rough=0.95, noise=0.3, noise_scale=0.15, bump=0.3)
    wall = S.mat("whitewash", WHITEWASH, rough=0.85, noise=0.12, noise_scale=1.5)
    roof = S.mat("roof_tile_old", ROOF_TILE, rough=0.8, noise=0.25, noise_scale=0.8)
    poly = star_fort(*at)
    H_ = 6.0 * (1 - demolished)
    b = S.Builder("citadel", col)
    if H_ > 0.3:
        rings = [(_ring_offset(poly, 7.0), 0.0), (_ring_offset(poly, 1.0), H_), (_ring_offset(poly, -5.0), H_), (_ring_offset(poly, -9.0), 0.0)]
        verts, faces = [], []
        n = len(poly)
        for ring, z in rings:
            verts += [(p.x, p.y, z) for p in ring]
        for r in range(3):
            for i in range(n):
                j = (i + 1) % n
                faces.append((r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i))
        b.mesh_raw(grass, verts, faces)
        # white parapet wall along the outer crest (ref: white walls on the rampart)
        ring = _ring_offset(poly, 1.0)
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            d = q - p; L = d.length
            m = int(L / 4)
            for k in range(m):
                a = p + d * (k / max(1, m)); c = p + d * ((k + 1) / max(1, m))
                if rnd.random() < 0.85:
                    b.mesh_raw(wall, [(a.x, a.y, H_), (c.x, c.y, H_), (c.x, c.y, H_ + 1.1), (a.x, a.y, H_ + 1.1)], [(0, 1, 2, 3), (3, 2, 1, 0)])
    # inner courtyard: barracks with red tiled roofs + white tower
    cx, cy = at
    if demolished < 0.5:
        for k, (dx, dy, w, d, rot) in enumerate(((-35, 25, 46, 11, 0), (35, 25, 46, 11, 0), (-35, -28, 46, 11, 0), (35, -28, 46, 11, 0), (0, 0, 11, 34, 0))):
            x0, y0 = cx + dx - w / 2, cy + dy - d / 2
            b.box(wall, x0, y0, 0, x0 + w, y0 + d, 5.0)
            hh = 3.2
            b.mesh_raw(roof, [(x0 - 0.8, y0 - 0.8, 5.0), (x0 + w + 0.8, y0 - 0.8, 5.0), (x0 + w + 0.8, y0 + d + 0.8, 5.0),
                              (x0 - 0.8, y0 + d + 0.8, 5.0), (x0 + 0.5, cy + dy, 5.0 + hh), (x0 + w - 0.5, cy + dy, 5.0 + hh)] if w > d else
                       [(x0 - 0.8, y0 - 0.8, 5.0), (x0 + w + 0.8, y0 - 0.8, 5.0), (x0 + w + 0.8, y0 + d + 0.8, 5.0),
                        (x0 - 0.8, y0 + d + 0.8, 5.0), (cx + dx, y0 + 0.5, 5.0 + hh), (cx + dx, y0 + d - 0.5, 5.0 + hh)],
                       [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)] if w > d else [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)])
            # dark window openings
            for q in range(int(w / 3.2) if w > d else int(d / 3.2)):
                if w > d:
                    x = x0 + 1.6 + q * 3.2
                    b.box(S.mat("win_dark", (0.03, 0.03, 0.03), rough=0.6), x - 0.5, y0 - 0.05, 1.2, x + 0.5, y0, 3.4)
                    b.box(S.mat("win_dark", (0.03, 0.03, 0.03), rough=0.6), x - 0.5, y0 + d, 1.2, x + 0.5, y0 + d + 0.05, 3.4)
        # white tower (citadel_b)
        tx, ty = cx + 40, cy - 60
        b.box(wall, tx - 3.5, ty - 3.5, 0, tx + 3.5, ty + 3.5, 16)
        b.box(wall, tx - 4.0, ty - 4.0, 16, tx + 4.0, ty + 4.0, 17)
        b.box(S.mat("win_dark", (0.03, 0.03, 0.03), rough=0.6), tx - 1.2, ty - 3.55, 11, tx + 1.2, ty - 3.5, 14)
        b.box(dirt, cx - 60, cy - 50, 0.01, cx + 60, cy + 50, 0.04)
    obs = b.finish()
    if demolished > 0:
        rubble(col, at, 75, n=int(1400 * demolished), seed=seed)
    return obs


def rubble(col, at, R, n=1200, seed=1, mounds=26):
    """broken masonry (white + brick) and earth mounds"""
    rnd = random.Random(seed)
    wall = S.mat("whitewash_dusty", (0.30, 0.285, 0.255), rough=0.9, noise=0.3, noise_scale=2.5)
    brick = S.mat("brick_old", (0.24, 0.10, 0.06), rough=0.9, noise=0.3, noise_scale=3)
    dirt2 = S.mat("dirt_mound", (0.17, 0.115, 0.07), rough=0.95, noise=0.35, noise_scale=0.4, bump=0.5)
    b = S.Builder("rubble", col)
    # earth mounds
    for k in range(mounds):
        x, y = at[0] + rnd.uniform(-R, R), at[1] + rnd.uniform(-R, R)
        r = rnd.uniform(2.5, 6.5); h = rnd.uniform(0.5, 1.7)
        verts, faces = [], []
        seg, rings_ = 16, 5
        for j in range(rings_ + 1):
            t = j / rings_
            for i in range(seg):
                a = 2 * math.pi * i / seg
                rr = r * math.cos(t * math.pi / 2) * (1 + 0.2 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, k))))
                verts.append((x + rr * math.cos(a), y + rr * math.sin(a), h * math.sin(t * math.pi / 2)))
        for j in range(rings_):
            for i in range(seg):
                faces.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
        b.mesh_raw(dirt2, verts, faces)
    for k in range(n):
        x, y = at[0] + rnd.gauss(0, R * 0.45), at[1] + rnd.gauss(0, R * 0.45)
        s = rnd.uniform(0.25, 1.4)
        m = wall if rnd.random() < 0.55 else brick
        z = s * 0.12
        # tilted block
        Rm = Matrix.Rotation(rnd.uniform(0, 6.3), 3, "Z") @ Matrix.Rotation(rnd.uniform(-0.6, 0.6), 3, "X")
        ex = Vector((s, s * rnd.uniform(0.4, 1.0), s * rnd.uniform(0.2, 0.6))) / 2
        if (x - at[0]) ** 2 + (y - at[1]) ** 2 > (R * 0.9) ** 2 and rnd.random() < 0.6:
            continue
        cs = [Vector((sx * ex.x, sy * ex.y, sz * ex.z)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        vs = [tuple(Rm @ c + Vector((x, y, z))) for c in cs]
        b.mesh_raw(m, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    obs = b.finish(smooth_names=("dirt_mound",)) if mounds else b.finish()
    for o in obs:
        if o.name.endswith("dirt_mound"):
            sd = o.modifiers.new("sub", "SUBSURF"); sd.levels = sd.render_levels = 3
            tx = bpy.data.textures.new("dirt_lumps", "CLOUDS"); tx.noise_scale = 1.1; tx.noise_depth = 3
            dm = o.modifiers.new("lumps", "DISPLACE"); dm.texture = tx; dm.strength = 0.55; dm.mid_level = 0.5
            dm.texture_coords = "GLOBAL"
    return obs


def ruin_wall(col, x0, x1, y, h=5.0, t=0.5, seed=3):
    """half-demolished whitewashed barracks wall: jagged top, exposed brick at the breaks, dark window holes"""
    rnd = random.Random(seed)
    wall = S.mat("whitewash_old", (0.30, 0.285, 0.25), rough=0.9, noise=0.45, noise_scale=1.2, bump=0.25)
    brick = S.mat("brick_old", (0.24, 0.10, 0.06), rough=0.9, noise=0.3, noise_scale=3)
    dark = S.mat("win_dark", (0.03, 0.03, 0.03), rough=0.6)
    b = S.Builder("ruinwall", col)
    x = x0
    while x < x1:
        w = rnd.uniform(0.5, 1.2)
        top = max(0.4, h * (0.25 + 0.75 * abs(math.sin((x - x0) * 0.21 + seed))) + rnd.uniform(-0.6, 0.4))
        b.box(wall, x, y - t / 2, 0, x + w, y + t / 2, top - 0.25)
        b.box(brick, x + 0.02, y - t / 2 + 0.03, top - 0.25, x + w - 0.02, y + t / 2 - 0.03, top)
        x += w
    for k in range(int((x1 - x0) / 3.2)):
        wx = x0 + 1.6 + k * 3.2
        b.box(dark, wx - 0.5, y - t / 2 - 0.01, 1.2, wx + 0.5, y + t / 2 + 0.01, min(3.4, h * 0.55))
    b.finish()


def bulldozer(col, at, rot=0.0):
    """1950s crawler dozer (Caterpillar D7 class), faded yellow"""
    yel = S.mat("dozer_yellow", (0.36, 0.24, 0.035), rough=0.55, noise=0.25, noise_scale=3)
    dark = S.mat("dozer_dark", (0.03, 0.03, 0.028), rough=0.7)
    steel = S.mat("dozer_steel", (0.18, 0.17, 0.16), rough=0.45, metal=0.8, noise=0.3, noise_scale=6)
    b = S.Builder("dozer", col)
    for sy in (-1.05, 1.05):
        b.box(dark, -2.0, sy - 0.28, 0.12, 2.0, sy + 0.28, 0.78)            # track frame
        b.box(steel, -1.85, sy - 0.3, 0, 1.85, sy + 0.3, 0.12)             # ground run
        b.box(steel, -1.85, sy - 0.3, 0.78, 1.85, sy + 0.3, 0.86)          # top run
        for k in range(5):                                                 # road wheels
            b.box(steel, -1.65 + k * 0.75, sy - 0.31, 0.14, -1.35 + k * 0.75, sy + 0.31, 0.44)
    b.box(yel, -1.9, -0.75, 0.78, -0.55, 0.75, 1.3)                      # rear deck / fuel tank
    b.box(yel, -0.55, -0.55, 0.78, 1.45, 0.55, 1.62)                     # engine hood (narrower than tracks)
    b.box(dark, 1.42, -0.48, 0.85, 1.5, 0.48, 1.55)                      # radiator grille
    b.box(yel, -1.9, -0.95, 1.22, -0.55, 0.95, 1.3)                      # fenders over the tracks
    b.box(dark, -1.55, -0.3, 1.3, -1.0, 0.3, 1.55)                       # seat
    b.box(dark, -1.6, -0.32, 1.55, -1.5, 0.32, 1.95)                     # seat back
    b.box(dark, -0.6, -0.12, 1.3, -0.5, -0.02, 1.85)                     # control levers
    b.box(dark, -0.6, 0.02, 1.3, -0.5, 0.12, 1.8)
    b.box(dark, 0.9, -0.06, 1.62, 1.02, 0.06, 2.45)                      # exhaust stack
    b.box(steel, 2.35, -1.6, 0.0, 2.52, 1.6, 1.15)                       # blade
    b.box(steel, 2.2, -1.6, 0.95, 2.38, 1.6, 1.15)                       # blade top lip
    for sy in (-1.0, 1.0):
        b.box(yel, 1.45, sy - 0.08, 0.32, 2.36, sy + 0.08, 0.5)          # push arms
    b.box(yel, 1.45, -0.3, 1.62, 2.3, 0.3, 1.7)                          # cable/lift beam
    b.box(dark, 2.0, -0.1, 1.15, 2.1, 0.1, 1.68)
    obs = b.finish()
    root = bpy.data.objects.new("dozer_root", None); (col or bpy.context.scene.collection).objects.link(root)
    for o in obs:
        o.parent = root
    root.location = at; root.rotation_euler = (0, 0, rot)
    # driver
    return root


def lattice_mast(b, m, x, y, z0, z1, w, step=2.0, r=0.06):
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(m, x + sx * w / 2 - r, y + sy * w / 2 - r, z0, x + sx * w / 2 + r, y + sy * w / 2 + r, z1)
    z = z0
    k = 0
    while z < z1:
        for (ax, ay, bx, by) in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
            pa = Vector((x + ax * w / 2, y + ay * w / 2, z)); pb = Vector((x + bx * w / 2, y + by * w / 2, min(z1, z + step)))
            _strut(b, m, pa if k % 2 else Vector((pa.x, pa.y, pb.z)), pb if k % 2 else Vector((pb.x, pb.y, pa.z)), r * 0.7)
        z += step; k += 1


def _strut(b, m, p0, p1, r):
    d = p1 - p0; L = d.length
    if L < 1e-4:
        return
    q = d.to_track_quat("Z", "Y").to_matrix()
    cs = [Vector((sx * r, sy * r, sz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (0, L)]
    vs = [tuple(q @ c + p0) for c in cs]
    b.mesh_raw(m, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])


def pile_driver(col, at, h=16.0):
    steel = S.mat("pd_steel", (0.10, 0.10, 0.10), rough=0.5, metal=0.7, noise=0.3, noise_scale=4)
    red = S.mat("pd_red", (0.22, 0.04, 0.03), rough=0.6)
    b = S.Builder("piledriver", col)
    x, y = at
    lattice_mast(b, steel, x, y, 0, h, 0.9, step=1.5, r=0.05)
    b.box(red, x - 2.0, y - 1.8, 0, x + 2.0, y + 2.5, 0.9)        # base / winch house
    b.box(red, x - 1.2, y + 0.6, 0.9, x + 1.2, y + 2.4, 2.6)
    b.box(steel, x - 0.35, y - 0.35, h * 0.55, x + 0.35, y + 0.35, h * 0.55 + 1.6)   # hammer
    b.cyl(S.mat("concrete_pile", (0.30, 0.29, 0.27), rough=0.8), x, y, 0, h * 0.5, 0.22, seg=12)
    _strut(b, steel, Vector((x, y - 0.45, h)), Vector((x, y + 5.0, 0)), 0.06)     # backstay
    return b.finish()


def tower_crane(col, at, h=70.0, jib=50.0, rot=0.0):
    yel = S.mat("crane_yellow", (0.34, 0.25, 0.04), rough=0.5, noise=0.2)
    b = S.Builder("crane", col)
    x, y = at
    lattice_mast(b, yel, x, y, 0, h, 1.8, step=2.0, r=0.07)
    # jib + counter jib (horizontal lattice, along +X before rotation)
    for (x0, x1) in ((0, jib), (-14, 0)):
        for sy in (-0.6, 0.6):
            b.box(yel, x + x0, y + sy - 0.06, h, x + x1, y + sy + 0.06, h + 0.12)
        b.box(yel, x + x0, y - 0.06, h + 1.6, x + x1, y + 0.06, h + 1.72)
        for k in range(int(abs(x1 - x0) / 2)):
            xa = x + x0 + k * 2
            _strut(b, yel, Vector((xa, y - 0.6, h)), Vector((xa + 1, y, h + 1.6)), 0.04)
            _strut(b, yel, Vector((xa + 2, y + 0.6, h)), Vector((xa + 1, y, h + 1.6)), 0.04)
    b.box(S.mat("crane_cw", (0.2, 0.2, 0.19), rough=0.8), x - 13, y - 1.0, h - 2.5, x - 9, y + 1.0, h)
    b.box(yel, x - 1.2, y - 1.2, h - 3, x + 1.2, y + 1.2, h)        # cab
    b.box(yel, x - 0.12, y - 0.12, h, x + 0.12, y + 0.12, h + 7)   # tower head
    _strut(b, yel, Vector((x, y, h + 7)), Vector((x + jib * 0.7, y, h + 1.7)), 0.03)
    _strut(b, yel, Vector((x, y, h + 7)), Vector((x - 13, y, h + 1.7)), 0.03)
    _strut(b, S.mat("cable", (0.02, 0.02, 0.02), rough=0.4), Vector((x + jib * 0.6, y, h)), Vector((x + jib * 0.6, y, h * 0.45)), 0.03)
    obs = b.finish()
    if rot:
        for o in obs:
            o.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Translation((-x, -y, 0)))
    return obs


def flag(col, at, h=8.0, seed=0, scale=1.0):
    """red-white flag on a pole, slight wave"""
    pole = S.mat("pole", (0.30, 0.30, 0.29), rough=0.4, metal=0.8)
    red = S.mat("flag_red", (0.33, 0.015, 0.02), rough=0.8)
    wht = S.mat("flag_white", (0.42, 0.41, 0.39), rough=0.8)
    b = S.Builder("flag", col)
    x, y = at
    b.cyl(pole, x, y, 0, h, 0.05 * scale, seg=8)
    W, Hf = 1.8 * scale, 1.2 * scale
    for m, (z0, z1) in ((red, (h - Hf / 2, h)), (wht, (h - Hf, h - Hf / 2))):
        nx, nz = 10, 2
        verts, faces = [], []
        for j in range(nz + 1):
            for i in range(nx + 1):
                u = i / nx
                verts.append((x + 0.05 + u * W, y + 0.12 * u * math.sin(u * 6 + seed), z0 + (z1 - z0) * j / nz - 0.05 * u))
        for j in range(nz):
            for i in range(nx):
                a = j * (nx + 1) + i
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
        b.mesh_raw(m, verts, faces)
    obs = b.finish()
    for o in obs:
        o.modifiers.new("sol", "SOLIDIFY").thickness = 0.01
    return obs


def prasasti_pillar(col, at=(0.0, 0.0), draped=True):
    """marble pillar with the inauguration plaque (ref prasasti.jpg); drape pulled aside"""
    import sets_people as SPp
    marble = S.mat("pr_marble", (0.40, 0.38, 0.34), rough=0.3, noise=0.12, noise_scale=2.0)
    x, y = at
    b = S.Builder("pillar", col)
    b.box(marble, x - 1.0, y, 0, x + 1.0, y + 1.0, 4.2)
    b.box(S.mat("plaque_frame", (0.30, 0.28, 0.25), rough=0.3, metal=0.6), x - 0.66, y - 0.025, 1.18, x + 0.66, y, 2.12)
    b.finish()
    SPp.quad("plaque", [(x - 0.62, y - 0.03, 1.22), (x + 0.62, y - 0.03, 1.22), (x + 0.62, y - 0.03, 2.08), (x - 0.62, y - 0.03, 2.08)],
             SPp.img_mat("plaque_m", "prasasti.png", rough=0.35), col)
    if draped:
        # gathered curtain hanging at the left of the plaque
        cl = S.mat("drape", (0.30, 0.025, 0.03), rough=0.75)
        verts, faces = [], []
        nx, nz = 16, 10
        for j in range(nz + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / nz
                verts.append((x - 0.95 + 0.30 * u, y - 0.06 - 0.05 * math.sin(u * math.pi * 6), 2.2 - 1.2 * v))
        for j in range(nz):
            for i in range(nx):
                a = j * (nx + 1) + i
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
        bb = S.Builder("drape", col); bb.mesh_raw(cl, verts, faces); o = bb.finish()[0]
        o.modifiers.new("sol", "SOLIDIFY").thickness = 0.008
        for p in o.data.polygons:
            p.use_smooth = True


def tunnel_pavilion(col, at=(-150.0, -128.0), rot=0.0):
    """glass entrance pavilion of the Silaturahim tunnel (refs/tunnel.jpg): steel-framed glass box, low dark roof slab,
    sign on the front planter wall"""
    glass = S.mat("pav_glass", (0.07, 0.08, 0.085), rough=0.03, metal=0.35, spec=0.7)
    steel = S.mat("pav_steel", (0.12, 0.12, 0.12), rough=0.4, metal=0.8)
    roof = S.mat("pav_roof", (0.16, 0.16, 0.15), rough=0.6)
    plant = S.mat("planter", (0.18, 0.17, 0.15), rough=0.8)
    x, y = at
    W, D, Hh = 34.0, 12.0, 5.2
    b = S.Builder("pavilion", col)
    b.box(glass, x - W / 2, y - D / 2, 0, x + W / 2, y + D / 2, Hh - 0.4)
    b.box(roof, x - W / 2 - 0.6, y - D / 2 - 0.6, Hh - 0.4, x + W / 2 + 0.6, y + D / 2 + 0.6, Hh)
    for k in range(18):
        xx = x - W / 2 + k * W / 17
        b.box(steel, xx - 0.07, y - D / 2 - 0.08, 0, xx + 0.07, y - D / 2 + 0.02, Hh - 0.4)
    b.box(plant, x - W / 2, y - D / 2 - 3.0, 0, x + W / 2, y - D / 2 - 2.2, 0.8)
    obs = b.finish()
    # warm lit interior behind the glass (stairs down to the tunnel)
    L = bpy.data.objects.new("pav_in", bpy.data.lights.new("pav_in", "AREA")); L.data.size = W - 2; L.data.size_y = D - 2
    L.data.shape = "RECTANGLE"; L.data.energy = 4000; L.data.color = (1.0, 0.86, 0.66); L.location = (x, y, Hh - 0.6)
    (col or bpy.context.scene.collection).objects.link(L)
    # sign letters on the planter wall
    bpy.ops.object.text_add(location=(x - 7.5, y - D / 2 - 3.02, 0.25), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.active_object; t.data.body = "TEROWONGAN SILATURAHIM"; t.data.size = 0.42
    t.data.extrude = 0.02
    t.data.materials.append(S.mat("sign_letters", (0.40, 0.40, 0.38), rough=0.4, metal=0.6))
    return obs


def tunnel_cutaway(col, p0=(-150.0, -70.0), p1=(-150.0, -132.0), depth=6.0):
    """underground passage drawn as a lit tube below a cut in the ground (diagram-like reveal for T1)"""
    wallm = S.mat("tun_wall", (0.40, 0.38, 0.34), rough=0.6, noise=0.06)
    floor = S.mat("tun_floor", (0.20, 0.19, 0.18), rough=0.3)
    light = S.mat("tun_light", (0.0, 0.0, 0.0), emit=((1.0, 0.86, 0.66), 6.0))
    earth = S.mat("tun_earth", (0.13, 0.085, 0.05), rough=0.95, noise=0.3, noise_scale=0.6, bump=0.3)
    x = p0[0]
    y0, y1 = min(p0[1], p1[1]), max(p0[1], p1[1])
    b = S.Builder("tunnel", col)
    # trench cut walls (earth section)
    b.box(earth, x - 6, y0, -depth - 1.5, x - 5.6, y1, 0.0)
    b.box(earth, x + 5.6, y0, -depth - 1.5, x + 6, y1, 0.0)
    b.box(earth, x - 6, y0, -depth - 1.6, x + 6, y1, -depth - 1.2)
    # the passage itself: floor, side walls, ceiling strip lights (open top = cutaway)
    b.box(floor, x - 3.5, y0, -depth, x + 3.5, y1, -depth + 0.15)
    b.box(wallm, x - 3.7, y0, -depth, x - 3.5, y1, -0.6)
    b.box(wallm, x + 3.5, y0, -depth, x + 3.7, y1, -0.6)
    for k in range(int((y1 - y0) / 4)):
        yy = y0 + 2 + k * 4
        b.box(light, x - 3.49, yy - 1.2, -2.4, x - 3.45, yy + 1.2, -2.2)
        b.box(light, x + 3.45, yy - 1.2, -2.4, x + 3.49, yy + 1.2, -2.2)
    obs = b.finish()
    L = bpy.data.objects.new("tun_l", bpy.data.lights.new("tun_l", "AREA"))
    L.data.shape = "RECTANGLE"; L.data.size = 6; L.data.size_y = y1 - y0; L.data.energy = 6000; L.data.color = (1.0, 0.88, 0.7)
    L.location = (x, (y0 + y1) / 2, -0.8); (col or bpy.context.scene.collection).objects.link(L)
    return obs
