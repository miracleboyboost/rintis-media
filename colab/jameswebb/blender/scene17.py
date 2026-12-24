"""#17 James Webb: assemble the stage + the ONE continuous camera."""
import math
import bpy
import common as C
import tl17 as T
import util17 as U
import webb17 as W
import space17 as SP


def build(opts):
    col = U.coll("webb")
    wb = W.build(col)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    sc.frame_set(0)
    pmw = wb["pm"].matrix_world.translation.copy()
    sp = SP.build(U.coll("space"), pmw)
    cam = C.camera("Cam", 30)
    cam.data.clip_start, cam.data.clip_end = 0.1, 6.0e7
    if not opts.get("nocam"):
        import cam17
        f0, f1 = int(opts.get("f0", 0)), int(opts.get("f1", T.NF - 1))
        cam17.bake(cam, f0, f1)
        star_keys(sp["starsz"], f0, f1)
    sc.camera = cam
    return cam


def star_keys(sock_node, f0, f1):
    """stars stay ~1 px whatever the lens: key the world star size from the camera lens"""
    import cam17
    s = sock_node.outputs[0]
    for f in list(range(max(0, f0 - 12), min(T.NF - 1, f1 + 12) + 1, 6)):
        lens = cam17.sample(f / T.FPS)[2]
        s.default_value = 0.22 * min(1.6, 30.0 / lens)
        s.keyframe_insert("default_value", frame=f)


def star_static(sock_node, lens):
    sock_node.outputs[0].default_value = 0.22 * min(1.6, 30.0 / lens)


# label anchors for Remotion (world points or obj:Name = follows the object)
PROJ = {
    "mirror": "obj:pm",
    "sm": "obj:sm",
    "hubble": "obj:hub_ap",
    "hoop": "obj:hoop",
    "seg": "obj:seg05",
    "hot": "4.0,-3.0,-0.1",
    "cold": "4.0,-3.0,0.75",
    "earth": "obj:earth",
    "galaxy": ",".join(str(c * T.R_GAL) for c in T.D_GAL),
    "z14": ",".join(str(c * T.R_GAL) for c in T.D_Z14),
}
