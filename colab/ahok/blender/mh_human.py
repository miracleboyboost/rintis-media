"""Realistic human figures from MakeHuman CC0 DATA (base mesh, macro targets, default rig + weights).

Only data files from the MPFB2 checkout are read (no MPFB code is imported or executed).
build_person(...) returns (armature, [mesh objects]).
Coordinates: MakeHuman decimetres, y-up, z-forward  ->  Blender metres, z-up, -y forward.
"""
import bpy, bmesh, json, gzip, math, os
import numpy as np
from mathutils import Vector, Matrix

_LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "mh")
MH = os.environ.get("MH_DATA", _LOCAL if os.path.exists(_LOCAL) else "/home/user/makehumancommunity/mpfb2/src/mpfb/data")
_CACHE = {}


def _conv(a):
    a = np.asarray(a, dtype=np.float64)
    return np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1) * 0.1


def load_base():
    if "base" in _CACHE:
        return _CACHE["base"]
    V, VT, F, FT, FG = [], [], [], [], []
    g = "body"
    with open(f"{MH}/3dobjs/base.obj") as fh:
        for ln in fh:
            if ln.startswith("v "):
                V.append([float(x) for x in ln.split()[1:4]])
            elif ln.startswith("vt "):
                VT.append([float(x) for x in ln.split()[1:3]])
            elif ln.startswith("g "):
                g = ln.split()[1].strip()
            elif ln.startswith("f "):
                vs, ts = [], []
                for tok in ln.split()[1:]:
                    p = tok.split("/")
                    vs.append(int(p[0]) - 1)
                    ts.append(int(p[1]) - 1 if len(p) > 1 and p[1] else -1)
                F.append(vs); FT.append(ts); FG.append(g)
    groups = json.load(open(f"{MH}/mesh_metadata/basemesh_vertex_groups.json"))
    vg = {}
    for k, rngs in groups.items():
        idx = []
        for a, b in rngs:
            idx.extend(range(a, b + 1))
        vg[k] = np.array(idx, dtype=np.int64)
    _CACHE["base"] = (np.array(V), np.array(VT), F, FT, FG, vg)
    return _CACHE["base"]


def load_target(rel):
    key = "t:" + rel
    if key in _CACHE:
        return _CACHE[key]
    idx, d = [], []
    with gzip.open(f"{MH}/targets/{rel}", "rt") as fh:
        for ln in fh:
            if not ln.strip() or ln[0] == "#":
                continue
            p = ln.split()
            idx.append(int(p[0])); d.append([float(p[1]), float(p[2]), float(p[3])])
    _CACHE[key] = (np.array(idx, dtype=np.int64), np.array(d, dtype=np.float64).reshape(-1, 3))
    return _CACHE[key]


def _two(v, lo, hi, cut=0.5):
    """weights for a macro slider split at `cut` into (low, avg, high)."""
    if v < cut:
        t = v / cut
        return {lo: 1 - t, "average": t}
    t = (v - cut) / (1 - cut)
    return {"average": 1 - t, hi: t}


def morph(gender=1.0, age_years=50, race=None, muscle=0.5, weight=0.5):
    V, *_ = load_base()
    co = V.copy()
    race = race or {"asian": 1.0}
    gw = {"female": 1 - gender, "male": gender}
    a = 0.5 + 0.5 * max(0.0, min(1.0, (age_years - 25) / 65.0))
    aw = {"young": 1 - (a - 0.5) / 0.5, "old": (a - 0.5) / 0.5}
    mw = {("averagemuscle" if k == "average" else k): w for k, w in _two(muscle, "minmuscle", "maxmuscle").items()}
    ww = {("averageweight" if k == "average" else k): w for k, w in _two(weight, "minweight", "maxweight").items()}
    for gk, gv in gw.items():
        for ak, av in aw.items():
            if gv * av < 1e-4:
                continue
            for mk, mv in mw.items():
                for wk, wv in ww.items():
                    w = gv * av * mv * wv
                    if w < 1e-4:
                        continue
                    i, d = load_target(f"macrodetails/universal-{gk}-{ak}-{mk}-{wk}.target.gz")
                    co[i] += w * d
            for rk, rv in race.items():
                w = gv * av * rv
                if w > 1e-4:
                    i, d = load_target(f"macrodetails/{rk}-{gk}-{ak}.target.gz")
                    co[i] += w * d
    return co


def _mat(name, color, rough=0.5, sss=0.0, metal=0.0, spec=0.5, bump=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if sss > 0:
        try:
            b.inputs["Subsurface Weight"].default_value = sss
            b.inputs["Subsurface Radius"].default_value = (0.9, 0.45, 0.3)
            b.inputs["Subsurface Scale"].default_value = 0.012
        except KeyError:
            pass
    if bump:
        scale, strength, dist = bump
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 8.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = strength
        bp.inputs["Distance"].default_value = dist
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def skin_mat(tone):
    """tone: linear RGB. Skin with SSS, pore bump, darker lips/brows via MH masks if present."""
    name = "skin_%.3f_%.3f_%.3f" % tone
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = _mat(name, tone, rough=0.56, sss=0.15, spec=0.38, bump=(420.0, 0.18, 0.0006))
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tcv = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 28.0; nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tcv.outputs["Object"], nz.inputs["Vector"])
    vary = nt.nodes.new("ShaderNodeMix"); vary.data_type = "RGBA"
    vary.inputs["A"].default_value = (tone[0] * 0.92, tone[1] * 0.88, tone[2] * 0.86, 1)
    vary.inputs["B"].default_value = (tone[0] * 1.06, tone[1] * 0.98, tone[2] * 0.95, 1)
    nt.links.new(nz.outputs["Fac"], vary.inputs["Factor"])
    nt.links.new(vary.outputs["Result"], b.inputs["Base Color"])
    # lips mask (MakeHuman UV)
    lips = f"{MH}/textures/mpfb_lips.jpg"
    if os.path.exists(lips):
        im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(lips, check_existing=True)
        im.image.colorspace_settings.name = "Non-Color"
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(vary.outputs["Result"], mix.inputs["A"])
        mix.inputs["B"].default_value = (tone[0] * 0.72, tone[1] * 0.5, tone[2] * 0.48, 1)
        nt.links.new(im.outputs["Color"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def _bone_pos(spec, co, vg):
    s = spec["strategy"]
    if s == "CUBE":
        return co[vg[spec["cube_name"]]].mean(0)
    if s == "VERTEX":
        return co[spec["vertex_index"]]
    if s == "MEAN":
        return co[spec["vertex_indices"]].mean(0)
    return _conv(spec["default_position"])  # unlikely


def build_person(name, *, age=50, weight=0.5, muscle=0.5, gender=1.0, race=None, tone=(0.33, 0.19, 0.12),
                 height=1.68, outfit="suit", suit_color=(0.035, 0.035, 0.04), shirt_color=(0.62, 0.61, 0.58),
                 trouser_color=None, hair="black", peci=False, glasses=False, tie=True, location=(0, 0, 0), rot_z=0.0,
                 collection=None, cap=None):
    V, VT, F, FT, FG, vg = load_base()
    co = _conv(morph(gender, age, race, muscle, weight))
    body_idx = vg["body"]
    zmin = co[body_idx, 2].min()
    co[:, 2] -= zmin
    s = height / co[body_idx, 2].max()
    co *= s

    col = collection or bpy.context.scene.collection
    rig_def = json.load(open(f"{MH}/rigs/standard/rig.default.json"))
    W = json.load(open(f"{MH}/rigs/standard/weights.default.json"))["weights"]

    arm_d = bpy.data.armatures.new(name + "_rig")
    arm = bpy.data.objects.new(name + "_rig", arm_d)
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bn, bd in rig_def.items():
        eb = arm_d.edit_bones.new(bn)
        eb.head = Vector(_bone_pos(bd["head"], co, vg))
        eb.tail = Vector(_bone_pos(bd["tail"], co, vg))
        if (eb.tail - eb.head).length < 1e-4:
            eb.tail = eb.head + Vector((0, 0, 0.01))
        eb.roll = bd.get("roll", 0.0)
    for bn, bd in rig_def.items():
        if bd.get("parent"):
            arm_d.edit_bones[bn].parent = arm_d.edit_bones[bd["parent"]]
            arm_d.edit_bones[bn].use_connect = bool(bd.get("use_connect", False))
    bpy.ops.object.mode_set(mode="OBJECT")

    vw = {}  # vert -> list of (bone, w)
    for bn, lst in W.items():
        for vi, w in lst:
            vw.setdefault(vi, []).append((bn, w))

    def make_part(pname, face_ids, mat, offset=0.0, solid=0.0, subsurf=1, smooth=True, deform=None):
        used = sorted({v for fi in face_ids for v in F[fi]})
        remap = {v: i for i, v in enumerate(used)}
        me = bpy.data.meshes.new(pname)
        me.from_pydata([tuple(co[v]) for v in used], [], [[remap[v] for v in F[fi]] for fi in face_ids])
        uvl = me.uv_layers.new(name="UVMap")
        k = 0
        for fi in face_ids:
            for t in FT[fi]:
                uvl.data[k].uv = VT[t] if t >= 0 else (0, 0)
                k += 1
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(pname, me)
        col.objects.link(ob)
        ob.data.materials.append(mat)
        groups = {}
        for v in used:
            for bn, w in vw.get(v, []):
                if bn not in groups:
                    groups[bn] = ob.vertex_groups.new(name=bn)
                groups[bn].add([remap[v]], w, "REPLACE")
        me.update()
        if deform:
            deform(me, used)
        if offset:
            nrm = [v.normal.copy() for v in me.vertices]
            for vtx, nn in zip(me.vertices, nrm):
                vtx.co += nn * offset
        if subsurf:
            sm = ob.modifiers.new("sub", "SUBSURF"); sm.levels = subsurf; sm.render_levels = subsurf
        if solid:
            so = ob.modifiers.new("sol", "SOLIDIFY"); so.thickness = solid; so.offset = 1.0
        am = ob.modifiers.new("arm", "ARMATURE"); am.object = arm
        # armature must run first
        while ob.modifiers[0].name != "arm":
            bpy.ops.object.select_all(action="DESELECT")
            with bpy.context.temp_override(object=ob):
                bpy.ops.object.modifier_move_up(modifier="arm")
        ob.parent = arm
        return ob

    # dominant bone per vertex (for clothing segmentation)
    def dom(v):
        l = vw.get(v)
        return max(l, key=lambda x: x[1])[0] if l else ""

    parts = []
    skin = skin_mat(tone)
    body_faces = [i for i, g in enumerate(FG) if g == "body"]
    parts.append(make_part(name + "_body", body_faces, skin, subsurf=1))

    # eyes
    eye_w = _mat("eye_white", (0.62, 0.59, 0.55), rough=0.08, spec=0.6)
    iris = _mat("eye_iris", (0.06, 0.03, 0.014), rough=0.05, spec=0.7)
    pupil = _mat("eye_pupil", (0.004, 0.003, 0.003), rough=0.05, spec=0.7)
    for side in ("l", "r"):
        fids = [i for i, g in enumerate(FG) if g == f"helper-{side}-eye"]
        if fids:
            ob = make_part(f"{name}_eye_{side}", fids, eye_w, subsurf=1)
            ob.data.materials.append(iris); ob.data.materials.append(pupil)
            # subdivide so the iris cap is round, then assign by depth
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True, smooth=1.0)
            bm.to_mesh(ob.data); bm.free()
            ys = np.array([v.co.y for v in ob.data.vertices])
            depth = ys.max() - ys.min()
            for p in ob.data.polygons:
                cy = p.center.y
                p.material_index = 2 if cy < ys.min() + depth * 0.025 else (1 if cy < ys.min() + depth * 0.075 else 0)
            parts.append(ob)
    lash = _mat("lash", (0.01, 0.008, 0.007), rough=0.6)
    lf = [i for i, g in enumerate(FG) if "eyelashes" in g]
    if lf:
        parts.append(make_part(name + "_lashes", lf, lash, subsurf=0))
    _eyeL, _eyeR = co[vg["joint-l-eye"]].mean(0), co[vg["joint-r-eye"]].mean(0)
    _ez, _ey = (_eyeL[2] + _eyeR[2]) / 2, (_eyeL[1] + _eyeR[1]) / 2
    _hx = abs(_eyeL[0])
    bf = []
    for fi in body_faces:
        vs = F[fi]
        c = co[vs].mean(0)
        ax_ = abs(c[0])
        if c[1] > _ey or ax_ < _hx * 0.35 or ax_ > _hx * 1.85:
            continue
        u = (ax_ - _hx) / (_hx * 0.8)
        zc_ = _ez + 0.021 + 0.005 * (1 - u * u) - 0.003 * max(0, u)
        if abs(c[2] - zc_) < 0.0042 * (1.0 if u < 0.6 else 0.7):
            bf.append(fi)
    if bf:
        bcol = {"black": (0.022, 0.016, 0.012), "grey": (0.12, 0.115, 0.11), "salt": (0.05, 0.047, 0.045)}.get(hair or "black")
        bm_ = _mat("brow_" + (hair or "black"), bcol, rough=0.7, spec=0.3, bump=(3000.0, 0.6, 0.0006))
        parts.append(make_part(name + "_brows", bf, bm_, offset=0.0012, subsurf=1))

    # ---------- measurements ----------
    eyeL, eyeR = co[vg["joint-l-eye"]].mean(0), co[vg["joint-r-eye"]].mean(0)
    eye_z, eye_y = (eyeL[2] + eyeR[2]) / 2, (eyeL[1] + eyeR[1]) / 2
    H_ = co[body_idx, 2].max()
    headv = np.array([v for v in body_idx if dom(v) == "head"])
    hc = co[headv]

    def add_rigid(pname, verts_faces, mat, bone="head", smooth=True, mods=()):
        verts, faces = verts_faces
        me = bpy.data.meshes.new(pname); me.from_pydata(verts, [], faces)
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(pname, me); col.objects.link(ob)
        ob.data.materials.append(mat)
        g = ob.vertex_groups.new(name=bone); g.add(list(range(len(verts))), 1.0, "REPLACE")
        for mt, kw in mods:
            m = ob.modifiers.new(mt.lower(), mt)
            for k, v in kw.items():
                setattr(m, k, v)
        am = ob.modifiers.new("arm", "ARMATURE"); am.object = arm
        ob.parent = arm
        return ob

    # ---------- hair (scalp shell from body faces) ----------
    if hair:
        hcol = {"black": (0.010, 0.009, 0.008), "grey": (0.20, 0.195, 0.185), "salt": (0.09, 0.087, 0.083)}[hair]
        hm = bpy.data.materials.get("hair2_" + hair)
        if hm is None:
            hm = _mat("hair2_" + hair, hcol, rough=0.45, spec=0.5)
            nt = hm.node_tree; bsdf = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
            # combed-back strands: stretched noise along the front-back axis drives bump + a little colour variation
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (900.0, 60.0, 900.0)
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Detail"].default_value = 4
            nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.0015
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
            cm = nt.nodes.new("ShaderNodeMix"); cm.data_type = "RGBA"
            cm.inputs["A"].default_value = (*[c * 0.6 for c in hcol], 1); cm.inputs["B"].default_value = (*[c * 1.5 for c in hcol], 1)
            nt.links.new(nz.outputs["Fac"], cm.inputs["Factor"]); nt.links.new(cm.outputs["Result"], bsdf.inputs["Base Color"])
            # soft hairline: per-vertex mask (+ fine noise) blends to transparent
            at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "hmask"
            n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 900.0
            nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
            mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY_ADD"
            nt.links.new(n2.outputs["Fac"], mm.inputs[0]); mm.inputs[1].default_value = 0.5
            nt.links.new(at.outputs["Fac"], mm.inputs[2])
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 0.9
            nt.links.new(mm.outputs[0], mr.inputs["Value"])
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            ms = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(mr.outputs["Result"], ms.inputs["Fac"]); nt.links.new(tr.outputs[0], ms.inputs[1])
            nt.links.new(bsdf.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs["Surface"])
        def hline(c):
            """signed height of vertex above the hairline (m): front hairline ~5 cm above the eyes, receding temples,
            down to the nape at the back; ears kept clear."""
            x, y, z = abs(c[0]) , c[1] - eye_y, c[2] - eye_z
            front = 0.052 + 0.010 * min(1.0, (x / 0.055) ** 2)
            t = max(0.0, min(1.0, (y - 0.035) / 0.09))
            line = front * (1 - t) + (-0.065) * t
            sgn = z - line
            # ears and just in front of them stay bare
            if x > 0.060 and -0.045 < z < 0.028 and 0.02 < y < 0.115:
                sgn = min(sgn, (0.028 - z) * -1 if z > 0.028 else -0.01)
            if x > 0.055 and z < 0.03 and y < 0.06:
                sgn = min(sgn, -0.01)
            return sgn
        sf = []
        for fi in body_faces:
            vs = F[fi]
            if any(dom(v) != "head" for v in vs):
                continue
            c = co[vs].mean(0)
            if c[2] > eye_z - 0.09 and c[1] > eye_y - 0.02 and max(hline(co[v]) for v in vs) > -0.012:
                sf.append(fi)
        hob = make_part(name + "_hair", sf, hm, offset=0.0, subsurf=1)
        me = hob.data
        used = sorted({v for fi in sf for v in F[fi]})
        hmk = me.attributes.new("hmask", "FLOAT", "POINT")
        nrm = [v.normal.copy() for v in me.vertices]
        for i, v in enumerate(used):
            sg = hline(co[v])
            m_ = max(0.0, min(1.0, (sg + 0.004) / 0.012))
            hmk.data[i].value = m_
            # volume: thicker on top, thin at the edges
            top = max(0.0, min(1.0, (co[v][2] - eye_z - 0.03) / 0.08))
            me.vertices[i].co += nrm[i] * (0.003 + 0.007 * top * m_)
        so = hob.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.003; so.offset = -1
        parts.append(hob)

    # ---------- clothing (tights shell, loosened) ----------
    B = arm_d.bones
    def bh(n): return np.array(B[n].head_local)
    def bt(n): return np.array(B[n].tail_local)
    tf = [i for i, g in enumerate(FG) if g == "helper-tights"]
    waist_z = 0.585 * H_
    hem_z = 0.50 * H_ if outfit == "suit" else 0.545 * H_
    up_b = ("spine", "clavicle", "shoulder", "upperarm", "lowerarm", "breast", "neck")
    shirt_f, pants_f, shoe_f = [], [], []
    for fi in tf:
        vs = F[fi]
        bones = [dom(v) for v in vs]
        zc = co[vs, 2].mean()
        if any(b.startswith(("foot", "toe")) for b in bones):
            shoe_f.append(fi); continue
        if all(b.startswith(("wrist", "finger", "metacarpal")) for b in bones):
            continue
        isarm = any(b.startswith(("upperarm", "lowerarm", "wrist")) for b in bones)
        if outfit == "checked":
            # open-necked shirt: nothing above the collar line, small V at the front
            nz_ = bh("neck01")[2]
            cc = co[vs].mean(0)
            dz = nz_ - cc[2]
            if dz < -0.005:
                continue
            if cc[1] < 0.0 and dz < 0.11 and abs(cc[0]) < 0.045 * (1 - max(0.0, dz) / 0.11) + 0.006:
                continue
        if isarm or (zc > waist_z and any(b.startswith(up_b) for b in bones)) or (zc > waist_z and not any(b.startswith(("upperleg", "lowerleg")) for b in bones)):
            shirt_f.append(fi)
        else:
            pants_f.append(fi)
            if zc > hem_z and not any(b.startswith("lowerleg") for b in bones):
                shirt_f.append(fi)

    def poly_axis(pts, p):
        best, bd = None, 1e9
        for a, b in zip(pts[:-1], pts[1:]):
            ab = b - a; t = max(0.0, min(1.0, np.dot(p - a, ab) / np.dot(ab, ab)))
            q = a + t * ab; d = np.linalg.norm(p - q)
            if d < bd:
                bd, best = d, (q, t, a, b)
        return best

    legs = {s: [bh("upperleg01." + s), bh("lowerleg01." + s), bh("foot." + s)] for s in "LR"}
    arms = {s: [bh("upperarm01." + s), bh("lowerarm01." + s), bh("wrist." + s)] for s in "LR"}

    def loosen(kind):
        def f(me, used):
            for i, v in enumerate(used):
                p = np.array(me.vertices[i].co)
                d = dom(v)
                side = "L" if d.endswith(".L") else ("R" if d.endswith(".R") else None)
                if side and d.startswith(("upperleg", "lowerleg")) and kind == "pants":
                    pts = legs[side]
                    q = pts[0] + (pts[1] - pts[0]) * 0 
                    # axis point at this height (vertical legs)
                    z = p[2]
                    if z >= pts[1][2]:
                        t = (z - pts[1][2]) / max(1e-4, pts[0][2] - pts[1][2]); ax = pts[1] + (pts[0] - pts[1]) * t
                        rmin = 0.070 + 0.02 * t
                    else:
                        t = (z - pts[2][2]) / max(1e-4, pts[1][2] - pts[2][2]); ax = pts[2] + (pts[1] - pts[2]) * t
                        rmin = 0.085 - 0.012 * t
                    r = p[:2] - ax[:2]; rl = np.linalg.norm(r) + 1e-6
                    nr = max(rl + 0.010, rmin)
                    p[:2] = ax[:2] + r / rl * nr
                elif side and d.startswith(("upperarm", "lowerarm", "wrist")) and kind == "top":
                    q, t, a, b = poly_axis(arms[side], p)
                    r = p - q; rl = np.linalg.norm(r) + 1e-6
                    rmin = 0.050 if b is arms[side][2] else 0.056
                    nr = max(rl + (0.014 if outfit == "suit" else 0.011), rmin)
                    p = q + r / rl * nr
                else:
                    n = np.array(me.vertices[i].normal)
                    off = (0.016 if outfit == "suit" else 0.013) if kind == "top" else 0.012
                    if kind == "top" and p[2] < waist_z:
                        off += 0.010
                    p = p + n * off
                me.vertices[i].co = p
        return f

    top_col = suit_color if outfit == "suit" else shirt_color
    if outfit == "checked":
        cloth_top = checked_mat(name + "_top", shirt_color)
    else:
        cloth_top = _mat(f"{name}_top", top_col, rough=0.82, spec=0.25, bump=(700.0, 0.25, 0.0008))
    cloth_bot = _mat(f"{name}_bot", trouser_color or (suit_color if outfit == "suit" else (0.035, 0.035, 0.04)),
                     rough=0.82, spec=0.25, bump=(700.0, 0.25, 0.0008))
    shoe_m = _mat("shoe_black", (0.012, 0.011, 0.01), rough=0.28, spec=0.6)
    top = make_part(name + "_top", shirt_f, cloth_top, subsurf=1, deform=loosen("top"))
    bot = make_part(name + "_bottom", pants_f, cloth_bot, subsurf=1, deform=loosen("pants"))
    sh = make_part(name + "_shoes", shoe_f, shoe_m, offset=0.008, subsurf=1)
    parts += [top, bot, sh]

    # shirt V + tie for suits / button line for tunics (material zones on jacket front)
    if outfit in ("suit", "tunic"):
        shirt_m = _mat(name + "_shirt", shirt_color, rough=0.7, spec=0.3)
        top.data.materials.append(shirt_m)
        tie_m = _mat(name + "_tie", (0.05, 0.02, 0.02), rough=0.5, spec=0.4)
        top.data.materials.append(tie_m)
        neck_z = bh("neck01")[2]
        zone = top.data.color_attributes.new("zone", "FLOAT_COLOR", "POINT")
        for v in top.data.vertices:
            c = v.co
            sh_, ti_ = 0.0, 0.0
            if c[1] < 0.03 and outfit == "suit":
                dz = neck_z - c[2]
                if -0.02 < dz < 0.25:
                    w = 0.072 * (1 - max(0.0, dz) / 0.25) + 0.004
                    sh_ = max(0.0, min(1.0, (w - abs(c[0])) / 0.010))
                    if tie and dz > 0.03:
                        ti_ = max(0.0, min(1.0, (0.021 - abs(c[0])) / 0.005)) * min(1.0, (dz - 0.03) / 0.01)
            zone.data[v.index].color = (sh_, ti_, 0, 1)
        nt = cloth_top.node_tree; bsdf = nt.nodes["Principled BSDF"]
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "zone"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(at.outputs["Color"], sep.inputs["Color"])
        m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"
        m1.inputs["A"].default_value = (*top_col, 1); m1.inputs["B"].default_value = (*shirt_color, 1)
        nt.links.new(sep.outputs["Red"], m1.inputs["Factor"])
        m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"
        m2.inputs["B"].default_value = (0.06, 0.018, 0.016, 1)
        nt.links.new(m1.outputs["Result"], m2.inputs["A"]); nt.links.new(sep.outputs["Green"], m2.inputs["Factor"])
        nt.links.new(m2.outputs["Result"], bsdf.inputs["Base Color"])
        # buttons
        bmat = _mat("button", (0.03, 0.025, 0.02) if outfit == "suit" else (0.25, 0.22, 0.16), rough=0.35, spec=0.6)
        front = [v for v in top.data.vertices if abs(v.co[0]) < 0.006]
        zs = [neck_z - 0.30, neck_z - 0.40] if outfit == "suit" else [neck_z - 0.05 - 0.085 * k for k in range(5)]
        for k, zb in enumerate(zs):
            cand = min(front, key=lambda v: abs(v.co[2] - zb) + (1 if v.co[1] > 0 else 0)) if front else None
            if cand is None:
                continue
            loc = cand.co + cand.normal * 0.003
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.009)
            bmesh.ops.scale(bm, vec=(1, 0.45, 1), verts=bm.verts)
            bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
            me = bpy.data.meshes.new("btn"); bm.to_mesh(me); bm.free()
            bo = bpy.data.objects.new(f"{name}_btn{k}", me); col.objects.link(bo); bo.data.materials.append(bmat)
            g = bo.vertex_groups.new(name="spine03"); g.add(list(range(len(me.vertices))), 1.0, "REPLACE")
            am = bo.modifiers.new("arm", "ARMATURE"); am.object = arm; bo.parent = arm
            parts.append(bo)
        # shirt collar band
        cf = []
        for fi in body_faces:
            vs = F[fi]; c = co[vs].mean(0)
            if neck_z - 0.01 < c[2] < neck_z + 0.045 and all(dom(v).startswith(("neck", "spine05", "clavicle", "head")) for v in vs):
                cf.append(fi)
        collar_m = shirt_m if outfit == "suit" else cloth_top
        cob = make_part(name + "_collar", cf, collar_m, offset=0.006, subsurf=1)
        so = cob.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.003
        parts.append(cob)
    if outfit == "checked":
        # turned-down shirt collar around the back and sides of the neck, open at the front
        neck_z = bh("neck01")[2]
        cf = []
        for fi in body_faces:
            vs = F[fi]; c = co[vs].mean(0)
            if neck_z - 0.025 < c[2] < neck_z + 0.03 and all(dom(v).startswith(("neck", "spine05", "clavicle", "head")) for v in vs):
                if c[1] < 0 and abs(c[0]) < 0.03:
                    continue
                cf.append(fi)
        cob = make_part(name + "_collar", cf, cloth_top, offset=0.014, subsurf=1)
        so = cob.modifiers.new("sol", "SOLIDIFY"); so.thickness = 0.004
        parts.append(cob)

    # ---------- peci ----------
    skull = hc[(hc[:, 2] > eye_z + 0.05) & (hc[:, 2] < eye_z + 0.075)]
    if peci and len(skull):
        cx, cy = skull[:, 0].mean(), (skull[:, 1].max() + skull[:, 1].min()) / 2
        rx = (skull[:, 0].max() - skull[:, 0].min()) / 2 + 0.005
        ry = (skull[:, 1].max() - skull[:, 1].min()) / 2 + 0.005
        z0 = eye_z + 0.040; hgt = 0.086
        n = 64; verts, faces = [], []
        rings = [(0.0, 1.0), (0.6, 0.995), (0.92, 0.975), (1.0, 0.93)]
        for zf, sc_ in rings:
            for k in range(n):
                a = 2 * math.pi * k / n
                # back of peci a bit lower than front (tilt)
                tilt = -0.012 * math.sin(a) if zf == 0 else 0.0
                verts.append((cx + rx * sc_ * math.cos(a), cy + ry * sc_ * math.sin(a), z0 + hgt * zf + tilt))
        for r in range(len(rings) - 1):
            for k in range(n):
                a, b = r * n + k, r * n + (k + 1) % n
                faces.append((a, b, b + n, a + n))
        ci = len(verts); verts.append((cx, cy, z0 + hgt + 0.004))
        top0 = (len(rings) - 1) * n
        for k in range(n):
            faces.append((top0 + k, top0 + (k + 1) % n, ci))
        pm = _mat("peci_velvet", (0.009, 0.008, 0.008), rough=0.95, spec=0.15, bump=(2500.0, 0.25, 0.0003))
        pc = add_rigid(name + "_peci", (verts, faces), pm,
                       mods=(("SOLIDIFY", {"thickness": 0.003}), ("SUBSURF", {"levels": 1, "render_levels": 2})))
        parts.append(pc)

    # ---------- baseball cap (e.g. PPSU orange) ----------
    if cap is not None and len(skull):
        cx, cy = skull[:, 0].mean(), (skull[:, 1].max() + skull[:, 1].min()) / 2
        rx = (skull[:, 0].max() - skull[:, 0].min()) / 2 + 0.008
        ry = (skull[:, 1].max() - skull[:, 1].min()) / 2 + 0.008
        z0 = eye_z + 0.030
        n = 48; verts, faces = [], []
        rings = [(0.0, 1.0), (0.35, 0.97), (0.65, 0.86), (0.85, 0.62), (0.97, 0.3)]
        for zf, sc_ in rings:
            for k in range(n):
                a = 2 * math.pi * k / n
                verts.append((cx + rx * sc_ * math.cos(a), cy + ry * sc_ * math.sin(a), z0 + 0.085 * zf))
        for r in range(len(rings) - 1):
            for k in range(n):
                a, b = r * n + k, r * n + (k + 1) % n
                faces.append((a, b, b + n, a + n))
        ci = len(verts); verts.append((cx, cy, z0 + 0.088))
        top0 = (len(rings) - 1) * n
        for k in range(n):
            faces.append((top0 + k, top0 + (k + 1) % n, ci))
        # brim: half-ellipse in front, slightly drooping
        b0 = len(verts); m = 16
        for k in range(m + 1):
            a = math.pi + math.pi * k / m
            ex, ey = math.cos(a), math.sin(a)
            verts.append((cx + rx * 0.98 * ex, cy + ry * 0.98 * ey, z0 + 0.004))
            verts.append((cx + rx * 1.02 * ex, cy + (ry + 0.075 * abs(ey)) * ey, z0 - 0.012 * abs(ey)))
        for k in range(m):
            i0 = b0 + 2 * k
            faces.append((i0, i0 + 2, i0 + 3, i0 + 1))
        cm = _mat("cap_cloth", cap, rough=0.85, spec=0.2, bump=(900.0, 0.2, 0.0004))
        cp = add_rigid(name + "_cap", (verts, faces), cm, mods=(("SOLIDIFY", {"thickness": 0.004}), ("SUBSURF", {"levels": 1, "render_levels": 2})))
        parts.append(cp)

    # ---------- glasses ----------
    if glasses:
        gm = _mat("glasses_frame", (0.015, 0.013, 0.012), rough=0.3, spec=0.6)
        verts, edges = [], []
        for e in (eyeL, eyeR):
            base = len(verts)
            for k in range(36):
                a_ = 2 * math.pi * k / 36
                verts.append((e[0] + 0.0265 * math.cos(a_), e[1] - 0.026, e[2] - 0.003 + 0.0205 * math.sin(a_)))
                edges.append((base + k, base + (k + 1) % 36))
        # eyeL ring = indices 0..35 (k=0 is +x side), eyeR ring = 36..71
        Lp, Rp = (0, 36) if eyeL[0] > eyeR[0] else (36, 0)
        edges.append((Lp + 18, Rp + 0))            # bridge (inner sides)
        for ring_out, sg, e in ((Lp + 0, 1, eyeL if Lp == 0 else eyeR), (Rp + 18, -1, eyeR if Lp == 0 else eyeL)):
            n0 = len(verts)
            verts.append((e[0] + sg * 0.036, e[1] + 0.085, e[2] + 0.0))
            edges.append((ring_out, n0))
        me2 = bpy.data.meshes.new(name + "_glasses"); me2.from_pydata(verts, edges, [])
        gob = bpy.data.objects.new(name + "_glasses", me2); col.objects.link(gob)
        gob.data.materials.append(gm)
        gob.modifiers.new("skin", "SKIN")
        for i_, v in enumerate(gob.data.skin_vertices[0].data):
            v.radius = (0.0016, 0.0016)
            v.use_root = (i_ == 0)
        g = gob.vertex_groups.new(name="head"); g.add(list(range(len(verts))), 1.0, "REPLACE")
        am = gob.modifiers.new("arm", "ARMATURE"); am.object = arm; gob.parent = arm
        parts.append(gob)

    arm.location = location
    arm.rotation_euler = (0, 0, rot_z)
    return arm, parts


def pose(arm, rots, frame=None):
    """rots: {bone: (x_deg, y_deg, z_deg)} local euler."""
    for bn, r in rots.items():
        pb = arm.pose.bones[bn]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = tuple(math.radians(a) for a in r)
        if frame is not None:
            pb.keyframe_insert("rotation_euler", frame=frame)


def checked_mat(name, base):
    """soft woven plaid (two sets of stripes multiplied), ~2.5 cm repeat"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = _mat(name, base, rough=0.85, spec=0.25)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    def stripes(axis):
        w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = axis
        w.inputs["Scale"].default_value = 40.0; w.inputs["Distortion"].default_value = 0.0
        w.wave_profile = "SAW"
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeMath"); r.operation = "LESS_THAN"; r.inputs[1].default_value = 0.35
        nt.links.new(w.outputs["Fac"], r.inputs[0])
        return r
    sx, sz = stripes("X"), stripes("Z")
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
    nt.links.new(sx.outputs[0], ad.inputs[0]); nt.links.new(sz.outputs[0], ad.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Max"].default_value = 2.0
    nt.links.new(ad.outputs[0], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (*base, 1)
    mx.inputs["B"].default_value = (base[0] * 0.55, base[1] * 0.6, base[2] * 0.72, 1)
    nt.links.new(mr.outputs["Result"], mx.inputs["Factor"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


def _eval_head(arm, bone):
    bpy.context.view_layer.update()
    return np.array(arm.pose.bones[bone].head)


def relax_arms(arm, down=56.0, elbow=10.0):
    """Lower the arms from the A-pose; axis/sign found numerically so it works for any rig roll."""
    for s in "LR":
        ua, la, wr = "upperarm01." + s, "lowerarm01." + s, "wrist." + s
        best = None
        for ax in (2,):
            for sg in (-1, 1):
                r = [0, 0, 0]; r[ax] = sg * down
                pose(arm, {ua: tuple(r)})
                w = _eval_head(arm, wr)
                score = w[2]
                if best is None or score < best[0]:
                    best = (score, tuple(r))
                pose(arm, {ua: (0, 0, 0)})
        ax_i = [i for i in range(3) if best[1][i] != 0][0]; sg_ = 1 if best[1][ax_i] > 0 else -1
        pick = None
        for ang in range(30, 86, 2):
            r = [0, 0, 0]; r[ax_i] = sg_ * ang
            pose(arm, {ua: tuple(r)})
            w = _eval_head(arm, wr)
            sc_ = abs(abs(w[0]) - 0.215)
            if pick is None or sc_ < pick[0]:
                pick = (sc_, tuple(r))
        best = (0, pick[1])
        pose(arm, {ua: best[1]})
        bestb = None
        for ax in range(3):
            for sg in (-1, 1):
                r = [0, 0, 0]; r[ax] = sg * elbow
                pose(arm, {la: tuple(r)})
                w = _eval_head(arm, wr)
                score = w[1]  # most forward (-y)
                if bestb is None or score < bestb[0]:
                    bestb = (score, tuple(r))
                pose(arm, {la: (0, 0, 0)})
        pose(arm, {la: bestb[1]})
        arm["arm_axes_" + s] = str((best[1], bestb[1]))
