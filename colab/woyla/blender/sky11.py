"""#11 sky: five real skies (Poly Haven CC0 HDRIs) blended in-scene, so time passes inside a shot (rule 44):
day (10.00 over Sumatra) -> late afternoon -> sunset -> night (Bangkok, Jakarta) -> dawn -> ... Sun lamp follows."""
import math, os
import numpy as np
import bpy, mathutils
from env_ph import PH, _dir_from_uv
import common as C

SKIES = {
    "day": ("kloofendal_48d_partly_cloudy_puresky", 95, 58, 3.4, (1.0, 0.97, 0.92)),
    "gold": ("qwantani_late_afternoon_puresky", 275, 18, 2.6, (1.0, 0.80, 0.56)),
    "sunset": ("qwantani_sunset_puresky", 275, 3, 1.1, (1.0, 0.52, 0.26)),
    "night": ("qwantani_night_puresky", 210, 38, 0.06, (0.62, 0.72, 1.0)),
    "dawn": ("qwantani_dawn_puresky", 85, 3, 0.9, (1.0, 0.62, 0.40)),
}
CAM_GAIN = {"night": 0.32}
ORDER = ["day", "gold", "sunset", "night", "dawn"]


def _vec(state):
    v = {"day": [0, 0, 0, 0], "gold": [1, 0, 0, 0], "sunset": [1, 1, 0, 0], "night": [1, 1, 1, 0], "dawn": [None, None, None, 1]}[state]
    return v


def build(timeline):
    """timeline: [(frame, state)], linear blend between consecutive keys."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new("ShaderNodeTexCoord")
    lights, cams = {}, {}
    for st, (name, az, el, en, col) in SKIES.items():
        im = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_2k.hdr"), check_existing=True)
        W0, H0 = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(H0, W0, 4)[..., :3].sum(2)
        a[: H0 // 2] = 0          # lower hemisphere ignored (rows start at the bottom)
        j0, i0 = np.unravel_index(np.argmax(a), a.shape)
        d0 = _dir_from_uv((i0 + 0.5) / W0, (j0 + 0.5) / H0, 0.0)
        rot = math.radians(az) - math.atan2(d0.y, d0.x)
        mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        h = N.new("ShaderNodeTexEnvironment"); h.image = im; L.new(mp.outputs["Vector"], h.inputs["Vector"])
        j = N.new("ShaderNodeTexEnvironment")
        j.image = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_bg.jpg"), check_existing=True)
        j.interpolation = "Cubic"; L.new(mp.outputs["Vector"], j.inputs["Vector"])
        cc = j.outputs["Color"]
        if CAM_GAIN.get(st, 1.0) != 1.0:    # the night bg jpg is tonemapped grey; seen by the camera it reads as day
            g = N.new("ShaderNodeMix"); g.data_type = "RGBA"; g.blend_type = "MULTIPLY"; g.inputs["Factor"].default_value = 1.0
            L.new(cc, g.inputs[6]); k = CAM_GAIN[st]; g.inputs[7].default_value = (k, k, k * 1.12, 1); cc = g.outputs[2]
        lights[st] = h.outputs["Color"]; cams[st] = cc
    vals = []
    cur_l, cur_c = lights["day"], cams["day"]
    for i, st in enumerate(ORDER[1:]):
        v = N.new("ShaderNodeValue"); v.name = f"a{i + 1}"; vals.append(v)
        for src, which in ((lights, "l"), (cams, "c")):
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
            L.new(v.outputs[0], mx.inputs["Factor"])
            L.new(cur_l if which == "l" else cur_c, mx.inputs[6]); L.new(src[st], mx.inputs[7])
            if which == "l":
                nl = mx.outputs[2]
            else:
                nc = mx.outputs[2]
        cur_l, cur_c = nl, nc
    bg = N["Background"]; L.new(cur_l, bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9
    bg2 = N.new("ShaderNodeBackground"); L.new(cur_c, bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = 0.62
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["World Output"].inputs["Surface"])
    # key the chain factors
    for k, (f, st) in enumerate(timeline):
        v = _vec(st)
        prev = _vec(timeline[k - 1][1]) if k else [0, 0, 0, 0]
        nxt = _vec(timeline[k + 1][1]) if k + 1 < len(timeline) else v
        for i in range(4):
            x = v[i]
            if x is None:        # masked by dawn: keep the previous values, then jump to the next state's one frame later
                x = prev[i] if prev[i] is not None else 1
                y = nxt[i] if nxt[i] is not None else x
                vals[i].outputs[0].default_value = x; vals[i].outputs[0].keyframe_insert("default_value", frame=f)
                vals[i].outputs[0].default_value = y; vals[i].outputs[0].keyframe_insert("default_value", frame=f + 1)
            else:
                vals[i].outputs[0].default_value = x; vals[i].outputs[0].keyframe_insert("default_value", frame=f)
    for fc in C.fcurves(w.node_tree):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    # sun / moon lamp
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.angle = math.radians(0.8); sun.rotation_mode = "QUATERNION"
    for f, st in timeline:
        _, az, el, en, col = SKIES[st]
        e, a = math.radians(el), math.radians(az)
        dd = mathutils.Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        sun.rotation_quaternion = (-dd).to_track_quat("-Z", "Y"); sun.keyframe_insert("rotation_quaternion", frame=f)
        sun.data.energy = en; sun.data.keyframe_insert("energy", frame=f)
        sun.data.color = col; sun.data.keyframe_insert("color", frame=f)
    for idb in (sun, sun.data):
        for fc in C.fcurves(idb):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return sun


def night_curve(timeline, nf):
    """0 (day) .. 1 (night) per frame from the sky timeline (for city lights, lamps)"""
    lvl = {"day": 0.0, "gold": 0.0, "sunset": 0.5, "night": 1.0, "dawn": 0.5}
    fr = [f for f, _ in timeline]; v = [lvl[s] for _, s in timeline]
    return np.interp(np.arange(nf), fr, v)


def key_exposure(pairs):
    vs = bpy.context.scene.view_settings
    for f, e in pairs:
        vs.exposure = e; vs.keyframe_insert("exposure", frame=f)
