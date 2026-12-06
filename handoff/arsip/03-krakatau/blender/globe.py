"""Realistic Earth globe (Natural Earth land-cover relief, recoloured ocean, cloud shell, thin atmosphere).
Earth radius R = 100 BU. Lon/lat helpers + per-frame screen projection export for Remotion overlays."""
import os, math, json
import numpy as np
import bpy, mathutils, lib

R = 100.0
DATA = os.path.join(lib.HERE, "data")


def ll2xyz(lon, lat, r=R):
    lo, la = math.radians(lon), math.radians(lat)
    return (r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la))


def earth_texture(out_col, out_spec, width=8192):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    src = [f for f in os.listdir(os.path.join(DATA, "ne")) if f.lower().endswith(".tif")][0]
    im = Image.open(os.path.join(DATA, "ne", src)).convert("RGB")
    im = im.resize((width, width // 2), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    # water in NE1 is a flat pale blue; detect by hue (blue dominant, low saturation variance)
    r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
    water = (b_ > r_ + 0.03)
    from scipy import ndimage
    water = ndimage.binary_opening(water, iterations=1)
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    land = lin * np.array([0.55, 0.56, 0.48])   # darker, less pastel (satellite-like)
    gray = land.mean(-1, keepdims=True)
    land = gray + (land - gray) * 1.4
    # ocean: deep navy, slightly lighter on continental shelves (distance to coast)
    dist = ndimage.distance_transform_edt(water) / (width / 8192)
    shelf = np.clip(1 - dist / 14.0, 0, 1)[..., None]
    ocean = np.array([0.006, 0.018, 0.05]) * (1 - shelf) + np.array([0.012, 0.045, 0.075]) * shelf
    col = np.where(water[..., None], ocean, land)
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(np.clip(col, 0, 1), 1 / 2.4) - 0.055)
    Image.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(out_col, quality=95)
    Image.fromarray((water * 255).astype(np.uint8)).save(out_spec)


def build(cloud_seed=1.0, clouds=0.55, f0=1, f1=240):
    col, spec = os.path.join(DATA, "earth_col.jpg"), os.path.join(DATA, "earth_water.png")
    if not os.path.exists(col):
        earth_texture(col, spec)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R)
    e = bpy.context.object; e.name = "Earth"; bpy.ops.object.shade_smooth()
    m, n, l = lib.mat("EarthMat")
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    # equirect mapping from object normal: lon = atan2(y,x), lat = asin(z)
    ic = n.new("ShaderNodeTexEnvironment") if False else n.new("ShaderNodeTexImage")
    ic.image = bpy.data.images.load(col); ic.interpolation = "Cubic"; ic.projection = "SPHERE"
    iw = n.new("ShaderNodeTexImage"); iw.image = bpy.data.images.load(spec); iw.projection = "SPHERE"
    iw.image.colorspace_settings.name = "Non-Color"
    # SPHERE projection expects vector around origin with lon=0 at -Y? use mapping rotation to align: Blender sphere
    # projection: u = (atan2(dir.y, -dir.x) - pi) / (-2 pi). Map so u=0.5 is lon 0 (+X).
    mp = n.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs[0], ic.inputs["Vector"]); l.new(mp.outputs[0], iw.inputs["Vector"])
    l.new(ic.outputs["Color"], b.inputs["Base Color"])
    rr = n.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.9; rr.inputs[4].default_value = 0.62
    b.inputs["Specular IOR Level"].default_value = 0.3
    l.new(iw.outputs["Color"], rr.inputs[0]); l.new(rr.outputs[0], b.inputs["Roughness"])
    lib.link(e, m)
    # clouds: shell with crisp-edged fractal pattern, casting shadows
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=R * 1.006)
    c = bpy.context.object; c.name = "Clouds"; bpy.ops.object.shade_smooth()
    cm, cn, cl = lib.mat("CloudMat")
    cb = cn["Principled BSDF"]; cb.inputs["Base Color"].default_value = (0.78, 0.78, 0.77, 1); cb.inputs["Roughness"].default_value = 1
    ctc = cn.new("ShaderNodeTexCoord")
    warp = cn.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.012; warp.inputs["Detail"].default_value = 3
    cl.new(ctc.outputs["Object"], warp.inputs["Vector"])
    vm = cn.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"; vm.inputs[1].default_value = (40, 40, 15)
    cl.new(warp.outputs["Color"], vm.inputs[0]); cl.new(ctc.outputs["Object"], vm.inputs[2])
    nz = cn.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["W"].default_value = cloud_seed
    nz.inputs["Scale"].default_value = 0.085; nz.inputs["Detail"].default_value = 14; nz.inputs["Roughness"].default_value = 0.62
    cl.new(vm.outputs[0], nz.inputs["Vector"])
    # less cloud in the subtropical belts, more in the ITCZ / mid-latitudes
    sep = cn.new("ShaderNodeSeparateXYZ"); cl.new(ctc.outputs["Object"], sep.inputs[0])
    lat = cn.new("ShaderNodeMath"); lat.operation = "ABSOLUTE"; cl.new(sep.outputs[2], lat.inputs[0])
    lr = cn.new("ShaderNodeFloatCurve")
    cv = lr.mapping.curves[0]
    pts = [(0.0, 0.55), (0.25, 0.4), (0.45, 0.2), (0.7, 0.62), (1.0, 0.4)]
    cv.points[0].location = pts[0]; cv.points[1].location = pts[-1]
    for p in pts[1:-1]:
        cv.points.new(*p)
    lr.mapping.update()
    dv = cn.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = R * 1.006
    cl.new(lat.outputs[0], dv.inputs[0]); cl.new(dv.outputs[0], lr.inputs["Value"])
    th = cn.new("ShaderNodeMath"); th.operation = "SUBTRACT"
    cl.new(nz.outputs["Fac"], th.inputs[0]); cl.new(lr.outputs[0], th.inputs[1])
    mr = cn.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.25; mr.inputs[2].default_value = 0.36; mr.inputs[4].default_value = 0.6
    cl.new(th.outputs[0], mr.inputs[0])
    # fine breakup so cloud fields read as wisps/streets, not cotton balls
    fz = cn.new("ShaderNodeTexNoise"); fz.inputs["Scale"].default_value = 0.6; fz.inputs["Detail"].default_value = 8
    cl.new(vm.outputs[0], fz.inputs["Vector"])
    fr = cn.new("ShaderNodeMapRange"); fr.inputs[1].default_value = 0.38; fr.inputs[2].default_value = 0.62
    fr.inputs[3].default_value = 0.25; fr.inputs[4].default_value = 1.0
    cl.new(fz.outputs["Fac"], fr.inputs[0])
    mu = cn.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    cl.new(mr.outputs[0], mu.inputs[0]); cl.new(fr.outputs[0], mu.inputs[1])
    cl.new(mu.outputs[0], cb.inputs["Alpha"])
    lib.link(c, cm)
    # atmosphere: thin scattering shell, density falling off with altitude
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.025)
    a = bpy.context.object; a.name = "Atmo"; bpy.ops.object.shade_smooth()
    am, an, al = lib.mat("AtmoMat")
    an.remove(an["Principled BSDF"])
    vs = an.new("ShaderNodeVolumeScatter"); vs.inputs["Color"].default_value = (0.25, 0.45, 1.0, 1); vs.inputs["Anisotropy"].default_value = 0.1
    atc = an.new("ShaderNodeTexCoord")
    ln = an.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; al.new(atc.outputs["Object"], ln.inputs[0])
    dr = an.new("ShaderNodeMapRange"); dr.inputs[1].default_value = R; dr.inputs[2].default_value = R * 1.025
    dr.inputs[3].default_value = 0.035; dr.inputs[4].default_value = 0.0
    dr.interpolation_type = "SMOOTHSTEP"
    al.new(ln.outputs["Value"], dr.inputs[0]); al.new(dr.outputs[0], vs.inputs["Density"])
    al.new(vs.outputs[0], an["Material Output"].inputs["Volume"])
    lib.link(a, am)
    a.visible_shadow = False
    return e, c, a


def space(sc):
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0, 0, 0, 1); bg.inputs["Strength"].default_value = 0


def sun_dir(lon, lat, energy=4.5):
    d = bpy.data.lights.new("Sun", "SUN"); d.energy = energy; d.angle = math.radians(0.53)
    o = bpy.data.objects.new("Sun", d); bpy.context.scene.collection.objects.link(o)
    v = mathutils.Vector(ll2xyz(lon, lat, 1.0))
    o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    return o


def export_geo(sc, shot, f0, f1, points=None, paths=None):
    """points: {name: (lon,lat)}; paths: {name: fn(frame)->list[(lon,lat)]}. Writes screen px + visibility."""
    from bpy_extras.object_utils import world_to_camera_view
    cam = sc.camera
    out = {}
    def proj(lon, lat, h=0.3):
        p = mathutils.Vector(ll2xyz(lon, lat, R + h))
        v = world_to_camera_view(sc, cam, p)
        cpos = cam.matrix_world.translation
        vis = (p.normalized()).dot((cpos - p).normalized()) > 0.0
        return [round(v.x * 1080, 1), round((1 - v.y) * 1920, 1), 1 if vis else 0]
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        row = {}
        for k, (lo, la) in (points or {}).items():
            row[k] = proj(lo, la)
        for k, fn in (paths or {}).items():
            row[k] = [proj(lo, la) for lo, la in fn(f)]
        out[f] = row
    d = os.path.join(lib.HERE, "renders", "points"); os.makedirs(d, exist_ok=True)
    json.dump(out, open(os.path.join(d, shot + ".json"), "w"))


def great_circle(a, b, n=64):
    (lo1, la1), (lo2, la2) = a, b
    p1 = mathutils.Vector(ll2xyz(lo1, la1, 1)); p2 = mathutils.Vector(ll2xyz(lo2, la2, 1))
    om = math.acos(max(-1, min(1, p1.dot(p2))))
    pts = []
    for i in range(n + 1):
        t = i / n
        p = (math.sin((1 - t) * om) * p1 + math.sin(t * om) * p2) / math.sin(om)
        pts.append((math.degrees(math.atan2(p.y, p.x)), math.degrees(math.asin(max(-1, min(1, p.z))))))
    return pts, om * 6371


def small_circle(center, ang_rad, n=96):
    lo, la = center
    c = mathutils.Vector(ll2xyz(lo, la, 1))
    t1 = c.cross(mathutils.Vector((0, 0, 1)))
    if t1.length < 1e-6:
        t1 = mathutils.Vector((1, 0, 0))
    t1.normalize(); t2 = c.cross(t1).normalized()
    pts = []
    for i in range(n + 1):
        th = i / n * math.tau
        p = c * math.cos(ang_rad) + (t1 * math.cos(th) + t2 * math.sin(th)) * math.sin(ang_rad)
        pts.append((math.degrees(math.atan2(p.y, p.x)), math.degrees(math.asin(max(-1, min(1, p.z))))))
    return pts
