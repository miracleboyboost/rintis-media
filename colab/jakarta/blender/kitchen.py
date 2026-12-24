"""G1: small kampung kitchen in Muara Baru. A woman opens the tap; clean piped water runs into the sink."""
import math
import bpy
from env_ph import hdri_world, pbr
import common as C
import jkt_lib as J


def build(sc, cam, N, proj):
    hdri_world("kloofendal_48d_partly_cloudy_puresky", sun_az=120, light=0.6, sun=2.6, backplate=True, bg_gain=0.55)
    sc.view_settings.exposure = -0.1
    tiles = pbr("tiles", "interior_tiles", scale=0.6, macro=0.1, tint=(0.82, 0.86, 0.84), box=True)
    wallp = J.stained_plaster("kwall", base=(150, 170, 160), waterline=-50, clean=0.6)
    floor = pbr("kfloor", "interior_tiles", scale=0.8, macro=0.15, tint=(0.6, 0.55, 0.5), box=True)
    # room 3.2 x 2.6 x 2.8, back wall at y=+0.9
    J.box("floor", (0, 0, -0.05), (4, 4, 0.1), floor)
    back = J.box("back", (0, 1.0, 1.4), (4, 0.2, 2.8), wallp)
    J.box("backtiles", (0, 0.89, 1.15), (3.2, 0.02, 0.7), tiles)
    J.box("side", (-1.7, 0, 1.4), (0.2, 4, 2.8), wallp)
    # window (daylight) on the side wall to the right
    sidew = J.box("sideR", (1.7, 0, 1.4), (0.2, 4, 2.8), wallp)
    boolean = sidew.modifiers.new("b", "BOOLEAN"); cut = J.box("wcut", (1.7, 0.2, 1.65), (0.6, 1.0, 0.9)); boolean.object = cut
    bpy.context.view_layer.objects.active = sidew; bpy.ops.object.modifier_apply(modifier="b"); bpy.data.objects.remove(cut)
    J.box("ceiling", (0, 0, 2.85), (4, 4, 0.1), J.flat("ceil", (150, 146, 136), 0.9))
    # counter + sink
    cnt = J.flat("counter", (90, 92, 96), 0.5)
    J.box("counter", (0, 0.6, 0.42), (2.4, 0.6, 0.84), J.flat("cntbody", (120, 100, 80), 0.8))
    J.box("countertop", (0, 0.6, 0.86), (2.5, 0.64, 0.04), cnt)
    steel = J.flat("steel", (150, 152, 156), 0.25, metal=0.9)
    sink = J.box("sink", (0.1, 0.6, 0.95), (0.6, 0.42, 0.16), steel)
    inner = J.box("sinkcut", (0.1, 0.6, 1.0), (0.52, 0.34, 0.18))
    bm_ = sink.modifiers.new("b", "BOOLEAN"); bm_.object = inner
    bpy.context.view_layer.objects.active = sink; bpy.ops.object.modifier_apply(modifier="b"); bpy.data.objects.remove(inner)
    chrome = J.flat("chrome", (180, 182, 186), 0.12, metal=1.0)
    J.cyl("tapbody", (0.1, 0.80, 1.02), 0.022, 0.32, chrome, 16)
    J.cyl("tapspout", (0.1, 0.69, 1.17), 0.018, 0.22, chrome, 16, rot=(math.pi / 2, 0, 0))
    handle = J.box("taphandle", (0.1, 0.80, 1.2), (0.09, 0.02, 0.02), J.flat("blue", (40, 80, 150), 0.4))
    # water stream (clear, appears when the tap opens)
    wm = bpy.data.materials.new("waterstream"); wm.use_nodes = True
    b = wm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.8, 0.9, 0.95, 1); b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    st = J.cyl("stream", (0.1, 0.59, 1.16), 0.011, 0.001, wm, 12)
    for v in st.data.vertices:
        v.co.z = 0.0 if v.co.z > 0 else -0.32
    st.scale = (1, 1, 0.0); st.keyframe_insert("scale", frame=30)
    st.scale = (1, 1, 1.0); st.keyframe_insert("scale", frame=36)
    handle.rotation_euler = (0, 0, 0); handle.keyframe_insert("rotation_euler", frame=18)
    handle.rotation_euler = (0, 0, math.radians(80)); handle.keyframe_insert("rotation_euler", frame=30)
    # props: pans on a shelf, a bucket, plastic jerry cans (old habit of buying water)
    J.box("shelf", (-0.9, 0.82, 1.75), (1.2, 0.25, 0.03), J.flat("wood", (110, 78, 50), 0.7))
    for i, x in enumerate((-1.3, -1.0, -0.65)):
        J.cyl(f"pan{i}", (x, 0.8, 1.83), 0.11 + 0.02 * i, 0.12, J.flat("alu", (160, 158, 150), 0.35, metal=0.8), 20)
    J.cyl("ember", (-0.95, 0.5, 0.18), 0.18, 0.36, J.flat("ember", (40, 110, 160), 0.5), 24)
    J.cyl("gayung", (0.12, 0.6, 0.95), 0.12, 0.16, J.flat("gayung", (200, 80, 40), 0.5), 24)
    J.box("jerigen", (1.0, 0.35, 0.2), (0.28, 0.18, 0.4), J.flat("jerigen", (190, 150, 40), 0.5))
    lamp = bpy.data.objects.new("winlight", bpy.data.lights.new("winlight", "AREA"))
    lamp.data.energy = 260; lamp.data.size = 0.9; lamp.data.color = (1.0, 0.96, 0.9)
    lamp.location = (2.2, 0.2, 1.7); lamp.rotation_euler = (0, math.radians(-90), 0); J.link(lamp)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
    fill.data.energy = 60; fill.data.size = 2.0; fill.location = (-0.5, -1.8, 2.4); fill.rotation_euler = (math.radians(50), 0, 0); J.link(fill)
    # the woman: right hand to the tap handle
    import people08 as P8, people as P, mh_human as H
    arm, parts = H.build_person("bapak", age=46, weight=0.5, muscle=0.6, tone=(0.28, 0.16, 0.095), height=1.66,
                                outfit="shirt", shirt_color=(0.36, 0.42, 0.40), trouser_color=(0.16, 0.15, 0.13), tie=False,
                                hair="black", peci=True, location=(0.02, 0.16, 0.0), rot_z=math.pi)
    H.relax_arms(arm)
    P.look(arm, pitch=-16)
    tgt = P.reach(arm, "R", (0.3, 0.5, 1.0), pole=(0.7, -0.3, 0.9))
    tgt.keyframe_insert("location", frame=1)
    tgt.location = (0.14, 0.78, 1.19); tgt.keyframe_insert("location", frame=18)
    tgt.keyframe_insert("location", frame=30)
    tgt.location = (0.28, 0.55, 1.0); tgt.keyframe_insert("location", frame=46)
    proj(tap=(0.1, 0.62, 1.1))
    cam.data.lens = 22
    C.key_cam(cam, [(1, (1.45, 0.05, 1.5), (0.0, 0.45, 1.22)), (N, (1.38, 0.12, 1.46), (0.0, 0.47, 1.2))])
