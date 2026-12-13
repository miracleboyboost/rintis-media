"""#11 ground: real land cover (ESA WorldCover 2021) + relief (terrarium DEM), region map + 3 sharper patches.
Night: built-up areas carry small warm lights (keyed by the world 'night' value)."""
import json, math, os
import numpy as np
import bpy, bmesh
import geo11 as G
import n250 as K

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.normpath(os.path.join(HERE, "..", "data", "map"))
META = json.load(open(os.path.join(MAP, "maps.json")))
NIGHT = {"v": None}          # shader value node output shared by all map materials (set by sky11)
EXAG = {"region": 2.5}


def night_socket():
    """a single driver value (0 day .. 1 night) every material can read: object 'NightCtl' custom prop via Attribute node"""
    ob = bpy.data.objects.get("NightCtl")
    if ob is None:
        ob = bpy.data.objects.new("NightCtl", None); bpy.context.scene.collection.objects.link(ob)
        ob["night"] = 0.0
    return ob


def mat_map(name):
    m = bpy.data.materials.new("map_" + name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap")
    col = N.new("ShaderNodeTexImage"); col.image = bpy.data.images.load(os.path.join(MAP, f"{name}_col.jpg"), check_existing=True)
    col.interpolation = "Cubic"; col.extension = "EXTEND"
    L.new(uv.outputs["UV"], col.inputs["Vector"])
    L.new(col.outputs["Color"], b.inputs["Base Color"])
    # sea / water: smoother (sun glint), land rough
    sea = N.new("ShaderNodeAttribute"); sea.attribute_name = "sea"
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.92; rr.inputs["To Max"].default_value = 0.30
    L.new(sea.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.35
    # night lights: built-up mask x fine dotted noise x night value
    lit = N.new("ShaderNodeTexImage"); lit.image = bpy.data.images.load(os.path.join(MAP, f"{name}_lit.png"), check_existing=True)
    lit.image.colorspace_settings.name = "Non-Color"; lit.extension = "EXTEND"
    L.new(uv.outputs["UV"], lit.inputs["Vector"])
    tc = N.new("ShaderNodeTexCoord")
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 1 / 45.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    dots = N.new("ShaderNodeMapRange"); dots.inputs["From Min"].default_value = 0.0; dots.inputs["From Max"].default_value = 0.07
    dots.inputs["To Min"].default_value = 1.0; dots.inputs["To Max"].default_value = 0.0
    L.new(vor.outputs["Distance"], dots.inputs["Value"])
    nv = N.new("ShaderNodeAttribute"); nv.attribute_type = "OBJECT"; nv.attribute_name = "night"
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(lit.outputs["Color"], m1.inputs[0]); L.new(dots.outputs["Result"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L.new(m1.outputs[0], m2.inputs[0]); L.new(nv.outputs["Fac"], m2.inputs[1])
    b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.22, 1)
    m3 = N.new("ShaderNodeMath"); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = 14.0
    L.new(m2.outputs[0], m3.inputs[0]); L.new(m3.outputs[0], b.inputs["Emission Strength"])
    return m


FLATS = []       # (geo x, geo y, r0, r1): terrain lowered to just under the set ground (z=0) within r0, blended out to r1


def grid(name, holes=()):
    """mesh in metres relative to the tile centre (its anchor), z = DEM (exaggerated on the region map)."""
    md = META[name]
    E = np.load(os.path.join(MAP, f"{name}_dem.npy")).astype(np.float32)
    H, W = E.shape
    ex = EXAG.get(name, 1.0)
    lon = md["lon0"] + (np.arange(W) + 0.5) / W * (md["lon1"] - md["lon0"])
    lat = md["lat1"] - (np.arange(H) + 0.5) / H * (md["lat1"] - md["lat0"])
    c = G.geo((md["lon0"] + md["lon1"]) / 2, (md["lat0"] + md["lat1"]) / 2)
    X = (lon - G.LON0) * G.KX - c[0]; Y = (lat - G.LAT0) * G.KY - c[1]
    XX, YY = np.meshgrid(X, Y)
    sea = (E <= 0.5).astype(np.float32)
    Z = np.where(E > 0.5, E * ex, -2.0 if name == "region" else -0.5)
    for (fx, fy, r0, r1) in FLATS:
        d = np.hypot(XX + c[0] - fx, YY + c[1] - fy)
        w = np.clip((r1 - d) / (r1 - r0), 0, 1)
        w = w * w * (3 - 2 * w)
        Z = Z * (1 - w) + np.minimum(Z, 0.0) * w - 0.25 * w
    verts = np.stack([XX.ravel(), YY.ravel(), Z.ravel()], 1)
    # faces, skipping holes (lon/lat boxes covered by a sharper patch)
    ii, jj = np.meshgrid(np.arange(W - 1), np.arange(H - 1))
    ii = ii.ravel(); jj = jj.ravel()
    keep = np.ones(len(ii), bool)
    for (a0, a1, b0, b1) in holes:
        lo = lon[np.minimum(ii + 1, W - 1)]; la = lat[np.minimum(jj + 1, H - 1)]
        keep &= ~((lon[ii] > a0) & (lo < a1) & (la > b0) & (lat[jj] < b1))
    ii = ii[keep]; jj = jj[keep]
    v0 = jj * W + ii
    faces = np.stack([v0, v0 + W, v0 + W + 1, v0 + 1], 1)
    me = bpy.data.meshes.new("map_" + name)
    me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces)); me.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name="UVMap")
    u = ((XX + c[0]) / G.KX + G.LON0 - md["lon0"]) / (md["lon1"] - md["lon0"])
    v = ((YY + c[1]) / G.KY + G.LAT0 - md["lat0"]) / (md["lat1"] - md["lat0"])
    uvv = np.stack([u.ravel(), v.ravel()], 1)
    uv.data.foreach_set("uv", uvv[faces.ravel()].astype(np.float32).ravel())
    at = me.attributes.new("sea", "FLOAT", "POINT"); at.data.foreach_set("value", sea.ravel())
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("map_" + name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat_map(name))
    ob["night"] = 0.0
    G.anchor(ob, c)
    return ob


def ocean():
    """deep sea beyond the region map, to the horizon"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=9.0e6)
    me = bpy.data.meshes.new("ocean"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("ocean", me); bpy.context.scene.collection.objects.link(ob)
    m = K.mat_basic("ocean_deep", K.rgb(12, 30, 50), 0.32)
    ob.data.materials.append(m)
    G.anchor(ob, np.array((0.0, 0.0, -60.0)))
    return ob


def build(names=("region", "plm", "bkk", "jkt")):
    obs = {}
    holes = []
    for n in names:
        if n != "region":
            md = META[n]; pad = 0.02
            holes.append((md["lon0"] + pad, md["lon1"] - pad, md["lat0"] + pad, md["lat1"] - pad))
    for n in names:
        obs[n] = grid(n, holes if n == "region" else ())
    obs["ocean"] = ocean()
    return obs


def key_night(obs, pairs):
    """pairs: [(frame, 0..1)] -> every map object's 'night' property"""
    for ob in obs.values():
        if "night" not in ob.keys():
            continue
        for f, v in pairs:
            ob["night"] = v; ob.keyframe_insert('["night"]', frame=f)


# ---------------------------------------------------------------- route lines + city pins (map overlays)
def route(name, pts_geo, f0, f1, col=(222, 120, 40), width=1.0):
    """great-circle-ish polyline on the map (raised arc), drawn progressively from f0 to f1.
    width in metres is keyed later by the caller (scale with camera altitude)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    P = []
    for a, b in zip(pts_geo, pts_geo[1:]):
        for k in range(40):
            t = k / 40
            p = a + (b - a) * t
            P.append(p.copy())
    P.append(pts_geo[-1])
    c0 = P[0].copy()
    sp.points.add(len(P) - 1)
    L = sum(np.linalg.norm(b[:2] - a[:2]) for a, b in zip(pts_geo, pts_geo[1:]))
    acc = 0.0
    for i, p in enumerate(P):
        if i:
            acc += np.linalg.norm(P[i][:2] - P[i - 1][:2])
        h = 4000.0 + 0.04 * L * math.sin(math.pi * acc / L)     # gentle arc above the map, ends at 4 km
        sp.points[i].co = (p[0] - c0[0], p[1] - c0[1], h, 1)
    cu.bevel_depth = 1.0; cu.bevel_resolution = 2; cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    m = K.mat_basic(name + "_m", K.rgb(*col), 0.5, emit=K.rgb(*col), es=1.6)
    ob.data.materials.append(m)
    cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=f0)
    cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=f1)
    G.anchor(ob, np.array((c0[0], c0[1], 0.0)))
    return ob


def pin(name, p_geo, col=(222, 120, 40)):
    """city marker: a disc + short post, unit size (scaled per frame by the caller with the camera altitude)"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1.0, radius2=1.0, depth=0.12)
    bmesh.ops.translate(bm, vec=(0, 0, 0.06), verts=bm.verts[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(K.mat_basic(name + "_m", K.rgb(*col), 0.5, emit=K.rgb(*col), es=1.4))
    G.anchor(ob, np.array((p_geo[0], p_geo[1], 4000.0)))
    return ob
