"""Shared scene setup for Kisah dari Bumi Blender scenes. Works with `blender -b -P x.py -- args` and the bpy pip module."""
import math, os, sys
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    opts = {"engine": "EEVEE", "res": 0.5, "samples": 0, "frames": None, "out": os.path.join(HERE, "out"), "still": None}
    for x in a:
        if "=" in x:
            k, v = x.split("=", 1)
            opts[k] = v
    opts["res"] = float(opts["res"])
    opts["samples"] = int(opts["samples"])
    return opts


def reset(opts, fps=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = int(opts["res"] * 100)
    sc.render.fps = fps
    # Standard keeps photo-matched colours exact (AgX greyed the sky); exposure set per scene
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = float(opts.get("exposure", -0.35))
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    eng = opts["engine"].upper()
    if eng == "CYCLES":
        sc.render.engine = "CYCLES"
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("OPTIX", "CUDA"):
                try:
                    prefs.compute_device_type = kind
                    prefs.get_devices()
                    if any(d.type == kind for d in prefs.devices):
                        break
                except Exception:
                    pass
            gpu = False
            for d in prefs.devices:
                d.use = d.type != "CPU"
                gpu = gpu or d.use
            sc.cycles.device = "GPU" if gpu else "CPU"
        except Exception:
            sc.cycles.device = "CPU"
        try:
            used = [d.name for d in prefs.devices if d.use]
        except Exception:
            used = []
        print("CYCLES device:", sc.cycles.device, prefs.compute_device_type if used else "", used, flush=True)
        sc.cycles.samples = opts["samples"] or 64
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoiser = "OPENIMAGEDENOISE"
            sc.cycles.denoising_use_gpu = True
        except Exception:
            pass
        sc.cycles.max_bounces = 6
        sc.cycles.transparent_max_bounces = 24
        sc.cycles.sample_clamp_indirect = 3.0
        # speed: keep BVH, textures and shaders on the GPU between frames (scene is rebuilt only where it moves)
        sc.render.use_persistent_data = True
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.02
    else:
        names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in names else "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = opts["samples"] or 32
        try:
            sc.eevee.use_shadows = True
            sc.eevee.use_raytracing = True
            sc.eevee.ray_tracing_options.resolution_scale = "2"
        except Exception:
            pass
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    return sc


def sky(sun_elev=35, sun_rot=200, strength=0.30, sun_energy=4.2, dust=0.4, air=1.0, ozone=1.0, sun_color=(1, 0.96, 0.9),
        cam_sky=((62, 112, 182), (150, 182, 214)), cam_sky_strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    sk = nt.nodes.new("ShaderNodeTexSky")
    sk.sky_type = "NISHITA" if "NISHITA" in [i.identifier for i in sk.bl_rna.properties["sky_type"].enum_items] else sk.sky_type
    try:
        sk.sun_disc = False
        sk.sun_elevation = math.radians(sun_elev)
        sk.sun_rotation = math.radians(sun_rot)
        sk.air_density, sk.dust_density, sk.ozone_density = air, dust, ozone
    except Exception:
        pass
    nt.links.new(sk.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = strength
    if cam_sky:
        # what the camera sees: a sky gradient matched to real photos (no milky horizon); lighting stays Nishita
        zen, hor = [tuple((c / 255.0) ** 2.2 for c in col) for col in cam_sky]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.6
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].color = (*hor, 1)
        ramp.color_ramp.elements[1].color = (*zen, 1)
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
        bg2 = nt.nodes.new("ShaderNodeBackground")
        nt.links.new(ramp.outputs["Color"], bg2.inputs["Color"])
        bg2.inputs["Strength"].default_value = cam_sky_strength
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(nt.nodes["Background"].outputs[0], mix.inputs[1])
        nt.links.new(bg2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = sun_energy
    sun.data.color = sun_color
    sun.data.angle = math.radians(0.8)
    # light direction matches the sky sun
    el, rot = math.radians(sun_elev), math.radians(sun_rot)
    sun.rotation_euler = (math.pi / 2 - el, 0, rot + math.pi / 2)
    sc.collection.objects.link(sun)
    return sun


def camera(name="Cam", lens=35):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.data.lens = lens
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    cam.data.clip_start, cam.data.clip_end = 0.1, 60000
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def look_at(obj, target):
    import mathutils
    d = mathutils.Vector(target) - obj.location
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = d.to_track_quat("-Z", "Y")


def key_cam(cam, frames_pos_look, lens=None):
    """frames_pos_look: list of (frame, (x,y,z), (tx,ty,tz)[, lens])"""
    import mathutils
    for item in frames_pos_look:
        f, p, t = item[:3]
        cam.location = p
        look_at(cam, t)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        if len(item) > 3:
            cam.data.lens = item[3]
            cam.data.keyframe_insert("lens", frame=f)


def linear_all():
    for a in bpy.data.actions:
        try:
            for fc in a.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "BEZIER"
                    k.easing = "EASE_IN_OUT"
        except Exception:
            pass


def render(opts, name, frame_start, frame_end, stills=None):
    sc = bpy.context.scene
    out = os.path.join(opts["out"], name)
    os.makedirs(out, exist_ok=True)
    if opts.get("proj"):
        project_points(out, frame_start, frame_end)
        return
    if stills or opts.get("still"):
        fl = [int(x) for x in (opts["still"].split(",") if opts.get("still") else stills)]
        for f in fl:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, f"still_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start, sc.frame_end = frame_start, frame_end
        if opts.get("fmt", "png") == "jpg":
            sc.render.image_settings.file_format = "JPEG"
            sc.render.image_settings.quality = 96
        # resumable: frames already on disk are skipped (Colab can disconnect mid-shot)
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.filepath = os.path.join(out, "f_")
        bpy.ops.render.render(animation=True)


def bounds_in_view(cam, roots, frames, margin=0.04):
    """Rule 39: report if any part of the given objects leaves the frame (left/right/top/bottom)."""
    from bpy_extras.object_utils import world_to_camera_view
    import mathutils
    sc = bpy.context.scene
    bad = []
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        xs, ys = [], []
        for r in roots:
            for ob in [r] + list(r.children_recursive):
                if ob.type != "MESH":
                    continue
                for c in _verts(ob):
                    p = world_to_camera_view(sc, cam, c)
                    if p.z > 0:
                        xs.append(p.x); ys.append(p.y)
        if xs:
            r = (min(xs), max(xs), min(ys), max(ys))
            ok = r[0] >= margin and r[1] <= 1 - margin and r[2] >= margin and r[3] <= 1 - margin
            print(f"FRAME-CHECK f{f}: x {r[0]:.2f}..{r[1]:.2f}  y {r[2]:.2f}..{r[3]:.2f}  {'OK' if ok else 'CUT!'}")
            if not ok:
                bad.append(f)
    return bad


_VCACHE = {}


def _verts(ob, step=3):
    import mathutils
    if ob.name not in _VCACHE:
        _VCACHE[ob.name] = [v.co.copy() for v in ob.data.vertices][::step] or [mathutils.Vector(c) for c in ob.bound_box]
    mw = ob.matrix_world
    return [mw @ v for v in _VCACHE[ob.name]]


def aim_fit(cam, roots, frame, margin=0.08, look_bias=(0, 0, 0), max_lens=200, min_lens=12, center_box=False, safe=None):
    """aim camera at the centre of the objects at `frame` and set lens so they fit inside (1-2*margin) of the frame width."""
    import mathutils
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(frame)
    pts = []
    for r in roots:
        for ob in [r] + list(r.children_recursive):
            if ob.type == "MESH":
                pts += _verts(ob, 6)
    c = sum(pts, mathutils.Vector()) / len(pts) + mathutils.Vector(look_bias)
    look_at(cam, c)
    cam.data.shift_y = 0.0
    # safe=(ylo, yhi): vertical band (0=bottom, 1=top) clear of the header and captions
    half_y = (0.5 - margin) if not safe else (safe[1] - safe[0]) / 2 - margin / 2
    for _ in range(3):
        bpy.context.view_layer.update()
        xs = [world_to_camera_view(sc, cam, p).x - 0.5 for p in pts]
        ys = [world_to_camera_view(sc, cam, p).y - 0.5 for p in pts]
        aspect = sc.render.resolution_x / sc.render.resolution_y
        need = max(max(abs(x) for x in xs) / (0.5 - margin), max(abs(y) for y in ys) / half_y)
        cam.data.lens = max(min_lens, min(max_lens, cam.data.lens / need))
        if center_box:   # re-aim so the projected bounding box (not the vertex centroid) sits in the middle
            mx = (min(xs) + max(xs)) / 2; my = (min(ys) + max(ys)) / 2
            d = (cam.matrix_world.inverted() @ c).z * -1
            Hh = d * 24 / cam.data.lens; Ww = Hh * aspect
            c = cam.matrix_world @ mathutils.Vector((mx * Ww, my * Hh, -d))
            look_at(cam, c)
    if safe:
        cam.data.shift_y = -((safe[0] + safe[1]) / 2 - 0.5)
    return c, cam.data.lens


def key_fit(cam, roots, keys, margin=0.08, look_bias=(0, 0, 0), center_box=False, safe=None):
    """keys: list of (frame, position). For each key, aim+fit and keyframe location/rotation/lens."""
    for f, p in keys:
        bpy.context.scene.frame_set(f)
        cam.location = p
        aim_fit(cam, roots, None, margin, look_bias, center_box=center_box, safe=safe)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        if safe:
            cam.data.keyframe_insert("shift_y", frame=f)


def fcurves(idblock):
    """all F-curves of an object/ID's action (Blender 4.4+ layered actions and older)."""
    ad = getattr(idblock, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and not hasattr(act, "layers"):
        return list(act.fcurves)
    out = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
    except Exception:
        out = list(getattr(act, "fcurves", []))
    return out


def set_linear(*idblocks):
    for idb in idblocks:
        for fc in fcurves(idb):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


def _anchor(name):
    """world point for a named anchor: 'katedral' = top centre of the cathedral, 'istiqlal' = dome apex, or 'x,y,z'"""
    import mathutils
    if name == "katedral":
        vs = [o.matrix_world @ mathutils.Vector(c) for o in bpy.data.objects if o.name.startswith("katedral") and o.type == "MESH" for c in o.bound_box]
        if not vs:
            return None
        xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
        return mathutils.Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(zs) * 0.8))
    if name == "istiqlal":
        return mathutils.Vector((0, 0, 61.0))
    return mathutils.Vector([float(v) for v in name.split(",")])


PROJ = {"katedral": "katedral", "istiqlal": "istiqlal", "monas": "-520,880,115", "tunnelA": "-150,-125,0", "tunnelB": "-150,-163,0",
        "road": "-150,-142,0"}


def project_points(out, f0, f1):
    """write proj.json: per frame, every anchor in 1080x1920 pixels (x, y, in_front)"""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; cam = sc.camera
    objs = {k: bpy.data.objects.get(v[4:]) for k, v in PROJ.items() if v.startswith("obj:")}
    pts = {k: _anchor(v) for k, v in PROJ.items() if not v.startswith("obj:")}
    res = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for k, o in objs.items():
            pts[k] = o.matrix_world.translation.copy() if o else None
        row = {}
        for k, p in pts.items():
            if p is None:
                continue
            v = world_to_camera_view(sc, cam, p)
            row[k] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), v.z > 0]
        res[f] = row
    json.dump(res, open(os.path.join(out, "proj.json"), "w"))
    print("proj written", os.path.join(out, "proj.json"))
