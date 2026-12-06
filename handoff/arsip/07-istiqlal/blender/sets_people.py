"""Interior period sets for the people shots: Silaban's 1955 office (Bogor) and the jury hall at the Istana."""
import bpy, bmesh, math, os
from mathutils import Vector
import istiqlal_set as S

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")


def img_mat(name, fn, rough=0.7, spec=0.3, gain=1.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEX, fn))
    if gain != 1.0:
        mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"
        mm.inputs["Factor"].default_value = 1.0; mm.inputs["B"].default_value = (gain, gain, gain, 1)
        nt.links.new(t.outputs["Color"], mm.inputs["A"]); nt.links.new(mm.outputs["Result"], b.inputs["Base Color"])
    else:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    return m


def quad(name, corners, m, col=None, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    me = bpy.data.meshes.new(name)
    me.from_pydata(corners, [], [(0, 1, 2, 3)])
    ul = me.uv_layers.new()
    for i in range(4):
        ul.data[i].uv = uv[i]
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(m)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def board(name, fn, center, w, h, tilt_deg=0.0, yaw_deg=0.0, thick=0.02, col=None, backing=None):
    """a drawing board: image quad on a thin backing, tilted back by tilt_deg, facing -Y before yaw."""
    from mathutils import Matrix
    R = Matrix.Rotation(math.radians(yaw_deg), 4, "Z") @ Matrix.Rotation(math.radians(-tilt_deg), 4, "X")
    c = Vector(center)
    pts = [c + (R @ Vector(p)) for p in ((-w / 2, -thick / 2 - 0.002, -h / 2), (w / 2, -thick / 2 - 0.002, -h / 2),
                                         (w / 2, -thick / 2 - 0.002, h / 2), (-w / 2, -thick / 2 - 0.002, h / 2))]
    q = quad(name, [tuple(p) for p in pts], img_mat(name + "_m", fn), col)
    bk = S.Builder(name + "_bk", col)
    bk.box(backing or S.mat("board_back", (0.24, 0.19, 0.13), rough=0.7), -w / 2 - 0.01, -thick / 2, -h / 2 - 0.01, w / 2 + 0.01, thick / 2, h / 2 + 0.01)
    ob = bk.finish()[0]
    ob.matrix_world = Matrix.Translation(c) @ R
    return q, ob


def wood():
    return S.mat("wood_dark", (0.12, 0.065, 0.035), rough=0.45, noise=0.25, noise_scale=30, bump=0.05)


def office(col=None):
    """Silaban's drawing office, 1955. Origin = room centre floor. Window wall at +Y, drafting table near it."""
    import env_ph as E
    col = col or bpy.context.scene.collection
    X0, X1, Y0, Y1, Hh = -4.0, 4.0, -3.5, 3.0, 3.6
    plaster = S.mat("off_plaster", (0.40, 0.37, 0.31), rough=0.9, noise=0.08, noise_scale=3)
    wains = S.mat("off_wainscot", (0.09, 0.13, 0.11), rough=0.5, noise=0.06)
    frame = S.mat("off_window_frame", (0.16, 0.11, 0.06), rough=0.55)
    metal = S.mat("off_lamp", (0.08, 0.13, 0.10), rough=0.35, metal=0.6)
    brass = S.mat("off_brass", (0.45, 0.33, 0.14), rough=0.3, metal=1.0)
    floor = E.pbr("off_floor", "dark_wooden_planks", scale=2.0, tint=(0.75, 0.68, 0.62))
    b = S.Builder("office", col)
    b.box(floor, X0, Y0, -0.05, X1, Y1, 0)
    # walls with two tall windows in the +Y wall (x = -2.4..-0.9 and 0.9..2.4, z 0.9..2.9)
    b.box(plaster, X0 - 0.2, Y0, 0, X0, Y1, Hh); b.box(plaster, X1, Y0, 0, X1 + 0.2, Y1, Hh)
    b.box(plaster, X0, Y0 - 0.2, 0, X1, Y0, Hh)
    b.box(plaster, X0, Y0, Hh, X1, Y1, Hh + 0.1)
    wins = ((-2.4, -0.9), (0.9, 2.4))
    xs = [X0] + [v for w in wins for v in w] + [X1]
    for i in range(0, len(xs), 2):
        b.box(plaster, xs[i], Y1, 0, xs[i + 1], Y1 + 0.25, Hh)
    for (a, c) in wins:
        b.box(plaster, a, Y1, 0, c, Y1 + 0.25, 0.9); b.box(plaster, a, Y1, 2.9, c, Y1 + 0.25, Hh)
        # wooden frame + mullions + upper louvres (jalousie)
        for x in (a, (a + c) / 2, c):
            b.box(frame, x - 0.04, Y1 + 0.08, 0.9, x + 0.04, Y1 + 0.16, 2.9)
        for z in (0.9, 2.3, 2.9):
            b.box(frame, a, Y1 + 0.08, z - 0.04, c, Y1 + 0.16, z + 0.04)
        for k in range(6):
            z = 2.36 + k * 0.09
            b.box(frame, a, Y1 + 0.10, z, c, Y1 + 0.14, z + 0.045)
    # wainscot band on all walls
    b.box(wains, X0, Y0, 0, X0 + 0.02, Y1, 1.05); b.box(wains, X1 - 0.02, Y0, 0, X1, Y1, 1.05)
    b.box(wains, X0, Y0, 0, X1, Y0 + 0.02, 1.05)
    # drafting table at (0.4, 1.6): A-frame legs, tilted board (drawing applied separately)
    tx, ty = 0.4, 1.7
    for sx in (-0.65, 0.65):
        b.box(wood(), tx + sx - 0.03, ty - 0.35, 0, tx + sx + 0.03, ty - 0.29, 0.86)
        b.box(wood(), tx + sx - 0.03, ty + 0.29, 0, tx + sx + 0.03, ty + 0.35, 0.98)
        b.box(wood(), tx + sx - 0.03, ty - 0.35, 0.15, tx + sx + 0.03, ty + 0.35, 0.2)
    # side desk with books, lamp, rolls
    dx, dy = -2.6, 1.9
    b.box(wood(), dx - 0.7, dy - 0.4, 0.72, dx + 0.7, dy + 0.4, 0.76)
    for sx in (-0.65, 0.65):
        for sy in (-0.35, 0.35):
            b.box(wood(), dx + sx - 0.03, dy + sy - 0.03, 0, dx + sx + 0.03, dy + sy + 0.03, 0.72)
    book_cols = [(0.20, 0.06, 0.04), (0.06, 0.10, 0.16), (0.10, 0.12, 0.06), (0.25, 0.20, 0.12), (0.14, 0.05, 0.05)]
    for k in range(7):
        bm_ = S.mat(f"book{k % 5}", book_cols[k % 5], rough=0.7)
        b.box(bm_, dx - 0.6 + k * 0.05, dy + 0.2, 0.76, dx - 0.56 + k * 0.05, dy + 0.38, 0.76 + 0.22 + 0.03 * (k % 3))
    paper_m = S.mat("roll_paper", (0.62, 0.58, 0.48), rough=0.8)
    for k in range(3):
        b.cyl(paper_m, dx + 0.1 + k * 0.12, dy - 0.1, 0.80, 0.80, 0.04, seg=16)
    obs = b.finish()
    # rolls lie along X: build separately
    for k in range(3):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.9, location=(dx + 0.15, dy - 0.2 + k * 0.09, 0.80), rotation=(0, math.pi / 2, 0))
        r = bpy.context.active_object; r.data.materials.append(paper_m)
    # warm lamp light over the drafting table (fixture out of frame)
    lp = bpy.data.objects.new("desk_lamp", bpy.data.lights.new("desk_lamp", "SPOT"))
    lp.data.energy = 45; lp.data.spot_size = math.radians(80); lp.data.color = (1.0, 0.78, 0.5); lp.data.shadow_soft_size = 0.1
    lp.location = (tx + 0.3, ty - 0.2, 2.3); lp.rotation_euler = (math.radians(-20), 0, 0); col.objects.link(lp)
    # framed photo + calendar + shelf on the left wall for period detail
    fr = S.Builder("walldeco", col)
    fr.box(wood(), X0 + 0.02, -1.2, 1.55, X0 + 0.05, -0.2, 2.25)
    fr.box(S.mat("photo_dark", (0.10, 0.09, 0.08), rough=0.4), X0 + 0.05, -1.12, 1.62, X0 + 0.055, -0.28, 2.18)
    fr.box(wood(), X0 + 0.02, 0.6, 1.9, X0 + 0.35, 2.4, 1.94)
    for k in range(10):
        fr.box(S.mat(f"book{k % 5}", book_cols[k % 5], rough=0.7), X0 + 0.05, 0.7 + k * 0.08, 1.94, X0 + 0.3, 0.76 + k * 0.08, 2.2 + 0.03 * (k % 3))
    fr.finish()
    # drawing on the board (tilt 25 deg towards the person standing at -Y)
    board("drawing_ist", "draw_ist.png", (tx, ty + 0.05, 1.08), 1.25, 0.9, tilt_deg=-25, col=col)
    # T-square + triangle
    ts = S.Builder("tsq", col)
    ts.box(S.mat("tsq_wood", (0.30, 0.18, 0.08), rough=0.4), -0.68, -0.03, -0.004, 0.62, 0.03, 0.006)
    tso = ts.finish()[0]
    from mathutils import Matrix
    tso.matrix_world = Matrix.Translation((tx, ty + 0.05 - 0.035, 1.08 - 0.18)) @ Matrix.Rotation(math.radians(25), 4, "X") @ Matrix.Translation((0, -0.012, 0))
    # outside: real park panorama seen through the windows (kept dim: rule 42) + low sun for floor shafts
    E.hdri_world("rooitou_park", light=0.35, sun=0.0, bg_gain=0.42)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 5.0; sun.data.color = (1.0, 0.9, 0.75); sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(55), 0, math.radians(200)); col.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
    fill.data.size = 3.0; fill.data.energy = 160; fill.data.color = (0.85, 0.92, 1.0)
    fill.location = (0, Y1 - 0.3, 2.0); fill.rotation_euler = (math.radians(-90), 0, 0); col.objects.link(fill)
    bounce = bpy.data.objects.new("bounce", bpy.data.lights.new("bounce", "AREA"))
    bounce.data.size = 5; bounce.data.energy = 120; bounce.data.color = (1.0, 0.85, 0.7)
    bounce.location = (0, -1.0, Hh - 0.1); col.objects.link(bounce)
    return dict(table=(tx, ty), desk=(dx, dy))


def jury_hall(col=None):
    """Istana Negara style hall: cream walls, tall shuttered windows, marble floor, chandelier, easels in a row,
    jury table with green cloth. Origin = centre. Easels along y = 2.0 facing -Y."""
    col = col or bpy.context.scene.collection
    X0, X1, Y0, Y1, Hh = -9.0, 9.0, -6.0, 4.5, 6.5
    wall = S.mat("ist_wall", (0.34, 0.32, 0.28), rough=0.85, noise=0.06)
    pil = S.mat("ist_pilaster", (0.31, 0.29, 0.26), rough=0.7)
    shutter = S.mat("ist_shutter", (0.07, 0.11, 0.08), rough=0.6)
    floor = S.mat("ist_floor", (0.30, 0.28, 0.25), rough=0.25, spec=0.5, noise=0.15, noise_scale=1.5)
    cloth = S.mat("green_cloth", (0.03, 0.09, 0.05), rough=0.95)
    b = S.Builder("hall", col)
    b.box(floor, X0, Y0, -0.05, X1, Y1, 0)
    b.box(wall, X0 - 0.3, Y0, 0, X0, Y1, Hh); b.box(wall, X1, Y0, 0, X1 + 0.3, Y1, Hh)
    b.box(wall, X0, Y1, 0, X1, Y1 + 0.3, Hh); b.box(wall, X0, Y0 - 0.3, 0, X1, Y0, Hh)
    b.box(wall, X0, Y0, Hh, X1, Y1, Hh + 0.2)
    # cornice + pilasters + tall dark green shutters on the back wall
    b.box(pil, X0, Y1 - 0.25, Hh - 0.5, X1, Y1, Hh - 0.2)
    for k in range(-3, 4):
        x = k * 2.6
        b.box(pil, x - 0.3, Y1 - 0.2, 0, x + 0.3, Y1, Hh - 0.5)
        if k < 3:
            xm = x + 1.3
            b.box(shutter, xm - 0.6, Y1 - 0.06, 0.6, xm + 0.6, Y1 - 0.02, 4.4)
            b.box(pil, xm - 0.7, Y1 - 0.12, 4.4, xm + 0.7, Y1 - 0.02, 4.6)
    # skirting
    b.box(S.mat("skirting", (0.10, 0.07, 0.05), rough=0.5), X0, Y1 - 0.04, 0, X1, Y1, 0.25)
    # jury table
    b.box(cloth, -3.0, -2.6, 0.74, 3.0, -1.6, 0.78)
    b.box(cloth, -3.0, -2.62, 0.2, 3.0, -2.58, 0.78)
    obs = b.finish()
    # easels with the entries
    easels = []
    names = ["draw_alt0.png", "draw_alt1.png", "draw_ist.png", "draw_alt2.png"]
    tags = ["tag_alt0.png", "tag_alt1.png", "tag_ketuhanan.png", "tag_alt2.png"]
    for k, (fn, tg) in enumerate(zip(names, tags)):
        x = -4.5 + k * 3.0
        eb = S.Builder(f"easel{k}", col)
        for sx in (-0.45, 0.45):
            eb.box(wood(), x + sx - 0.025, 2.0, 0, x + sx + 0.025, 2.05, 2.3)
        eb.box(wood(), x - 0.025, 2.35, 0, x + 0.025, 2.4, 2.1)
        eb.box(wood(), x - 0.6, 1.94, 0.86, x + 0.6, 2.06, 0.9)
        eb.finish()
        board(f"entry{k}", fn, (x, 1.98, 1.36), 1.2, 0.86, tilt_deg=-8, col=col)
        board(f"tag{k}", tg, (x, 1.93, 0.80), 0.42, 0.13, tilt_deg=0, thick=0.004, col=col)
        easels.append((x, 1.98))
    # chandelier glow + window light
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, -1, Hh - 1.2))
    ch = bpy.context.active_object; ch.data.materials.append(S.mat("chand", (0.35, 0.30, 0.20), rough=0.2, metal=1.0, emit=((1.0, 0.82, 0.55), 3.0)))
    L = bpy.data.objects.new("chand_l", bpy.data.lights.new("chand_l", "POINT")); L.data.energy = 260; L.data.color = (1.0, 0.82, 0.58)
    L.data.shadow_soft_size = 0.6; L.location = (0, -1, Hh - 1.6); col.objects.link(L)
    for x in (-5, 0, 5):
        A = bpy.data.objects.new("winlight", bpy.data.lights.new("winlight", "AREA"))
        A.data.size = 3.0; A.data.energy = 220; A.data.color = (1.0, 0.93, 0.82)
        A.location = (x, -5.5, 3.5); A.rotation_euler = (math.radians(70), 0, 0); col.objects.link(A)
    w = bpy.data.worlds.new("Wh"); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.4, 0.38, 0.34, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12
    return dict(easels=easels, table=(0, -2.1))


def envelope_props(col=None):
    """J5 close-up: envelope + typed card on the green cloth table (around origin, z=0.78)."""
    col = col or bpy.context.scene.collection
    cloth = S.mat("green_cloth", (0.03, 0.09, 0.05), rough=0.95)
    b = S.Builder("tablec", col); b.box(cloth, -1.5, -1.0, 0.70, 1.5, 1.0, 0.78); b.box(wood(), -1.5, -1.0, 0.0, 1.5, 1.0, 0.70); b.finish()
    env = quad("envelope", [(-0.30, -0.05, 0.781), (0.06, -0.05, 0.781), (0.06, 0.18, 0.781), (-0.30, 0.18, 0.781)], img_mat("env_m", "envelope.png"), col)
    env.rotation_euler = (0, 0, math.radians(-8))
    cd = quad("card", [(-0.05, -0.18, 0.786), (0.20, -0.18, 0.786), (0.20, -0.03, 0.786), (-0.05, -0.03, 0.786)], img_mat("card_m", "card.png"), col)
    cd.rotation_euler = (0, 0, math.radians(5))
    return env, cd
