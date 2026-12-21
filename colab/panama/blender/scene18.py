"""#18 Panama: assemble the whole stage + camera."""
import bpy
import common as C
import tl18 as T
from util18 import coll, to_col, key_series, vis_keys
import terrain18 as TR
import locks18 as LK
import ships18 as SH


def light():
    # tropical late morning, sun high from the east-north-east (camera mostly looks north / east): dimmed, warm
    from env_ph import hdri_world
    hdri_world("qwantani_mid_morning_puresky", sun_az=60, light=0.8, sun=2.6, backplate=True, bg_gain=0.72,
               sun_color=(1.0, 0.94, 0.85))


def flags(col, top):
    """control-house pole: Panama flag in the present; US flag from 1914, lowered in T_FLAG, Panama flag goes up."""
    x, y, z = top
    a, b = T.T_FLAG
    m = (a + b) / 2
    us = LK.flag("flag_us", "us", (x + 0.1, y, z - 2.0), (8.6, 4.5))
    key_series(us, "location", [(0, z - 2.0), (a, z - 2.0), (m, z - 12.0)], index=2, interp="BEZIER")
    vis_keys(us, [(T.T_LOCKS[1], m)])
    pa = LK.flag("flag_pa", "pa", (x + 0.1, y, z - 2.0), (8.1, 5.4))
    key_series(pa, "location", [(0, z - 2.4), (m, z - 12.0), (b, z - 2.4)], index=2, interp="BEZIER")
    vis_keys(pa, [(0, T.T_PAST), (m, T.END + 1)])
    to_col([us, pa], col)


def build(opts):
    light()
    col = coll("stage")
    TR.ground(col)
    TR.seas(col)
    TR.dam(col)
    TR.slide_slab(col)
    if not opts.get("notrees"):
        TR.trees(coll("trees"), int(opts.get("ntrees", 600)))
        TR.jungle(coll("jungle"), float(opts.get("jungle", 1.0)))
    lc = coll("locks")
    LK.walls(lc)
    LK.cutaway(lc)
    LK.gates(lc)
    LK.chamber_water(lc)
    LK.rails(lc)
    top = LK.control_house(lc)
    flags(lc, top)
    LK.new_locks(lc)
    LK.outlet(lc)
    sc_ = coll("ships")
    ships = SH.build(sc_)
    if not opts.get("nomules"):
        SH.mules(sc_, ships)
    if not opts.get("nohist"):
        import hist18
        hist18.build(coll("history"))
    cam = C.camera("Cam", 30)
    cam.data.clip_start, cam.data.clip_end = 0.1, 60000
    if not opts.get("nocam"):
        import cam18
        cam18.bake(cam, int(opts.get("f0", 0)), int(opts.get("f1", T.NF - 1)))
    bpy.context.scene.camera = cam
    return cam


# label anchors for Remotion (world points)
PROJ = {
    "lockD": f"{T.LANE_X['W']},{T.ch_y(1)[2]},30",
    "isthmus": "300,300,60",
    "swamp1": f"{T.SWAMP1[0] - 40},{T.SWAMP1[1]},3",
    "cut": f"{T.CUT_X},150,20",
    "campF": f"{T.CAMP_F[0]},{T.CAMP_F[1]},8",
    "graves": f"{T.CAMP_F[0] + 34},{T.CAMP_F[1] - 34},2",
    "campUS": f"{T.CAMP_US[0]},{T.CAMP_US[1]},8",
    "dam": f"-900,{T.DAM_Y},34",
    "lake": "-900,-1500,26",
    "chamber0": f"{T.LANE_X['E']},{T.ch_y(0)[2]},4",
    "gate0": f"{T.LANE_X['E']},{T.gate_y(0)},10",
    "culvert": f"50.5,320,{T.floor_z(0) + 3.6}",
    "valve": f"50.5,206.7,{T.floor_z(0) + 3.6}",
    "step1": f"{T.LANE_X['E']},{T.gate_y(1)},20",
    "gap": f"{T.LANE_X['E'] + 16.4},{T.ch_y(1)[2] + 20},18",
    "mule": f"{LK.TRACK_X['E'][1]},{T.ch_y(1)[2] - 60},{T.wall_top(1) + 3}",
    "flag": f"{T.CTRL[0]},{T.CTRL[1] + 10},{T.wall_top(1) + 30}",
    "newlocks": f"{T.NX},{T.NY0 - 1.5 * T.NL},30",
    "outlet": f"{T.LANE_X['E']},{T.Y0 + 60},0",
    "shore": "-700,-700,24",
}
