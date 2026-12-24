"""#14 Lapindo: assemble the whole stage + camera."""
import math, random
import bpy
import common as C
import world14 as W
import props14 as Pr
import cam14
import tl14 as T


def light():
    # soft mid-morning light from a real sky photo (Poly Haven, CC0): sun from the south-east (lights the
    # east-facing cross-section), not too strong, sky with a few clouds toned down (no glare, rule 42)
    from env_ph import hdri_world
    hdri_world("qwantani_mid_morning_puresky", sun_az=-45, light=0.9, sun=3.0, backplate=True, bg_gain=0.82,
               sun_color=(1.0, 0.96, 0.9))


def tree_libs():
    libs = []
    for aid in ("island_tree_01", "island_tree_02", "island_tree_03"):
        try:
            c = W.gltf_collection(aid)
        except Exception as e:
            print("tree missing", aid, e); continue
        # normalise to ~11 m tall
        zs = [(o.matrix_world @ __import__("mathutils").Vector(v)).z for o in c.all_objects if o.type == "MESH" for v in o.bound_box]
        h = max(zs) - min(zs) if zs else 10.0
        wrap = bpy.data.collections.new(f"tree_{aid}"); bpy.context.scene.collection.children.link(wrap)
        e = bpy.data.objects.new("t", None); e.instance_type = "COLLECTION"; e.instance_collection = c
        s = 11.0 / max(h, 0.1); e.scale = (s, s, s); wrap.objects.link(e)
        bpy.context.view_layer.layer_collection.children[wrap.name].exclude = True
        libs.append(wrap)
    return libs


def build(opts):
    light()
    col = W.coll("stage")
    W.ground(col)
    W.mud(col)
    dyke, rings = W.dyke(col)
    sl = W.slice_parts(col)
    W._attach(rings[1], sl)                      # east half of the ring dyke rides on the slice
    W.roads(col); W.river(col); W.mountains(col)
    rnd = random.Random(14)
    trees = tree_libs() if not opts.get("notrees") else []
    W.cars(col, rnd)
    # villages inside the pond (buried by the mud)
    inside = [(450, -330, 130), (560, 420, 120), (-620, 320, 150), (-470, -600, 140), (150, -930, 90), (-200, 820, 110), (820, -40, 80)]
    for i, (x, y, s) in enumerate(inside):
        W.village(col, x, y, int(s * 0.6), random.Random(100 + i), spread=s, slice_ob=sl, trees=trees)
    W.mosque(col, -430, -560, sl)
    W.sheds(col, -860, -320, 4, rnd, sl, "factory")
    W.sheds(col, -640, 620, 2, rnd, sl, "school")
    # villages outside the dyke (stay dry); random clusters in an annulus, away from the river and the roads
    k = 0
    tries = 0
    while k < 38 and tries < 400:
        tries += 1
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1650, 7000)
        x, y = r * math.cos(a), r * math.sin(a)
        if W.in_pond(x, y, 260) or abs(y - T.RIVER_Y) < 260 or -1700 < x < -1380 or abs(x + 930) < 60:
            continue
        s = rnd.uniform(90, 200)
        W.village(col, x, y, int(s * 0.7), random.Random(300 + k), spread=s, slice_ob=None, trees=trees)
        k += 1
    W.sheds(col, -1900, 300, 6, rnd, None, "factory2")
    # 2006 villagers near the young vent (east side, facing west), gone before the mud reaches them
    spots = [(118 + rnd.uniform(-8, 8), rnd.uniform(-26, 26), 0.0, math.radians(rnd.uniform(70, 110)) + math.pi / 2) for _ in range(9)]
    for e in Pr.crowd(col, "warga", spots, seed=3, slice_ob=sl):
        W.vis_keys(e, [(T.T_REWIND[0], 21.0)])
    rig = W.rig(col)
    W.steam(col); W.surge(col)
    cr = Pr.crane(col)
    for o in [cr] + list(cr.children_recursive):
        W.vis_keys(o, [(36.0, 84.0)])
    wk = Pr.crowd(col, "worker", [(T.CRANE[0] - 10 + rnd.uniform(-3, 3), T.CRANE[1] + rnd.uniform(-10, 10), 13.2,
                                   math.radians(rnd.uniform(-20, 20)) - math.pi / 2) for _ in range(6)], seed=4)
    for e in wk:
        W.vis_keys(e, [(36.0, 84.0)])
    Pr.balls(col)
    Pr.fire(col, -320.0, -160.0)
    Pr.dredger(col)
    cam = C.camera("Cam", 28)
    cam.data.clip_start, cam.data.clip_end = 0.5, 260000
    cam14.bake(cam, int(opts.get("f0", 0)), int(opts.get("f1", T.NF - 1)))
    bpy.context.scene.camera = cam
    return cam


# label anchors for Remotion (world points); depth anchors use the exaggerated cross-section scale
ZS = T.ZS
PROJ = {
    "vent": "0,0,14",
    "rig": f"{T.RIG[0]},{T.RIG[1]},40",
    "village": "-450,-580,8",
    "fire": "-320,-160,20",
    "balls": "-1,0,20",
    "clay": f"0,-150,{-1400 * ZS}",
    "lime": f"0,-150,{-3000 * ZS}",
    "depth": f"0,120,{-2830 * ZS}",
    "crack": f"0,0,{-1200 * ZS}",
    "magma": f"0,-450,{-3200 * ZS}",
    "mount": "-33000,-9000,3000",
    "dyke": "1206,-300,14",
    "dredger": "260,-960,14",
    "river": "1200,-1600,2",
}
