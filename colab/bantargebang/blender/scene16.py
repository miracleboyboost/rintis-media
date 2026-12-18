"""#16 Bantargebang: assemble the whole stage + camera."""
import bpy
import common as C
import tl16 as T
import world16 as W
import props16 as Pr
import fx16 as FX


def light():
    # daytime, soft (same feel as #15): real sky photo; December sun stands south of Bekasi (6 deg S): from the
    # south-east, so the faces the camera sees (looking north) are lit from the side, relief reads; dimmed, warm
    from env_ph import hdri_world
    hdri_world("qwantani_mid_morning_puresky", sun_az=-35, light=0.8, sun=2.6, backplate=True, bg_gain=0.72,
               sun_color=(1.0, 0.93, 0.83))


def build(opts):
    light()
    col = W.coll("stage")
    W.ground(col)
    W.mounds(col)
    W.slide_slab(col)
    W.ramp(col)
    W.roads(col)
    W.ponds(col)
    W.boundary(col)
    if not opts.get("nokamp"):
        W.kampung(W.coll("kampung"))
    if not opts.get("notrees"):
        W.trees(W.coll("trees"), int(opts.get("ntrees", 900)))
    pc = W.coll("props")
    hero, loop = Pr.trucks(W.coll("trucks"))
    if not opts.get("nopeople"):
        Pr.house_set(pc, hero)
        Pr.deck(pc)
    vp = Pr.vents(pc)
    lib = Pr.debris_lib()
    dx, dy = T.DECK_DUMP
    Pr.debris_patch(pc, lib, "deb_deck", dx, dy, 24, 20, 800, zcap=T.LAYER_H * 8 + 2.5, seed=1)
    Pr.rdf_plant(W.coll("rdf"))
    if not opts.get("nofx"):
        fxc = W.coll("fx")
        FX.vent_haze(fxc, vp); FX.slide_dust(fxc)
    cam = C.camera("Cam", 30)
    cam.data.clip_start, cam.data.clip_end = 0.1, 60000
    if not opts.get("nocam"):
        import cam16
        cam16.bake(cam, int(opts.get("f0", 0)), int(opts.get("f1", T.NF - 1)))
    bpy.context.scene.camera = cam
    return cam


# label anchors for Remotion (world points)
PROJ = {
    "peak": "0,0,50",
    "house": f"{T.HOUSE[0] + 4},{T.HOUSE[1]},4.5",
    "bag": f"{T.PICK[0] - 1.6},{T.PICK[1] - 2.6},1.0",
    "gate": f"{T.ROAD_X},{T.GATE_Y},7",
    "dump": f"{T.DECK_DUMP[0] + 1},{T.DECK_DUMP[1] - 2.4},50.5",
    "vent": "-118,-30,40",
    "slide": f"{T.SLIDE[0]},{T.SLIDE[1]},20",
    "rdf": f"{T.RDF[0]},{T.RDF[1]},17",
    "bins": f"{T.HOUSE[0] + 7.4},{T.HOUSE[1]},1.4",
    "site": "0,180,0",
}
