"""#11 local sets at their real places (all parts parented to one root per set, anchored in geo11):
  DMK  Don Mueang, Bangkok: remote taxiway where PK-GNJ stood 28-31 March 1981, Thai Army ring, command post
  KMY  Kemayoran, Jakarta: Garuda hangar with a DC-9 for rehearsal, apron briefing, makeshift firing range
Woyla itself is built in world11 (it flies in shot A and stands at DMK afterwards)."""
import math, random
import numpy as np
import bpy, bmesh, mathutils
import common as C
import env_ph as E
import jkt_lib as J
import n250 as K
import bandung as B
import dc9 as D
import props11 as PR
import cast11 as CA
import people09 as Q
import people08 as P8
import people as PP
import geo11 as G
from tl11 import T, NF

V = mathutils.Vector
# DMK: Woyla stood on a taxiway north of the terminal; local +Y = runway direction (03, 033 deg true)
DMK_TH = math.radians(-33.0)
DMK_W = G.Frame(G.DMK, DMK_TH)(-160.0, 900.0)          # geo of the parking spot (set origin)
KMY_O = G.KMY


class Capture:
    def __init__(self, r):
        self.r = r

    def __enter__(self):
        self.before = set(bpy.data.objects)
        return self

    def __exit__(self, *a):
        for o in set(bpy.data.objects) - self.before:
            if o.parent is None and o is not self.r and o.name not in ("NightCtl",):
                o.parent = self.r


def root(name):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r)
    return r


def vis(ob, pairs):
    """pairs: [(frame, visible)] -> hide_render keys (CONSTANT), applied to the object and its children"""
    for o in [ob] + list(ob.children_recursive):
        for f, v in pairs:
            o.hide_render = not v; o.keyframe_insert("hide_render", frame=f)
        o.hide_viewport = False


def keys(ob, path, pairs, interp="BEZIER"):
    for f, v in pairs:
        setattr(ob, path, v); ob.keyframe_insert(path, frame=f)
    for fc in C.fcurves(ob):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = interp


ALTFAC = []   # Value sockets: 0 near the ground (looks exactly like the first render), 1 from the air (keyed in world11)


def _altfac(N):
    v = N.new("ShaderNodeValue"); v.name = "altfac"; v.outputs[0].default_value = 1.0; ALTFAC.append(v.outputs[0])
    return v.outputs[0]


def antitile(m, scale2, rot=0.63, mix_scale=0.011, big=None, scale1=None):
    """kill the visible repeat of a Poly Haven ground texture seen from altitude: a second sample of the Diffuse map at
    another scale/rotation blended by a noise mask, plus (big) large field-scale colour patches like mown/dry grass."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    dif = [n for n in N if n.type == "TEX_IMAGE" and "Diffuse" in (n.image.filepath if n.image else "")][0]
    outs = [(lk.to_node, lk.to_socket) for lk in dif.outputs["Color"].links]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale2,) * 3; mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    t2 = N.new("ShaderNodeTexImage"); t2.image = dif.image; t2.projection = dif.projection; L.new(mp.outputs["Vector"], t2.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = mix_scale; nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.42; mr.inputs["From Max"].default_value = 0.58
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(mr.outputs[0], mx.inputs["Factor"])
    a_out = dif.outputs["Color"]
    if scale1:      # from the air: replace the base sample too (its short repeat is what reads as a grid)
        mp1 = N.new("ShaderNodeMapping"); mp1.inputs["Scale"].default_value = (1 / scale1,) * 3; mp1.inputs["Rotation"].default_value = (0, 0, -0.29)
        L.new(tc.outputs["Object"], mp1.inputs["Vector"])
        t1 = N.new("ShaderNodeTexImage"); t1.image = dif.image; t1.projection = dif.projection; L.new(mp1.outputs["Vector"], t1.inputs["Vector"])
        a_out = t1.outputs["Color"]
    L.new(a_out, mx.inputs[6]); L.new(t2.outputs["Color"], mx.inputs[7])
    col = mx.outputs[2]
    if big:
        for sc_, amp in ((0.0025, 1.0), (0.009, 0.6)):
            nb = N.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = sc_; nb.inputs["Detail"].default_value = 2
            L.new(tc.outputs["Object"], nb.inputs["Vector"])
            rp = N.new("ShaderNodeValToRGB"); a, b = big
            rp.color_ramp.elements[0].position = 0.35; rp.color_ramp.elements[1].position = 0.65
            rp.color_ramp.elements[0].color = tuple(1 + (c - 1) * amp for c in a) + (1,)
            rp.color_ramp.elements[1].color = tuple(1 + (c - 1) * amp for c in b) + (1,)
            L.new(nb.outputs["Fac"], rp.inputs["Fac"])
            mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1
            L.new(col, mu.inputs[6]); L.new(rp.outputs["Color"], mu.inputs[7]); col = mu.outputs[2]
    fm = N.new("ShaderNodeMix"); fm.data_type = "RGBA"; L.new(_altfac(N), fm.inputs["Factor"])
    L.new(dif.outputs["Color"], fm.inputs[6]); L.new(col, fm.inputs[7]); col = fm.outputs[2]
    for nd, so in outs:
        L.new(col, so)
    return m


def slabs(m, size=7.5, joint=(0.55, 0.55, 0.55), vary=0.07):
    """concrete apron: expansion joints every `size` m and slightly different tone per slab"""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]; src = b.inputs["Base Color"].links[0].from_socket
    tc = N.new("ShaderNodeTexCoord")
    br = N.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0 / size; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.018; br.inputs["Mortar Smooth"].default_value = 0.3; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (1 - vary, 1 - vary, 1 - vary, 1); br.inputs["Color2"].default_value = (1 + vary * 0.6,) * 3 + (1,)
    br.inputs["Mortar"].default_value = joint + (1,)
    L.new(tc.outputs["Object"], br.inputs["Vector"])
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; L.new(_altfac(N), mu.inputs["Factor"])
    L.new(src, mu.inputs[6]); L.new(br.outputs["Color"], mu.inputs[7]); L.new(mu.outputs[2], b.inputs["Base Color"])
    return m


def faded_ground(name, x0, x1, y0, y1, mat_name, tex, scale, tint, fade=250.0):
    """ground plane whose outer `fade` metres blend into transparency, so the set melts into the real map below"""
    bm = bmesh.new()
    nx, ny = 24, 24
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0.0)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = J.link(bpy.data.objects.new(name, me))
    m = E.pbr(mat_name, tex, scale, tint=tint, macro=0.4)
    antitile(m, scale * 4.1, big=((0.84, 0.9, 0.74), (1.14, 1.07, 0.9)), scale1=scale * 2.3)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    out = N["Material Output"]; bsdf = out.inputs["Surface"].links[0].from_node
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])

    def edge(val, lo, hi):
        a = N.new("ShaderNodeMapRange"); a.inputs["From Min"].default_value = lo; a.inputs["From Max"].default_value = lo + fade
        L.new(val, a.inputs["Value"])
        b = N.new("ShaderNodeMapRange"); b.inputs["From Min"].default_value = hi; b.inputs["From Max"].default_value = hi - fade
        L.new(val, b.inputs["Value"])
        mm = N.new("ShaderNodeMath"); mm.operation = "MINIMUM"; L.new(a.outputs[0], mm.inputs[0]); L.new(b.outputs[0], mm.inputs[1])
        return mm.outputs[0]
    ex, ey = edge(sep.outputs["X"], x0, x1), edge(sep.outputs["Y"], y0, y1)
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(ex, mm.inputs[0]); L.new(ey, mm.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(mm.outputs[0], mx.inputs["Fac"]); L.new(tr.outputs[0], mx.inputs[1]); L.new(bsdf.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    ob.data.materials.append(m)
    return ob


def rect(name, x0, x1, y0, y1, z, mat):
    return B.plane(name, x0, x1, y0, y1, z, mat)


def crowd(kind, n_var, prefix, pose=None, seed0=0):
    """a few frozen people (shared meshes) to instance as linked copies"""
    lib = []
    for i in range(n_var):
        o = CA.static(kind, f"{prefix}{i}", seed=seed0 + i, pose=pose)
        o.hide_render = True; o.hide_viewport = True
        lib.append(o)
    return lib


def put(lib, name, loc, rz, rnd=None):
    src = (rnd or random).choice(lib) if isinstance(lib, list) else lib
    o = bpy.data.objects.new(name, src.data); J.link(o)
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return o


def face(dx, dy):
    """rot_z so a MakeHuman figure (faces -Y) faces direction (dx, dy)"""
    return math.atan2(dx, -dy)


# ====================================================================== Woyla's cabin people (parented to the plane root)
def woyla_people(P):
    """48 passengers + crew in the cabin (seated, frozen), 5 hijackers (rigged: rise at T['stand'], guns out),
    hands-up versions of the passengers near the cut-away after the hijack."""
    r = P["root"]; rnd = random.Random(81)
    out = {"pax": [], "pax_up": [], "hij": [], "hij_down": []}
    with Capture(r):
        def seated(a):
            Q.sit(a, 0.47); return []

        def seated_up(a):
            Q.sit(a, 0.47); CA.hands_up(a); return []
        kinds = ["pax"] * 8 + ["western"] * 2
        lib = [CA.static(k, f"paxlib{i}", seed=100 + i, pose=seated) for i, k in enumerate(kinds)]
        lib_up = [CA.static(k, f"paxup{i}", seed=100 + i, pose=seated_up) for i, k in enumerate(kinds)]
        for o in lib + lib_up:
            o.hide_render = True; o.hide_viewport = True
        seats = [(i, j) for i in range(24) for j in range(5)]
        rnd.shuffle(seats)
        hij_seats = [(5, 1), (9, 3), (13, 0), (16, 4), (20, 2)]
        taken = [s for s in seats if s not in hij_seats][:48]
        for k, (i, j) in enumerate(taken):
            p = D.seat_pos(P, i, j)
            v = k % len(lib)
            a = bpy.data.objects.new(f"pax{k}", lib[v].data); J.link(a); a.location = (p.x, p.y, p.z); a.rotation_euler = (0, 0, math.pi / 2)
            b = bpy.data.objects.new(f"paxu{k}", lib_up[v].data); J.link(b); b.location = (p.x, p.y, p.z); b.rotation_euler = (0, 0, math.pi / 2)
            out["pax"].append(a); out["pax_up"].append(b)
        # hijackers: rigged, seated -> stand in the aisle, pistol / grenade raised
        for h, (i, j) in enumerate(hij_seats):
            arm, _ = CA.make("hijacker", f"hij{h}", seed=200 + h)
            p = D.seat_pos(P, i, j)
            arm.location = (p.x, p.y, p.z); arm.rotation_euler = (0, 0, math.pi / 2)
            CA.stand_up(arm, 0.47, T["stand"] + h * 3, T["stand"] + 16 + h * 3)
            gun = PR.pistol(f"hijgun{h}") if h != 2 else PR.grenade(f"hijgun{h}")
            gun.parent = arm; gun.parent_type = "BONE"; gun.parent_bone = "wrist.R"
            gun.location = (0, 0.08, 0.0); gun.rotation_euler = (math.pi / 2, 0, 0)
            # step into the aisle and raise the arm
            ay = 0.30
            keys(arm, "location", [(T["stand"] + 18 + h * 3, V((p.x, p.y, arm.location.z))),
                                   (T["stand"] + 34 + h * 3, V((p.x, ay, arm.location.z)))])
            out["hij"].append(arm)
    return out


def woyla_lying(P, prefix="hd"):
    """the hijackers on the cabin floor after the assault (frozen, shown from T['down'])"""
    r = P["root"]; obs = []
    with Capture(r):
        for h, x in enumerate((-2.0, -6.0, 2.5)):
            o = CA.static("hijacker", f"{prefix}{h}", seed=200 + h, loc=(x, 0.3, D.FLOOR_Z + 0.12))
            o.rotation_euler = (0, math.pi / 2, math.pi / 2 + 0.3 * h)
            obs.append(o)
    return obs


# ====================================================================== DMK
def build_dmk(W, want_people=True):
    """W = Woyla parts dict (plane stands at the DMK origin, nose to +Y)."""
    rt = root("DMK"); rnd = random.Random(11)
    G.anchor(rt, lambda f: (np.array((DMK_W[0], DMK_W[1], 0.0)), DMK_TH))
    S = {"root": rt}
    with Capture(rt):
        grass = faded_ground("dmk_grass", -1600, 1600, -3600, 1600, "dmk_grass_m", "aerial_grass_rock", 14.0, (0.55, 0.74, 0.42))
        grass.location.z = 0.0
        asphalt = antitile(E.pbr("dmk_asphalt", "asphalt_02", 5.0, tint=(0.55, 0.55, 0.53), macro=0.3), 16.3)
        conc = slabs(antitile(B.desat(E.pbr("dmk_conc", "concrete_floor_02", 6.0, macro=0.3), (128, 128, 124)), 19.7))
        rect("dmk_taxi", -12, 12, -900, 700, 0.03, asphalt)
        rect("dmk_pad", -60, 60, -60, 60, 0.035, conc)
        for k, x in enumerate((210.0, 590.0)):
            rect(f"dmk_rw{k}", x - 30, x + 30, -3200, 600, 0.03, asphalt)
            rect(f"dmk_conn{k}", 12, x - 30, -500 + 400 * k - 11, -500 + 400 * k + 11, 0.03, asphalt)
            paint = B.mat_paint_line()
            for y in np.arange(-3100, 550, 50):
                rect(f"dmk_cl{k}", x - 0.45, x + 0.45, y, y + 30, 0.045, paint)
        yel = B.mat_flat("taxi_yellow", (176, 140, 40), 0.7)
        rect("dmk_tcl", -0.2, 0.2, -900, 700, 0.045, yel)
        # edge lights (blue taxiway, warm runway) - small, not glaring
        tl = [(s * 13.0, y) for s in (-1, 1) for y in np.arange(-900, 700, 30)]
        PR.edge_lights("dmk_taxilights", tl, (40, 90, 220), es=5.0)
        rl = [(x + s * 31.0, y) for x in (210.0, 590.0) for s in (-1, 1) for y in np.arange(-3200, 600, 60)]
        PR.edge_lights("dmk_rwlights", rl, (230, 170, 90), es=4.0)
        # terminal + tower (1981), far to the south-west
        wall = B.mat_flat("dmk_term", (150, 144, 132), 0.7)
        winm = B.mat_flat("dmk_termwin", (40, 44, 46), 0.2, emit=(230, 170, 100), es=0.0)
        S["winm"] = winm
        for i in range(6):
            J.box(f"dmk_term{i}", (-520 - 40 * (i % 2), -1500 + i * 110, 7), (40, 90, 14), wall)
            J.box(f"dmk_termw{i}", (-499.5 - 40 * (i % 2), -1500 + i * 110, 8), (0.2, 84, 3.0), winm)
        J.cyl("dmk_tower", (-430, -1100, 20), 3.0, 40, wall, 16)
        J.cyl("dmk_towercab", (-430, -1100, 42), 4.6, 5.0, B.mat_flat("dmk_cab", (30, 36, 40), 0.1, emit=(120, 200, 150), es=0.0), 16)
        # Thai Army ring: trucks + soldiers facing the aircraft
        trucks = []
        for k, ang in enumerate((25, 75, 140, 205, 255, 320)):
            a = math.radians(ang); rr = 85 + rnd.uniform(-8, 8)
            t = PR.thai_truck(f"dmk_truck{k}")
            t.location = (rr * math.cos(a), rr * math.sin(a), 0); t.rotation_euler = (0, 0, a + math.pi + rnd.uniform(-0.3, 0.3))
            trucks.append(t)
        S["trucks"] = trucks
        # weak work lights from two trucks so the aircraft reads at night
        for k, (x, y) in enumerate(((-70, 40), (60, -50))):
            L = bpy.data.objects.new(f"dmk_work{k}", bpy.data.lights.new(f"dmk_work{k}", "SPOT")); J.link(L)
            L.location = (x, y, 3.5); L.data.energy = 9000.0; L.data.spot_size = math.radians(40); L.data.spot_blend = 0.8
            L.data.color = (1.0, 0.78, 0.5); L.data.shadow_soft_size = 0.5
            d = V((0, 0, 1.5)) - V((x, y, 3.5)); L.rotation_mode = "QUATERNION"; L.rotation_quaternion = d.to_track_quat("-Z", "Y")
        if want_people:
            def rifle(a):
                return [CA.hold_rifle(a, PR.m16(a.name + "_g"))]
            lib = crowd("thai", 4, "thlib", pose=rifle, seed0=300)
            S["thai"] = []
            for k in range(28):
                ang = math.radians(rnd.uniform(0, 360)); rr = rnd.uniform(52, 70)
                x, y = rr * math.cos(ang), rr * math.sin(ang)
                S["thai"].append(put(lib, f"thai{k}", (x, y, 0), face(-x, -y) + rnd.uniform(-0.3, 0.3), rnd))
            # command post: tent, table, two jeeps
            tent = PR.tent("dmk_tent"); tent.location = (-150, -120, 0); tent.rotation_euler = (0, 0, 0.6)
            tb = PR.table("dmk_table"); tb.location = (-148, -121.5, 0); tb.rotation_euler = (0, 0, 0.6)
            for k, (x, y, rz) in enumerate(((-138, -130, 0.4), (-160, -106, 2.0))):
                j = PR.jeep(f"dmk_jeep{k}"); j.location = (x, y, 0); j.rotation_euler = (0, 0, rz)
            S["tent"] = tent
    return S


def dmk_escape(W, S):
    """29 March: a passenger opens the left over-wing exit, steps onto the wing and gets away (Robert Wainwright)."""
    rt = S["root"]; P = W
    f0 = T["escape"] + 10
    D.open_door(P["doors"]["OW1_14.6"], f0, f0 + 10)
    with Capture(rt):
        arm, _ = CA.make("western", "escapee", seed=7)
        # plane is at the set origin, nose to +Y: model (x, y) -> set (-y, x)
        ex = D.X0 - 14.6
        path = [(-1.75, ex), (-4.5, ex - 1.2), (-8.0, ex - 3.0)]
        arm.location = (path[0][0], path[0][1], 1.75)
        P8.walk(arm, path, f0 + 14, f0 + 44, stride=0.6)
        z_w = arm.location.z
        # down off the trailing edge, then run toward the Thai soldiers
        keys(arm, "location", [(f0 + 44, V((-8.0, ex - 3.0, 1.75))), (f0 + 52, V((-8.6, ex - 3.6, 0.0)))], "LINEAR")
        P8.walk(arm, [(-8.6, ex - 3.6), (-30, -20), (-48, -35)], f0 + 54, f0 + 120, stride=0.95, swing=34, knee=46)
        vis(arm, [(0, False), (f0 + 12, True), (f0 + 125, False)])
    return arm


def dmk_handshake(S):
    """30 March: Benny Moerdani and a Thai commander at the command post; Thailand gives the green light"""
    rt = S["root"]
    with Capture(rt):
        a, _ = CA.make("benny", "benny_dmk")
        b, _ = CA.make("thai_officer", "thai_cmd", seed=4)
        a.location = (-146.0, -116.4, 0); b.location = (-145.2, -115.6, 0)
        a.rotation_euler = (0, 0, face(0.8, 0.8)); b.rotation_euler = (0, 0, face(-0.8, -0.8))
        bpy.context.view_layer.update()
        CA.handshake(a, b)
        bo = CA.freeze_one(a, "benny_dmk_s"); bo2 = CA.freeze_one(b, "thai_cmd_s")
        CA.delete_rig(a); CA.delete_rig(b)
        for o in (bo, bo2):
            vis(o, [(0, False), (T["dmk_day"] - 30, True), (T["night"] + 40, False)])
        # their staff
        lib = crowd("thai", 2, "thstaff", seed0=330)
        for k, (x, y) in enumerate(((-150, -112), (-143, -121), (-152, -119))):
            o = put(lib, f"thstaff{k}", (x, y, 0), face(-146 - x, -116 - y))
            vis(o, [(0, False), (T["dmk_day"] - 30, True), (T["night"] + 40, False)])
    return bo, bo2


def dmk_teams(S):
    """31 March, ~02.00: the assault teams gather behind the tail (no windows there), split, and creep to the doors"""
    rt = S["root"]; rnd = random.Random(31)
    out = {"rigs": [], "statics": []}
    gather = (0.0, -95.0)
    # doors in set coords (plane at origin, nose +Y): L1 on -X side, R1 on +X side, over-wing both sides
    yL1 = D.X0 - (D.L1[0] + D.L1[1]) / 2; yR1 = D.X0 - (D.R1[0] + D.R1[1]) / 2; yOW = D.X0 - 15.1
    goals = [(-5.5, yL1), (5.5, yR1), (-6.5, yOW - 4), (6.5, yOW - 4)]
    f_creep = T["creep"]
    with Capture(rt):
        for team, g in enumerate(goals):
            for m in range(4):
                gx = gather[0] + (team - 1.5) * 2.4 + rnd.uniform(-0.4, 0.4); gy = gather[1] + m * 1.3
                end = (g[0] + (0.9 * m if g[0] > 0 else -0.9 * m), g[1] - 1.6 * m)
                mid = (g[0] * 1.6, -26.0 - m * 1.2)
                if team == 0 or (team == 1 and m < 2):
                    arm, _ = CA.make("kopassus", f"kp{team}_{m}", seed=400 + team * 10 + m)
                    gun = PR.mp5(f"kp{team}_{m}_g"); gun.parent = arm; gun.parent_type = "BONE"; gun.parent_bone = "wrist.R"
                    gun.location = (0, 0.1, 0); gun.rotation_euler = (math.pi / 2, 0, 0)
                    arm.location = (gx, gy, 0); arm.rotation_euler = (0, 0, face(0, 1))
                    CA.crouch_walk(arm, [(gx, gy), mid, end], f_creep + team * 6 + m * 3, T["doors"] - 8 + m)
                    out["rigs"].append(arm)
                else:
                    lib = out.setdefault("lib", None)
                    if lib is None:
                        def crouch(a):
                            ax, sg = P8._leg_axis(a)
                            from mh_human import pose
                            for side in "LR":
                                r = [0, 0, 0]; r[ax] = sg * 50; pose(a, {"upperleg01." + side: tuple(r)})
                                k = [0, 0, 0]; k[ax] = -sg * 85; pose(a, {"lowerleg01." + side: tuple(k)})
                            a.location.z -= 0.28
                            return [CA.hold_rifle(a, PR.mp5(a.name + "_g"))]
                        out["lib"] = crowd("kopassus", 3, "kpc", pose=crouch, seed0=450)
                    o = put(out["lib"], f"kps{team}_{m}", (gx, gy, 0), 0.0, rnd)
                    pts = [(gx, gy), mid, end]
                    f0 = f_creep + team * 6 + m * 3; f1 = T["doors"] - 8 + m
                    for k in range(0, 11):
                        t = k / 10; d = t * 2
                        a_ = np.array(pts[0]) if d <= 0 else None
                        seg = 0 if d < 1 else 1; tt = d - seg
                        p = np.array(pts[seg]) + (np.array(pts[seg + 1]) - np.array(pts[seg])) * min(1, tt)
                        dv = np.array(pts[seg + 1]) - np.array(pts[seg])
                        o.location = (p[0], p[1], 0); o.keyframe_insert("location", frame=int(f0 + (f1 - f0) * t))
                        o.rotation_euler = (0, 0, face(dv[0], dv[1])); o.keyframe_insert("rotation_euler", frame=int(f0 + (f1 - f0) * t))
                    out["statics"].append(o)
        for o in out["rigs"] + out["statics"]:
            vis(o, [(0, False), (T["teams"] - 20, True), (T["price"], False)])
    return out


def dmk_assault(W, S, people):
    """02.40: doors open together; Untung Suroso's team up the ladder at L1 and into the cabin; other teams hold the
    slides; passengers slide down and run; hijackers down. Ladders appear with the teams."""
    rt = S["root"]; P = W; out = {}
    fd = T["doors"]
    D.open_door(P["doors"]["L1"], fd, fd + 14)
    D.open_door(P["doors"]["R1"], fd + 2, fd + 16)
    D.open_door(P["doors"]["OW1_14.6"], fd + 1, fd + 12) if False else None
    D.open_door(P["doors"]["OW-1_14.6"], fd + 1, fd + 12)
    D.deploy_slide(P["slides"]["R1"], T["slides"] + 6, T["slides"] + 26)
    yL1 = D.X0 - (D.L1[0] + D.L1[1]) / 2; yR1 = D.X0 - (D.R1[0] + D.R1[1]) / 2
    with Capture(rt):
        for k, (x, y, s) in enumerate(((-1.75, yL1, -1), (1.75, yR1, 1))):
            ld = PR.ladder(f"ladder{k}", 3.0)
            ld.location = (x + s * 1.25, y, 0); ld.rotation_euler = (0, -s * 0.38, math.pi / 2) if False else (s * 0.0, 0, 0)
            ld.rotation_mode = "XYZ"; ld.rotation_euler = (0, s * -0.42, 0)
            vis(ld, [(0, False), (T["t0240"] - 10, True)])
        # Untung Suroso climbs the L1 ladder and goes in
        un, _ = CA.make("untung", "untung")
        g = PR.mp5("untung_g"); g.parent = un; g.parent_type = "BONE"; g.parent_bone = "wrist.R"; g.location = (0, 0.1, 0); g.rotation_euler = (math.pi / 2, 0, 0)
        fu = T["untung"]
        un.location = (-3.4, yL1, 0.0); un.rotation_euler = (0, 0, face(1, 0))
        keys(un, "location", [(fu - 4, V((-3.4, yL1, 0.0))), (fu + 30, V((-2.15, yL1, 1.45))), (fu + 44, V((-1.2, yL1, D.FLOOR_Z + 0.02))),
                              (fu + 60, V((0.0, yL1, D.FLOOR_Z + 0.02)))], "LINEAR")
        keys(un, "rotation_euler", [(fu + 44, V((0, 0, face(1, 0)))), (fu + 60, V((0, 0, face(0, -1))))], "LINEAR")
        P8.walk(un, [(0.0, yL1), (0.0, yL1 - 9.0)], fu + 62, fu + 130, stride=0.55)
        vis(un, [(0, False), (T["t0240"] - 10, True), (T["price"], False)])
        out["untung"] = un
        # two men hold the foot of the R1 slide
        def hold(a):
            CA.hands_up(a); return []
        foot = (1.75 + 4.2, yR1 + 0.0)
        for k in range(2):
            o = CA.static("kopassus", f"slideholder{k}", seed=480 + k, loc=(foot[0] + 0.8, foot[1] + (k - 0.5) * 1.3, 0), rz=face(-1, 0))
            vis(o, [(0, False), (T["slides"] - 10, True), (T["price"], False)])
        # passengers coming down the slide (seated pose slides along it), then walking away
        def seated(a):
            Q.sit(a, 0.47); return []
        lib = crowd("pax", 4, "slpax", pose=seated, seed0=520)
        top = V((1.9, yR1, 2.55)); bot = V((foot[0] - 0.2, yR1, 0.25))
        for k in range(10):
            f0 = T["out"] + 4 + k * 9
            o = put(lib, f"slpax{k}", tuple(top), face(1, 0))
            keys(o, "location", [(f0, top), (f0 + 14, bot), (f0 + 22, bot + V((2.5, (k % 3 - 1) * 1.5, -0.25)))], "LINEAR")
            vis(o, [(0, False), (f0, True), (f0 + 23, False)])
        walkers = []
        for k in range(5):
            a, _ = CA.make("pax", f"runpax{k}", seed=540 + k)
            st = (foot[0] + 2.5, yR1 + (k % 3 - 1) * 1.5)
            a.location = (st[0], st[1], 0)
            f0 = T["out"] + 26 + k * 9
            P8.walk(a, [st, (st[0] + 30, st[1] + 20 + k * 3), (60 + k * 2, 42)], f0, f0 + 120, stride=0.8, swing=30, knee=40)
            vis(a, [(0, False), (f0, True), (T["price"], False)])
            walkers.append(a)
        # all passengers safe: a group away from the aircraft
        stand = crowd("pax", 6, "safepax", seed0=560)
        rnd = random.Random(5)
        for k in range(34):
            o = put(stand, f"safe{k}", (62 + rnd.uniform(-7, 7), 44 + rnd.uniform(-6, 6), 0), face(-1, -0.6) + rnd.uniform(-0.6, 0.6), rnd)
            vis(o, [(0, False), (T["clock"], True), (T["three"] + 60, False)])
    return out


def dmk_price(S):
    """the ambulance: Capt. Herman Rante and Achmad Kirang on stretchers (both died days later)"""
    rt = S["root"]
    with Capture(rt):
        amb, doors, bcn = PR.ambulance("amb")
        amb.location = (-22.0, 30.0, 0); amb.rotation_euler = (0, 0, math.radians(200))
        for k, hg in enumerate(doors):
            s = 1 if k else -1
            hg.rotation_euler = (0, 0, s * math.radians(100))
        PR.beacon_flash(bcn, T["price"] - 40, T["three"] + 140)
        L = bpy.data.objects.new("amb_beacon_L", bpy.data.lights.new("amb_beacon_L", "POINT")); J.link(L)
        L.parent = amb; L.location = (1.6, 0, 2.6); L.data.color = (1.0, 0.15, 0.08)
        s = L.data
        for f in range(T["price"] - 40, T["three"] + 140, 7):
            on = ((f - T["price"]) // 7) % 2 == 0
            s.energy = 300.0 if on else 10.0; s.keyframe_insert("energy", frame=f)
        # stretchers behind the ambulance
        a = math.radians(200); back = V((math.cos(a), math.sin(a), 0)) * -3.4
        side = V((-math.sin(a), math.cos(a), 0))
        for k, (kind, nm) in enumerate((("rante", "rante"), ("kirang", "kirang"))):
            c = V((-22.0, 30.0, 0)) + back * (1 + 0.8 * k) + side * (k - 0.5) * 1.6
            st = PR.stretcher(f"str_{nm}"); st.location = c; st.rotation_euler = (0, 0, a)
            body = CA.static(kind, nm, seed=600 + k)
            body.parent = st
            body.location = (-0.95, 0.0, 0.33); body.rotation_euler = (0, -math.pi / 2, math.pi / 2)
            bl = PR.blanket(f"bl_{nm}", 1.25); bl.parent = st; bl.location = (0.25, 0, 0.30)
            for o in (st,):
                vis(o, [(0, False), (T["price"] - 40, True), (T["three"] + 40, False)])
        # medics / soldiers by the stretchers
        lib = crowd("kopassus", 3, "medic", seed0=620)
        for k in range(4):
            p = V((-22.0, 30.0, 0)) + back * 2.6 + side * ((k - 1.5) * 1.2)
            o = put(lib, f"medic{k}", tuple(p + back * 0.9 * (k % 2)), face(-back.x, -back.y))
            vis(o, [(0, False), (T["price"] - 40, True), (T["three"] + 40, False)])
        # the ambulance leaves as the day breaks
        keys(amb, "location", [(T["three"] + 40, V((-22.0, 30.0, 0))), (T["three"] + 140, V((-15.0, 300.0, 0)))], "BEZIER")
        vis(amb, [(0, False), (T["price"] - 40, True), (T["three"] + 140, False)])
    return amb


# ====================================================================== KMY
def build_kmy(want_people=True):
    rt = root("KMY")
    G.anchor(rt, lambda f: (np.array((KMY_O[0], KMY_O[1], 0.0)), 0.0))
    S = {"root": rt}
    with Capture(rt):
        faded_ground("kmy_grass", -900, 900, -900, 900, "kmy_grass_m", "aerial_grass_rock", 14.0, (0.5, 0.68, 0.4))
        asphalt = antitile(E.pbr("kmy_asphalt", "asphalt_02", 5.0, tint=(0.55, 0.55, 0.53), macro=0.3), 16.3)
        conc = slabs(antitile(B.desat(E.pbr("kmy_conc", "concrete_floor_02", 6.0, macro=0.3), (124, 124, 120)), 19.7))
        rect("kmy_apron", -120, 140, -110, 0.5, 0.035, conc)
        rect("kmy_rw", -30, 30, -900, -260, 0.03, asphalt)        # old 17/35 runway (south of the hangars)
        rect("kmy_rw2", -900, 900, -330, -290, 0.03, asphalt)
        Hm = B.hangar(0.0, 0.0, 64.0, 60.0, 19.0, 52.0, 14.0, name="kmyhangar", sign=("GARUDA",), interior=True, door_open=1.0)
        S["hangar"] = Hm
        # a second, closed hangar beside it
        B.hangar(-80.0, 0.0, 60.0, 55.0, 18.0, 48.0, 13.0, name="kmyhangar2", sign=("GARUDA",), interior=False, door_open=0.0)
        # apron flood masts
        for k, (x, y) in enumerate(((-26, -36), (26, -36), (60, -36))):
            fl = PR.floodlight(f"kmy_flood{k}", 10.0, energy=2600.0); fl.location = (x, y, 0)
            fl.rotation_euler = (0, 0, math.pi if y < 0 else 0)
            fl.rotation_euler = (0, 0, 0.0)
        # firing range on the east apron: firing line x=48, targets at x=73, sandbag berm behind
        tb = PR.table("rng_table", 2.0, 0.8); tb.location = (46.0, -14.0, 0); tb.rotation_euler = (0, 0, 0)
        S["table"] = tb
        for k, y in enumerate((-17.0, -13.0, -9.0)):
            tg = PR.target(f"rng_tgt{k}", holes_from=(T["retest"] + 6) if k == 1 else None); tg.location = (73.0, y, 0)
            tg.rotation_euler = (0, 0, math.pi / 2)
        for k in range(3):
            sb = PR.sandbags(f"rng_sb{k}", 7, 6); sb.location = (77.0, -13.0 + (k - 1) * 4.2, 0); sb.rotation_euler = (0, 0, math.pi / 2)
        for k, (x, y) in enumerate(((50.0, -24.0), (50.0, -2.0))):
            fl = PR.floodlight(f"rng_flood{k}", 8.0, energy=1800.0); fl.location = (x, y, 0)
            fl.rotation_euler = (0, 0, math.atan2(-13 - y, 73 - x) - math.pi / 2 + math.pi)
        # weapons on the table: M16 (rejected) and MP5 (chosen); old ammo can
        m16 = PR.m16("tbl_m16"); m16.location = (45.6, -14.2, 0.78); m16.rotation_euler = (math.pi / 2, 0, 0.2)
        mp = PR.mp5("tbl_mp5"); mp.location = (46.3, -13.75, 0.78); mp.rotation_euler = (math.pi / 2, 0, -0.1)
        S["m16"], S["mp5"] = m16, mp
        old = PR.ammo_box("ammo_old", old=True); old.location = (46.7, -14.3, 0.755); old.rotation_euler = (0, 0, 0.3)
        S["old"] = old
    return S


def kmy_training():
    """a Garuda DC-9 of the same type in the hangar: the team rehearses doors, steps to the cockpit, hijackers' seats"""
    P = D.build("Latih", reg="", gear=True, cabin=True, livery=True, acname="")
    r = P["root"]
    r.location = (0.0, 32.0, 0.0); r.rotation_euler = (0, 0, -math.pi / 2)     # nose to the door (-Y)
    cut = D.add_cutter(P, 6.0, 20.0, side=1, name="cut_latih")                 # cut-away on model +Y = set +X side
    D.animate_cut(cut, T["train"] - 4, T["train"] + 22, True)
    D.open_door(P["doors"]["L1"], T["door"] - 6, T["door"] + 8)
    return P


def kmy_people(S, P):
    rt = S["root"]; out = {}
    rnd = random.Random(12)
    with Capture(rt):
        # briefing on the apron in front of the hangar (night): troops in olive, facing the hangar
        lib = crowd("troop", 5, "troop")
        for row in range(4):
            for col in range(7):
                x = (col - 3) * 1.25 + rnd.uniform(-0.05, 0.05); y = -26.0 - row * 1.4
                put(lib, f"troop{row}_{col}", (x, y, 0), face(0, 1), rnd)
        benny, _ = CA.make("benny", "benny")
        benny.location = (-1.6, -17.5, 0); benny.rotation_euler = (0, 0, face(0.3, -1))
        PP.look(benny, yaw=-15)
        # Benny gestures toward Sintong when naming him
        hand = CA.bone_world(benny, "wrist.R")
        t = PP.reach(benny, "R", hand)
        keys(t, "location", [(T["sintong"] - 12, V(hand)), (T["sintong"] + 6, V((0.2, -17.9, 1.35))), (T["sintong"] + 60, V((0.2, -17.9, 1.35))),
                             (T["sintong"] + 80, V(hand))])
        sintong, _ = CA.make("sintong", "sintong")
        sintong.location = (0.9, -17.8, 0); sintong.rotation_euler = (0, 0, face(-0.2, -1))
        bpy.context.view_layer.update()
        CA.crutches(sintong, "sintong")
        out["benny"], out["sintong"] = benny, sintong
        # rehearsal inside the DC-9 (model coords -> world via the plane root, so parent to it)
    pr = P["root"]
    with Capture(pr):
        def aim(a):
            return [CA.hold_rifle(a, PR.mp5(a.name + "_g"), aim=False)]
        tl = crowd("kopassus", 3, "trn", pose=aim, seed0=700)
        # men standing where a hijacker could stand (rows 5, 9, 13, 16, 20 aisle)
        for k, i in enumerate((5, 9, 13, 16, 20)):
            p = D.seat_pos(P, i, 1)
            put(tl, f"trn_stand{k}", (p.x, 0.30, D.FLOOR_Z), math.pi / 2 if k % 2 else -math.pi / 2)
        # one man enters at L1 and counts his steps to the cockpit
        w, _ = CA.make("kopassus", "counter", seed=720)
        xL1 = D.X0 - (D.L1[0] + D.L1[1]) / 2
        w.location = (xL1, 1.0, D.FLOOR_Z)
        P8.walk(w, [(xL1, 1.0), (xL1 + 0.4, 0.3), (D.X0 - 2.6, 0.3)], T["steps"] - 4, T["steps"] + 30, stride=0.62)
        # stairs truck at L1 (DC-9 forward airstair stand-in)
        st = bpy.data.materials.get("stand_yellow") or B.mat_flat("stand_yellow", (170, 134, 34), 0.6)
        sill = D.surf((D.L1[0] + D.L1[1]) / 2, 0.25, 1)[0].z
        n = 9
        for k in range(n):
            h = sill * (k + 1) / n
            J.box(f"latih_step{k}", (xL1, 1.95 + (n - 1 - k) * 0.30, h - 0.04), (1.1, 0.32, 0.08), st)
        for sx in (-1, 1):
            J.box(f"latih_rail{sx}", (xL1 + sx * 0.6, 1.95 + 1.3, sill * 0.55 + 0.45), (0.05, 2.9, 0.05), st, rot_z=0.0).rotation_euler = (-math.atan2(sill, 2.7), 0, 0)
    return out


def kmy_weapons(S):
    """Benny picks the MP5 (1699-1790); a shooter at the line: one shot, jam (old ammo), then a burst with new ammo"""
    rt = S["root"]; out = {}
    with Capture(rt):
        benny, _ = CA.make("benny", "benny_rng")
        benny.location = (46.0, -15.1, 0); benny.rotation_euler = (0, 0, face(0, 1))
        bpy.context.view_layer.update()
        rest = CA.bone_world(benny, "wrist.R")
        t = PP.reach(benny, "R", rest)
        mp = S["mp5"]
        grab = V((46.3, -13.75, 0.80)); lift = V((46.25, -14.45, 1.25))
        f = T["mp5"]
        keys(t, "location", [(f, V(rest)), (f + 14, grab), (f + 20, grab), (f + 40, lift), (f + 110, lift)])
        keys(mp, "location", [(f + 20, V(mp.location)), (f + 40, lift + V((0.02, 0, 0.0)))])
        keys(mp, "rotation_euler", [(f + 20, V(mp.rotation_euler)), (f + 40, V((0.0, -0.15, math.pi / 2)))])
        PP.look(benny, yaw=0, pitch=-25)
        out["benny"] = benny
        # shooter (frozen aiming pose) + flashes
        def aim(a):
            return [CA.hold_rifle(a, PR.mp5(a.name + "_g"), aim=True)]
        sh = CA.static("kopassus", "shooter", seed=730, pose=aim, loc=(49.0, -13.0, 0), rz=face(1, 0))
        muzzle = V((49.0 + 0.55 + 0.30, -13.0 - 0.10, 1.47))
        fe = bpy.data.objects.new("muzzle", None); J.link(fe); fe.location = muzzle
        PR.muzzle_flash("flash1", fe, [T["test"] + 8])
        PR.muzzle_flash("flash2", fe, list(range(T["retest"] + 6, T["retest"] + 26, 3)))
        # jeep with a fresh ammo crate arrives
        jp = PR.jeep("rng_jeep")
        keys(jp, "location", [(T["new"] - 30, V((10.0, -70.0, 0))), (T["new"] + 4, V((40.0, -22.0, 0)))])
        keys(jp, "rotation_euler", [(T["new"] - 30, V((0, 0, 0.9))), (T["new"] + 4, V((0, 0, 0.15)))])
        cr = PR.ammo_box("ammo_new"); cr.parent = jp; cr.location = (-0.9, 0.0, 1.1)
        drv = CA.static("troop", "jeepdriver", seed=740, pose=lambda a: (Q.sit(a, 0.55), [])[1])
        drv.parent = jp; drv.location = (-0.1, 0.4, 0.55); drv.rotation_euler = (0, 0, -math.pi / 2)
        # a few men watching the test
        lib = crowd("troop", 3, "rngw", seed0=750)
        for k in range(5):
            put(lib, f"rngw{k}", (44.0 - k * 0.9, -19.0 - (k % 2) * 0.8, 0), face(1, 0.5))
    return out
