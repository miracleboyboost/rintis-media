"""Environment pieces: grass (texture + hair near camera), runway, palms, broadleaf trees, tree lines, hangar."""
import math, os, random
import bpy, bmesh
import numpy as np
# PIL is imported lazily (Blender's bundled Python on Colab has no PIL; textures ship pre-made)
import dc3

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mat_grass_ground(name="ground_grass", tint=(0.045, 0.085, 0.018), dry=(0.13, 0.12, 0.045)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.05; n1.inputs["Detail"].default_value = 6
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.2; n2.inputs["Detail"].default_value = 12; n2.inputs["Roughness"].default_value = 0.65
    n3 = N.new("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = 60.0
    for n in (n1, n2, n3):
        L.new(tc.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*tint, 1)
    r.color_ramp.elements[1].color = (*dry, 1)
    r.color_ramp.elements[0].position = 0.45; r.color_ramp.elements[1].position = 0.75
    L.new(n1.outputs["Fac"], r.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.55
    L.new(r.outputs["Color"], mx.inputs[6])
    r2 = N.new("ShaderNodeValToRGB")
    r2.color_ramp.elements[0].color = (0.45, 0.45, 0.42, 1); r2.color_ramp.elements[1].color = (1.35, 1.3, 1.15, 1)
    L.new(n2.outputs["Fac"], r2.inputs["Fac"]); L.new(r2.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    try:
        b.inputs["Specular IOR Level"].default_value = 0.2
    except Exception:
        pass
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.03
    L.new(n3.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def ground(size=6000, mat=None):
    bpy.ops.mesh.primitive_plane_add(size=size)
    g = bpy.context.object
    g.name = "ground"
    g.data.materials.append(mat or mat_grass_ground())
    return g


def grass_patch(center, size, count=250000, length=0.12, mat=None, seed=1):
    """hair-particle grass on a square patch (renders in Eevee and Cycles)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], 0.003))
    p = bpy.context.object
    p.name = "grass_patch"
    p.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=20); bpy.ops.object.mode_set(mode="OBJECT")
    gm = mat or mat_grass_ground("patch_ground")
    p.data.materials.append(gm)
    blade = bpy.data.materials.new("grass_blade")
    blade.use_nodes = True
    N, Lk = blade.node_tree.nodes, blade.node_tree.links
    b = N["Principled BSDF"]
    hi = N.new("ShaderNodeHairInfo")
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.035, 0.07, 0.015, 1)
    r.color_ramp.elements[1].color = (0.13, 0.20, 0.05, 1)
    Lk.new(hi.outputs["Intercept"], r.inputs["Fac"])
    rnd = N.new("ShaderNodeValToRGB")
    rnd.color_ramp.elements[0].color = (0.8, 0.8, 0.7, 1); rnd.color_ramp.elements[1].color = (1.15, 1.05, 0.8, 1)
    Lk.new(hi.outputs["Random"], rnd.inputs["Fac"])
    mm = N.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs["Factor"].default_value = 1
    Lk.new(r.outputs["Color"], mm.inputs[6]); Lk.new(rnd.outputs["Color"], mm.inputs[7])
    Lk.new(mm.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    p.data.materials.append(blade)
    ps = p.modifiers.new("grass", "PARTICLE_SYSTEM").particle_system
    st = ps.settings
    st.type = "HAIR"
    st.count = count
    st.hair_length = length
    st.use_advanced_hair = False
    st.material = 2
    st.use_rotations = True
    st.factor_random = 0.0
    st.brownian_factor = 0.02
    st.root_radius = 0.004 if False else 1.0
    st.tip_radius = 0.0
    st.radius_scale = 0.004
    st.length_random = 0.6
    st.display_step = 2; st.render_step = 2
    ps.seed = seed
    return p


def runway(length=1400, width=40, center=(0, 0), heading=0.0, color=(0.13, 0.13, 0.125)):
    m = bpy.data.materials.new("asphalt")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.4; n1.inputs["Detail"].default_value = 8
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 300
    L.new(tc.outputs["Object"], n1.inputs["Vector"]); L.new(tc.outputs["Object"], n2.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (color[0] * 0.7, color[1] * 0.7, color[2] * 0.7, 1)
    r.color_ramp.elements[1].color = (color[0] * 1.25, color[1] * 1.22, color[2] * 1.15, 1)
    L.new(n1.outputs["Fac"], r.inputs["Fac"]); L.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center[0], center[1], 0.02))
    rw = bpy.context.object
    rw.name = "runway"
    rw.scale = (length, width, 1)
    rw.rotation_euler = (0, 0, heading)
    rw.data.materials.append(m)
    return rw


# ------------------------------------------------------------------ vegetation
def _leaf_texture(path, kind="palm"):
    if os.path.exists(path):
        return path
    from PIL import Image, ImageDraw
    W, H = 512, 2048 if kind == "palm" else 512
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(4)
    if kind == "palm":
        # frond: central rachis along the image height, leaflets to both sides
        for i in range(70):
            y = int(H * (0.04 + 0.94 * i / 70))
            f = i / 70
            ln = int(W * 0.48 * math.sin(math.pi * min(0.05 + f, 1.0)) ** 0.6)
            for sgn in (-1, 1):
                x0 = W // 2
                x1 = x0 + sgn * ln
                y1 = y + int(H * 0.06)
                g = rnd.randint(-12, 12)
                d.polygon([(x0, y), (x1, y1), (x1, y1 + 6), (x0, y + 14)], fill=(48 + g, 78 + g, 22 + g // 2, 255))
        d.line([(W // 2, 0), (W // 2, H)], fill=(70, 80, 35, 255), width=10)
    else:
        for i in range(260):
            x, y = rnd.randint(30, W - 30), rnd.randint(30, H - 30)
            r = rnd.randint(14, 30)
            g = rnd.randint(-15, 15)
            d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(40 + g, 70 + g, 22 + g // 2, 255))
    im.save(path)
    return path


def mat_leaf(kind="palm"):
    p = _leaf_texture(os.path.join(TEX, f"leaf_{kind}.png"), kind)
    m = bpy.data.materials.new(f"leaf_{kind}")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p, check_existing=True)
    L.new(t.outputs["Color"], b.inputs["Base Color"])
    L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.6
    try:
        b.inputs["Subsurface Weight"].default_value = 0.0
        b.inputs["Transmission Weight"].default_value = 0.0
    except Exception:
        pass
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        m.blend_method = "CLIP"
    return m


def palm(name, loc, height=12.0, lean=(0.0, 0.0), seed=0, mats=None):
    rnd = random.Random(seed)
    trunk_m, leaf_m = mats
    # trunk: curved tube
    pts = []
    for i in range(13):
        f = i / 12
        pts.append((loc[0] + lean[0] * height * f * f, loc[1] + lean[1] * height * f * f, loc[2] + height * f))
    rings = []
    for i, p in enumerate(pts):
        r = 0.22 - 0.07 * i / 12
        rings.append([(p[0] + r * math.cos(a), p[1] + r * math.sin(a), p[2]) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
    tr = dc3.mesh_from_rings(name + "_trunk", rings, cap1=True, subsurf=0)
    tr.data.materials.append(trunk_m)
    top = pts[-1]
    parts = [tr]
    nf = 16
    for k in range(nf):
        a = 2 * math.pi * k / nf + rnd.uniform(-0.15, 0.15)
        up = rnd.uniform(-0.15, 0.7)
        L = rnd.uniform(4.2, 5.4)
        # frond strip: bending arc
        verts, faces, uvs = [], [], []
        n = 14
        for i in range(n + 1):
            f = i / n
            s = f * L
            elev = up - 1.6 * f * f
            px = top[0] + math.cos(a) * s * math.cos(0.35 * elev)
            py = top[1] + math.sin(a) * s * math.cos(0.35 * elev)
            pz = top[2] + s * 0.45 * elev
            w = 0.9 * math.sin(math.pi * min(f + 0.08, 1)) ** 0.5 + 0.05
            nx, ny = -math.sin(a), math.cos(a)
            droop = 0.25 * w
            verts += [(px - nx * w, py - ny * w, pz - droop), (px + nx * w, py + ny * w, pz - droop)]
            uvs += [(0, f), (1, f)]
        for i in range(n):
            faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        me = bpy.data.meshes.new(f"{name}_f{k}")
        me.from_pydata(verts, [], faces)
        uvl = me.uv_layers.new()
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                uvl.data[li].uv = uvs[vi]
        ob = _link(bpy.data.objects.new(f"{name}_f{k}", me))
        ob.data.materials.append(leaf_m)
        sol = ob.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.01
        parts.append(ob)
    return parts


def broadleaf(name, loc, height=9.0, radius=4.0, seed=0, mats=None):
    rnd = random.Random(seed)
    trunk_m, leaf_m = mats
    parts = []
    t = dc3.cylinder(name + "_t", (loc[0], loc[1], 0), (loc[0], loc[1], height * 0.55), 0.25, trunk_m, 10)
    parts.append(t)
    for k in range(9):
        r = radius * rnd.uniform(0.45, 0.7)
        c = (loc[0] + rnd.uniform(-1, 1) * radius * 0.6, loc[1] + rnd.uniform(-1, 1) * radius * 0.6, height * rnd.uniform(0.55, 0.9))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=c)
        ob = bpy.context.object
        ob.name = f"{name}_c{k}"
        ob.scale = (1, 1, 0.75)
        d = ob.modifiers.new("disp", "DISPLACE")
        tx = bpy.data.textures.new(f"{name}_n{k}", "CLOUDS"); tx.noise_scale = 0.9
        d.texture = tx; d.strength = r * 0.35
        ob.data.materials.append(leaf_m)
        bpy.ops.object.shade_smooth()
        parts.append(ob)
    return parts


def mat_foliage():
    m = bpy.data.materials.new("foliage")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 3.0
    L.new(tc.outputs["Object"], v.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.02, 0.045, 0.012, 1); r.color_ramp.elements[1].color = (0.075, 0.12, 0.03, 1)
    L.new(v.outputs["Distance"], r.inputs["Fac"]); L.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8
    L.new(v.outputs["Distance"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def tree_line(seed, cx, cy, length, depth, n_palm, n_broad, heading=0.0, mats=None):
    """scatter trees in a band; returns list of objects (join to reduce object count)."""
    rnd = random.Random(seed)
    obs = []
    ch, sh = math.cos(heading), math.sin(heading)
    for i in range(n_palm + n_broad):
        u = rnd.uniform(-length / 2, length / 2)
        v = rnd.uniform(-depth / 2, depth / 2)
        x, y = cx + u * ch - v * sh, cy + u * sh + v * ch
        if i < n_palm:
            obs += palm(f"palm{seed}_{i}", (x, y, 0), rnd.uniform(9, 16), (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06)), seed * 100 + i, mats["palm"])
        else:
            obs += broadleaf(f"tree{seed}_{i}", (x, y, 0), rnd.uniform(8, 15), rnd.uniform(3.5, 6.5), seed * 100 + i, mats["broad"])
    return join(obs, f"trees{seed}")


def join(obs, name):
    for o in obs:
        for md in list(o.modifiers):
            if md.type in ("DISPLACE", "SOLIDIFY", "SUBSURF"):
                bpy.context.view_layer.objects.active = o
                try:
                    bpy.ops.object.modifier_apply(modifier=md.name)
                except Exception:
                    pass
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    j = bpy.context.object
    j.name = name
    return j


def veg_mats():
    trunk = dc3.mat_simple("trunk", (0.12, 0.10, 0.08), 0.9, noise=0.4, bump=0.3)
    return {"palm": (trunk, mat_leaf("palm")), "broad": (dc3.mat_simple("bark", (0.07, 0.06, 0.05), 0.9), mat_foliage())}


def hangar(loc, heading=0.0, w=40, d=32, h=12):
    """1940s steel hangar: curved roof (corrugated), dark interior opening."""
    roof = dc3.mat_simple("corrugated", (0.24, 0.25, 0.26), 0.55, 0.6, noise=0.25)
    wall = dc3.mat_simple("hangar_wall", (0.30, 0.29, 0.26), 0.85, 0.0, noise=0.3)
    dark = dc3.mat_simple("hangar_in", (0.02, 0.02, 0.02), 0.9)
    obs = []
    # arched roof
    rings = []
    for xi in np.linspace(-d / 2, d / 2, 2):
        ring = []
        for a in np.linspace(0, math.pi, 24):
            ring.append((xi, (w / 2) * math.cos(a), h * 0.6 + h * 0.4 * math.sin(a)))
        rings.append(ring)
    r = dc3.mesh_from_rings("hangar_roof", rings, closed=False, subsurf=0)
    sol = r.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.15
    r.data.materials.append(roof)
    obs.append(r)
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(location=(0, sgn * w / 2, h * 0.3))
        c = bpy.context.object; c.scale = (d / 2, 0.15, h * 0.3); c.data.materials.append(wall); obs.append(c)
    bpy.ops.mesh.primitive_cube_add(location=(-d / 2, 0, h * 0.5))
    c = bpy.context.object; c.scale = (0.15, w / 2, h * 0.5); c.data.materials.append(wall); obs.append(c)
    bpy.ops.mesh.primitive_cube_add(location=(d / 2 - 0.3, 0, h * 0.45))
    c = bpy.context.object; c.scale = (0.1, w / 2 - 1.5, h * 0.45); c.data.materials.append(dark); obs.append(c)
    j = join(obs, "hangar")
    j.location = loc
    j.rotation_euler = (0, 0, heading)
    return j


def hills_ring(radius=4200, height=260, seed=5):
    """low forested hills all around the horizon (bluish aerial tint baked into the colour)."""
    rnd = random.Random(seed)
    rings = []
    n = 256
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    for k, (r, zf) in enumerate(((radius, 0.0), (radius + 300, 0.55), (radius + 900, 1.0), (radius + 1800, 0.7), (radius + 2600, 0.0))):
        ring = []
        for j in range(n):
            a = 2 * math.pi * j / n
            h = sum(math.sin(a * (2 + i * 3) + ph[i]) / (1 + i) for i in range(6)) * 0.35 + 0.75
            ring.append((r * math.cos(a), r * math.sin(a), -2 + zf * height * max(0.15, h)))
        rings.append(ring)
    ob = dc3.mesh_from_rings("hills", rings, subsurf=1)
    m = dc3.mat_simple("hills", (0.040, 0.075, 0.060), 0.95, noise=0.35)
    ob.data.materials.append(m)
    return ob
