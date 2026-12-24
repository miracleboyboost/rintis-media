"""Surroundings of Istiqlal: ground, roads, the Ciliwung canal, trees, city blocks, Monas, Katedral."""
import bpy, math, random
import env_ph as E
import istiqlal_set as S


def plane(name, x0, y0, x1, y1, z, m, col=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, (u, v) in enumerate(((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
        uv.data[i].uv = (u / 10.0, v / 10.0)
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(m)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def water_mat():
    m = bpy.data.materials.get("canal_water")
    if m:
        return m
    m = S.mat("canal_water", (0.035, 0.045, 0.035), rough=0.08, spec=0.5, noise=0.2, noise_scale=0.3, bump=0.08)
    return m


def city_mat(name, wall, glass):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # windows: brick texture on (x+y, z) so every facade gets rows of windows
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    nt.links.new(sep.outputs["X"], add.inputs[0]); nt.links.new(sep.outputs["Y"], add.inputs[1])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(add.outputs[0], comb.inputs["X"]); nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    # one brick = one window bay (3 m wide, 3.6 m floor); mortar = spandrels / mullions
    br.inputs["Scale"].default_value = 1 / 6.0; br.inputs["Mortar Size"].default_value = 0.13
    br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.6
    br.inputs["Color1"].default_value = (*glass, 1); br.inputs["Color2"].default_value = (glass[0] * 1.3, glass[1] * 1.3, glass[2] * 1.3, 1)
    br.inputs["Mortar"].default_value = (*wall, 1)
    br.offset = 0.0; br.squash = 1.0
    nt.links.new(comb.outputs[0], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.28; rr.inputs["To Max"].default_value = 0.7
    nt.links.new(br.outputs["Fac"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def city(col=None, seed=5, radius=(600, 2200), n=170, avoid=None):
    rnd = random.Random(seed)
    b = S.Builder("city", col)
    mats = [city_mat(f"city_{i}", c, g) for i, (c, g) in
            enumerate([((0.20, 0.20, 0.21), (0.03, 0.045, 0.06)), ((0.16, 0.17, 0.18), (0.025, 0.045, 0.065)),
                       ((0.24, 0.22, 0.20), (0.04, 0.045, 0.05)), ((0.12, 0.13, 0.15), (0.02, 0.04, 0.06)),
                       ((0.19, 0.18, 0.16), (0.035, 0.04, 0.045))])]
    for _ in range(n * 3):
        if n <= 0:
            break
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(*radius)
        x, y = r * math.cos(a), r * math.sin(a)
        if avoid and avoid(x, y):
            continue
        w, d = rnd.uniform(25, 60), rnd.uniform(25, 60)
        h = rnd.choice([24, 30, 45, 60, 90, 120, 160]) * (1.4 if r > 900 else 1.0)
        b.box(rnd.choice(mats), x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, h)
        n -= 1
    return b.finish()


def kampung(houses_at, extent=2300, seed=9):
    """small low-rise buildings with terracotta / grey / rusty roofs filling the gaps between parks"""
    rnd = random.Random(seed)
    roofs = [S.mat("roof_terra", (0.26, 0.09, 0.05), rough=0.8, noise=0.25, noise_scale=0.4),
             S.mat("roof_grey", (0.16, 0.16, 0.15), rough=0.8, noise=0.2, noise_scale=0.4),
             S.mat("roof_rust", (0.20, 0.11, 0.07), rough=0.85, noise=0.3, noise_scale=0.4),
             S.mat("roof_light", (0.32, 0.31, 0.29), rough=0.8, noise=0.2, noise_scale=0.4)]
    walls = S.mat("house_wall", (0.25, 0.23, 0.20), rough=0.8, noise=0.35, noise_scale=0.05)
    b = S.Builder("kampung")
    step = 17.0
    y = -extent
    while y < extent:
        x = -extent
        while x < extent:
            px, py = x + rnd.uniform(-3, 3), y + rnd.uniform(-3, 3)
            if houses_at(px, py) and rnd.random() < 0.9:
                w, d = rnd.uniform(8, 15), rnd.uniform(8, 15)
                h = rnd.choice((4, 4, 7, 7, 10, 14))
                b.box(walls, px - w / 2, py - d / 2, 0, px + w / 2, py + d / 2, h)
                r = rnd.choice(roofs)
                if rnd.random() < 0.6:   # pitched roof
                    b.mesh_raw(r, [(px - w / 2 - 0.5, py - d / 2 - 0.5, h), (px + w / 2 + 0.5, py - d / 2 - 0.5, h),
                                   (px + w / 2 + 0.5, py + d / 2 + 0.5, h), (px - w / 2 - 0.5, py + d / 2 + 0.5, h),
                                   (px - w / 2 - 0.5, py, h + 2.5), (px + w / 2 + 0.5, py, h + 2.5)],
                               [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)])
                else:
                    b.box(r, px - w / 2, py - d / 2, h, px + w / 2, py + d / 2, h + 0.3)
            x += step
        y += step
    return b.finish()


def build_site(era="modern", lit=False, trees=True, cathedral=True, monas=True, city_blocks=True, tree_spacing=11.0,
               mosque=True, towers=None, clear=None):
    """era '1950' = no mosque, no towers; clear=(x0,x1,y0,y1) keeps an area free of trees (construction site)."""
    info = {}
    if towers is None:
        towers = era in ("modern",)
    if mosque:
        ist, geo = S.build_istiqlal(era=era, lit=lit)
    else:
        ist, geo = [], dict(hall=(-50, 50, -50, 50, 30.0), court=(-200, -78, -50, 50), minaret=(-194.5, 44.5), dome_z=33.0)
    info["ist"], info["geo"] = ist, geo
    grass = E.pbr("grass", "leafy_grass", scale=6.0, tint=(0.62, 0.80, 0.50))
    asph = E.pbr("asphalt", "asphalt_02", scale=4.0)
    pav = E.pbr("pavers", "patterned_concrete_pavers_03", scale=3.0, tint=(0.8, 0.78, 0.74))
    plane("ground_s", -2500, -2500, 2500, -91, -0.02, grass)
    plane("ground_n", -2500, -77, 2500, 2500, -0.02, grass)
    # roads framing the complex
    plane("road_front", -600, -112, 600, -96, 0.03, asph)
    plane("road_left", -262, -600, -246, 600, 0.01, asph)
    plane("road_right", 92, -600, 108, 600, 0.01, asph)
    plane("road_back", -600, 92, 600, 108, 0.03, asph)
    if mosque:
        plane("plaza", -240, -92, 88, -56, 0.02, pav)
        plane("plaza2", 52, -56, 88, 70, 0.02, pav)
    # canal along the front
    plane("canal", -600, -90, 600, -78, -0.6, water_mat())
    wall = S.mat("canal_wall", (0.24, 0.23, 0.21), rough=0.85, noise=0.2, noise_scale=0.5)
    bw = S.Builder("canalwalls")
    bw.box(wall, -600, -91, -1.2, 600, -90, 0.4); bw.box(wall, -600, -78, -1.2, 600, -77, 0.4)
    bw.finish()
    if cathedral:
        root, _ = S.build_cathedral(at=(-160.0, -175.0), rot=-math.pi / 2)   # facade to the west, nave runs east
        info["kat"] = root
    if monas:
        S.build_monas(at=(-520.0, 880.0))
    if city_blocks and towers:
        def avoid(x, y):
            return (-600 < x < 200 and -300 < y < 250) or (math.hypot(x + 520, y - 880) < 160)
        city(avoid=avoid)
    def houses_at(x, y):
        # urban fabric (kampung / low-rise) where the park noise is low and outside the Istiqlal-Lapangan Banteng zone
        from mathutils import noise, Vector
        if -330 < x < 180 and -300 < y < 180:
            return False
        if math.hypot(x + 520, y - 880) < 260 or (-700 < x < -330 and 300 < y < 1300):
            return False   # Monas park
        return noise.noise(Vector((x / 140.0, y / 140.0, 0.3))) < 0.05
    if city_blocks:
        kampung(houses_at)
    if trees:
        import trees as T
        from mathutils import noise, Vector
        def bad(x, y):
            if -212 < x < 62 and -60 < y < 74:   # buildings + courtyard
                return True
            if -98 < y < -74:                    # canal / front road edge
                return True
            if -222 < x < -92 and -198 < y < -150:   # cathedral
                return True
            if -240 < x < 88 and -92 < y < -56:      # plaza
                return True
            if -266 < x < -242 or 88 < x < 112 or 88 < y < 112 or -116 < y < -92:
                return True
            if math.hypot(x + 520, y - 880) < 150:
                return True
            return False
        def dens(x, y):
            n = noise.noise(Vector((x / 140.0, y / 140.0, 0.3)))
            d = 0.55 + 0.6 * n
            # tree-lined streets: always trees right next to the roads
            if 112 < x < 122 or -276 < x < -266 or 112 < y < 122 or -126 < y < -116:
                d = 1.0
            return max(0.0, min(1.0, d))
        def bad2(x, y):
            if clear and clear[0] < x < clear[1] and clear[2] < y < clear[3]:
                return True
            if not mosque and not clear and -96 < y < -74:
                return True
            return (bad(x, y) if mosque or clear else False) or houses_at(x, y)
        info["trees"] = T.forest((-1500, 1300, -1300, 1500), spacing=tree_spacing, seed=7, avoid=bad2, density=dens)
    return info
