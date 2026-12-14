"""#11 Woyla 1981: ONE continuous world at real scale (Palembang -> Penang -> Bangkok, Jakarta), one camera path.
Every move starts and ends on a visible anchor (rule 44); time of day changes inside the shots (sky11)."""
import math, os
import numpy as np
import bpy, mathutils
import common as C
import geo11 as G
import map11 as MP
import sky11 as SK
import dc9 as D
import sets11 as S
from tl11 import T, NF, SKY

V = mathutils.Vector
SWITCH = 600          # Woyla leaves the Sumatra sky (camera 700 km up) and stands at Don Mueang from here on
HDG = math.radians(135.0)      # GA 206 Palembang -> Medan: bearing 315 deg = +X rotated 135 deg
PITCH = -0.055
FL0 = G.PLM + np.array((-0.7071, 0.7071, 0.0)) * 18000.0


def woyla_geo(f):
    if f < SWITCH:
        p = FL0 + np.array((-0.7071, 0.7071, 0.0)) * 140.0 * f / 24.0
        p[2] = 2400.0 + 7.0 * f / 24.0
        return p, (0.0, PITCH, HDG)
    return np.array((S.DMK_W[0], S.DMK_W[1], 0.0)), (0.0, 0.0, S.DMK_TH + math.pi / 2)


def woyla_xf(f):
    p, r = woyla_geo(f)
    return p, mathutils.Euler(r, "XYZ").to_matrix()


# ---------------------------------------------------------------- camera keys
def pl(x, y, z):
    return ("pl", np.array((x, y, z), float))


def dm(x, y, z):
    return ("g", np.asarray(G.Frame(np.array((S.DMK_W[0], S.DMK_W[1], 0.0)), S.DMK_TH)(x, y, z)))


def km(x, y, z):
    return ("g", np.asarray(G.Frame(np.array((S.KMY_O[0], S.KMY_O[1], 0.0)), 0.0)(x, y, z)))


def gp(p, z):
    return ("g", np.array((p[0], p[1], z), float))


def mid(a, b, t=0.5):
    return a + (b - a) * t


CAM = [
    # A  10.00 over South Sumatra (plane-local: nose +X, left wing +Y)
    (0, pl(52, 30, 12), pl(-2, 0, 2.2), 30), (110, pl(30, 46, 9), pl(-1, 0, 2.4), 30),
    (215, pl(2.5, 11.5, 3.8), pl(2, 0, 2.5), 28), (300, pl(1.5, 6.6, 3.5), pl(0, 0, 3.0), 26),
    (390, pl(-2.5, 5.8, 3.5), pl(-1.5, 0, 2.95), 26), (452, pl(-9, 16, 6.5), pl(0, 0, 2.5), 28),
    # B  up to the map: refuel at Penang, on to Bangkok; sunset; down to Don Mueang at night
    (500, ("g", None), ("g", None), 28),            # filled below (behind/above the plane)
    (545, gp(mid(G.PLM, G.PEN, 0.45) + np.array((0, -260e3, 0)), 520e3), gp(mid(G.PLM, G.PEN, 0.55), 0), 24),
    (640, gp(mid(G.PEN, G.DMK, 0.35) + np.array((0, -330e3, 0)), 720e3), gp(mid(G.PEN, G.DMK, 0.62), 0), 24),
    (712, gp(G.DMK + np.array((-60e3, -180e3, 0)), 160e3), gp(G.DMK, 0), 24),
    (760, dm(-500, -1100, 1100), dm(0, 0, 0), 28), (805, dm(-62, -64, 14), dm(0, 8, 3), 26),
    (865, dm(-36, 26, 6), dm(0, 5, 3), 24), (915, dm(-82, 44, 2.2), dm(0, 0, 3), 28), (930, dm(-84, 42, 4), dm(0, 0, 3), 28), (946, dm(-900, -1300, 3500), dm(0, -300, 0), 26),
    # C  south to Jakarta at night; Benny names Sintong; into the Garuda hangar
    (962, gp(G.DMK + np.array((0, -150e3, 0)), 430e3), gp(G.DMK + np.array((0, -600e3, 0)), 0), 24),
    (986, gp(mid(G.DMK, G.KMY, 0.55), 760e3), gp(mid(G.DMK, G.KMY, 0.85), 0), 24),
    (1012, km(0, -320, 1900), km(0, -20, 0), 28), (1045, km(4, -46, 2.6), km(0, -12, 5.0), 26),
    (1100, km(5, -24, 2.0), km(0.4, -17.8, 1.25), 40), (1135, km(2.9, -20.6, 0.75), km(0.9, -17.8, 0.5), 40),
    (1200, km(3.5, -25.5, 1.8), km(-0.3, -17.6, 1.2), 30), (1255, km(10, -30, 6), km(0, 10, 4), 24),
    (1305, km(8, -8, 7), km(0, 25, 4), 24), (1355, km(14, 22, 4.2), km(0, 30, 2.6), 24),
    (1425, km(9, 17, 3.5), km(0, 19, 2.6), 26), (1485, km(6, 21, 3.3), km(0, 17, 2.6), 26),
    (1535, km(4.0, 35, 5.4), km(0, 34, 2.0), 22), (1557, km(6, 6, 7.5), km(26, -24, 1.5), 22), (1572, km(13, -12, 8.0), km(40, -16, 1.2), 24),
    # D  firing range beside the hangar
    (1585, km(30, -5, 6), km(46, -14, 1), 24), (1625, km(47.0, -11.3, 1.7), km(46.1, -14.4, 1.0), 30),
    (1705, km(45.2, -11.2, 1.8), km(46.1, -14.4, 1.15), 30), (1795, km(47.0, -11.0, 1.7), km(46.1, -14.3, 1.2), 32),
    (1825, km(47.0, -18.0, 1.7), km(52, -13, 1.4), 26), (1870, km(47.4, -16.8, 1.7), km(49.4, -13.2, 1.3), 30),
    (1905, km(47.6, -11.8, 1.6), km(46.6, -14.1, 0.85), 34), (1930, km(42, -12, 4.6), km(42, -20, 1.2), 28), (1955, km(36, -26, 3), km(40, -22, 1), 26),
    (1992, km(44.0, -12.0, 1.8), km(56, -12.8, 1.2), 26), (2034, km(58, -18, 2.2), km(73, -13, 1.2), 40),
    # E  north to Bangkok at sunrise; escape over the wing; green light; night of the 31st; teams creep
    (2070, km(30, -60, 420), km(0, 0, 0), 26), (2098, gp(G.KMY + np.array((0, -150e3, 0)), 450e3), gp(G.KMY + np.array((0, 500e3, 0)), 0), 24),
    (2128, gp(mid(G.KMY, G.DMK, 0.5), 780e3), gp(mid(G.KMY, G.DMK, 0.8), 0), 24),
    (2158, dm(-700, -800, 800), dm(0, 0, 0), 26), (2190, dm(-22, -6, 6), dm(-4, 0, 2), 26),
    (2240, dm(-26, -16, 4), dm(-8, -4, 1.5), 24), (2268, dm(-9.5, 3, 3.6), dm(0, 2, 3.0), 26),
    (2330, dm(-141.4, -120.2, 1.6), dm(-145.6, -116.0, 1.3), 30), (2392, dm(-139, -123, 2.4), dm(-145.6, -116, 1.2), 26),
    (2445, dm(-90, -165, 60), dm(-6, -22, 0), 24), (2505, dm(-40, -152, 24), dm(0, -95, 0.8), 26),
    (2552, dm(-22, -112, 8), dm(0, -60, 1), 26), (2588, dm(-18, -40, 5), dm(-3, 0, 1.5), 26),
    # F  02.40: doors, Untung Suroso in, slides, 2:49, all passengers safe
    (2622, dm(-12, 2, 3), dm(-2, 13, 2), 26), (2662, dm(-10, 6, 3.2), dm(0, 8, 2.4), 24),
    (2702, dm(-7.5, 9.5, 2.6), dm(-1.8, 12.1, 2.2), 28), (2782, dm(-5.5, 6, 3.0), dm(0, 6, 2.0), 22),
    (2832, dm(12, 18, 3), dm(4, 12.5, 1.2), 24), (2882, dm(16, 4, 3), dm(6, 14, 1), 24),
    (2930, dm(28, -20, 25), dm(0, 5, 2), 24), (2966, dm(-6.5, 2, 3.8), dm(0, 2, 3.1), 30),
    (3022, dm(72, 12, 8), dm(62, 44, 1), 24),
    # G  the price; three days / three minutes; quiet morning
    (3072, dm(-10, 45, 4), dm(-22, 30, 1.2), 26), (3132, dm(-9.5, 22.5, 2.6), dm(-19, 30.5, 0.7), 30),
    (3222, dm(-14, 20, 4), dm(-20, 30, 1), 26), (3262, dm(-30, -40, 30), dm(0, 0, 2), 24),
    (3350, dm(-80, -120, 110), dm(0, 0, 0), 24), (3420, dm(-60, -90, 60), dm(0, 2, 2), 26),
    (NF - 1, dm(-112, -165, 125), dm(0, 0, 2), 26),
]


DETOURS = [(1870, 1905, km(47.9, -15.9, 2.6), km(46.7, -14.3, 0.8))]


def camera_arrays():
    frames = np.arange(NF)
    keys = []
    for f, p, t, lens in CAM:
        if p[1] is None:      # 500: behind and above the climbing aircraft
            wp, R = woyla_xf(f)
            p = ("g", wp + np.array((1600.0, -2400.0, 2600.0))); t = ("g", wp.copy())
        keys.append((f, p, t, lens))

    def to_geo(f, k):
        kind, v = k
        if kind == "pl":
            wp, R = woyla_xf(f)
            return wp + np.array(R @ V(tuple(v)))
        return v
    gpos = [(f, to_geo(f, p)) for f, p, t, l in keys]
    gtgt = [(f, to_geo(f, t)) for f, p, t, l in keys]
    pos = G.path(gpos, frames); tgt = G.path(gtgt, frames)
    lens = G.pchip([k[0] for k in keys], [k[3] for k in keys], frames)
    # plane-relative stretch: interpolate in the plane's frame, so the aircraft holds still in the picture
    pk = [(f, p[1], t[1]) for f, p, t, l in keys if p[0] == "pl"]
    if pk:
        f0, f1 = pk[0][0], pk[-1][0]
        fr = np.arange(f0, f1 + 1)
        lp = G.path([(f, p) for f, p, t in pk], fr, logz=False)
        lt = G.path([(f, t) for f, p, t in pk], fr, logz=False)
        for i, f in enumerate(fr):
            wp, R = woyla_xf(f)
            pos[f] = wp + np.array(R @ V(tuple(lp[i]))); tgt[f] = wp + np.array(R @ V(tuple(lt[i])))
    # detours: bend the path inside (f0, f1) only (sin^2 weight, zero at both ends with zero slope), so frames
    # outside stay bit-identical to the Colab render. (v3, 14 Dec: 1871-1904 passed through the shooter's legs)
    for f0, f1, P, Tg in DETOURS:
        fm = (f0 + f1) // 2
        dp, dt = P[1] - pos[fm], Tg[1] - tgt[fm]
        for f in range(f0 + 1, f1):
            w = math.sin(math.pi * (f - f0) / (f1 - f0)) ** 2
            pos[f] = pos[f] + w * dp; tgt[f] = tgt[f] + w * dt
    return pos, tgt, lens


def origin_override(pos):
    def fn(f):
        if f < SWITCH and pos[f][2] < 200e3:
            return G.PLM if f < 470 else G.origin_for(pos[f])
        return G.origin_for(pos[f])
    return fn


# ---------------------------------------------------------------- Woyla
def build_woyla(sets):
    P = D.build("Woyla", reg="PK-GNJ", gear=True, cabin=True, livery=True)
    r = P["root"]
    G.anchor(r, lambda f: woyla_geo(f))
    # gear up in flight
    for o in r.children_recursive:
        if any(t in o.name for t in ("_mg", "_mw", "_ng", "_nw")):
            o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
            o.hide_render = False; o.keyframe_insert("hide_render", frame=SWITCH)
    # one cut-away box reused: A (hijack), E (hostages still inside), F (assault)
    cut = D.add_cutter(P, 7.0, 22.0, side=1, name="cut_woyla")
    zo = cut.location.z; zc = zo + 6.0

    def seg(s0, s1):
        return D.X0 - (s0 + s1) / 2, s1 - s0
    plan = [(0, (7.0, 22.0), False), (T["cut_a"], (7.0, 22.0), False), (T["cut_a"] + 26, (7.0, 22.0), True),
            (440, (7.0, 22.0), True), (468, (7.0, 22.0), False),
            (T["inside"], (9.0, 18.0), False), (T["inside"] + 14, (9.0, 18.0), True), (T["green"] - 16, (9.0, 18.0), True),
            (T["green"] - 2, (9.0, 18.0), False),
            (T["untung"] + 50, (5.6, 16.0), False), (T["untung"] + 72, (5.6, 16.0), True), (T["safe"] + 6, (5.6, 16.0), True),
            (T["safe"] + 30, (5.6, 16.0), False)]
    for f, (s0, s1), open_ in plan:
        x, L = seg(s0, s1)
        cut.location = (x, cut.location.y, zo if open_ else zc); cut.keyframe_insert("location", frame=f)
        cut.scale = (L, cut.scale.y, cut.scale.z); cut.keyframe_insert("scale", frame=f)
    for fc in C.fcurves(cut):
        for k in fc.keyframe_points:
            k.interpolation = "BEZIER"
    if "people" in sets:
        people = S.woyla_people(P)
        P["people"] = people
        for o in people["pax"]:
            S.vis(o, [(0, True), (T["stand"] + 40, False), (T["doors"], True), (T["down"] + 30, False)])
        for o in people["pax_up"]:
            S.vis(o, [(0, False), (T["stand"] + 40, True), (T["doors"], False)])
        lying = S.woyla_lying(P)
        for o in lying:
            S.vis(o, [(0, False), (T["down"], True)])
        for a in people["hij"]:
            S.vis(a, [(0, True), (T["down"], False)])
    return P


# ---------------------------------------------------------------- map overlays
def overlays(pos):
    obs = {}
    for nm, p in (("pin_plm", G.PLM), ("pin_pen", G.PEN), ("pin_dmk", G.DMK), ("pin_kmy", G.KMY), ("pin_mdn", G.MDN)):
        obs[nm] = MP.pin(nm, p, (222, 120, 40) if nm != "pin_mdn" else (150, 150, 146))
    r1 = MP.route("route1", [G.PLM, G.PEN, G.DMK], T["penang"] - 6, T["to_bkk"] + 46)
    r2 = MP.route("route2", [G.KMY, G.DMK], T["fly"], T["fly"] + 44)
    r0 = MP.route("route0", [G.PLM, G.MDN], 470, 471, col=(150, 150, 146))       # planned route (grey)
    alt = pos[:, 2]
    show = {"route0": [(0, False), (470, True), (T["to_bkk"] + 46, True), (760, False)],
            "route1": [(0, False), (470, True), (760, False)],
            "route2": [(0, False), (2080, True), (2160, False)]}
    for nm, o in (("route0", r0), ("route1", r1), ("route2", r2)):
        S.vis(o, show[nm])
        cu = o.data
        for f in range(0, NF, 4):
            cu.bevel_depth = float(max(60.0, alt[f] * 0.0016)); cu.keyframe_insert("bevel_depth", frame=f)
    for nm, o in obs.items():
        for f in range(0, NF, 4):
            s = float(max(1.0, alt[f] * 0.006))
            o.scale = (s, s, s); o.keyframe_insert("scale", frame=f)
        S.vis(o, [(0, False), (470, True), (760, False), (950, True), (1010, False), (2080, True), (2160, False)])
    return obs


def proj_points(out, f0, f1):
    """per frame screen positions (1080x1920) of the city pins + named people, for Remotion labels"""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; cam = sc.camera
    names = [n for n in ("pin_plm", "pin_pen", "pin_dmk", "pin_kmy", "pin_mdn", "benny", "sintong", "untung", "benny_rng",
                         "rante", "kirang", "escapee", "benny_dmk_s") if bpy.data.objects.get(n) or bpy.data.objects.get(n + "_rig")
             or bpy.data.objects.get(n + "_s")]
    res = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f); row = {}
        for n in names:
            o = bpy.data.objects.get(n + "_rig") or bpy.data.objects.get(n + "_s") or bpy.data.objects.get(n)
            p = o.matrix_world.translation.copy()
            if o.type in ("ARMATURE",) or n.endswith("_s") or o.name.endswith("_s"):
                p = p + V((0, 0, 1.85))
            v = world_to_camera_view(sc, cam, p)
            row[n] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), bool(v.z > 0 and not o.hide_render)]
        res[f] = row
    json.dump(res, open(os.path.join(out, "proj.json"), "w"))


def altfac(pos):
    """0 when the camera is near the ground, 1 from the air: the anti-tiling / apron-joint look of the set grounds only
    switches on where the aircraft-height views needed it (v2 re-render), low views stay identical to v1"""
    return np.clip((np.asarray(pos)[:, 2] - 25.0) / 35.0, 0.0, 1.0)


def key_altfac(pos):
    fac = altfac(pos)
    for so in S.ALTFAC:
        for f in range(NF):
            if f == 0 or f == NF - 1 or fac[f] != fac[f - 1] or fac[f] != fac[f + 1]:
                so.default_value = float(fac[f]); so.keyframe_insert("default_value", frame=f)
    for mat in bpy.data.materials:
        if mat.node_tree and mat.node_tree.animation_data:
            for fc in C.fcurves(mat.node_tree):
                if "altfac" in fc.data_path:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"


# ---------------------------------------------------------------- build
def build(sets="woyla,dmk,kmy,people", lite=False):
    sets = set(sets.split(","))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, NF - 1
    SK.build(SKY)
    nightv = SK.night_curve(SKY, NF)
    # exposure: day -0.6, night lifts so lit people read (lamps stay below white)
    SK.key_exposure([(0, -0.7), (600, -0.7), (760, 0.1), (2070, 0.1), (2165, -0.7), (2400, -0.7), (2490, 0.0), (3250, 0.0),
                     (3390, -0.3), (NF - 1, -0.3)])
    fd = G.Frame(np.array((S.DMK_W[0], S.DMK_W[1], 0.0)), S.DMK_TH)(0, -1000)
    MP.FLATS[:] = [(fd[0], fd[1], 3900.0, 6500.0), (S.KMY_O[0], S.KMY_O[1], 1300.0, 2600.0)]
    maps = MP.build(("region", "plm", "bkk", "jkt") if not lite else ("region",))
    MP.key_night(maps, [(f, float(v)) for f, v in zip(range(0, NF, 10), nightv[::10])])
    cam = C.camera("Cam", lens=28)
    cam.data.clip_start = 0.05; cam.data.clip_end = 2.5e6
    pos, tgt, lens = camera_arrays()
    W = build_woyla(sets) if "woyla" in sets else None
    Sd = Sk = None
    if "dmk" in sets:
        Sd = S.build_dmk(W, want_people="people" in sets)
        for nm in ("dmk_taxilights_m", "dmk_rwlights_m"):
            sk = bpy.data.materials[nm].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
            for f in range(0, NF, 10):
                sk.default_value = float(nightv[f]) * (5.0 if "taxi" in nm else 4.0); sk.keyframe_insert("default_value", frame=f)
        for f in range(0, NF, 10):
            Sd["winm"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = float(nightv[f]) * 3.0
            Sd["winm"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        if "people" in sets and W is not None:
            S.dmk_escape(W, Sd); S.dmk_handshake(Sd); S.dmk_teams(Sd)
            S.dmk_assault(W, Sd, W.get("people", {"pax": [], "pax_up": []})); S.dmk_price(Sd)
    if "kmy" in sets:
        Sk = S.build_kmy(want_people="people" in sets)
        Pl = S.kmy_training()
        Pl["root"].parent = Sk["root"]
        if "people" in sets:
            S.kmy_people(Sk, Pl); S.kmy_weapons(Sk)
    key_altfac(pos)
    overlays(pos)
    G.bake(cam, pos, tgt, lens, NF, origin_override=origin_override(pos))
    sc.camera = cam
    # people smoothing: level 1 is plenty at these distances
    for ob in bpy.data.objects:
        for md in ob.modifiers:
            if md.type == "SUBSURF" and md.render_levels > 1:
                md.render_levels = 1
    return cam
