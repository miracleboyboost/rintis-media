"""#10 Ahok & banjir Jakarta: ONE continuous world on the real map (Overture/OSM data, origin = Monas, x east, y north).
Local sets sit at their real places: Kampung Pulo (Ciliwung), Waduk Pluit + pump house, Balai Kota culvert, Cipinang Melayu.
The camera flies between them without cuts (rule 44): every move starts and ends on a visible anchor object."""
import json, math, os, random
import bpy, bmesh, mathutils
import numpy as np
import common as C
import jkt_lib as J
from env_ph import pbr, PH, _dir_from_uv
import city

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
FPS = 24
NF = 2280
A = json.load(open(os.path.join(DATA, "anchors.json")))
LITE = os.environ.get("W10_LITE") == "1"
KP = (A["kp"]["x"], A["kp"]["y"]); KP_T = A["kp"]["ang"] - math.pi / 2          # local +y = river direction
BK = (-88.0, -536.0); BK_T = math.pi                                             # local +y = south (toward the building)
PC = (A["pump"]["x"], A["pump"]["y"])
CM = (A["cm"]["x"], A["cm"]["y"])
IST = (A["istana"]["x"], A["istana"]["y"])
DAY = "kloofendal_48d_partly_cloudy_puresky"
GOLD = "qwantani_late_afternoon_puresky"

# ---------------------------------------------------------------- timeline (frames, from words.json)
T = dict(p1=235, p2=450, reveal=468, p3=638, dig=690, turap=760, evict=700, rusun=850, protest=880, p4=936, waduk=990,
         p5=1105, off=1221, istana=1251, on=1315, p6=1405, got=1470, bk=1536, p7=1667, k480=1700, k80=1820, p8=1898,
         p9=2040, end=NF - 1)


def to_world(org, th, lx, ly, lz=0.0):
    c, s = math.cos(th), math.sin(th)
    return (org[0] + lx * c - ly * s, org[1] + lx * s + ly * c, lz)


def root(name, org, th):
    e = bpy.data.objects.new(name, None); J.link(e)
    e.location = (org[0], org[1], 0.0); e.rotation_euler = (0, 0, th)
    return e


class Capture:
    """parent every object created inside the block (and without a parent) to `root`."""
    def __init__(self, r):
        self.r = r

    def __enter__(self):
        self.before = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        for o in set(bpy.data.objects) - self.before:
            if o.parent is None and o is not self.r:
                o.parent = self.r
        self.objs = set(bpy.data.objects) - self.before


def keys(o, path, pairs, interp=None):
    for f, v in pairs:
        setattr(o, path, v); o.keyframe_insert(path, frame=f)
    if interp:
        for fc in C.fcurves(o):
            for k in fc.keyframe_points:
                k.interpolation = interp


# ---------------------------------------------------------------- world light: day -> golden hour at the end
def world_light():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new("ShaderNodeTexCoord")

    def env(name, sun_az):
        im = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_2k.hdr"), check_existing=True)
        W0, H0 = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(H0, W0, 4)[..., :3].sum(2)
        j0, i0 = np.unravel_index(np.argmax(a), a.shape)
        d0 = _dir_from_uv((i0 + 0.5) / W0, (j0 + 0.5) / H0, 0.0)
        rot = math.radians(sun_az) - math.atan2(d0.y, d0.x)
        elev = math.degrees(math.asin(max(-1, min(1, d0.z))))
        mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, rot)
        L.new(tc.outputs["Generated"], mp.inputs["Vector"])
        h = N.new("ShaderNodeTexEnvironment"); h.image = im; L.new(mp.outputs["Vector"], h.inputs["Vector"])
        j = N.new("ShaderNodeTexEnvironment"); j.image = bpy.data.images.load(os.path.join(PH, "hdri", f"{name}_bg.jpg"), check_existing=True)
        j.interpolation = "Cubic"; L.new(mp.outputs["Vector"], j.inputs["Vector"])
        return h, j, elev
    hd, jd, el_d = env(DAY, 130)
    hg, jg, el_g = env(GOLD, 250)
    mix_l = N.new("ShaderNodeMix"); mix_l.data_type = "RGBA"; L.new(hd.outputs["Color"], mix_l.inputs[6]); L.new(hg.outputs["Color"], mix_l.inputs[7])
    mix_c = N.new("ShaderNodeMix"); mix_c.data_type = "RGBA"; L.new(jd.outputs["Color"], mix_c.inputs[6]); L.new(jg.outputs["Color"], mix_c.inputs[7])
    val = N.new("ShaderNodeValue"); val.name = "gold"; val.outputs[0].default_value = 0.0
    L.new(val.outputs[0], mix_l.inputs["Factor"]); L.new(val.outputs[0], mix_c.inputs["Factor"])
    bg = N["Background"]; L.new(mix_l.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9
    bg2 = N.new("ShaderNodeBackground"); L.new(mix_c.outputs[2], bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = 0.6
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["World Output"].inputs["Surface"])
    gv = val.outputs[0]
    gv.default_value = 0.0; gv.keyframe_insert("default_value", frame=T["p9"] + 20)
    gv.default_value = 1.0; gv.keyframe_insert("default_value", frame=T["p9"] + 200)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.angle = math.radians(0.8)

    sun.rotation_mode = "QUATERNION"

    def sun_at(f, elev, az, energy, col):
        e, a = math.radians(elev), math.radians(az)
        dd = mathutils.Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        sun.rotation_quaternion = (-dd).to_track_quat("-Z", "Y"); sun.keyframe_insert("rotation_quaternion", frame=f)
        sun.data.energy = energy; sun.data.keyframe_insert("energy", frame=f)
        sun.data.color = col; sun.data.keyframe_insert("color", frame=f)
    # the sun swings only while the camera is high over the city, so each set's section/front is lit:
    # Kampung Pulo section faces az ~252, Waduk/pump from the south, Balai Kota culvert faces north (az ~90)
    W_ = (1, 0.97, 0.92)
    for f, el, az in ((0, 52, 235), (935, 52, 235), (1000, 58, 200), (1430, 58, 200), (1470, 30, 92), (1680, 30, 92),
                      (1730, 52, 150), (T["p9"] + 20, 50, 150)):
        sun_at(f, el, az, 3.6, W_)
    sun_at(T["p9"] + 200, max(min(el_g, 25), 10), 250, 3.0, (1.0, 0.78, 0.52))
    return sun


# ---------------------------------------------------------------- city from the real map
def built(k):
    only = os.environ.get("W10_SETS")          # each shot builds only the sets it can see (render speed)
    return not only or k in only.split(",")


def footprint_masks(all_=False):
    """rectangles (in each set's local frame) where map buildings/roads are replaced by the hand-built sets.
    Only for sets that are built in this shot; elsewhere the real map stays (no holes)."""
    m = [("kp", (KP, KP_T, (-110, 72, -125, 172))), ("bk", (BK, BK_T, (-46, 46, -14, 75))), ("pump", (PC, 0.0, (-40, 40, -40, 30)))]
    return [v for k, v in m if all_ or built(k)]


def in_masks(x, y, all_=False):
    x = np.asarray(x); y = np.asarray(y); m = np.zeros(x.shape, bool)
    for org, th, (x0, x1, y0, y1) in footprint_masks(all_):
        c, s = math.cos(-th), math.sin(-th)
        lx = (x - org[0]) * c - (y - org[1]) * s; ly = (x - org[0]) * s + (y - org[1]) * c
        m |= (lx > x0) & (lx < x1) & (ly > y0) & (ly < y1)
    return m


def tri_masked(name, v, f, z, mat):
    c = v[f].mean(1)
    keep = ~in_masks(c[:, 0], c[:, 1])
    return city.tri_mesh(name, v, f[keep], z, mat)


def sample_tris(v, f, n, rnd, weight=None):
    a = v[f[:, 1]] - v[f[:, 0]]; b = v[f[:, 2]] - v[f[:, 0]]
    area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    w = area if weight is None else area * weight
    idx = rnd.choice(len(f), size=n, p=w / w.sum())
    r1 = rnd.random(n); r2 = rnd.random(n); s = np.sqrt(r1)
    return v[f[idx, 0]] * (1 - s)[:, None] + v[f[idx, 1]] * (s * (1 - r2))[:, None] + v[f[idx, 2]] * (s * r2)[:, None]


def build_city():
    d = {}
    for fn in ("jkt_base.npz", "jkt_bld.npz"):
        z = np.load(os.path.join(DATA, fn)); d.update({k: z[k] for k in z.files})
    rnd = np.random.default_rng(4)
    gm = pbr("ground", "dirty_concrete", scale=30.0, tint=(0.62, 0.58, 0.52), macro=0.35)
    g = J.box("ground", (0, 0, -1.2), (120000, 120000, 2.0), gm)   # a slab (manifold) so the boolean holes really open
    # holes where the sets open the ground (Ciliwung trench + reveal pit, culvert pit at Balai Kota)
    cut = []
    for org, th, (x0, x1, y0, y1) in [r for k, r in (("kp", (KP, KP_T, (-70, 70, -120, 170))), ("bk", (BK, BK_T, (-45, 45, -13, 4.0)))) if built(k)]:
        cx, cy, _ = to_world(org, th, (x0 + x1) / 2, (y0 + y1) / 2)
        cut.append(J.box("cut", (cx, cy, -1.2), (x1 - x0, y1 - y0, 4.0), None, th))
    J.boolean_diff(g, cut)
    asph = pbr("asphalt", "asphalt_02", scale=12.0, tint=(0.55, 0.55, 0.55), macro=0.2)
    tri_masked("road_minor", d["road_minor_v"], d["road_minor_f"], 0.05, asph)
    tri_masked("road_major", d["road_major_v"], d["road_major_f"], 0.1, asph)
    grass = pbr("grass", "aerial_grass_rock", scale=25.0, tint=(0.58, 0.82, 0.46), macro=0.3)
    tri_masked("green", d["green_v"], d["green_f"], 0.15, grass)
    rv = city.water_mat((66, 60, 42), 0.04, 1.5, "river")
    rv.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.4    # no sun glint (rule 42)
    tri_masked("water", d["water_v"], d["water_f"], 0.2, rv)
    sea = city.water_mat((34, 50, 56), 0.05, 0.6, "sea")
    sea.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32
    city.tri_mesh("sea", d["sea_v"], d["sea_f"], 0.0, sea)
    J.mesh_obj("sea_far", [(-60000, 10590, -0.05), (60000, 10590, -0.05), (60000, 60000, -0.05), (-60000, 60000, -0.05)], [(0, 1, 2, 3)], sea)

    def keep(x, y):
        k = (x * x + y * y > 70 ** 2) & ~in_masks(x, y)
        if LITE:   # local test machine (15 GB): every 4th building, all of them near the story places
            near = np.zeros(len(x), bool)
            for c in ((0, 0), KP, BK, PC, CM, IST):
                near |= np.hypot(x - c[0], y - c[1]) < 1200
            k &= near | (np.arange(len(x)) % 4 == 0)
        return k
    city.buildings(d, keep=keep)
    city.monas()
    plaza = pbr("plaza", "concrete_floor_02", scale=8.0, tint=(0.72, 0.70, 0.66), macro=0.15)
    J.box("plaza", (0, 0, 0.18), (150, 150, 0.1), plaza)
    for ang in (0, math.pi / 2):
        J.box("path", (0, 0, 0.17), (12, 820, 0.08), plaza, ang)
    can = city.tree_lib()
    tp = sample_tris(d["green_v"], d["green_f"], 15000 if LITE else 60000, rnd)
    rp = sample_tris(d["road_minor_v"], d["road_minor_f"], 35000 if LITE else 140000, rnd); rp += rnd.normal(0, 5.0, rp.shape)
    pts = np.r_[tp, rp]
    ok = (np.maximum(np.abs(pts[:, 0]), np.abs(pts[:, 1])) > 80) & ((np.abs(pts[:, 0]) > 9) | (np.abs(pts[:, 1]) > 420)) & ((np.abs(pts[:, 1]) > 9) | (np.abs(pts[:, 0]) > 420))
    ok &= ~in_masks(pts[:, 0], pts[:, 1])
    pts = pts[ok]
    city.scatter_trees(can, np.c_[pts, np.full(len(pts), 2.5)], (3.0, 6.5))
    return d


# ---------------------------------------------------------------- red flood points (2012: ~2.200; 2016: ~480; 2017: 80)
def flood_domes(d, cam):
    """GN instances on streets. Each dome keeps about the same size on screen (scales with camera distance, like a map
    marker) and shrinks away at its 'kill' frame. Positions are illustrative; the survivors sit where the rivers were
    not normalised (Kali Sunter / Cipinang Melayu, Bukit Duri - Kampung Melayu - Bidara Cina)."""
    rnd = np.random.default_rng(11)
    v = np.r_[d["road_minor_v"], d["road_major_v"]]
    f = np.r_[d["road_minor_f"], d["road_major_f"] + len(d["road_minor_v"])]
    cy = v[f].mean(1)
    wgt = np.clip(0.4 + (cy[:, 1] + 6000) / 9000.0, 0.25, 2.2)
    p = sample_tris(v, f, 5200, rnd, wgt)
    bad = in_masks(p[:, 0], p[:, 1], all_=True) | (np.hypot(p[:, 0], p[:, 1]) < 160) | (np.hypot(p[:, 0] - IST[0], p[:, 1] - IST[1]) < 250)
    for org in (KP, BK, PC):
        bad |= np.hypot(p[:, 0] - org[0], p[:, 1] - org[1]) < 320
    p = p[~bad]
    # survivors (80): near Cipinang Melayu and along the un-normalised Ciliwung reach (Bukit Duri / Bidara Cina)
    def near(c, r):
        return np.where(np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) < r)[0]
    a1 = near(CM, 1100); a2 = near((3300, -5600), 1000)
    s80 = list(rnd.choice(a1, min(34, len(a1)), replace=False)) + list(rnd.choice(a2, min(28, len(a2)), replace=False))
    s80 = list(dict.fromkeys(s80))
    rest = [i for i in range(len(p)) if i not in set(s80)]
    s80 += list(rnd.choice(rest, 80 - len(s80), replace=False))
    rest = np.array([i for i in range(len(p)) if i not in set(s80)])
    s480 = list(rnd.choice(rest, 400, replace=False))
    others = [i for i in rest if i not in set(s480)]
    others = list(rnd.choice(others, 2200 - 480, replace=False))
    idx = np.array(s80 + s480 + others)
    pts = p[idx]
    kill = np.r_[np.full(80, 99999.0), rnd.uniform(T["k80"], T["k80"] + 42, 400), rnd.uniform(T["k480"], T["k480"] + 70, len(others))]
    me = bpy.data.meshes.new("domepts")
    P3 = np.c_[pts, np.full(len(pts), 0.3)].astype(np.float32)
    me.vertices.add(len(P3)); me.vertices.foreach_set("co", P3.ravel())
    a = me.attributes.new("kill", "FLOAT", "POINT"); a.data.foreach_set("value", kill.astype(np.float32))
    o = J.link(bpy.data.objects.new("flood_domes", me))
    red = J.flat("flood_red", (20, 2, 2), 0.5, emit=(255, 40, 30), emit_str=7.0)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
    bmesh.ops.delete(bm, geom=[vv for vv in bm.verts if vv.co.z < -0.01], context="VERTS")
    dm = bpy.data.meshes.new("dome"); bm.to_mesh(dm); bm.free(); dm.materials.append(red)
    for pp in dm.polygons:
        pp.use_smooth = True
    dome = bpy.data.objects.new("dome", dm); bpy.data.collections["treelib"].objects.link(dome)
    gn = o.modifiers.new("inst", "NODES")
    ng = bpy.data.node_groups.new("domeinst", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints"); L.new(gi.outputs[0], m2p.inputs["Mesh"])
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = dome
    ci = N.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = cam
    pos = N.new("GeometryNodeInputPosition")
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; L.new(pos.outputs[0], dist.inputs[0]); L.new(ci.outputs["Location"], dist.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.0095; L.new(dist.outputs["Value"], mul.inputs[0])
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.55; L.new(mul.outputs[0], mx.inputs[0])
    mn = N.new("ShaderNodeMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = 16.0; L.new(mx.outputs[0], mn.inputs[0])
    st = N.new("GeometryNodeInputSceneTime")
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "kill"
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; L.new(na.outputs["Attribute"], sub.inputs[0]); L.new(st.outputs["Frame"], sub.inputs[1])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 7.0; dv.use_clamp = True; L.new(sub.outputs[0], dv.inputs[0])
    sc0 = N.new("ShaderNodeMath"); sc0.operation = "MULTIPLY"; L.new(mn.outputs[0], sc0.inputs[0]); L.new(dv.outputs[0], sc0.inputs[1])
    show = N.new("ShaderNodeValue"); show.name = "show"
    sc_ = N.new("ShaderNodeMath"); sc_.operation = "MULTIPLY"; L.new(sc0.outputs[0], sc_.inputs[0]); L.new(show.outputs[0], sc_.inputs[1])
    gt = N.new("ShaderNodeMath"); gt.operation = "LESS_THAN"; gt.inputs[1].default_value = 0.001; L.new(dv.outputs[0], gt.inputs[0])
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "POINT"; L.new(m2p.outputs[0], dl.inputs["Geometry"]); L.new(gt.outputs[0], dl.inputs["Selection"])
    ip = N.new("GeometryNodeInstanceOnPoints"); L.new(dl.outputs[0], ip.inputs["Points"]); L.new(oi.outputs["Geometry"], ip.inputs["Instance"])
    L.new(sc_.outputs[0], ip.inputs["Scale"])
    L.new(ip.outputs[0], go.inputs[0])
    gn.node_group = ng
    # domes are a map marker: shown while the camera is high over the city, shrunk away inside the street-level sets
    sv = show.outputs[0]
    for f, v in ((0, 1), (196, 1), (222, 0), (962, 0), (990, 1), (1078, 1), (1098, 0), (1440, 0), (1462, 1), (1482, 1), (1500, 0),
                 (1668, 0), (1692, 1)):
        sv.default_value = v; sv.keyframe_insert("default_value", frame=f)
    return o


# ---------------------------------------------------------------- people
def person(name, kind, loc, rz, rnd=None, **kw):
    """build at the origin, lower the arms from the A-pose (relax_arms measures in world space), then place."""
    import mh_human as H
    before = set(bpy.data.objects)
    arm, parts = _person(name, kind, (0, 0, 0), 0.0, rnd, **kw)
    for ob in set(bpy.data.objects) - before:      # hijab / skirt shells are loose objects: attach them to the body
        if ob.parent is None and ob is not arm:
            ob.parent = arm
    H.relax_arms(arm)
    arm.location = loc; arm.rotation_euler = (0, 0, rz)
    return arm, parts


def _person(name, kind, loc, rz, rnd=None, **kw):
    import mh_human as H
    rnd = rnd or random.Random(hash(name) & 0xffff)
    if kind == "ahok":   # 2012, age 46: Chinese-Indonesian, short black side-parted hair, white long-sleeve shirt, dark trousers
        return H.build_person(name, age=46, weight=0.58, muscle=0.5, race={"asian": 1.0}, tone=(0.50, 0.34, 0.24), height=1.70,
                              outfit="shirt", shirt_color=(0.56, 0.56, 0.54), trouser_color=(0.035, 0.035, 0.04), tie=False,
                              hair="black", location=loc, rot_z=rz, **kw)
    if kind == "pns":    # Pemprov staff in khaki uniform
        return H.build_person(name, age=rnd.randint(32, 52), weight=rnd.uniform(0.45, 0.6), tone=(0.29, 0.17, 0.10), height=rnd.uniform(1.62, 1.72),
                              outfit="shirt", shirt_color=(0.30, 0.24, 0.14), trouser_color=(0.26, 0.21, 0.12), tie=False, hair="black",
                              peci=rnd.random() < 0.3, location=loc, rot_z=rz, **kw)
    if kind == "ppsu":
        orange = (0.62, 0.16, 0.02)
        return H.build_person(name, age=rnd.randint(24, 48), weight=rnd.uniform(0.35, 0.55), muscle=0.65,
                              tone=(0.27 + rnd.uniform(-0.03, 0.02), 0.15, 0.085), height=rnd.uniform(1.6, 1.7), outfit="shirt",
                              shirt_color=orange, trouser_color=orange, tie=False, hair="black", cap=orange, location=loc, rot_z=rz, **kw)
    if kind == "operator":
        return H.build_person(name, age=rnd.randint(30, 50), weight=0.5, tone=(0.28, 0.16, 0.095), height=1.67, outfit="shirt",
                              shirt_color=(0.06, 0.12, 0.26), trouser_color=(0.04, 0.04, 0.05), tie=False, hair="black", location=loc, rot_z=rz, **kw)
    # resident (warga): casual shirt / kaos, some women in hijab
    import people08 as P8
    if rnd.random() < 0.4:
        arm, parts = P8.woman(name, location=loc, rot_z=rz)
        P8.hijab_and_skirt(arm, hcol=rnd.choice([(0.20, 0.30, 0.34), (0.30, 0.12, 0.14), (0.10, 0.10, 0.12), (0.36, 0.30, 0.22)]))
        return arm, parts
    sh = rnd.choice([(0.30, 0.10, 0.08), (0.10, 0.18, 0.30), (0.38, 0.36, 0.30), (0.12, 0.22, 0.12), (0.30, 0.22, 0.08)])
    return H.build_person(name, age=rnd.randint(18, 60), weight=rnd.uniform(0.35, 0.6), tone=(0.28 + rnd.uniform(-0.03, 0.02), 0.16, 0.09),
                          height=rnd.uniform(1.55, 1.70), outfit="shirt", shirt_color=sh, trouser_color=rnd.choice([(0.05, 0.05, 0.06), (0.10, 0.09, 0.07)]),
                          tie=False, hair="black", peci=rnd.random() < 0.2, location=loc, rot_z=rz, **kw)


def face(dx, dy):
    """rot_z so a MakeHuman figure (faces -Y) faces direction (dx, dy)."""
    return math.atan2(dx, -dy)


# ---------------------------------------------------------------- helpers (section prisms, cables)
def extrude_xz(name, poly, y0, y1, mat):
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in poly]
    b = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(a); bm.faces.new(b[::-1])
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new(name, me)); ob.data.materials.append(mat)
    return ob


def cable_curves(name, paths, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 1; cu.resolution_u = 3
    for pts in paths:
        sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1)
        sp.use_endpoint_u = True; sp.order_u = 3
    ob = J.link(bpy.data.objects.new(name, cu)); ob.data.materials.append(mat)
    return ob


def collapse(objs, f0, f1):
    """time-lapse demolition: the house squashes down to its footing between f0 and f1 (no fading)."""
    for o in objs:
        if o.type != "MESH":
            continue
        z0 = o.location.z
        bot = min((o.matrix_basis @ mathutils.Vector(c)).z for c in o.bound_box)
        o.keyframe_insert("scale", frame=f0); o.keyframe_insert("location", frame=f0)
        sz = o.scale.copy()
        o.scale = (sz.x, sz.y, 0.001); o.location.z = 0.06
        o.keyframe_insert("scale", frame=f1); o.keyframe_insert("location", frame=f1)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=f1 + 2)
        o.scale = sz; o.location.z = z0


# ---------------------------------------------------------------- set 1: Kampung Pulo (Ciliwung) before -> after normalisation
def excavator(name="excavator"):
    yel = J.flat("exc_yellow", (196, 150, 30), 0.45)
    dark = J.flat("exc_dark", (30, 30, 30), 0.6)
    steel = J.flat("exc_steel", (90, 90, 88), 0.4, metal=0.6)
    r = bpy.data.objects.new(name, None); J.link(r)
    parts = []
    for sx in (-1.2, 1.2):
        parts.append(J.box("trk", (sx, 0, 0.45), (0.7, 4.2, 0.9), dark))
    turret = bpy.data.objects.new(name + "_turret", None); J.link(turret); turret.parent = r; turret.location = (0, 0, 1.0)
    for p in (J.box("cab", (-0.55, -0.3, 0.9), (1.0, 1.4, 1.6), yel), J.box("cabwin", (-0.55, -1.02, 1.1), (0.85, 0.04, 1.0), J.flat("exc_glass", (30, 36, 40), 0.1)),
              J.box("body", (0.6, 0.5, 0.65), (1.6, 2.6, 1.2), yel), J.box("cw", (0.2, 1.75, 0.6), (2.4, 0.8, 1.0), dark)):
        p.parent = turret
    boom = bpy.data.objects.new(name + "_boom", None); J.link(boom); boom.parent = turret; boom.location = (0.5, -0.9, 0.9)
    b1 = J.box("boom1", (0, -2.6, 0.6), (0.5, 5.6, 0.6), yel); b1.rotation_euler = (math.radians(-22), 0, 0); b1.parent = boom
    stick = bpy.data.objects.new(name + "_stick", None); J.link(stick); stick.parent = boom; stick.location = (0, -5.2, 2.6)
    s1 = J.box("stick1", (0, 0, -1.8), (0.38, 0.38, 3.8), yel); s1.parent = stick
    bk = J.box("bucket", (0, -0.35, -3.9), (1.0, 0.9, 0.8), steel); bk.parent = stick
    for p in parts:
        p.parent = r
    return r, turret, boom, stick


def set_kampung_pulo():
    """local frame: river along +y, section plane at y=0. Front chunk (y<0) drops away to reveal the section."""
    R = root("KP", KP, KP_T)
    chunk = bpy.data.objects.new("KP_chunk", None); J.link(chunk); chunk.parent = R
    rnd = random.Random(2)
    L0, L1 = -120.0, 170.0

    def xl(z):
        return -8.0 + (-z) * 0.5
    ZB = -24.0
    layers = [("topsoil", 0.0, -1.8, "excavated_soil_wall", (0.80, 0.66, 0.50)), ("clay", -1.8, -9.0, "brown_mud_dry", (0.46, 0.40, 0.34)),
              ("sand", -9.0, -15.0, "excavated_soil_wall", (1.05, 0.92, 0.66)), ("clay2", -15.0, ZB, "brown_mud_dry", (0.40, 0.36, 0.32))]
    mats = {nm: pbr("L_" + nm, tex, scale=4.0, tint=tint, macro=0.25, box=True) for nm, _, _, tex, tint in layers}
    wedges = []
    yard = pbr("yard", "dirty_concrete", scale=5.0, tint=(0.62, 0.58, 0.52), macro=0.3)
    with Capture(R):
        for part, (y0, y1) in (("back", (0.0, L1)), ("front", (L0, 0.0))):
            objs = []
            for nm, zt, zb, tex, tint in layers:
                m = mats[nm]
                if zt > -5.0:
                    zb2 = max(zb, -5.0)
                    # bank beyond the future turap line (|x| > 12) + the wedge between the old slope and x = 12
                    objs.append(extrude_xz(nm + "_l", [(-70, zt), (-12, zt), (-12, zb2), (-70, zb2)][::-1], y0, y1, m))
                    objs.append(extrude_xz(nm + "_r", [(12, zt), (70, zt), (70, zb2), (12, zb2)][::-1], y0, y1, m))
                    wl = extrude_xz(nm + "_wl", [(-12, zt), (xl(zt), zt), (xl(zb2), zb2), (-12, zb2)][::-1], y0, y1, m)
                    wr = extrude_xz(nm + "_wr", [(-xl(zt), zt), (12, zt), (12, zb2), (-xl(zb2), zb2)][::-1], y0, y1, m)
                    objs += [wl, wr]
                    if part == "back":
                        wedges += [wl, wr]
                    if zb < -5.0:
                        objs.append(extrude_xz(nm + "_b", [(-70, -5), (70, -5), (70, zb), (-70, zb)], y0, y1, m))
                else:
                    objs.append(extrude_xz(nm, [(-70, zt), (70, zt), (70, zb), (-70, zb)], y0, y1, m))
            mud = pbr("mud", "brown_mud_dry", scale=2.0, tint=(0.40, 0.34, 0.28), rough_add=-0.35, macro=0.3, box=True)
            md = extrude_xz("mud_" + part, [(xl(-3.0), -3.0), (-xl(-3.0), -3.0), (-xl(-5), -5), (xl(-5), -5)][::-1], y0, y1, mud)
            objs.append(md)
            wa = extrude_xz("water_" + part, [(-12, -1.2), (12, -1.2), (12, -5.0), (-12, -5.0)][::-1],
                            y0 + (0.03 if part == "back" else 0), y1, river_water_mat())
            objs.append(wa)
            for sgn in (-1, 1):
                objs.append(J.box("bank_top", (sgn * 41, (y0 + y1) / 2, 0.02), (58, y1 - y0, 0.04), yard))
            if part == "front":
                for o in objs:
                    o.parent = chunk
            else:
                mud_back = md
        seam = J.flat("seam", (36, 30, 26), 0.9)
        for z in (-1.8, -9.0, -15.0):
            if z > -5:
                for sgn in (-1, 1):
                    x0, x1 = (-70, xl(z)) if sgn < 0 else (-xl(z), 70)
                    J.box("seam", ((x0 + x1) / 2, -0.01, z), (x1 - x0, 0.02, 0.06), seam).parent = chunk
            else:
                J.box("seam", (0, -0.01, z), (140, 0.02, 0.06), seam).parent = chunk
        trash(rnd, xl)
        import kampung2 as K
        gapL = [(0, 6.0, 24.0), (1, 6.0, 24.0)]
        back_L = K.row(-8.0, +1, 0.6, L1 - 2, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6, gaps=gapL)
        back_R = K.row(8.0, -1, 0.6, L1 - 2, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6)
        front_L = K.row(-8.0, +1, L0 + 2, -0.6, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6)
        front_R = K.row(8.0, -1, L0 + 2, -0.6, rnd, depth_rows=5, over=1.8, z=0.0, stilt=4.6)
        for _, _, _, objs in front_L + front_R:
            for o in objs:
                o.parent = chunk
        # concrete landing where Ahok stands (gap in rows 0-1, left bank)
        J.box("landing", (-13.0, 15.0, 0.06), (9.0, 16.0, 0.08), pbr("landing", "concrete_floor_02", scale=2.0, tint=(0.55, 0.53, 0.50), macro=0.4))
        # inspection road + turap (concrete sheet-pile wall) on both banks
        insp = pbr("insp", "asphalt_02", scale=4.0, tint=(0.5, 0.5, 0.5), macro=0.2)
        roads = [J.box("insp_road", (sgn * 15.5, L1 / 2, -0.4), (7.0, L1, 0.1), insp) for sgn in (-1, 1)]
        turap_m = pbr("turap", "concrete_wall_008", scale=1.5, tint=(0.66, 0.65, 0.62), macro=0.2, box=True)
        turaps = []
        for sgn in (-1, 1):
            y = 0.05
            while y < L1 - 4:
                turaps.append(J.box("turap", (sgn * 12.15, y + 2.0, -2.7), (0.3, 3.96, 7.0), turap_m)); y += 4.0
        # Rusunawa Jatinegara Barat: twin 16-storey blocks west of the river (they rise in time-lapse)
        rus = []
        for (x, y) in ((-92, 80), (-92, 122)):
            b = J.flats_block((x, y, 0), 18, 32, 16, col=(156, 150, 140), name="rusunawa")
            rus += [b, bpy.data.objects[b.name.replace("rusunawa", "rusunawaroof", 1)] if b.name.replace("rusunawa", "rusunawaroof", 1) in bpy.data.objects else None]
        rus = [o for o in rus if o]
        exc, turret, boom, stick = excavator()
        exc.location = (-15.5, 170.0, 0.04)
        can = bpy.data.objects["canopy"]
        tb = [(rnd.choice((-1, 1)) * rnd.uniform(48, 68), rnd.uniform(2, L1), 0.04) for _ in range(40)]
        city.scatter_trees(can, tb, (2.5, 4.0), seed=21)
        tf = [(rnd.choice((-1, 1)) * rnd.uniform(48, 68), rnd.uniform(L0 + 2, -2), 0.04) for _ in range(30)]
        city.scatter_trees(can, tf, (2.5, 4.0), seed=22)
        bpy.data.objects[[o.name for o in bpy.data.objects if o.name.startswith("trees")][-1]].parent = chunk
    # ---------------- animation
    keys(chunk, "location", [(T["reveal"], (0, 0, 0)), (T["reveal"] + 30, (0, 0, -48.0))])
    for f in C.fcurves(chunk):
        for k in f.keyframe_points:
            k.interpolation = "SINE"; k.easing = "EASE_IN"
    # eviction: rows 0-1 squash flat (time-lapse demolition), front of the set first
    ev = sorted([h for h in back_L + back_R if h[0] <= 1], key=lambda h: h[1])
    for r, y, xc, objs in ev:
        f0 = T["evict"] + int(y * 0.08) + (3 if r == 1 else 0)
        collapse(objs, f0, f0 + 6)
    # digging: the excavator comes down the bank toward the section; the old bank wedges disappear behind it
    keys(exc, "location", [(726, (-15.5, 168.0, 0.04)), (800, (-15.5, 10.0, 0.04))])
    turret.rotation_euler = (0, 0, math.radians(90))
    for i in range(0, 80, 16):
        f = 726 + i
        boom.rotation_euler = (math.radians(-8), 0, 0); boom.keyframe_insert("rotation_euler", frame=f)
        boom.rotation_euler = (math.radians(14), 0, 0); boom.keyframe_insert("rotation_euler", frame=f + 8)
    for w in wedges:
        keys(w, "scale", [(730, (1, 1, 1)), (804, (1, 0.0005, 1))])
    mud_back.data.transform(mathutils.Matrix.Translation((0, 0, 5.0))); mud_back.location.z -= 5.0
    keys(mud_back, "scale", [(730, (1, 1, 1)), (804, (1, 1, 0.35))])
    for seg in turaps:
        f0 = 740 + int(70 * (1 - seg.location.y / L1))
        x, y = seg.location.x, seg.location.y
        keys(seg, "location", [(f0, (x, y, -9.8)), (f0 + 8, (x, y, -2.7))])
    for rd in roads:
        keys(rd, "location", [(800, (rd.location.x, rd.location.y, -0.4)), (816, (rd.location.x, rd.location.y, 0.08))])
    for b in rus:
        x, y, z = b.location
        keys(b, "location", [(T["rusun"], (x, y, z - 50.0)), (T["rusun"] + 34, (x, y, z))])
    # people
    with Capture(R):
        import people as P
        import people08 as P8
        ahok, _ = person("ahok", "ahok", (-10.2, 14.5, 0.1), face(1, -0.15))
        P.look(ahok, yaw=-8, pitch=-6)
        person("pns1", "pns", (-12.0, 12.6, 0.1), face(1, 0.3))
        person("pns2", "pns", (-12.4, 17.2, 0.1), face(1, -0.4))
        for i in range(4):
            x = -21.0 - (i % 2) * 1.2
            arm, _ = person("warga%d" % i, "warga", (x, 6.0 + i * 3, 0.08), face(0, 1), rnd=random.Random(30 + i))
            P8.walk(arm, [(x, 6.0 + i * 3), (x, 60.0 + i * 3)], 820, 935)
        prot = []
        for i in range(5):
            arm, _ = person("protes%d" % i, "warga", (-19.0 - (i % 2) * 0.9, 31.0 + i * 1.0, 0.08), face(1, -0.5), rnd=random.Random(50 + i))
            prot.append(arm)
        ban = banner("TOLAK GUSUR", (-18.2, 33.0, 1.75), face(1, -0.5))
    for o in [ban]:
        x, y, z = o.location
        keys(o, "location", [(0, (x, y, z - 6.0)), (T["protest"] - 1, (x, y, z - 6.0)), (T["protest"], (x, y, z))], interp="CONSTANT")
    return R


def river_water_mat():
    if "riverwater" in bpy.data.materials:
        return bpy.data.materials["riverwater"]
    wat = bpy.data.materials.new("riverwater"); wat.use_nodes = True
    N, Ln = wat.node_tree.nodes, wat.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.12
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 8
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; Ln.new(nz.outputs["Fac"], bp.inputs["Height"]); Ln.new(bp.outputs["Normal"], b.inputs["Normal"])
    gr = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); Ln.new(gr.outputs["Object"], sp.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -3.0; mr.inputs["From Max"].default_value = -1.2
    Ln.new(sp.outputs["Z"], mr.inputs["Value"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*J.lin((70, 60, 42)), 1); rp.color_ramp.elements[1].color = (*J.lin((122, 104, 74)), 1)
    Ln.new(mr.outputs["Result"], rp.inputs["Fac"])
    Ln.new(rp.outputs["Color"], b.inputs["Base Color"])
    return wat


def trash(rnd, xl):
    tcols = [(120, 116, 106), (150, 146, 136), (60, 60, 58), (36, 36, 38), (110, 50, 44), (50, 70, 100), (130, 120, 80), (90, 100, 70)]
    tmats = [J.flat("tr%d" % i, c, 0.55) for i, c in enumerate(tcols)]

    def blob(name, loc, size, mat):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= size[0] * rnd.uniform(0.7, 1.3); v.co.y *= size[1] * rnd.uniform(0.7, 1.3); v.co.z *= size[2]
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = J.link(bpy.data.objects.new(name, me)); ob.location = loc; ob.rotation_euler = (0, 0, rnd.uniform(0, 3)); me.materials.append(mat)
        return ob
    clumps = [(rnd.choice((-1, 1)) * rnd.uniform(4.0, 6.3), rnd.uniform(0.5, 160)) for _ in range(46)] + [(rnd.uniform(-3, 3), rnd.uniform(5, 160)) for _ in range(10)]
    for cx, cy in clumps:
        for k in range(rnd.randint(6, 16)):
            x = cx + rnd.gauss(0, 0.6); y = cy + rnd.gauss(0, 1.2)
            if abs(x) > -xl(-1.2) - 0.2 or y < 0.3:
                continue
            sz = rnd.uniform(0.12, 0.35)
            blob("trash", (x, y, -1.2), (sz, sz * rnd.uniform(0.6, 1.4), 0.05), rnd.choice(tmats))
    for i in range(60):
        z = rnd.uniform(-4.85, -3.1); x = rnd.uniform(xl(z) + 0.3, -xl(z) - 0.3)
        blob("trash_m", (x, 0.0, z), (rnd.uniform(0.08, 0.25), 0.08, rnd.uniform(0.03, 0.08)), rnd.choice(tmats))


def banner(text, loc, rz):
    cl = J.flat("banner_cloth", (186, 180, 168), 0.9)
    ink = J.flat("banner_ink", (150, 24, 20), 0.8)
    r = bpy.data.objects.new("banner", None); J.link(r); r.location = loc; r.rotation_euler = (0, 0, rz)
    b = J.box("banner_cloth", (0, -0.25, 0), (3.2, 0.02, 0.8), cl); b.parent = r
    for sx in (-1.55, 1.55):
        p = J.box("banner_pole", (sx, -0.22, -0.6), (0.04, 0.04, 2.0), J.flat("pole", (90, 70, 50), 0.8)); p.parent = r
    cu = bpy.data.curves.new("btxt", "FONT"); cu.body = text; cu.size = 0.42; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.004
    t = bpy.data.objects.new("banner_txt", cu); J.link(t); t.data.materials.append(ink)
    t.rotation_euler = (math.radians(90), 0, 0); t.location = (0, -0.27, 0); t.parent = r
    return r


# ---------------------------------------------------------------- set 2: Waduk Pluit (squatter houses + sludge -> clean)
def set_waduk():
    poly = [tuple(p) for p in A["waduk"]["poly"]]
    rnd = random.Random(8)
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    # sludge surface (dark, weedy) just above the clean water; it sinks under the surface in patches = cleaned
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0.0)) for x, y in poly[:-1]]
    bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    me = bpy.data.meshes.new("sludge"); bm.to_mesh(me); bm.free()
    sl = J.link(bpy.data.objects.new("sludge", me))
    m = bpy.data.materials.new("sludge"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.7
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 8
    tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (*J.lin((34, 40, 26)), 1); rp.color_ramp.elements[1].color = (*J.lin((74, 96, 40)), 1)
    rp.color_ramp.elements[0].position = 0.45; rp.color_ramp.elements[1].position = 0.62
    L.new(nz.outputs["Fac"], rp.inputs["Fac"]); L.new(rp.outputs["Color"], b.inputs["Base Color"])
    sl.data.materials.append(m)
    sub = sl.modifiers.new("sub", "SUBSURF"); sub.levels = sub.render_levels = 2; sub.subdivision_type = "SIMPLE"
    tex = bpy.data.textures.new("sludge_n", "CLOUDS"); tex.noise_scale = 60.0
    dp = sl.modifiers.new("disp", "DISPLACE"); dp.texture = tex; dp.strength = 1.6; dp.direction = "Z"; dp.texture_coords = "GLOBAL"
    keys(sl, "location", [(T["waduk"], (0, 0, 0.05)), (T["waduk"] + 70, (0, 0, -2.2))])
    # squatter houses on the reservoir edge (west + south rim), on stilts; they come down in sequence
    def inside(pt, pg):
        x, y = pt; c = False
        for (x1, y1), (x2, y2) in zip(pg, pg[1:] + pg[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
                c = not c
        return c
    groups = []
    for gi in range(8):
        k = rnd.randrange(len(poly) - 1)
        (x0, y0), (x1, y1) = poly[k], poly[k + 1]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cxm, cym = sum(xs) / len(xs), sum(ys) / len(ys)
        dx, dy = cxm - cx, cym - cy; dl = math.hypot(dx, dy) or 1
        ax, ay = cx + dx / dl * 50, cy + dy / dl * 50
        o = J.kampung((ax - 60, ax + 60, ay - 45, ay + 45), 0.0, 70, seed=40 + gi, size=(4, 7), storeys=(1, 2), name="waduk_kampung%d" % gi,
                      avoid=lambda x, y: not inside((x, y), poly))
        groups.append(o)
    for gi, o in enumerate(groups):
        f0 = T["waduk"] + 6 * gi
        o.keyframe_insert("scale", frame=f0)
        o.scale = (1, 1, 0.001); o.keyframe_insert("scale", frame=f0 + 10); o.scale = (1, 1, 1)
    return sl


# ---------------------------------------------------------------- set 3: Pompa Waduk Pluit (pump house interior)
def set_pump():
    """hall 36 x 18 m, door to the south (reservoir side). Four big vertical pumps on a deck, control desk, operator
    with a phone (its screen shows the flooded street near the Istana, Feb 2015)."""
    R = root("PUMP", PC, 0.0)
    wall = pbr("ph_wall", "box_profile_metal_sheet", scale=1.5, tint=(0.70, 0.86, 1.2), macro=0.15, box=True)
    wall_in = J.flat("ph_wall_in", (150, 156, 150), 0.8)
    roof = pbr("ph_roof", "corrugated_iron_02", scale=2.0, tint=(0.62, 0.62, 0.6), macro=0.3)
    floor = pbr("ph_floor", "concrete_floor_02", scale=3.0, tint=(0.6, 0.6, 0.58), macro=0.2)
    green = J.flat("pump_green", (40, 96, 74), 0.4, metal=0.3)
    blue = J.flat("pump_blue", (36, 70, 120), 0.45, metal=0.3)
    steel = J.flat("ph_steel", (110, 110, 106), 0.35, metal=0.7)
    W_, D_, H_ = 36.0, 18.0, 11.0
    lamps, emis, leds = [], [], []
    with Capture(R):
        J.box("ph_floor", (0, 0, 0.1), (W_, D_, 0.2), floor)
        # walls with a door gap (south, 8 m wide, 6.5 m high)
        t = 0.25
        J.box("ph_wn", (0, D_ / 2, H_ / 2), (W_, t, H_), wall)
        J.box("ph_ww", (-W_ / 2, 0, H_ / 2), (t, D_, H_), wall)
        J.box("ph_we", (W_ / 2, 0, H_ / 2), (t, D_, H_), wall)
        J.box("ph_ws1", (-(W_ / 2 + 4) / 2, -D_ / 2, H_ / 2), (W_ / 2 - 4, t, H_), wall)
        J.box("ph_ws2", ((W_ / 2 + 4) / 2, -D_ / 2, H_ / 2), (W_ / 2 - 4, t, H_), wall)
        J.box("ph_wlintel", (0, -D_ / 2, (H_ + 6.5) / 2), (8.2, t, H_ - 6.5), wall)
        for (x, y, sx, sy) in ((0, D_ / 2 - 0.15, W_ - 0.6, 0.05), (-W_ / 2 + 0.15, 0, 0.05, D_ - 0.6), (W_ / 2 - 0.15, 0, 0.05, D_ - 0.6)):
            J.box("ph_inner", (x, y, H_ / 2), (sx, sy, H_ - 0.4), wall_in)
        J.box("ph_roof", (0, 0, H_ + 0.2), (W_ + 1.2, D_ + 1.2, 0.3), roof)
        # high windows (dark glass strip) on the long walls
        J.box("ph_win", (0, -D_ / 2 - 0.14, 9.0), (W_ - 6, 0.04, 1.1), J.flat("ph_glass", (40, 50, 56), 0.15))
        # four pumps: motor cylinder + cooling fan cap + discharge pipe through the north wall
        fans = []
        for i, x in enumerate((-12.0, -4.0, 4.0, 12.0)):
            J.box("deck", (x, 3.0, 0.5), (5.2, 5.2, 0.8), steel)
            J.cyl("motor", (x, 3.0, 2.6), 1.15, 3.4, green, 32)
            J.cyl("motor_top", (x, 3.0, 4.45), 1.0, 0.3, steel, 32)
            fan = J.box("fan", (x, 3.0, 4.66), (1.7, 0.18, 0.06), J.flat("fan", (30, 30, 30), 0.5)); fans.append(fan)
            pp = J.cyl("pipe", (x, 6.4, 1.6), 0.7, 5.2, blue, 24, rot=(math.pi / 2, 0, 0))
            J.box("plate", (x + 1.2, 1.8, 2.6), (0.05, 0.6, 0.3), J.flat("plate", (180, 170, 40), 0.4))
        J.box("rail", (0, -0.4, 1.4), (30, 0.06, 0.06), J.flat("rail_y", (200, 160, 30), 0.5))
        # control desk + panel with indicator LEDs
        J.box("desk", (12.0, -4.6, 0.9), (4.0, 1.2, 0.1), steel)
        J.box("desk_base", (12.0, -4.6, 0.45), (3.8, 1.0, 0.8), J.flat("desk_b", (80, 86, 90), 0.6))
        J.box("panel", (12.0, -3.85, 2.0), (4.0, 0.25, 2.4), J.flat("panel", (150, 152, 146), 0.5))
        for k in range(24):
            led = J.box("led", (10.5 + (k % 8) * 0.42, -3.98, 2.8 - (k // 8) * 0.35), (0.12, 0.04, 0.12), J.flat("led_g%d" % k, (10, 30, 10), 0.4, emit=(40, 255, 80), emit_str=6.0))
            leds.append(led)
        # ceiling lamps: emissive strips + area lights
        for x in (-13.5, -4.5, 4.5, 13.5):
            for y in (-4.0, 4.0):
                strip = J.box("lamp", (x, y, H_ - 0.5), (2.4, 0.3, 0.08), J.flat("lampm", (230, 226, 210), 0.3, emit=(255, 248, 230), emit_str=8.0))
                emis.append(strip)
                lt = bpy.data.objects.new("lampL", bpy.data.lights.new("lampL", "AREA")); J.link(lt)
                lt.data.size = 2.4; lt.data.size_y = 0.4; lt.data.shape = "RECTANGLE"; lt.data.energy = 900; lt.data.color = (1, 0.97, 0.9)
                lt.location = (x, y, H_ - 0.65); lamps.append(lt)
        # operator with a phone at the desk
        arm, _ = person("operator", "operator", (11.2, -5.7, 0.2), face(0, 1))
        import people as P
        phone_c = (11.25, -5.30, 1.32)
        P.reach(arm, "R", (phone_c[0] + 0.045, phone_c[1] - 0.075, phone_c[2] - 0.075)); P.reach(arm, "L", (phone_c[0] - 0.045, phone_c[1] - 0.075, phone_c[2] - 0.075))
        P.look(arm, yaw=0, pitch=-28)
        ph = J.box("phone", phone_c, (0.078, 0.008, 0.16), J.flat("phone_body", (20, 20, 22), 0.3))
        ph.rotation_euler = (math.radians(-55), 0, 0)
        scr = bpy.data.materials.new("phone_screen"); scr.use_nodes = True
        Nn, Ll = scr.node_tree.nodes, scr.node_tree.links
        bb = Nn["Principled BSDF"]; bb.inputs["Base Color"].default_value = (0, 0, 0, 1); bb.inputs["Roughness"].default_value = 0.15
        img_p = os.path.join(DATA, "istana_flood.jpg")
        ti = Nn.new("ShaderNodeTexImage")
        if os.path.exists(img_p):
            ti.image = bpy.data.images.load(img_p)
        uv = Nn.new("ShaderNodeTexCoord"); Ll.new(uv.outputs["UV"], ti.inputs["Vector"])
        Ll.new(ti.outputs["Color"], bb.inputs["Emission Color"]); bb.inputs["Emission Strength"].default_value = 1.6
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        sp = bpy.context.active_object; sp.name = "phone_scr"
        sp.scale = (0.07, 0.15, 1); sp.data.materials.append(scr)
        sp.parent = ph; sp.location = (0, -0.0045, 0); sp.rotation_euler = (math.radians(90), 0, 0)
        # outside: intake channel from the reservoir with a trash rack, outflow to the sea (north)
        J.box("apron", (0, -D_ / 2 - 8, 0.05), (14, 16, 0.1), floor)
        for k in range(30):
            J.box("rack", (-7 + k * 0.48, -D_ / 2 - 18, 1.0), (0.06, 0.2, 2.6), steel)
    # lights off at 'dipadamkan', back on after 'Sejak itu'
    for lt in lamps:
        keys(lt.data, "energy", [(T["off"] - 1, 900), (T["off"] + 2, 0), (T["on"] - 1, 0), (T["on"] + 3, 900)], interp="LINEAR")
    for strip in emis + leds:
        mt = strip.data.materials[0]
        bsdf = mt.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        v = bsdf.default_value
        for f, val in ((T["off"] - 1, v), (T["off"] + 2, 0.0), (T["on"] - 1, 0.0), (T["on"] + 3, v)):
            bsdf.default_value = val; bsdf.keyframe_insert("default_value", frame=f)
    for fan in fans:
        fan.rotation_euler = (0, 0, 0); fan.keyframe_insert("rotation_euler", frame=0)
        fan.rotation_euler = (0, 0, math.radians(30 * T["off"])); fan.keyframe_insert("rotation_euler", frame=T["off"])
        fan.keyframe_insert("rotation_euler", frame=T["on"])
        fan.rotation_euler = (0, 0, math.radians(30 * T["off"] + 30 * (NF - T["on"]))); fan.keyframe_insert("rotation_euler", frame=NF)
        for fc in C.fcurves(fan):
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    return R


# ---------------------------------------------------------------- set 4: Balai Kota + culvert full of cable skins (2016)
def set_balai_kota():
    R = root("BK", BK, BK_T)
    chunk = bpy.data.objects.new("BK_chunk", None); J.link(chunk); chunk.parent = R
    rnd = random.Random(5)
    soil = pbr("soil", "excavated_soil_wall", scale=2.0, tint=(0.78, 0.66, 0.52), macro=0.25, box=True)
    conc = pbr("culvert", "concrete_wall_008", scale=1.5, tint=(0.62, 0.62, 0.6), macro=0.2, box=True)
    pave = pbr("pave", "concrete_floor_02", scale=1.5, tint=(0.66, 0.64, 0.6), macro=0.25)
    asph = pbr("asph", "asphalt_02", scale=3.0, tint=(0.5, 0.5, 0.5), macro=0.2)
    X = 45.0
    ci_z0, ci_z1 = -1.75, -0.55
    with Capture(R):
        J.box("soil_below", (0, 2.0, -4.2), (2 * X, 4.0, 4.8), soil)
        J.box("soil_behind", (0, 2.75, -1.15), (2 * X, 2.5, 1.3), soil)
        J.box("soil_top", (0, 2.0, -0.33), (2 * X, 4.0, 0.44), soil)
        J.box("cv_floor", (0, 0.7, ci_z0 - 0.1), (2 * X, 1.4, 0.2), conc)
        J.box("cv_back", (0, 1.3, (ci_z0 + ci_z1) / 2), (2 * X, 0.2, ci_z1 - ci_z0), conc)
        J.box("cv_top", (0, 0.7, ci_z1 + 0.1), (2 * X, 1.4, 0.2), conc)
        J.box("pavement", (0, 2.0, -0.05), (2 * X, 4.0, 0.1), pave)
        J.box("curb", (0, 4.05, -0.02), (2 * X, 0.2, 0.2), J.flat("curbc", (120, 118, 112), 0.7))
        # front chunk = street (Jl. Medan Merdeka Selatan) with the culvert's front half under it; drops at the reveal
        fr = [J.box("street", (0, -6.5, -0.12), (2 * X, 13.0, 0.1), asph), J.box("street_soil", (0, -6.5, -2.6), (2 * X, 13.0, 4.9), soil),
              J.box("cv_front", (0, -0.1, (ci_z0 + ci_z1) / 2), (2 * X, 0.2, ci_z1 - ci_z0 + 0.4), conc)]
        for o in fr:
            o.parent = chunk
        for k in range(-6, 7):
            J.box("lane", (k * 6.0, -6.5, -0.065), (3.0, 0.15, 0.01), J.flat("lanem", (176, 172, 160), 0.6)).parent = chunk
        for nm in ("pavement", "soil_top", "cv_top"):
            J.boolean_diff(bpy.data.objects[nm], [J.box("hc", (-1.0, 0.6, -0.3), (1.0, 0.8, 1.0))])
        J.box("lid", (0.4, 2.6, 0.02), (1.0, 0.8, 0.08), conc, 0.3)
        # curbside drain inlet (got) where two workers scoop sludge
        J.box("got_grate", (9.0, 3.75, 0.0), (1.2, 0.4, 0.04), J.flat("grate", (40, 40, 40), 0.5, metal=0.5))
        cab = J.flat("cable", (46, 46, 48), 0.4); cab2 = J.flat("cable2", (78, 76, 72), 0.45)
        paths = []
        for i in range(520):
            y = rnd.uniform(0.08, 1.12); z = ci_z0 + 0.05 + 1.08 * rnd.random() ** 0.45
            pts = []; x = -14 + rnd.uniform(-1, 1)
            while x < 14:
                pts.append((x, min(1.15, max(0.05, y + rnd.uniform(-0.25, 0.25))), min(ci_z1 - 0.04, max(ci_z0 + 0.03, z + rnd.uniform(-0.22, 0.22)))))
                x += rnd.uniform(0.6, 1.6)
            paths.append(pts)
        cable_curves("cables_a", paths[:260], 0.014, cab)
        cable_curves("cables_b", paths[260:400], 0.022, cab2)
        cable_curves("cables_c", paths[400:], 0.03, cab)
        pull = [[(-1.0 + rnd.uniform(-0.3, 0.3), 0.6 + rnd.uniform(-0.25, 0.25), -1.2), (-1.0 + rnd.uniform(-0.15, 0.15), 0.55, -0.2),
                 (-0.95, 0.6, 0.35), (-0.78 + rnd.uniform(-0.04, 0.04), 0.72 + rnd.uniform(-0.04, 0.04), 0.78 + rnd.uniform(-0.03, 0.03))] for _ in range(22)]
        cable_curves("cables_pull", pull, 0.016, cab)
        heap = []
        for i in range(160):
            cx, cy = 2.8 + rnd.uniform(-0.9, 0.9), 2.2 + rnd.uniform(-0.6, 0.6)
            heap.append([(cx + rnd.uniform(-0.8, 0.8), cy + rnd.uniform(-0.6, 0.6), rnd.uniform(0.02, 0.5) * (1 - abs(cx - 2.8) / 1.2)) for _ in range(5)])
        cable_curves("cables_heap", heap, 0.018, cab)
        drape = []
        for i in range(14):
            sag = rnd.uniform(0.25, 0.55)
            drape.append([(1.62 + rnd.uniform(-0.15, 0.1), 1.12, 0.96), (1.75, 1.15 + rnd.uniform(-0.05, 0.05), 0.95 - sag), (1.9, 1.3, 0.95 - sag * 0.9),
                          (2.02 + rnd.uniform(-0.05, 0.1), 1.42, 0.96)])
        cable_curves("cables_drape", drape, 0.016, cab)
        cable_curves("cables_strand", [[(2.6, 2.3, 0.1), (2.9, 2.4, 0.4), (3.1, 2.48, 0.74), (3.35, 2.45, 0.74)]], 0.02, cab)
        import people as P
        for i, (loc, rz, hands) in enumerate([((-0.3, 1.15, 0), math.radians(-55), [(-0.76, 0.66, 0.8), (-0.8, 0.8, 0.76)]),
                                               ((1.5, 1.6, 0), math.radians(37), [(1.72, 1.2, 0.95), (1.95, 1.38, 0.95)]),
                                               ((3.2, 2.9, 0), math.radians(-25), [(3.05, 2.5, 0.78), (3.32, 2.46, 0.76)]),
                                               ((8.4, 3.0, 0), math.radians(-120), [(8.9, 3.6, 0.5), (9.0, 3.4, 0.55)]),
                                               ((9.8, 2.9, 0), math.radians(110), [(9.2, 3.6, 0.6), (9.3, 3.4, 0.62)])]):
            arm, _ = person("ppsu%d" % i, "ppsu", loc, rz, rnd=random.Random(70 + i))
            P.reach(arm, "L", hands[0]); P.reach(arm, "R", hands[1])
        # Balai Kota old building: two-storey colonial front, open portico with six columns, red hipped roof
        wall = J.flat("bk_wall", (178, 174, 164), 0.7)
        win = J.flat("bk_win", (34, 40, 44), 0.2)
        roofm = pbr("bk_roof", "box_profile_metal_sheet", scale=1.0, tint=(0.55, 0.22, 0.14), macro=0.2)
        by = 22.0
        J.box("bk_body", (0, by + 6, 5.0), (44, 12, 10), wall)
        for k in range(-10, 11):
            if abs(k) < 3:
                continue
            for zz in (2.2, 6.6):
                J.box("bk_w", (k * 2.0, by - 0.02, zz), (1.0, 0.06, 2.0), win)
        J.box("bk_steps", (0, by - 3.0, 0.3), (12.5, 6, 0.6), J.flat("bk_step", (140, 136, 128), 0.8))
        for k in range(6):
            J.cyl("bk_col", (-5.0 + 2.0 * k, by - 5.4, 4.0), 0.36, 6.8, wall, 24)
            J.box("bk_colcap", (-5.0 + 2.0 * k, by - 5.4, 7.5), (0.9, 0.9, 0.3), wall)
        J.box("bk_ent", (0, by - 3.0, 8.15), (12.6, 6.4, 1.0), wall)
        J.box("bk_door", (0, by - 0.03, 2.4), (2.4, 0.08, 3.6), J.flat("bk_doorm", (60, 40, 26), 0.5))
        for xx in (-3.2, 3.2):
            J.box("bk_pw", (xx, by - 0.03, 2.6), (1.2, 0.08, 2.4), win)
            J.box("bk_pw", (xx, by - 0.03, 6.4), (1.2, 0.08, 1.8), win)

        def hip(name, cx, cy, w, d, z, h, mat):
            bm = bmesh.new()
            a = [bm.verts.new((cx + sx * w / 2, cy + sy * d / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            t0 = bm.verts.new((cx - w / 2 + d / 2, cy, z + h)); t1 = bm.verts.new((cx + w / 2 - d / 2, cy, z + h))
            bm.faces.new((a[0], a[1], t1, t0)); bm.faces.new((a[2], a[3], t0, t1)); bm.faces.new((a[3], a[0], t0)); bm.faces.new((a[1], a[2], t1))
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
            ob = J.link(bpy.data.objects.new(name, me)); ob.data.materials.append(mat); return ob
        hip("bk_roof", 0, by + 6, 45, 13, 10, 4.0, roofm)
        hip("bk_proof", 0, by - 3.0, 13, 7, 9.2, 2.6, roofm)
        J.flats_block((-8, by + 40, 0), 30, 20, 24, col=(150, 150, 146), name="blokG")
        fence = J.flat("fence", (26, 28, 26), 0.4, metal=0.6)
        J.box("fence_base", (0, 4.7, 0.25), (90, 0.35, 0.5), wall)
        for k in range(-180, 181):
            J.box("bar", (k * 0.25, 4.7, 1.1), (0.03, 0.03, 1.4), fence)
        J.box("fence_top", (0, 4.7, 1.8), (90, 0.05, 0.05), fence)
        lawn = pbr("lawn", "grass_path_2", scale=4.0, tint=(0.55, 0.78, 0.45), macro=0.2)
        J.box("lawn", (0, 30, -0.04), (90, 52, 0.05), lawn)
        J.box("yard_road", (0, by - 9, -0.02), (10, 4, 0.05), asph)
        from env_ph import gltf_collection, instance
        for k, (x, y, s_) in enumerate([(-15, 11, 1.6), (15, 10, 1.7), (-25, 16, 1.9), (24, 15, 1.8), (-36, 20, 2.0), (35, 19, 2.0)]):
            instance(gltf_collection("island_tree_0%d" % (1 + k % 3)), (x, y, 0), k * 1.3, s_)
    keys(chunk, "location", [(T["bk"], (0, 0, 0)), (T["bk"] + 26, (0, 0, -30.0))])
    for f in C.fcurves(chunk):
        for k in f.keyframe_points:
            k.interpolation = "SINE"; k.easing = "EASE_IN"
    return R


# ---------------------------------------------------------------- set 5: Cipinang Melayu still floods (Kali Sunter)
def set_cipinang():
    m = bpy.data.materials.new("floodwater"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*J.lin((92, 76, 50)), 1); b.inputs["Roughness"].default_value = 0.25
    try:
        b.inputs["Specular IOR Level"].default_value = 0.12
    except Exception:
        pass
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 6
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.06; L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=72, radius=260.0)
    rnd = random.Random(3)
    for v in bm.verts:
        r = 1.0 + 0.25 * math.sin(math.atan2(v.co.y, v.co.x) * 3 + 1) + rnd.uniform(-0.05, 0.05)
        v.co.x *= r; v.co.y *= r * 0.7
    me = bpy.data.meshes.new("cm_flood"); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new("cm_flood", me)); o.data.materials.append(m)
    o.location = (CM[0], CM[1], 0.75); o.rotation_euler = (0, 0, A["cm"]["ang"])
    # residents standing in the water
    for i in range(4):
        x, y, _ = (CM[0] + rnd.uniform(-25, 25), CM[1] + rnd.uniform(-25, 25), 0)
        person("cm_warga%d" % i, "warga", (x, y, 0.0), rnd.uniform(0, 6.28), rnd=random.Random(90 + i))
    return o


# ---------------------------------------------------------------- camera: one path for the whole film
def camera_path(cam, tgt):
    kp = lambda x, y, z: to_world(KP, KP_T, x, y, z)
    bk = lambda x, y, z: to_world(BK, BK_T, x, y, z)
    pc = lambda x, y, z: (PC[0] + x, PC[1] + y, z)
    cm = lambda x, y, z: (CM[0] + x, CM[1] + y, z)
    OPEN = ((-150, -950, 640), (40, 760, 0))
    K = [  # frame, camera position, look-at point, lens
        (0, (-260, -1250, 800), (40, 760, 0), 24),
        (110, OPEN[0], OPEN[1], 24),
        (175, (800, -1800, 520), (3200, -3800, 0), 24),
        (232, kp(-60, -40, 70), kp(-10, 14, 1.0), 26),
        (290, kp(-1.5, 5.0, 2.6), kp(-10.2, 14.5, 1.6), 35),
        (420, kp(-2.5, 3.0, 3.0), kp(-10.2, 14.5, 1.5), 35),
        (462, kp(-2.0, -12.0, 6.0), kp(0, 22, -1.0), 26),
        (540, kp(1.0, -30.0, 10.0), kp(0, 28, -2.5), 22),
        (930, kp(1.5, -34.0, 12.0), kp(0, 30, -3.0), 22),
        (965, kp(0, -40, 160), (-600, 2500, 0), 24),
        (1005, (300, 1500, 3000), (-3000, 6300, 0), 24),
        (1060, (-2900, 5300, 600), (-3150, 6500, 0), 24),
        (1100, pc(0, -120, 70), pc(0, 0, 4), 24),
        (1140, pc(0, -24, 4.5), pc(0, 0, 3.5), 24),
        (1185, pc(1.5, -6.5, 3.6), pc(0, 3, 2.4), 22),
        (1235, pc(10.0, -7.6, 2.0), pc(11.25, -5.3, 1.3), 30),
        (1262, pc(11.25, -5.48, 1.57), pc(11.25, -5.30, 1.32), 35),
        (1300, pc(11.25, -5.415, 1.485), pc(11.25, -5.30, 1.32), 44),
        (1335, pc(7.0, -7.8, 3.0), pc(0, 3, 2.5), 22),
        (1395, pc(1.0, -7.0, 3.2), pc(0, 3, 2.5), 22),
        (1425, pc(0, -12, 4.0), pc(0, -60, 2.0), 22),
        (1450, (-3000, 6200, 1400), (-600, 1500, 0), 24),
        (1490, bk(0, -260, 420), bk(0, 10, 0), 24),
        (1520, bk(8.0, -9.0, 3.2), bk(9.0, 3.6, 0.4), 24),
        (1548, bk(1.0, -4.6, 1.25), bk(1.0, 6.0, -0.35), 18),
        (1655, bk(1.3, -5.4, 1.45), bk(1.0, 6.0, -0.3), 18),
        (1720, OPEN[0], OPEN[1], 24),
        (1860, (-300, -2200, 1900), (300, 1500, 0), 24),
        (1935, (10400, -10300, 1500), CM + (0,), 24),
        (1990, cm(170, -190, 80), cm(0, 0, 2), 26),
        (2036, cm(120, -140, 58), cm(0, 0, 1.5), 26),
        (2090, (7600, -7200, 1300), (1500, -400, 0), 24),
        (2175, OPEN[0], OPEN[1], 24),
        (NF - 1, (-280, -1300, 830), (40, 760, 0), 24),
    ]
    for f, p, t, lens in K:
        cam.location = p; cam.keyframe_insert("location", frame=f)
        tgt.location = (t[0], t[1], t[2] if len(t) > 2 else 0.0); tgt.keyframe_insert("location", frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)
    for idb in (cam, tgt, cam.data):
        for fc in C.fcurves(idb):
            for k in fc.keyframe_points:
                k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"


def build(shot=None):
    sc = bpy.context.scene
    world_light()
    sc.view_settings.exposure = -0.55
    cam = C.camera("Cam", lens=24)
    tgt = bpy.data.objects.new("CamTarget", None); J.link(tgt)
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    camera_path(cam, tgt)
    def mem(tag):
        try:
            rss = int(open("/proc/self/status").read().split("VmRSS:")[1].split()[0]) / 1e6
            print(f"MEM {tag}: {rss:.1f} GB", flush=True)
        except Exception:
            pass
    d = build_city(); mem("city")
    flood_domes(d, cam); del d; mem("domes")
    want = built
    if want("kp"):
        set_kampung_pulo(); mem("kp")
    if want("waduk"):
        set_waduk(); mem("waduk")
    if want("pump"):
        set_pump(); mem("pump")
    if want("bk"):
        set_balai_kota(); mem("bk")
    if want("cm"):
        set_cipinang(); mem("cm")
    bpy.data.collections["treelib"].hide_render = True
    for ob in bpy.data.objects:                 # people/hijab smoothing: level 1 is enough at these distances
        for md in ob.modifiers:
            if md.type == "SUBSURF" and md.render_levels > 1:
                md.render_levels = 1
    return cam


def istana_photo(o):
    """phone photo for the pump-house scene: street near the Istana in Feb 2015 with brown flood water (rendered from
    this same world, then shown on the operator's phone screen)."""
    sc = bpy.context.scene
    m = bpy.data.materials["floodwater"]
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=420.0)
    me = bpy.data.meshes.new("ist_flood"); bm.to_mesh(me); bm.free()
    fl = J.link(bpy.data.objects.new("ist_flood", me)); fl.data.materials.append(m)
    fl.location = (IST[0], IST[1] - 30, 0.5)
    cam = bpy.data.objects["Cam"]
    cam.animation_data_clear(); cam.data.animation_data_clear()
    cam.constraints.clear()
    # Istana Merdeka (faces south onto Jl. Medan Merdeka Utara): white front, six-column portico with pediment
    bld = bpy.data.objects.get("bld")
    if bld:
        bm = bmesh.new(); bm.from_mesh(bld.data); bm.faces.ensure_lookup_table()
        dead = [f for f in bm.faces if (f.calc_center_median().xy - mathutils.Vector(IST)).length < 75]
        bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(bld.data); bm.free()
    wall = J.flat("ist_wall", (204, 200, 190), 0.6); win = J.flat("ist_win", (40, 46, 50), 0.2)
    fy = IST[1] - 18.0; x0 = IST[0]
    J.box("ist_body", (x0, fy + 10, 5.5), (58, 20, 11), wall)
    J.box("ist_cornice", (x0, fy + 10, 11.2), (59, 21, 0.5), wall)
    for k in range(-12, 13):
        if abs(k) > 3:
            for zz in (2.5, 7.2):
                J.box("ist_w", (x0 + k * 2.2, fy - 0.03, zz), (1.1, 0.08, 2.4), win)
    J.box("ist_porch", (x0, fy - 5, 0.6), (20, 10, 1.2), wall)
    for k in range(6):
        J.cyl("ist_col", (x0 - 7.5 + 3.0 * k, fy - 9.0, 6.0), 0.5, 9.6, wall, 24)
    J.box("ist_ent", (x0, fy - 5, 11.3), (20.5, 10.5, 1.2), wall)
    bm = bmesh.new()
    a_ = [bm.verts.new((x0 + sx * 10.3, fy - 10.2, 11.9)) for sx in (-1, 1)]; t_ = bm.verts.new((x0, fy - 10.2, 15.0))
    b_ = [bm.verts.new((x0 + sx * 10.3, fy + 0.2, 11.9)) for sx in (-1, 1)]; u_ = bm.verts.new((x0, fy + 0.2, 15.0))
    bm.faces.new((a_[0], a_[1], t_)); bm.faces.new((b_[1], b_[0], u_)); bm.faces.new((a_[0], t_, u_, b_[0])); bm.faces.new((t_, a_[1], b_[1], u_))
    me2 = bpy.data.meshes.new("ist_ped"); bm.to_mesh(me2); bm.free()
    J.link(bpy.data.objects.new("ist_ped", me2)).data.materials.append(wall)
    J.box("ist_roof", (x0, fy + 10, 12.6), (56, 18, 1.6), J.flat("ist_roofm", (70, 66, 62), 0.7))
    J.box("ist_door", (x0, fy - 0.05, 2.8), (2.6, 0.1, 4.2), J.flat("ist_doorm", (70, 50, 34), 0.5))
    J.box("ist_lawn", (x0, fy - 30, 0.12), (120, 40, 0.06), J.flat("ist_grass", (70, 96, 50), 0.9))
    fence = J.flat("ist_fence", (30, 32, 30), 0.4, metal=0.5)
    for k in range(-240, 241):
        J.box("ist_bar", (x0 + k * 0.25, fy - 50, 1.2), (0.03, 0.03, 2.2), fence)
    J.box("ist_ftop", (x0, fy - 50, 2.3), (120, 0.05, 0.05), fence)
    J.cyl("ist_pole", (x0, fy - 32, 9.0), 0.08, 18.0, J.flat("ist_polem", (180, 178, 170), 0.4), 12)
    J.box("ist_flag_r", (x0 + 1.6, fy - 32, 16.9), (3.0, 0.02, 1.0), J.flat("flag_red", (176, 24, 28), 0.7))
    J.box("ist_flag_w", (x0 + 1.6, fy - 32, 15.9), (3.0, 0.02, 1.0), J.flat("flag_white", (206, 204, 198), 0.7))
    cp = mathutils.Vector((x0 + 14.0, fy - 88.0, 2.6)); tg = mathutils.Vector((x0 - 2.0, fy, 6.5))
    cam.location = cp; cam.rotation_euler = (tg - cp).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 26
    for t in [o for o in bpy.data.objects if o.name.startswith("trees") and o.type == "MESH"]:   # no canopy right at the lens
        bm = bmesh.new(); bm.from_mesh(t.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mathutils.Vector((v.co.x, v.co.y)) - cp.xy).length < 150], context="VERTS")
        bm.to_mesh(t.data); bm.free()
    sc.frame_set(1200)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1560, 100
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
    sc.render.filepath = os.path.join(DATA, "istana_flood.jpg")
    bpy.ops.render.render(write_still=True)
