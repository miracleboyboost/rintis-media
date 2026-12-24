"""#15 Gambut: assemble the whole stage + camera."""
import bpy
import common as C
import world15 as W
import fx15 as FX
import props15 as Pr
import cam15
import tl15 as T


def light():
    # daytime but soft (user: "siang tapi jangan cerah yang ga enak di mata"): real sky photo, sun from the
    # south-south-east (lights the south-facing peat wall), dimmed and warm as through thin haze
    from env_ph import hdri_world
    hdri_world("qwantani_mid_morning_puresky", sun_az=-75, light=0.8, sun=2.4, backplate=True, bg_gain=0.72,
               sun_color=(1.0, 0.92, 0.80))


def build(opts):
    light()
    col = W.coll("stage")
    gm, bm_ = W.ground(col)
    W.canal_water(col)
    root, walls = W.section(col, gm, bm_)
    if not opts.get("noveg"):
        W.degraded_veg(W.coll("veg"), root, opts)
        W.forest(W.coll("forest"), opts)
    fxc = W.coll("fx")
    if not opts.get("nofx"):
        FX.front_flames(fxc); FX.front_smoke(fxc); FX.smoulder(fxc); FX.far_plumes(fxc); FX.water_drop(fxc)
    pc = W.coll("props")
    Pr.helicopter(pc); Pr.dam(pc)
    if not opts.get("nocrew"):
        Pr.crew_and_well(pc)
    cam = C.camera("Cam", 28)
    cam.data.clip_start, cam.data.clip_end = 0.1, 260000
    cam15.bake(cam, int(opts.get("f0", 0)), int(opts.get("f1", T.NF - 1)))
    bpy.context.scene.camera = cam
    return cam


# label anchors for Remotion (world points)
PROJ = {
    "front": "-40,236,3",
    "peat_top": "-10,-0.05,-0.3",
    "peat_bot": "-10,-0.05,-10.5",
    "clay": "-10,-0.05,-12",
    "canal": f"{T.CANAL_X},0,-1.0",
    "wt": "-4,-0.05,-1.7",
    "ember": f"{T.IGN_X},-0.05,-0.9",
    "heli": f"{T.HELI_DROP[0]},{T.HELI_DROP[1]},47",
    "smoke2": f"{T.SMOKE2[0]},{T.SMOKE2[1]},4",
    "dam": f"{T.CANAL_X},{T.DAM_Y},1",
    "well": f"{T.WELL[0]},{T.WELL[1]},-5",
    "pump": f"{T.WELL[0] + 3},{T.WELL[1] + 3.2},0.6",
}
