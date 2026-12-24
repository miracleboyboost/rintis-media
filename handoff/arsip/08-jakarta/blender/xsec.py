"""E1/E2: cut-away under North Jakarta. Front face (y=0) shows soil layers; buildings on top pump groundwater
through wells (glowing blue flow in the pipes); the clay layer compresses and the city on top drops."""
import math, random
import bpy
from env_ph import hdri_world, pbr
import common as C
import jkt_lib as J

LAYERS = [  # name, z_top, z_bot, rgb, texture
    ("topsoil", 0.0, -3.0, (96, 76, 56), "excavated_soil_wall"),
    ("clay1", -3.0, -24.0, (120, 116, 104), "dirty_concrete"),
    ("aq1", -24.0, -33.0, (150, 128, 88), "excavated_soil_wall"),
    ("clay2", -33.0, -46.0, (108, 104, 94), "dirty_concrete"),
    ("aq2", -46.0, -54.0, (146, 124, 86), "excavated_soil_wall"),
    ("base", -54.0, -70.0, (80, 72, 64), "brown_mud_dry"),
]
W, DEP = 320.0, 140.0


def layer_mat(name, rgb, tex, emit=None):
    m = pbr("L_" + name, tex, scale=6.0, macro=0.25, tint=tuple(c / 140.0 for c in rgb), box=True)
    if emit:
        # water in the sand pores: blue glints from a fine noise mask (not a flat blue slab)
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.68
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        val = nt.nodes.new("ShaderNodeValue"); val.name = "glow"; val.outputs[0].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt.links.new(mr.outputs["Result"], mul.inputs[0]); nt.links.new(val.outputs[0], mul.inputs[1])
        b.inputs["Emission Color"].default_value = (*J.lin(emit), 1)
        nt.links.new(mul.outputs[0], b.inputs["Emission Strength"])
    return m


def flow_mat(name="flow"):
    """pipe interior water: blue emissive dashes moving up (mapping offset keyed)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*J.lin((20, 60, 90)), 1)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = N.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 0.08; wv.inputs["Distortion"].default_value = 0
    L.new(mp.outputs["Vector"], wv.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 9.0
    L.new(wv.outputs["Fac"], mr.inputs["Value"])
    b.inputs["Emission Color"].default_value = (*J.lin((40, 170, 255)), 1)
    L.new(mr.outputs["Result"], b.inputs["Emission Strength"])
    return m, mp


def build(sc, cam, SHOT, N, proj):
    hdri_world("kloofendal_48d_partly_cloudy_puresky", sun_az=215, light=0.9, sun=3.2, backplate=True, bg_gain=0.62)
    sc.view_settings.exposure = -0.5
    above = bpy.data.objects.new("above_clay", None); J.link(above)   # everything over the compressible clay
    clay = None
    aq_mats = []
    for name, zt, zb, rgb, tex in LAYERS:
        emit = (30, 150, 255) if name.startswith("aq") else None
        m = layer_mat(name, rgb, tex, emit)
        if emit:
            aq_mats.append(m)
        if name == "clay1":
            # origin at the layer bottom so scale.z squeezes it downwards
            h = zt - zb
            ob = J.box(name, (0, DEP / 2, 0), (W, DEP, h), m)
            for v in ob.data.vertices:
                v.co.z += h / 2
            ob.location = (0, DEP / 2, zb)
            clay = ob
        else:
            ob = J.box(name, (0, DEP / 2, (zt + zb) / 2), (W, DEP, zt - zb), m)
            if name == "topsoil":
                ob.parent = above
    # thin dark seams between layers (read as strata)
    seam = J.flat("seam", (40, 34, 30), 0.9)
    for name, zt, zb, rgb, tex in LAYERS[1:]:
        s = J.box("seam_" + name, (0, -0.02, zt), (W, 0.1, 0.25), seam)
        if zt >= -3.0:
            s.parent = above
    # city on top (offset +y so the face edge reads clean)
    k = J.kampung((-W / 2 + 4, W / 2 - 4, 4, DEP - 4), 0.0, 2200, seed=21, size=(3.5, 6.0), storeys=(1, 3), grid=(6, 8),
                  avoid=lambda x, y: (-38 < x < -6 and y < 30) or (14 < x < 34 and y < 28), name="kampungE")
    k.parent = above
    fac_m = J.rust_metal("factory")
    f = J.box("factory", (-22, 16, 6.0), (30, 22, 12), fac_m); f.parent = above
    J.box("factory_roof", (-22, 16, 12.4), (31, 23, 0.8), J.flat("facroof", (88, 92, 96), 0.6, 0.4)).parent = above
    J.cyl("chimney", (-30, 22, 18), 1.2, 12, J.flat("chim", (130, 120, 110), 0.8)).parent = above
    t = J.flats_block((24, 14, 0.0), 18, 18, 22, col=(120, 128, 134), name="towerE"); t.parent = above
    for ob in bpy.data.objects:
        if ob.name.startswith("towerEroof"):
            ob.parent = above
    pipe_m = J.flat("pipe", (110, 112, 110), 0.4, metal=0.6)
    fm, fmap = flow_mat()
    wells = [(-28, -29.0), (-16, -50.0), (24, -50.0), (19, -29.0), (-60, -29.0), (62, -29.0), (95, -50.0), (-100, -29.0)]
    for i, (x, zb) in enumerate(wells):
        L_ = 0 - zb + 1.0
        p = J.cyl(f"well{i}", (x, 0.0, zb + L_ / 2), 0.55, L_, pipe_m, 16)
        p.parent = above
        w = J.cyl(f"flow{i}", (x, -0.36, zb + L_ / 2), 0.22, L_, fm, 12)
        w.parent = above
        J.box(f"pump{i}", (x, 1.0, 1.0), (1.6, 1.6, 2.0), J.flat("pump", (60, 90, 120), 0.5, 0.3)).parent = above
    # animate: flow moves up all shot; aquifers glow then fade (drained); clay squeezes in E2
    fmap.inputs["Location"].default_value[2] = 0.0; fmap.inputs["Location"].keyframe_insert("default_value", frame=1)
    fmap.inputs["Location"].default_value[2] = -6.0 * N / 24; fmap.inputs["Location"].keyframe_insert("default_value", frame=N)
    for fc in C.fcurves(bpy.data.materials["flow"].node_tree):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    for m in aq_mats:
        e = m.node_tree.nodes["glow"].outputs[0]
        e.default_value = 0.0 if SHOT == "E1" else 2.5; e.keyframe_insert("default_value", frame=1)
        e.default_value = 3.0 if SHOT == "E1" else 0.4; e.keyframe_insert("default_value", frame=N if SHOT == "E2" else 60)
    H0 = 21.0
    if SHOT == "E2":
        sq = 0.72
        clay.scale.z = 1.0; clay.keyframe_insert("scale", frame=10)
        clay.scale.z = sq; clay.keyframe_insert("scale", frame=N - 8)
        above.location.z = 0.0; above.keyframe_insert("location", frame=10)
        above.location.z = -H0 * (1 - sq); above.keyframe_insert("location", frame=N - 8)
    proj(aq1=(-6, -0.5, -28.5), clay=(-6 if SHOT == "E1" else -22, -0.5, -12.0), well=(-16, -0.5, -8.0), well2=(-28, -0.5, -8.0))
    cam.data.lens = 24
    if SHOT == "E1":
        # from above the rooftops, sink down in front of the cut to face the strata
        C.key_cam(cam, [(1, (-8, -58, 26), (-6, 10, 0)), (70, (-8, -70, 2), (-6, 0, -16)), (N, (-4, -74, -14), (-4, 0, -24))])
    else:
        cam.data.lens = 28
        C.key_cam(cam, [(1, (-30, -50, 4), (-20, 0, -8)), (N, (-26, -47, 0), (-20, 0, -12))])
