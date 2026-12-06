"""Shared helpers for the Krakatau shots. Run a shot with:
  blender -b -P shots/sXX.py -- [preview|final] [frame|all]
(or with the bpy module: python shots/sXX.py preview 30)
Units: 1 Blender unit = 10 m for landscape shots.
"""
import bpy, math, os, sys, mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    q = a[0] if a else "preview"
    fr = a[1] if len(a) > 1 else "all"
    return q, fr


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.unit_settings.system = "METRIC"
    return sc


def setup_render(sc, quality, samples_final=128, samples_preview=16, vol_step=1.0):
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons.get("cycles")
    dev = "CPU"
    if prefs and quality == "final":
        cp = prefs.preferences
        for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
            try:
                cp.compute_device_type = t
                cp.get_devices()
                if any(d.type == t for d in cp.devices):
                    for d in cp.devices:
                        d.use = True
                    dev = "GPU"
                    break
            except Exception:
                pass
    sc.cycles.device = dev
    if quality == "final":
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        # denoised GPU render: 48 samples (64 with volumes) are clean after OIDN/OptiX; keeps laptop time down
        sc.cycles.samples = 64 if samples_final <= 96 else 48   # volume shots 64, solid-object shots 48
        sc.cycles.adaptive_threshold = 0.03
    else:
        sc.render.resolution_x, sc.render.resolution_y = 540, 960
        sc.cycles.samples = samples_preview
    sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
    sc.cycles.use_adaptive_sampling = True
    if quality != "final":
        sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.denoising_use_gpu = dev == "GPU"
    except Exception:
        pass
    sc.cycles.volume_step_rate = vol_step
    sc.cycles.volume_max_steps = 256
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.volume_bounces = 1
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.seed = 7  # fixed seed -> no noise crawl differences between runs
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_motion_blur = False  # user: no smeared/blurry frames
    if os.environ.get("BORDER"):
        x0, x1, y0, y1 = [float(v) for v in os.environ["BORDER"].split(",")]
        sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, y0, y1
    print("render device:", dev, "quality:", quality)


def out_and_render(sc, shot, quality, fr):
    if os.environ.get("DRY"):
        print("DRY: built", shot, len(bpy.data.objects), "objects"); return
    d = os.path.join(HERE, "renders", quality, shot)
    os.makedirs(d, exist_ok=True)
    sc.render.filepath = os.path.join(d, "")
    if fr == "all":
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        bpy.ops.render.render(animation=True)
    else:
        for f in fr.split(","):
            sc.frame_set(int(f))
            sc.render.filepath = os.path.join(d, f"{int(f):04d}.png")
            bpy.ops.render.render(write_still=True)


def save_blend(shot):
    """Self-contained .blend for rendering on another machine (images packed, relative output path,
    resumable animation render). Render there with:  blender -b blend/<shot>.blend -P render_gpu.py -a"""
    d = os.path.join(HERE, "blend")
    os.makedirs(d, exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = "//../renders/final/" + shot + "/"
    sc.render.use_overwrite = False
    sc.render.use_placeholder = True
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("pack_all:", e)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, shot + ".blend"), compress=True)
    print("saved", os.path.join(d, shot + ".blend"))


# ---------------------------------------------------------------- sky
def sky(sc, elev=20, rot=200, strength=0.9, air=1.0, aerosol=1.0, ozone=1.0, alt=0):
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    s = nt.nodes.new("ShaderNodeTexSky")
    for k in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING"):
        try:
            s.sky_type = k
            break
        except Exception:
            pass
    s.sun_elevation = math.radians(elev)
    s.sun_rotation = math.radians(rot)
    for attr, v in (("air_density", air), ("aerosol_density", aerosol), ("dust_density", aerosol), ("ozone_density", ozone), ("altitude", alt)):
        if hasattr(s, attr):
            setattr(s, attr, v)
    if hasattr(s, "sun_disc"):
        s.sun_disc = False  # the Sun lamp provides the direct light
    nt.links.new(s.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    return s


def sun(elev=20, rot=200, energy=4.0, color=(1, 0.95, 0.88), angle=0.6):
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new("Sun", d)
    bpy.context.scene.collection.objects.link(o)
    # Blender sun points along -Z; aim from elevation/rotation (matches sky sun_rotation)
    e, r = math.radians(elev), math.radians(rot)
    o.rotation_euler = (math.pi / 2 - e, 0, r + math.pi / 2)
    return o


# ---------------------------------------------------------------- camera
def camera(lens=35, clip_end=50000, sensor=36):
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    c.sensor_width = sensor
    c.sensor_fit = "VERTICAL" if False else "AUTO"
    c.clip_start = 0.05
    c.clip_end = clip_end
    o = bpy.data.objects.new("Cam", c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    tgt = bpy.data.objects.new("CamTarget", None)
    bpy.context.scene.collection.objects.link(tgt)
    tc = o.constraints.new("TRACK_TO")
    tc.target = tgt
    tc.track_axis = "TRACK_NEGATIVE_Z"
    tc.up_axis = "UP_Y"
    return o, tgt


def key_path(obj, keys, attr="location"):
    """keys: list of (frame, (x,y,z)); smooth bezier, auto-clamped."""
    for f, v in keys:
        setattr(obj, attr, v)
        obj.keyframe_insert(attr, frame=f)
    smooth(obj)


def smooth(obj, interp="BEZIER"):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out += list(cb.fcurves)
        return out


def linear(obj):
    smooth(obj, "LINEAR")


# ---------------------------------------------------------------- materials
def mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


def principled(name, color, rough=0.5, metal=0.0, **kw):
    m, n, l = mat(name)
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def link(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)


# ---------------------------------------------------------------- DEM terrain
def load_dem(name):
    return np.load(os.path.join(HERE, "data", name + ".npy"))


def resample(h, nx):
    from PIL import Image
    ny = int(round(h.shape[0] * nx / h.shape[1]))
    im = Image.fromarray(h.astype(np.float32), mode="F").resize((nx, ny), Image.BILINEAR)
    return np.asarray(im).astype(np.float64)


def clean_coast(h, lo=3.0):
    """Remove quantised shallow-bathymetry stripes: smooth everything below `lo` metres."""
    from PIL import Image, ImageFilter
    im = Image.fromarray(h.astype(np.float32), mode="F")
    sm = np.asarray(im.filter(ImageFilter.GaussianBlur(3))).astype(np.float64)
    out = np.where(h > lo, h, np.minimum(sm, -2.0) * 0 + np.minimum(sm, lo) - 0.0)
    # anything that is not clearly land becomes sea floor sloping down
    out = np.where(h > lo, h, np.minimum(out, -1.0) - 6.0)
    return out


def grid_mesh(name, hs, size_x, z_scale=0.1, keys=None):
    """hs: 2D height array in metres (row 0 = north). Creates a grid with optional shape keys
    {name: array} (same shape). size_x in BU; z in BU = metres * z_scale (1 BU = 10 m -> 0.1)."""
    ny, nx = hs.shape
    size_y = size_x * ny / nx
    xs = np.linspace(-size_x / 2, size_x / 2, nx)
    ys = np.linspace(size_y / 2, -size_y / 2, ny)
    X, Y = np.meshgrid(xs, ys)
    verts = np.stack([X, Y, hs * z_scale], -1).reshape(-1, 3)
    faces = []
    idx = np.arange(nx * ny).reshape(ny, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    faces = np.stack([a, d, c, b], -1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.astype(np.int32).ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", (np.arange(len(faces)) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
    me.update(calc_edges=True)
    me.validate()
    # UVs
    uv = me.uv_layers.new(name="UVMap")
    u = ((X + size_x / 2) / size_x).ravel()
    v = ((Y + size_y / 2) / size_y).ravel()
    lv = np.asarray([lp.vertex_index for lp in me.loops])
    uv.data.foreach_set("uv", np.stack([u[lv], v[lv]], -1).astype(np.float32).ravel())
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if keys:
        o.shape_key_add(name="Basis")
        for k, arr in keys.items():
            sk = o.shape_key_add(name=k)
            co = np.stack([X, Y, arr * z_scale], -1).reshape(-1, 3).astype(np.float32)
            sk.data.foreach_set("co", co.ravel())
    return o, size_y


def terrain_material(name="Terrain", z_scale=0.1, wet=0.4, veg=(0.035, 0.075, 0.025), rock=(0.06, 0.052, 0.045), sand=(0.26, 0.23, 0.18), ash=0.0):
    """Jungle on gentle slopes, dark volcanic rock on steep slopes, sand at the shoreline."""
    m, n, l = mat(name)
    b = n["Principled BSDF"]
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Position"], sep.inputs[0])
    nsep = n.new("ShaderNodeSeparateXYZ")
    l.new(geo.outputs["Normal"], nsep.inputs[0])
    # slope mask
    slope = n.new("ShaderNodeMapRange"); slope.inputs[1].default_value = 0.6; slope.inputs[2].default_value = 0.76
    l.new(nsep.outputs[2], slope.inputs[0])
    # shore mask (height in BU)
    shore = n.new("ShaderNodeMapRange"); shore.inputs[1].default_value = 0.25; shore.inputs[2].default_value = 0.9
    l.new(sep.outputs[2], shore.inputs[0])
    # canopy variation
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.6
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    vr = n.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (veg[0] * 0.6, veg[1] * 0.7, veg[2] * 0.6, 1)
    vr.color_ramp.elements[1].color = (veg[0] * 1.8, veg[1] * 1.4, veg[2] * 1.1, 1)
    l.new(nz.outputs["Fac"], vr.inputs[0])
    nz2 = n.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0; nz2.inputs["Detail"].default_value = 6
    l.new(tc.outputs["Object"], nz2.inputs["Vector"])
    rk = n.new("ShaderNodeMix"); rk.data_type = "RGBA"
    rk.inputs[6].default_value = (*rock, 1); rk.inputs[7].default_value = (rock[0] * 1.9, rock[1] * 1.8, rock[2] * 1.7, 1)
    l.new(nz2.outputs["Fac"], rk.inputs[0])
    mix1 = n.new("ShaderNodeMix"); mix1.data_type = "RGBA"   # rock vs veg by slope
    l.new(slope.outputs[0], mix1.inputs[0]); l.new(rk.outputs[2], mix1.inputs[6]); l.new(vr.outputs[0], mix1.inputs[7])
    mix2 = n.new("ShaderNodeMix"); mix2.data_type = "RGBA"   # sand at the shore
    l.new(shore.outputs[0], mix2.inputs[0]); mix2.inputs[6].default_value = (*sand, 1); l.new(mix1.outputs[2], mix2.inputs[7])
    out = mix2.outputs[2]
    if ash > 0:
        mix3 = n.new("ShaderNodeMix"); mix3.data_type = "RGBA"
        mix3.inputs[0].default_value = ash; l.new(out, mix3.inputs[6]); mix3.inputs[7].default_value = (0.16, 0.15, 0.14, 1)
        out = mix3.outputs[2]
    l.new(out, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    # micro bump for canopy / rock texture
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.3
    l.new(nz2.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


# ---------------------------------------------------------------- water
def sea_material(name="Sea", deep=(0.006, 0.035, 0.05), wave_scale=0.08, bump=0.5, shallow_img=None, shallow=(0.02, 0.16, 0.15)):
    m, n, l = mat(name)
    b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.06
    b.inputs["IOR"].default_value = 1.333
    b.inputs["Specular IOR Level"].default_value = 0.5
    col = (*deep, 1)
    b.inputs["Base Color"].default_value = col
    tc = n.new("ShaderNodeTexCoord")
    # two scales of wave normals
    w1 = n.new("ShaderNodeTexNoise"); w1.inputs["Scale"].default_value = wave_scale * 3; w1.inputs["Detail"].default_value = 8; w1.inputs["Roughness"].default_value = 0.6
    w2 = n.new("ShaderNodeTexWave"); w2.inputs["Scale"].default_value = wave_scale * 1.2; w2.inputs["Distortion"].default_value = 12; w2.inputs["Detail"].default_value = 6
    l.new(tc.outputs["Object"], w1.inputs["Vector"]); l.new(tc.outputs["Object"], w2.inputs["Vector"])
    add = n.new("ShaderNodeMath"); add.operation = "ADD"
    l.new(w1.outputs["Fac"], add.inputs[0]); l.new(w2.outputs["Fac"], add.inputs[1])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.4
    l.new(add.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], b.inputs["Normal"])
    m["w1"] = w1.name
    if shallow_img:
        img = n.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(shallow_img); img.image.colorspace_settings.name = "Non-Color"
        img.extension = "EXTEND"
        l.new(tc.outputs["UV"], img.inputs["Vector"])
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = col; mx.inputs[7].default_value = (*shallow, 1)
        l.new(img.outputs["Color"], mx.inputs[0]); l.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def animate_noise_w(m, f0, f1, speed=0.02):
    """Animate the 4D W of water noise so the sea surface moves (no texture sliding)."""
    n = m.node_tree.nodes
    for node in n:
        if node.type == "TEX_NOISE":
            node.noise_dimensions = "4D"
            node.inputs["W"].default_value = 0
            node.inputs["W"].keyframe_insert("default_value", frame=f0)
            node.inputs["W"].default_value = (f1 - f0) * speed
            node.inputs["W"].keyframe_insert("default_value", frame=f1)
    for fc in fcurves(m.node_tree.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def plane(name, size, z=0.0, loc=(0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(loc[0], loc[1], z))
    o = bpy.context.object
    o.name = name
    return o


def ocean(name, size_bu, spatial, res=11, choppy=1.0, wave_scale=1.0, f0=1, f1=100, z=0.0, repeat=1, foam=False, wind=8.0):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z))
    o = bpy.context.object
    o.name = name
    md = o.modifiers.new("Ocean", "OCEAN")
    md.geometry_mode = "GENERATE"
    md.size = size_bu / spatial if False else 1.0
    md.spatial_size = int(spatial)
    md.repeat_x = md.repeat_y = repeat
    md.resolution = res
    md.choppiness = choppy
    md.wave_scale = wave_scale
    md.wind_velocity = wind
    md.use_normals = True
    if foam:
        md.use_foam = True
        md.foam_layer_name = "foam"
        md.foam_coverage = 0.2
    md.time = 0
    md.keyframe_insert("time", frame=f0)
    md.time = (f1 - f0) / FPS
    md.keyframe_insert("time", frame=f1)
    for fc in fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ---------------------------------------------------------------- volumes
def plume_material(name="Plume", density=1.2, color=(0.12, 0.11, 0.10), glow=(1.0, 0.35, 0.08), glow_strength=6.0,
                   scale=2.2, detail=8, base_glow_height=0.12, f0=1, f1=120, rise=0.6, bright=0.0):
    """Billowing ash column inside a unit-ish cube/sphere domain (object space -1..1).
    Density = noise shaped by a soft column falloff; base glows orange (lava)."""
    m, n, l = mat(name)
    out = n["Material Output"]
    n.remove(n["Principled BSDF"])
    pv = n.new("ShaderNodeVolumePrincipled")
    l.new(pv.outputs[0], out.inputs["Volume"])
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    # upward drift so the billows rise
    mp.inputs["Location"].default_value = (0, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=f0)
    mp.inputs["Location"].default_value = (0, 0, -rise * (f1 - f0) / FPS)
    mp.inputs["Location"].keyframe_insert("default_value", frame=f1)
    nz = n.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 0.3
    nz.inputs["W"].default_value = 0; nz.inputs["W"].keyframe_insert("default_value", frame=f0)
    nz.inputs["W"].default_value = 0.25 * (f1 - f0) / FPS; nz.inputs["W"].keyframe_insert("default_value", frame=f1)
    l.new(mp.outputs[0], nz.inputs["Vector"])
    # radial falloff (sphere-ish domain)
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(tc.outputs["Object"], ln.inputs[0])
    fall = n.new("ShaderNodeMapRange"); fall.inputs[1].default_value = 0.55; fall.inputs[2].default_value = 1.0
    fall.inputs[3].default_value = 1.0; fall.inputs[4].default_value = 0.0
    l.new(ln.outputs["Value"], fall.inputs[0])
    # noise -> threshold for crisp cauliflower edges
    thr = n.new("ShaderNodeMapRange"); thr.inputs[1].default_value = 0.46; thr.inputs[2].default_value = 0.62
    l.new(nz.outputs["Fac"], thr.inputs[0])
    mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    l.new(thr.outputs[0], mul.inputs[0]); l.new(fall.outputs[0], mul.inputs[1])
    dens = n.new("ShaderNodeMath"); dens.operation = "MULTIPLY"; dens.inputs[1].default_value = density
    l.new(mul.outputs[0], dens.inputs[0])
    l.new(dens.outputs[0], pv.inputs["Density"])
    pv.inputs["Color"].default_value = (*color, 1)
    pv.inputs["Anisotropy"].default_value = 0.2
    # glow near the bottom of the domain
    gb = n.new("ShaderNodeMapRange"); gb.inputs[1].default_value = -1.0; gb.inputs[2].default_value = -1.0 + base_glow_height * 2
    gb.inputs[3].default_value = glow_strength; gb.inputs[4].default_value = bright
    l.new(sep.outputs[2], gb.inputs[0])
    em = n.new("ShaderNodeMath"); em.operation = "MULTIPLY"
    l.new(gb.outputs[0], em.inputs[0]); l.new(thr.outputs[0], em.inputs[1])
    l.new(em.outputs[0], pv.inputs["Emission Strength"])
    pv.inputs["Emission Color"].default_value = (*glow, 1)
    return m


def vol_object(name, loc, scale, m, kind="sphere", subdiv=3):
    if kind == "sphere":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1, location=loc)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    link(o, m)
    return o


def condensation_material(name="Shock", density=0.6, f0=1, f1=40):
    """Thin white condensation shell for the shock wave (volume, noisy, soft)."""
    m, n, l = mat(name)
    out = n["Material Output"]
    n.remove(n["Principled BSDF"])
    pv = n.new("ShaderNodeVolumePrincipled")
    l.new(pv.outputs[0], out.inputs["Volume"])
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 6
    nz.inputs["W"].default_value = 0; nz.inputs["W"].keyframe_insert("default_value", frame=f0)
    nz.inputs["W"].default_value = 0.6; nz.inputs["W"].keyframe_insert("default_value", frame=f1)
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    thr = n.new("ShaderNodeMapRange"); thr.inputs[1].default_value = 0.45; thr.inputs[2].default_value = 0.65
    l.new(nz.outputs["Fac"], thr.inputs[0])
    d = n.new("ShaderNodeMath"); d.operation = "MULTIPLY"; d.inputs[1].default_value = density
    l.new(thr.outputs[0], d.inputs[0]); l.new(d.outputs[0], pv.inputs["Density"])
    pv.inputs["Color"].default_value = (0.92, 0.93, 0.95, 1)
    m["dens_node"] = d.name
    return m


def key_value(socket, frames_vals, interp="BEZIER"):
    for f, v in frames_vals:
        socket.default_value = v
        socket.keyframe_insert("default_value", frame=f)


# ---------------------------------------------------------------- cauliflower ash plume from puffs
def puff_material(name="Puff", color=(0.42, 0.39, 0.35), density=1.2, noise_scale=2.2, edge=0.45, glow=None,
                  glow_strength=0.0, f0=1, f1=120, churn=0.18, fine=0.14, soft=0.05):
    """Volume for one cloud puff. Mesh radius 1; nominal surface at 1/(1+edge+fine) so lumps are never clipped.
    Two noise octaves (big lobes + small cauliflower bumps), crisp edge, grey-brown ash albedo."""
    m, n, l = mat(name)
    n.remove(n["Principled BSDF"])
    pv = n.new("ShaderNodeVolumePrincipled")
    l.new(pv.outputs[0], n["Material Output"].inputs["Volume"])
    tc = n.new("ShaderNodeTexCoord")
    ln = n.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(tc.outputs["Object"], ln.inputs[0])
    k = 1.0 + edge + fine + 0.04
    lk = n.new("ShaderNodeMath"); lk.operation = "MULTIPLY"; lk.inputs[1].default_value = k
    l.new(ln.outputs["Value"], lk.inputs[0])
    def noise(scale, detail, rough):
        nz = n.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = rough
        l.new(tc.outputs["Object"], nz.inputs["Vector"])
        key_value(nz.inputs["W"], [(f0, 0.0), (f1, churn * (f1 - f0) / FPS)])
        return nz
    big = noise(noise_scale, 3, 0.5)
    small = noise(noise_scale * 3.3, 6, 0.55)
    for fc in fcurves(m.node_tree.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    sub = n.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = 1.0
    l.new(lk.outputs[0], sub.inputs[1])
    nb = n.new("ShaderNodeMath"); nb.operation = "MULTIPLY_ADD"; nb.inputs[1].default_value = edge * 2; nb.inputs[2].default_value = -edge
    l.new(big.outputs["Fac"], nb.inputs[0])
    ns = n.new("ShaderNodeMath"); ns.operation = "MULTIPLY_ADD"; ns.inputs[1].default_value = fine * 2; ns.inputs[2].default_value = -fine
    l.new(small.outputs["Fac"], ns.inputs[0])
    a1 = n.new("ShaderNodeMath"); a1.operation = "ADD"; l.new(sub.outputs[0], a1.inputs[0]); l.new(nb.outputs[0], a1.inputs[1])
    a2 = n.new("ShaderNodeMath"); a2.operation = "ADD"; l.new(a1.outputs[0], a2.inputs[0]); l.new(ns.outputs[0], a2.inputs[1])
    sm = n.new("ShaderNodeMapRange"); sm.inputs[1].default_value = 0.0; sm.inputs[2].default_value = soft
    if soft > 0.1:
        sm.interpolation_type = "SMOOTHSTEP"   # wispy smoke: density fades gradually toward the edge
    sm.inputs[3].default_value = 0.0; sm.inputs[4].default_value = density
    l.new(a2.outputs[0], sm.inputs[0])
    dm = n.new("ShaderNodeMath"); dm.operation = "MULTIPLY"; dm.inputs[1].default_value = 1.0
    l.new(sm.outputs[0], dm.inputs[0])
    l.new(dm.outputs[0], pv.inputs["Density"])
    m["dm"] = dm.name
    pv.inputs["Color"].default_value = (*color, 1)
    pv.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1)
    pv.inputs["Anisotropy"].default_value = 0.0
    if glow:
        pv.inputs["Emission Color"].default_value = (*glow, 1)
        pv.inputs["Emission Strength"].default_value = glow_strength
        m["pv"] = pv.name
    return m


def puff(name, loc, r, m, f_on=None, grow=18, f_last=None, drift=(0, 0, 0), rise_from=None, r0=0.12):
    """Volume puff. With rise_from=(x,y,z) it is born at that point at f_on (small) and travels to `loc`
    by f_on+grow while expanding (eruption column: everything comes out of the vent, nothing pops up in the sky)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    link(o, m)
    o.scale = (r, r, r)
    o.visible_shadow = True
    if f_on is not None:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=max(f_on - 1, 0))
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f_on)
        o.scale = (r * r0,) * 3
        o.keyframe_insert("scale", frame=f_on)
        o.scale = (r,) * 3
        o.keyframe_insert("scale", frame=f_on + grow)
        if f_last and f_last > f_on + grow:
            o.scale = (r * 1.25,) * 3
            o.keyframe_insert("scale", frame=f_last)
        if rise_from is not None:
            o.location = rise_from
            o.keyframe_insert("location", frame=f_on)
            o.location = loc
            o.keyframe_insert("location", frame=f_on + grow)
            if f_last and f_last > f_on + grow:
                o.location = (loc[0] + drift[0], loc[1] + drift[1], loc[2] + drift[2])
                o.keyframe_insert("location", frame=f_last)
        elif f_last and any(drift):
            o.location = loc
            o.keyframe_insert("location", frame=f_on)
            o.location = (loc[0] + drift[0], loc[1] + drift[1], loc[2] + drift[2])
            o.keyframe_insert("location", frame=f_last)
        for fc in fcurves(o.animation_data.action):
            if fc.data_path == "hide_render":
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
            else:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"; kp.easing = "EASE_OUT"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    return o


def ash_column(base, height, radius, m, f_on, f_rise, f_last, seed=1, n=46, spread=1.0, anvil=0.0):
    """Eruption column: puffs leave the vent in order and climb to their place; the top reaches `height`
    at f_on+f_rise. Returns puffs."""
    import random
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        z = base[2] + t * height
        rr = radius * (0.5 + 0.7 * t + (anvil * max(0, t - 0.75) * 4)) * (0.75 + 0.5 * rnd.random())
        ang = rnd.random() * math.tau
        off = radius * spread * (0.2 + 0.6 * t + anvil * max(0, t - 0.75) * 3) * rnd.random()
        x = base[0] + math.cos(ang) * off
        y = base[1] + math.sin(ang) * off
        fb = int(f_on + t * f_rise * 0.35 + rnd.random() * 3)
        fa = int(f_on + t * f_rise)
        out.append(puff(f"ash{seed}_{i}", (x, y, z), rr, m, f_on=fb, grow=max(6, fa - fb), f_last=f_last,
                        drift=(rnd.uniform(-1, 1) * rr * 0.25, rnd.uniform(-1, 1) * rr * 0.25, rr * 0.3),
                        rise_from=(base[0], base[1], base[2] + 5), r0=0.3))
    return out


def export_points(sc, shot, points, f0, f1):
    """Write per-frame screen positions (pixels in 1080x1920) of 3D points for Remotion labels."""
    import json
    from bpy_extras.object_utils import world_to_camera_view
    cam = sc.camera
    out = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        row = {}
        for k, p in points.items():
            p = p(f) if callable(p) else p
            v = world_to_camera_view(sc, cam, mathutils.Vector(p))
            row[k] = [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), round(v.z, 2)]
        out[f] = row
    d = os.path.join(HERE, "renders", "points")
    os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, shot + ".json"), "w"))


def cloud_layer(name, size, z, scale=0.0008, cover=0.55, density=1.0, seed=0.0):
    """Cheap high-altitude cumulus as a translucent textured plane (for map shots seen from above)."""
    o = plane(name, size, z)
    m, n, l = mat(name)
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale * size; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = 0.62
    nz.noise_dimensions = "4D"; nz.inputs["W"].default_value = seed
    l.new(tc.outputs["UV"], nz.inputs["Vector"])
    mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value = cover; mr.inputs[2].default_value = cover + 0.12
    l.new(nz.outputs["Fac"], mr.inputs[0])
    b.inputs["Base Color"].default_value = (0.95, 0.95, 0.95, 1)
    b.inputs["Roughness"].default_value = 1.0
    try:
        b.inputs["Subsurface Weight"].default_value = 0.0
    except Exception:
        pass
    mm = n.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = density
    l.new(mr.outputs[0], mm.inputs[0]); l.new(mm.outputs[0], b.inputs["Alpha"])
    m.blend_method = "HASHED" if hasattr(m, "blend_method") else None
    link(o, m)
    o.visible_shadow = True
    return o
