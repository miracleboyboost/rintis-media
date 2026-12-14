"""#11 props, built from real dimensions: HK MP5 (1981 issue), M16A1, pistol, crutches, stretcher, ladder, ammo boxes,
paper targets, sandbags, folding table, floodlight tower, Thai Army 6x6 truck, jeep (M151-type), ambulance (1980s van),
command tent. Every builder returns a root empty; all parts parented to it."""
import math, random
import bpy, bmesh, mathutils
import n250 as K
import jkt_lib as J

rgb = K.rgb
V = mathutils.Vector


def _root(name, parent=None):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r)
    if parent:
        r.parent = parent
    return r


def bx(name, c, s, mat, root, rot=(0, 0, 0), bevel=0.0):
    o = J.box(name, c, s, mat); o.rotation_euler = rot; o.parent = root
    if bevel:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bevel; b.segments = 2
    return o


def cy(name, c, r, h, mat, root, rot=(0, 0, 0), n=16):
    o = J.cyl(name, c, r, h, mat, n, rot); o.parent = root
    return o


def M(name, col, rough=0.5, metal=0.0, emit=None, es=1.0):
    return K.mat_basic(name, rgb(*col) if isinstance(col[0], int) else col, rough, metal, emit=emit, es=es)


# ---------------------------------------------------------------- weapons (gun axis = +X, grip down -Z, origin at the grip)
def mp5(name, parent=None):
    r = _root(name, parent)
    blk = M("gun_black", (20, 20, 22), 0.45, 0.4)
    bx(name + "_rec", (0.10, 0, 0.06), (0.36, 0.05, 0.065), blk, r, bevel=0.006)
    bx(name + "_hg", (0.33, 0, 0.045), (0.16, 0.055, 0.055), blk, r, bevel=0.008)          # handguard
    cy(name + "_brl", (0.46, 0, 0.065), 0.011, 0.12, blk, r, rot=(0, math.pi / 2, 0))
    cy(name + "_ctube", (0.13, 0, 0.098), 0.014, 0.34, blk, r, rot=(0, math.pi / 2, 0))       # cocking tube
    bx(name + "_grip", (0.0, 0, -0.04), (0.04, 0.035, 0.11), blk, r, rot=(0, -0.25, 0))
    bx(name + "_trig", (0.04, 0, 0.0), (0.07, 0.03, 0.03), blk, r)
    mag = bx(name + "_mag", (0.17, 0, -0.06), (0.035, 0.025, 0.15), blk, r, rot=(0, 0.28, 0))     # curved 30-rd mag (tilted)
    bx(name + "_stock", (-0.16, 0, 0.055), (0.20, 0.04, 0.05), blk, r, bevel=0.006)
    bx(name + "_butt", (-0.27, 0, 0.03), (0.03, 0.045, 0.12), blk, r)
    bx(name + "_sight", (0.05, 0, 0.11), (0.03, 0.02, 0.03), blk, r)
    return r


def m16(name, parent=None):
    r = _root(name, parent)
    blk = M("gun_black", (20, 20, 22), 0.45, 0.4)
    bx(name + "_rec", (0.10, 0, 0.06), (0.30, 0.05, 0.07), blk, r, bevel=0.006)
    bx(name + "_carry", (0.10, 0, 0.12), (0.20, 0.02, 0.03), blk, r)                          # carry handle
    cy(name + "_hg", (0.42, 0, 0.065), 0.028, 0.34, blk, r, rot=(0, math.pi / 2, 0), n=12)     # round handguard
    cy(name + "_brl", (0.70, 0, 0.065), 0.009, 0.30, blk, r, rot=(0, math.pi / 2, 0))
    bx(name + "_fsight", (0.60, 0, 0.11), (0.02, 0.015, 0.07), blk, r)
    bx(name + "_grip", (0.0, 0, -0.04), (0.04, 0.035, 0.11), blk, r, rot=(0, -0.25, 0))
    bx(name + "_mag", (0.15, 0, -0.07), (0.035, 0.025, 0.17), blk, r, rot=(0, 0.12, 0))
    bx(name + "_stock", (-0.22, 0, 0.04), (0.30, 0.045, 0.07), blk, r, bevel=0.01)
    return r


def pistol(name, parent=None):
    r = _root(name, parent)
    blk = M("gun_black", (20, 20, 22), 0.45, 0.4)
    bx(name + "_slide", (0.06, 0, 0.05), (0.19, 0.03, 0.035), blk, r, bevel=0.004)
    bx(name + "_grip", (0.0, 0, -0.01), (0.035, 0.03, 0.10), blk, r, rot=(0, -0.2, 0))
    return r


def grenade(name, parent=None):
    r = _root(name, parent)
    g = M("grenade_olive", (58, 64, 40), 0.6)
    o = cy(name + "_b", (0, 0, 0), 0.03, 0.08, g, r, n=12)
    bx(name + "_lever", (0.02, 0, 0.05), (0.01, 0.015, 0.06), M("gun_black", (20, 20, 22), 0.45, 0.4), r)
    return r


def muzzle_flash(name, parent, frames, size=0.18):
    """short star-shaped flash (warm, not white) visible only on the given frames"""
    bm = bmesh.new()
    for k in range(4):
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=size * 0.32, radius2=0.0, depth=size)
        rot = mathutils.Matrix.Rotation(math.pi / 2, 4, "Y") @ mathutils.Matrix.Rotation(k * math.pi / 4, 4, "Z")
        bmesh.ops.transform(bm, matrix=mathutils.Matrix.Translation((size / 2, 0, 0)) @ rot, verts=ret["verts"])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    o.data.materials.append(K.mat_basic("flash_m", rgb(240, 150, 60), 0.5, emit=(1.0, 0.45, 0.10), es=25.0))
    L = bpy.data.objects.new(name + "_L", bpy.data.lights.new(name + "_L", "POINT")); bpy.context.scene.collection.objects.link(L)
    L.parent = parent; L.data.color = (1.0, 0.6, 0.3); L.data.shadow_soft_size = 0.05
    fs = set(frames)
    for f in range(min(frames) - 1, max(frames) + 2):
        on = f in fs
        o.hide_render = not on; o.keyframe_insert("hide_render", frame=f)
        L.data.energy = 120.0 if on else 0.0; L.data.keyframe_insert("energy", frame=f)
    return o


# ---------------------------------------------------------------- medical / access
def crutch(name, length=1.32, parent=None):
    """underarm crutch (wood, 1980s): two rails, hand grip, armpit pad, rubber tip. origin = tip on the floor, along +Z."""
    r = _root(name, parent)
    wood = M("crutch_wood", (120, 84, 52), 0.55)
    rub = M("crutch_rubber", (22, 22, 22), 0.8)
    for s in (-1, 1):
        o = cy(name + f"_rail{s}", (0, s * 0.035, length * 0.62), 0.011, length * 0.62, wood, r, n=8)
        o.rotation_euler = (s * 0.045, 0, 0)
    cy(name + "_shaft", (0, 0, length * 0.18), 0.013, length * 0.36, wood, r, n=8)
    bx(name + "_pad", (0, 0, length), (0.05, 0.16, 0.04), rub, r, bevel=0.01)
    cy(name + "_grip", (0, 0, length * 0.66), 0.013, 0.12, wood, r, rot=(math.pi / 2, 0, 0), n=8)
    cy(name + "_tip", (0, 0, 0.025), 0.02, 0.05, rub, r, n=10)
    return r


def stretcher(name, parent=None):
    """army canvas stretcher, 2.2 x 0.56 m, on short legs. origin = centre on the ground; long axis +X"""
    r = _root(name, parent)
    pole = M("str_pole", (120, 120, 116), 0.4, 0.6)
    canvas = M("str_canvas", (74, 80, 56), 0.85)
    for s in (-1, 1):
        cy(name + f"_pole{s}", (0, s * 0.28, 0.18), 0.018, 2.3, pole, r, rot=(0, math.pi / 2, 0), n=10)
    bx(name + "_can", (0, 0, 0.18), (1.9, 0.56, 0.01), canvas, r)
    for x in (-0.8, 0.8):
        for s in (-1, 1):
            bx(name + f"_leg{x}{s}", (x, s * 0.28, 0.09), (0.03, 0.03, 0.18), pole, r)
    return r


def blanket(name, length=1.7, parent=None):
    """dark green army blanket draped over a body on a stretcher (respectful: covers to the chest)"""
    r = _root(name, parent)
    bm = bmesh.new()
    ret = bmesh.ops.create_grid(bm, x_segments=16, y_segments=8, size=0.5)
    for v in bm.verts:
        x, y = v.co.x * length, v.co.y * 0.64
        z = 0.16 * math.cos(min(1, abs(y) / 0.32) * math.pi / 2) ** 0.5 - 0.02
        v.co = (x, y, max(0.0, z))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = r
    o.data.materials.append(M("blanket_m", (50, 58, 40), 0.95))
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = 0.01
    K.smooth(o)
    return r


def ladder(name, h=2.9, parent=None):
    """aluminium step ladder leaning on the fuselage. origin = foot centre, climbs along +Z (tilt by the caller)"""
    r = _root(name, parent)
    al = M("ladder_al", (150, 150, 146), 0.4, 0.8)
    for s in (-1, 1):
        bx(name + f"_rail{s}", (0, s * 0.22, h / 2), (0.05, 0.03, h), al, r)
    for k in range(int(h / 0.3)):
        bx(name + f"_rung{k}", (0, 0, 0.25 + k * 0.3), (0.04, 0.44, 0.03), al, r)
    return r


def ammo_box(name, old=False, parent=None):
    """M2A1 ammunition can (30 x 15 x 19 cm) - old one corroded"""
    r = _root(name, parent)
    if old:
        import env_ph as E
        m = E.pbr("ammo_rust", "rusty_metal_02", 1.2, tint=(0.75, 0.8, 0.6), macro=0.4, box=True)
    else:
        m = M("ammo_new", (62, 70, 44), 0.5, 0.3)
    bx(name + "_b", (0, 0, 0.095), (0.30, 0.15, 0.19), m, r, bevel=0.006)
    bx(name + "_lid", (0, 0, 0.195), (0.31, 0.16, 0.02), m, r, bevel=0.004)
    bx(name + "_hdl", (0, 0, 0.215), (0.12, 0.02, 0.015), M("gun_black", (20, 20, 22), 0.45, 0.4), r)
    return r


def crate(name, parent=None, col=(70, 78, 48), size=(0.8, 0.5, 0.35)):
    r = _root(name, parent)
    m = M(f"crate_{col}", col, 0.75)
    bx(name + "_b", (0, 0, size[2] / 2), size, m, r, bevel=0.01)
    for x in (-size[0] / 2 + 0.05, size[0] / 2 - 0.05):
        bx(name + f"_band{x}", (x, 0, size[2] / 2), (0.04, size[1] + 0.01, size[2] + 0.01), M("crate_band", (40, 40, 36), 0.6, 0.5), r)
    return r


def table(name, w=1.8, d=0.75, parent=None):
    r = _root(name, parent)
    top = M("table_top", (92, 70, 48), 0.6)
    leg = M("table_leg", (60, 60, 58), 0.5, 0.6)
    bx(name + "_top", (0, 0, 0.74), (w, d, 0.03), top, r)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(name + f"_leg{sx}{sy}", (sx * (w / 2 - 0.05), sy * (d / 2 - 0.05), 0.37), (0.03, 0.03, 0.74), leg, r)
    return r


def target(name, parent=None, holes_from=None):
    """paper silhouette target on a wooden frame. faces -Y (the shooter stands at -Y). holes appear from holes_from"""
    r = _root(name, parent)
    wood = M("tgt_wood", (110, 86, 58), 0.8)
    paper = M("tgt_paper", (196, 186, 160), 0.9)
    black = M("tgt_black", (24, 24, 24), 0.9)
    for s in (-1, 1):
        bx(name + f"_post{s}", (s * 0.36, 0, 0.9), (0.05, 0.05, 1.8), wood, r)
    bx(name + "_paper", (0, -0.03, 1.3), (0.62, 0.005, 0.9), paper, r)
    # silhouette: head + torso
    o = cy(name + "_head", (0, -0.04, 1.58), 0.09, 0.004, black, r, rot=(math.pi / 2, 0, 0), n=20)
    bx(name + "_torso", (0, -0.04, 1.2), (0.36, 0.004, 0.5), black, r)
    if holes_from is not None:
        rnd = random.Random(hash(name) & 0xffff)
        holem = M("tgt_hole", (8, 8, 8), 1.0)
        for k in range(9):
            h = cy(name + f"_hole{k}", (rnd.uniform(-0.1, 0.1), -0.046, 1.2 + rnd.uniform(-0.12, 0.25)), 0.012, 0.003, paper if False else holem, r,
                   rot=(math.pi / 2, 0, 0), n=8)
            f = holes_from + k * 2
            h.hide_render = True; h.keyframe_insert("hide_render", frame=f - 1)
            h.hide_render = False; h.keyframe_insert("hide_render", frame=f)
    return r


def sandbags(name, n=6, rows=3, parent=None):
    r = _root(name, parent)
    m = M("sandbag", (120, 106, 78), 0.95)
    for j in range(rows):
        for i in range(n - (j % 2)):
            x = (i - (n - 1) / 2 + 0.5 * (j % 2)) * 0.62
            o = bx(name + f"_{i}_{j}", (x, 0, 0.11 + j * 0.2), (0.6, 0.36, 0.2), m, r, bevel=0.06)
    return r


def floodlight(name, h=9.0, aim=None, energy=2500.0, parent=None):
    """lattice mast + 4 lamp heads + one real spot light (warm sodium-ish, not white)"""
    r = _root(name, parent)
    steel = M("mast_steel", (110, 110, 106), 0.5, 0.6)
    cy(name + "_mast", (0, 0, h / 2), 0.09, h, steel, r, n=8)
    bx(name + "_bar", (0, 0, h), (1.6, 0.12, 0.12), steel, r)
    lamp = M("flood_lamp", (180, 170, 150), 0.3, emit=(1.0, 0.78, 0.50), es=8.0)
    for k in range(4):
        bx(name + f"_head{k}", (-0.6 + k * 0.4, -0.15, h + 0.12), (0.32, 0.12, 0.26), lamp, r)
    L = bpy.data.objects.new(name + "_spot", bpy.data.lights.new(name + "_spot", "SPOT"))
    bpy.context.scene.collection.objects.link(L); L.parent = r
    L.location = (0, -0.3, h + 0.1)
    L.data.energy = energy; L.data.spot_size = math.radians(95); L.data.spot_blend = 0.6
    L.data.color = (1.0, 0.80, 0.56); L.data.shadow_soft_size = 0.6
    L.rotation_euler = (math.radians(55), 0, 0)   # tilted down toward -Y
    return r


# ---------------------------------------------------------------- vehicles (+X forward, origin on the ground at the centre)
def _wheels(name, r, xs, half_track, rad, width, root):
    tyre = M("tyre", (18, 18, 18), 0.85)
    hub = M("hub_olive", (60, 66, 44), 0.5, 0.3)
    for x in xs:
        for s in (-1, 1):
            K.wheel(f"{name}_w{x}{s}", rad, width, tyre, hub, root, (x, s * half_track, rad))


def thai_truck(name, parent=None, seed=0):
    """Thai Army 2.5-t 6x6 (M35 family): olive drab cab, canvas-covered cargo bed"""
    r = _root(name, parent)
    od = M("od_paint", (64, 70, 46), 0.6, 0.1)
    can = M("canvas_od", (70, 74, 52), 0.95)
    dark = M("truck_dark", (20, 20, 20), 0.6)
    glass = M("truck_glass", (12, 14, 16), 0.08)
    bx(name + "_frame", (0, 0, 0.95), (6.6, 1.0, 0.25), dark, r)
    bx(name + "_hood", (2.55, 0, 1.45), (1.4, 1.55, 0.8), od, r, bevel=0.03)
    bx(name + "_grille", (3.26, 0, 1.35), (0.06, 1.3, 0.6), dark, r)
    bx(name + "_cab", (1.45, 0, 1.85), (1.0, 2.1, 1.4), od, r, bevel=0.03)
    bx(name + "_ws", (1.96, 0, 2.15), (0.03, 1.8, 0.6), glass, r)
    for s in (-1, 1):
        bx(name + f"_fender{s}", (2.6, s * 1.05, 1.15), (1.3, 0.45, 0.08), od, r)
        cy(name + f"_lamp{s}", (3.3, s * 0.75, 1.55), 0.1, 0.06, M("lamp_glass", (60, 56, 40), 0.2), r, rot=(0, math.pi / 2, 0), n=12)
    bx(name + "_bed", (-1.3, 0, 1.35), (4.2, 2.3, 0.6), od, r)
    # canvas cover on bows
    bm = bmesh.new()
    prof = [(-1.15, 1.6), (-1.15, 2.6), (-0.8, 2.95), (0.0, 3.05), (0.8, 2.95), (1.15, 2.6), (1.15, 1.6)]
    for xx in (-3.4, 0.8):
        pass
    verts = []
    for xx in (-3.4, 0.8):
        verts.append([bm.verts.new((xx, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((verts[0][i], verts[0][i + 1], verts[1][i + 1], verts[1][i]))
    bm.faces.new(verts[1]); bm.faces.new(list(reversed(verts[0])))
    me = bpy.data.meshes.new(name + "_canvas"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name + "_canvas", me); bpy.context.scene.collection.objects.link(o); o.parent = r
    o.data.materials.append(can); K.smooth(o, 50)
    _wheels(name, r, (2.6, -0.9, -2.3), 0.95, 0.55, 0.32, r)
    return r


def jeep(name, parent=None, col=(64, 70, 46)):
    """M151-type 1/4-t utility vehicle, open top"""
    r = _root(name, parent)
    od = M(f"jeep_{col}", col, 0.6, 0.1)
    dark = M("truck_dark", (20, 20, 20), 0.6)
    bx(name + "_body", (0, 0, 0.75), (3.3, 1.6, 0.55), od, r, bevel=0.03)
    bx(name + "_hood", (1.05, 0, 1.05), (1.1, 1.5, 0.12), od, r, bevel=0.02)
    bx(name + "_grille", (1.62, 0, 0.85), (0.05, 1.2, 0.45), dark, r)
    bx(name + "_ws", (0.45, 0, 1.35), (0.04, 1.5, 0.5), M("jeep_ws", (30, 34, 36), 0.1), r, rot=(0, -0.2, 0))
    for s in (-1, 1):
        bx(name + f"_seat{s}", (-0.1, s * 0.4, 1.05), (0.45, 0.45, 0.12), dark, r)
    bx(name + "_rseat", (-0.95, 0, 1.05), (0.45, 1.2, 0.12), dark, r)
    _wheels(name, r, (1.1, -1.05), 0.72, 0.38, 0.24, r)
    return r


def ambulance(name, parent=None):
    """early-1980s van ambulance: off-white (rule 42), red stripe + cross, rear doors (keyable hinges), red roof beacon"""
    r = _root(name, parent)
    wht = M("amb_white", (200, 200, 194), 0.4, coat=0.0) if False else K.mat_paint_white("amb_white")
    red = M("amb_red", (176, 28, 30), 0.5)
    dark = M("truck_dark", (20, 20, 20), 0.6)
    glass = M("truck_glass", (12, 14, 16), 0.08)
    bx(name + "_body", (-0.4, 0, 1.35), (3.8, 1.9, 1.9), wht, r, bevel=0.06)
    bx(name + "_cab", (1.95, 0, 1.15), (1.0, 1.85, 1.5), wht, r, bevel=0.08)
    bx(name + "_ws", (2.42, 0, 1.55), (0.05, 1.6, 0.6), glass, r, rot=(0, -0.3, 0))
    for s in (-1, 1):
        bx(name + f"_stripe{s}", (0.2, s * 0.955, 1.25), (4.8, 0.01, 0.16), red, r)
        bx(name + f"_crossh{s}", (-0.8, s * 0.956, 1.85), (0.6, 0.01, 0.18), red, r)
        bx(name + f"_crossv{s}", (-0.8, s * 0.956, 1.85), (0.18, 0.01, 0.6), red, r)
        bx(name + f"_sidewin{s}", (1.95, s * 0.93, 1.55), (0.6, 0.01, 0.5), glass, r)
    bx(name + "_floor_in", (-0.6, 0, 0.52), (3.2, 1.7, 0.04), M("amb_floor", (60, 62, 60), 0.6), r)
    # van nose: bonnet, grille, lamps, bumpers, dark sill (so it reads as a vehicle, not a box)
    bx(name + "_hood", (2.72, 0, 0.88), (0.62, 1.82, 0.62), wht, r, bevel=0.1)
    bx(name + "_grille", (3.035, 0, 0.86), (0.02, 1.1, 0.34), dark, r)
    lamp = M("amb_lamp", (178, 176, 160), 0.1)
    for s in (-1, 1):
        bx(name + f"_hl{s}", (3.04, s * 0.7, 0.9), (0.03, 0.22, 0.2), lamp, r, bevel=0.04)
        bx(name + f"_tl{s}", (-2.33, s * 0.82, 0.75), (0.03, 0.14, 0.22), red, r)
    chrome = M("amb_bumper", (120, 122, 122), 0.35, metal=1.0)
    bx(name + "_bumper_f", (3.08, 0, 0.5), (0.1, 1.92, 0.16), chrome, r)
    bx(name + "_bumper_r", (-2.36, 0, 0.5), (0.1, 1.92, 0.16), chrome, r)
    bx(name + "_sill", (0.3, 0, 0.5), (5.2, 1.93, 0.14), dark, r)
    # rear doors on hinges
    doors = []
    for s in (-1, 1):
        hg = bpy.data.objects.new(name + f"_dh{s}", None); bpy.context.scene.collection.objects.link(hg); hg.parent = r
        hg.location = (-2.31, s * 0.94, 0)
        d = bx(name + f"_door{s}", (0, -s * 0.47, 1.35), (0.05, 0.93, 1.85), wht, hg)
        bx(name + f"_dwin{s}", (-0.03, -s * 0.47, 1.75), (0.01, 0.6, 0.45), glass, hg)
        doors.append(hg)
    bcn = M("amb_beacon", (150, 30, 24), 0.3, emit=(1.0, 0.12, 0.06), es=0.0)
    bx(name + "_beacon", (1.6, 0, 2.38), (0.25, 0.9, 0.12), bcn, r, bevel=0.03)
    _wheels(name, r, (1.6, -1.5), 0.82, 0.36, 0.22, r)
    return r, doors, bcn


def beacon_flash(mat, f0, f1, period=14, es=9.0):
    s = mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f in range(f0, f1, period // 2):
        on = ((f - f0) // (period // 2)) % 2 == 0
        s.default_value = es if on else 0.4; s.keyframe_insert("default_value", frame=f)


def tent(name, w=5.0, d=4.0, h=2.6, parent=None):
    """army command tent, olive canvas, open front"""
    r = _root(name, parent)
    can = M("canvas_od", (70, 74, 52), 0.95)
    bm = bmesh.new()
    a = [bm.verts.new(v) for v in ((-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0),
                                   (-w / 2, -d / 2, h * 0.65), (w / 2, -d / 2, h * 0.65), (w / 2, d / 2, h * 0.65), (-w / 2, d / 2, h * 0.65),
                                   (-w / 2, 0, h), (w / 2, 0, h))]
    for f in ((1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 9, 8), (5, 6, 9), (6, 7, 8, 9), (7, 4, 8)):
        bm.faces.new([a[i] for i in f])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = r
    o.data.materials.append(can)
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = 0.02
    L = bpy.data.objects.new(name + "_bulb", bpy.data.lights.new(name + "_bulb", "POINT"))
    bpy.context.scene.collection.objects.link(L); L.parent = r; L.location = (0, 0, h * 0.8)
    L.data.energy = 60.0; L.data.color = (1.0, 0.74, 0.45); L.data.shadow_soft_size = 0.1
    return r


def edge_lights(name, pts, col, es=6.0, parent=None):
    """runway/taxiway edge lights: one mesh of small domes (emissive, small)"""
    bm = bmesh.new()
    for p in pts:
        ret = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=4, radius=0.12)
        bmesh.ops.translate(bm, vec=(p[0], p[1], 0.3), verts=ret["verts"])
        ret2 = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.04, radius2=0.04, depth=0.3)
        bmesh.ops.translate(bm, vec=(p[0], p[1], 0.15), verts=ret2["verts"])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.data.materials.append(K.mat_basic(name + "_m", rgb(*col), 0.4, emit=rgb(*col), es=es))
    return o
