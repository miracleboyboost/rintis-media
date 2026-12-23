"""Photo-based environment helpers (Poly Haven CC0 assets): HDRI world + backplate, PBR ground, glTF instancing."""
import math, os, random
import bpy, mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.path.normpath(os.path.join(HERE, "..", "data", "ph"))


def _dir_from_uv(u, v, rot):
    phi = (u - 0.5) * 2 * math.pi
    th = (v - 0.5) * math.pi
    d = mathutils.Vector((-math.cos(phi) * math.cos(th), math.sin(phi) * math.cos(th), math.sin(th)))
    return mathutils.Matrix.Rotation(rot, 3, "Z") @ d


def hdri_world(name, sun_az=None, rot_deg=0.0, light=1.0, sun=3.0, backplate=True, bg_gain=1.0, sun_color=(1, 0.97, 0.92), cam_gradient=None):
    """HDR lights the scene; the camera sees the high-res tonemapped JPG of the same panorama. Adds a sun lamp
    aimed from the brightest HDR pixel so shadows are crisp in Eevee and Cycles."""
    sc = bpy.context.scene
    rot = math.radians(rot_deg)
    if sun_az is not None:
        im0 = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_2k.hdr"), check_existing=True)
        W0, H0 = im0.size
        a = np.array(im0.pixels[:], dtype=np.float32).reshape(H0, W0, 4)[..., :3].sum(2)
        j0, i0 = np.unravel_index(np.argmax(a), a.shape)
        d0 = _dir_from_uv((i0 + 0.5) / W0, (j0 + 0.5) / H0, 0.0)
        rot = math.radians(sun_az) - math.atan2(d0.y, d0.x)
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs["Generated"], mp.inputs["Vector"])
    hdr = N.new("ShaderNodeTexEnvironment")
    hdr.image = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_2k.hdr"), check_existing=True)
    L.new(mp.outputs["Vector"], hdr.inputs["Vector"])
    bg = N["Background"]; L.new(hdr.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = light
    out = N["World Output"]
    if cam_gradient:
        # camera sees a clean blue gradient matched to real clear-sky photos (no milky horizon band)
        zen, hor = [tuple((c / 255.0) ** 2.2 for c in col) for col in cam_gradient]
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.05; mr.inputs["From Max"].default_value = 0.55
        L.new(sep.outputs["Z"], mr.inputs["Value"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "EASE"
        rp.color_ramp.elements[0].color = (*hor, 1); rp.color_ramp.elements[1].color = (*zen, 1)
        L.new(mr.outputs["Result"], rp.inputs["Fac"])
        bg2 = N.new("ShaderNodeBackground"); L.new(rp.outputs["Color"], bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = bg_gain
        lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs["Surface"])
    elif backplate:
        jp = N.new("ShaderNodeTexEnvironment")
        jp.image = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_bg.jpg"), check_existing=True)
        jp.interpolation = "Cubic"
        L.new(mp.outputs["Vector"], jp.inputs["Vector"])
        bg2 = N.new("ShaderNodeBackground"); L.new(jp.outputs["Color"], bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = bg_gain
        lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs["Surface"])
    # sun from the brightest pixel
    im = hdr.image
    W, H = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., :3].sum(2)
    j, i = np.unravel_index(np.argmax(px), px.shape)
    d = _dir_from_uv((i + 0.5) / W, (j + 0.5) / H, rot)
    lamp = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    lamp.data.energy = sun; lamp.data.angle = math.radians(1.0); lamp.data.color = sun_color
    lamp.rotation_mode = "QUATERNION"; lamp.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    sc.collection.objects.link(lamp)
    print(f"HDRI {name}: sun elev {math.degrees(math.asin(max(-1, min(1, d.z)))):.1f} az {math.degrees(math.atan2(d.y, d.x)):.1f}")
    return lamp, d


def pbr(name, tex_id, scale=4.0, tint=(1, 1, 1), rough_add=0.0, disp=0.0, macro=0.35, box=False, bump=False):
    """Poly Haven texture set; object-space planar UV (x,y) / scale m. macro: large-scale brightness variation."""
    td = os.path.join(PH, "tex", tex_id)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(fn, noncolor):
        p = None
        for ext in ("jpg", "png"):
            q = os.path.join(td, f"{fn}.{ext}")
            if os.path.exists(q): p = q
        if not p: return None
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p, check_existing=True)
        if box:
            t.projection = "BOX"; t.projection_blend = 0.25
        if noncolor: t.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    d = img("Diffuse", False); r = img("Rough", True); n = img("nor_gl", True)
    col = d.outputs["Color"]
    if macro:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB")
        rp.color_ramp.elements[0].color = (1 - macro, 1 - macro, 1 - macro * 0.8, 1); rp.color_ramp.elements[1].color = (1 + macro * 0.5, 1 + macro * 0.45, 1 + macro * 0.2, 1)
        L.new(nz.outputs["Fac"], rp.inputs["Fac"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        L.new(col, mx.inputs[6]); L.new(rp.outputs["Color"], mx.inputs[7]); col = mx.outputs[2]
    if tint != (1, 1, 1):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        mx.inputs[7].default_value = (*tint, 1); L.new(col, mx.inputs[6]); col = mx.outputs[2]
    L.new(col, b.inputs["Base Color"])
    if r:
        if rough_add:
            ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.use_clamp = True; ad.inputs[1].default_value = rough_add
            L.new(r.outputs["Color"], ad.inputs[0]); L.new(ad.outputs[0], b.inputs["Roughness"])
        else:
            L.new(r.outputs["Color"], b.inputs["Roughness"])
    if n and bump:
        # tangent-free relief (flat roof tops with planar mapping went black with the tangent-space normal map)
        bw = N.new("ShaderNodeRGBToBW"); L.new(d.outputs["Color"], bw.inputs["Color"])
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.02
        L.new(bw.outputs["Val"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    elif n:
        nm = N.new("ShaderNodeNormalMap"); L.new(n.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    try:
        b.inputs["Specular IOR Level"].default_value = 0.3
    except Exception:
        pass
    return m


_LIB = {}


def gltf_collection(aid, hide=True):
    """import a Poly Haven glTF once into its own excluded collection; returns the collection (for instancing)."""
    if aid in _LIB:
        return _LIB[aid]
    path = os.path.join(PH, "model", aid, f"{aid}.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(f"lib_{aid}")
    bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None:
            o.location = (0, 0, 0)
    for o in new:  # alpha-tested leaves
        for ms in getattr(o, "material_slots", []):
            if ms.material:
                try:
                    ms.material.surface_render_method = "DITHERED"
                except Exception:
                    pass
    if hide:
        bpy.context.view_layer.layer_collection.children[col.name].exclude = True
    _LIB[aid] = col
    return col


def instance(col, loc, rot_z=0.0, scale=1.0, name=None):
    e = bpy.data.objects.new(name or f"inst_{col.name}", None)
    e.instance_type = "COLLECTION"; e.instance_collection = col
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(e)
    return e


def scatter(col, n, area, seed=0, scale=(0.8, 1.2), avoid=None, z=0.0):
    """area: (xmin, xmax, ymin, ymax); avoid: callable(x,y)->True to skip."""
    rnd = random.Random(seed)
    out = []
    tries = 0
    while len(out) < n and tries < n * 20:
        tries += 1
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        if avoid and avoid(x, y):
            continue
        out.append(instance(col, (x, y, z), rnd.uniform(0, 6.283), rnd.uniform(*scale)))
    return out


def grass_particles(ground_obj, col, count, seed=1, scale=1.0, scale_rand=0.5, vgroup=None):
    """scatter a grass clump collection over an object surface with a particle system (instanced, cheap)."""
    ps = ground_obj.modifiers.new("grassps", "PARTICLE_SYSTEM").particle_system
    st = ps.settings
    st.type = "HAIR"; st.use_advanced_hair = True
    st.count = count; st.hair_length = 1.0
    st.render_type = "COLLECTION"; st.instance_collection = col
    st.particle_size = scale; st.size_random = scale_rand
    st.use_rotations = True; st.rotation_mode = "OB_Z" if False else "GLOB_Z"
    st.phase_factor_random = 2.0
    st.use_rotation_instance = False
    ps.seed = seed
    if vgroup:
        ps.vertex_group_density = vgroup
    return ps
