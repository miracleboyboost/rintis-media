"""#13 extra sets: the coast where the sea draws back (shot J), the far lowland city for the aerial (L), and the
foundation/wall cutaway illustration (P)."""
import math, random
import bpy, bmesh
from mathutils import Vector
import jkt_lib as J
import kampung2 as K
import env_ph as E
from env_ph import pbr
import props13 as P
import world13 as W

X0 = 3000.0                       # shoreline (x) about 3 km north of the mosque
CUT = Vector((0.0, 0.0, 0.0))


def _heightfield(name, xs, ys, zf, mat, col):
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y, zf(x, y))) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = J.link(bpy.data.objects.new(name, me)); ob.data.materials.append(mat)
    W.to_col([ob], col)
    return ob


def beach_z(x, y):
    """land at +1.2 m, a sand beach, then a very gentle sea floor (about 1:90) so a 3 m drop bares ~250 m."""
    d = x - X0
    if d < -20:
        return 1.2
    if d < 25:
        return 1.2 - (d + 20) / 45 * 1.6
    return -0.4 - (d - 25) / 90.0 - 0.15 * math.sin(y * 0.05) * min(1, (d - 25) / 60)


def coast(col, f0, f1):
    rnd = random.Random(7)
    sand = pbr("c_sand", "coast_sand_04", scale=3.0, tint=(1.15, 1.08, 0.92), macro=0.35)
    floor = P.mud_mat("c_seabed", wet=0.9)
    xs = [X0 - 300 + i * 4.0 for i in range(76)] + [X0 + 4 + i * 6.0 for i in range(200)]
    ys = [-500 + j * 8.0 for j in range(126)]
    _heightfield("land", [x for x in xs if x <= X0 + 30], ys, beach_z, sand, col)
    _heightfield("seabed", [x for x in xs if x >= X0 + 26], ys, beach_z, floor, col)
    # sea: draws back from +0.3 m to -2.8 m
    sea = J.sea_water(size=2500, rgb=(46, 82, 84), wave=0.25)
    sea.location = (X0 + 2500 - 40, 0, 0.3)
    sea.keyframe_insert("location", index=2, frame=f0)
    sea.location.z = -2.8; sea.keyframe_insert("location", index=2, frame=f1)
    W.to_col([sea], col)
    # rocks and stranded fish/boats on the bared sea floor (appear as the water leaves)
    stone = J.flat("c_rock", (70, 66, 58), 0.8)
    o = []
    for i in range(160):
        x = rnd.uniform(X0 + 40, X0 + 330); y = rnd.uniform(-200, 220)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(0.3, 1.1))
        me = bpy.data.meshes.new("rock"); bm.to_mesh(me); bm.free()
        r = J.link(bpy.data.objects.new("rock", me)); r.data.materials.append(stone)
        r.location = (x, y, beach_z(x, y) - 0.1); r.scale = (1, rnd.uniform(0.6, 1.0), rnd.uniform(0.4, 0.7)); o.append(r)
    for i in range(6):
        x = X0 + 35 + i * 16 + rnd.uniform(-4, 4); y = rnd.uniform(-20, 40)
        b = J.boat((x, y, 0.3), rot=rnd.uniform(0, 3.14), L=rnd.uniform(8, 12), col=rnd.choice([(40, 92, 120), (150, 60, 40), (60, 110, 80)]), seed=i)
        bed = beach_z(x, y) + 0.45
        b.location.z = 0.3 + 0.2; b.keyframe_insert("location", index=2, frame=f0)
        tf = f0 + int((f1 - f0) * min(1.0, max(0.1, (0.3 + 0.2 - bed) / 3.1)))
        b.location.z = max(bed, 0.5 - 3.1 * (tf - f0) / (f1 - f0)); b.keyframe_insert("location", index=2, frame=tf)
        b.rotation_euler.x = 0.0; b.keyframe_insert("rotation_euler", index=0, frame=tf)
        b.rotation_euler.x = rnd.choice((-1, 1)) * 0.22; b.keyframe_insert("rotation_euler", index=0, frame=min(f1, tf + 18))
        o += [b] + list(b.children)
    # shore kampung, trees
    for i in range(40):
        x = X0 - 40 - rnd.uniform(0, 160); y = rnd.uniform(-300, 300)
        if abs(y) < 22 and x > X0 - 80:
            continue
        o += K.house(x, y, rnd.uniform(6, 8), rnd.uniform(5, 7), rnd.choice((1, 1, 2)), rnd, face=1, z=1.2)
    libs = [E.gltf_collection(a) for a in ("island_tree_01", "island_tree_02", "island_tree_03")]
    for i in range(40):
        x = X0 - 25 - rnd.uniform(0, 60); y = rnd.uniform(-300, 300)
        o.append(E.instance(rnd.choice(libs), (x, y, 1.2), rnd.uniform(0, 6.28), rnd.uniform(1.2, 1.6)))
    W.to_col(o, col)
    # curious people walking out onto the bared sea floor
    paths = []
    for i in range(5):
        y = rnd.uniform(-14, 30)
        paths.append([(X0 + 4 + rnd.uniform(-3, 3), y - 8), (X0 + 40 + rnd.uniform(0, 20), y + rnd.uniform(-4, 4))])
    arms = P.runners(col, paths, f0, f1, seed=3, z=1.2)
    for a in arms:   # walking pace, and follow the beach down
        fcs = [fc for fc in J.fcurves(a.animation_data.action) if fc.data_path == "location" and fc.array_index == 2] if False else []
    _follow_ground(arms)
    W.hills(col)
    return sea


def _follow_ground(arms):
    """re-key each walker's z so the feet stay on the sloping beach."""
    for a in arms:
        act = a.animation_data.action
        fx = fy = None
        for fc in J.fcurves(act):
            if fc.data_path == "location" and fc.array_index == 0:
                fx = fc
            if fc.data_path == "location" and fc.array_index == 1:
                fy = fc
        if not fx:
            continue
        for kp in fx.keyframe_points:
            f = kp.co[0]
            x = kp.co[1]; y = fy.evaluate(f) if fy else a.location.y
            a.location.z = beach_z(x, y)
            a.keyframe_insert("location", index=2, frame=f)


def far_city(col, seed=17):
    """instanced low houses over the lowland between the coast and 1 km inland of the mosque (aerial shot only)."""
    rnd = random.Random(seed)
    protos = []
    for k in range(6):
        c = bpy.data.collections.new(f"farhouse{k}"); bpy.context.scene.collection.children.link(c)
        w, d, h = rnd.uniform(7, 12), rnd.uniform(7, 12), rnd.choice((3.2, 3.2, 6.4, 9.6))
        b = J.box("fh", (0, 0, h / 2), (w, d, h), K.plaster())
        r = J.box("fhr", (0, 0, h + 0.15), (w + 0.8, d + 0.8, 0.2), K.roof_mat(rnd.choice(("rust", "zinc", "zinc", "zinc"))))
        W.to_col([b, r], c)
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
        protos.append(c)
    trees = [E.gltf_collection(a) for a in ("island_tree_01", "island_tree_02")]
    out = []
    for gx in range(-90, 300):
        for gy in range(-240, 240, 1):
            if rnd.random() > 0.03:
                continue
            x = gx * 10.0 + rnd.uniform(-4, 4); y = gy * 10.0 + rnd.uniform(-4, 4)
            if math.hypot(x, y) < 430 or x > X0 - 60:
                continue
            if rnd.random() < 0.82:
                out.append(E.instance(rnd.choice(protos), (x, y, 0), rnd.choice((0, 1.5708)) + rnd.uniform(-0.1, 0.1)))
            else:
                out.append(E.instance(rnd.choice(trees), (x, y, 0), rnd.uniform(0, 6.28), rnd.uniform(1.2, 1.7)))
    W.to_col(out, col)
    # the sea beyond the coast
    sea = J.sea_water(size=3000, rgb=(50, 70, 66), wave=0.2)
    sea.location = (X0 + 3000, 0, 0.6)
    W.to_col([sea], col)
    return out


def cutaway(col):
    """ILUSTRASI: section through the ground: mosque footing + plinth + 0.8 m brick wall (left) beside a house wall of
    single planks on a shallow footing (right). The camera looks at the cut face (y = CUT.y - 2)."""
    c = CUT
    soil = pbr("cut_soil", "brown_mud_dry", scale=2.5, tint=(0.72, 0.62, 0.50), macro=0.3, box=True)
    brick = pbr("cut_brick", "red_brick_03", scale=1.6, tint=(0.80, 0.74, 0.70), macro=0.2, box=True)
    conc = pbr("cut_conc", "concrete_wall_008", scale=2.0, tint=(0.66, 0.64, 0.60), macro=0.2, box=True)
    m = W.mats()
    grass = m["grass"]
    o = []
    y0 = c.y - 2.0
    # soil block with two pits holding the footings (rendered as solid soil around them)
    o.append(J.box("cut_soilL", (c.x - 1.0, c.y + 3.0, c.z - 5.0), (12.0, 10.0, 10.0), soil))
    o.append(J.box("cut_soilR", (c.x + 10.5, c.y + 3.0, c.z - 5.0), (11.0, 10.0, 10.0), soil))
    o.append(J.box("cut_grass", (c.x + 4.0, c.y + 3.0, c.z + 0.03), (26.0, 10.0, 0.06), grass))
    o.append(J.box("cut_back", (c.x + 4.0, c.y + 60.0, c.z - 0.02), (300.0, 100.0, 0.04), grass))
    # mosque: wide reinforced footing, stem wall, raised plinth, thick brick wall, plaster skin outside
    o.append(J.box("cut_footing", (c.x, c.y + 3.0 - 0.04, c.z - 3.3), (4.6, 10.0, 1.0), conc))
    o.append(J.box("cut_stem", (c.x, c.y + 3.0 - 0.04, c.z - 1.4), (1.4, 10.0, 2.8), conc))
    o.append(J.box("cut_plinth", (c.x - 2.0, c.y + 3.0, c.z + W.PL / 2), (5.0, 10.0, W.PL), m["step"]))
    o.append(J.box("cut_wall", (c.x, c.y + 3.0, c.z + W.PL + 4.0), (0.8, 10.0, 8.0), brick))
    o.append(J.box("cut_skin", (c.x + 0.42, c.y + 3.0 + 0.04, c.z + W.PL + 4.0), (0.05, 10.0, 8.0), m["white"]))
    o.append(J.box("cut_skin2", (c.x - 0.42, c.y + 3.0 + 0.04, c.z + W.PL + 4.0), (0.05, 10.0, 8.0), m["white"]))
    o.append(J.box("cut_roof", (c.x - 3.0, c.y + 3.0, c.z + W.PL + 8.15), (7.0, 10.0, 0.3), m["roof"]))
    o.append(J.box("cut_corn", (c.x + 0.4, c.y + 3.0, c.z + W.PL + 7.7), (1.2, 10.0, 0.5), m["trim"]))
    for k in range(6):
        o.append(J.box("cut_merl", (c.x + 0.2, c.y - 1.6 + k * 1.6, c.z + W.PL + 8.75), (0.35, 0.7, 0.9), m["trim"]))
    # the dark cut faces of soil are what the camera reads as "underground"; a thin edge line marks the ground
    o.append(J.box("cut_edge", (c.x + 4.0, y0 - 0.01, c.z - 0.03), (26.0, 0.02, 0.06), J.flat("cut_line", (40, 34, 26), 0.9)))
    # house: plank wall on posts with a shallow footing, tin roof
    planks = pbr("cut_planks", "weathered_planks", scale=1.2, macro=0.3, box=True)
    hx = c.x + 9.0
    o.append(J.box("cut_hfoot", (hx, c.y + 3.0 - 0.04, c.z - 0.25), (0.5, 10.0, 0.5), conc))
    o.append(J.box("cut_hwall", (hx, c.y + 3.0, c.z + 1.6), (0.12, 10.0, 3.2), planks))
    o.append(J.box("cut_hfloor", (hx - 2.0, c.y + 3.0, c.z + 0.25), (4.0, 10.0, 0.12), planks))
    r = J.box("cut_hroof", (hx - 1.6, c.y + 3.0, c.z + 3.5), (4.6, 10.0, 0.04), K.roof_mat("rust"))
    r.rotation_euler = (0, -0.18, 0); o.append(r)
    W.to_col(o, col)
    return o
