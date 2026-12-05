"""People shots: S1 S2 (Silaban, office 1955), J1 J2 (Soekarno + jury, entries on easels), J3 (motto tags),
J4 (Silaban with the KETUHANAN entry), J5 (envelope + card), J6 (Soekarno + Silaban at the winning entry)."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, sets_people as SP, people as P, mh_human as H
from mathutils import Vector

FR = {"S1": 60, "S2": 65, "J1": 64, "J2": 77, "J3": 81, "J4": 89, "J5": 71, "J6": 75}
o = C.args()
SHOT = o.get("shot", "S1")
n = FR[SHOT]
sc = C.reset(o)
sc.view_settings.exposure = float(o.get("exposure", -0.2))
cam = C.camera(lens=35)


def dof(dist, f=2.8):
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = dist; cam.data.dof.aperture_fstop = f


if SHOT in ("S1", "S2", "J4"):
    info = SP.office()
    tx, ty = info["table"]
    arm, parts = P.silaban(location=(tx - 0.12, ty - 0.52, 0), rot_z=math.pi)   # facing +Y, towards the board
    H.relax_arms(arm)
    # right hand on the drawing (pencil), left hand resting on the board edge
    P.reach(arm, "R", (tx + 0.08, ty - 0.14, 1.0), pole=(tx + 0.5, ty - 1.2, 0.6))
    P.look(arm, pitch=-18)
    if SHOT == "S1":
        cam.data.lens = 30
        C.key_cam(cam, [(1, (tx - 2.7, ty - 0.15, 1.5), (tx - 0.05, ty - 0.4, 1.22)), (n, (tx - 2.45, ty - 0.3, 1.48), (tx - 0.05, ty - 0.4, 1.22))])
        dof(2.5, 4.0)
    elif SHOT == "S2":
        # over the shoulder onto the elevation drawing
        cam.data.lens = 40
        C.key_cam(cam, [(1, (tx - 0.95, ty - 2.1, 1.95), (tx + 0.05, ty + 0.05, 1.05)), (n, (tx - 0.8, ty - 1.85, 1.9), (tx + 0.05, ty + 0.05, 1.05))])
        dof(1.75, 5.6)
    else:
        # J4: slow push to the title block with SANDI: KETUHANAN, Silaban in the foreground left
        cam.data.lens = 38
        C.key_cam(cam, [(1, (tx + 1.7, ty - 2.4, 1.6), (tx - 0.05, ty - 0.3, 1.15)), (n, (tx + 0.95, ty - 1.1, 1.35), (tx + 0.46, ty + 0.0, 0.9))])
        dof(2.2, 8.0)
    C.set_linear(cam, cam.data)

elif SHOT in ("J1", "J2", "J3", "J6"):
    info = SP.jury_hall()
    es = info["easels"]
    people = []
    if SHOT in ("J1", "J2", "J6"):
        x2 = es[2][0]
        a, _ = P.soekarno(location=(x2 - 0.85, 0.95, 0), rot_z=math.radians(-35) if SHOT != "J6" else math.radians(-15))
        H.relax_arms(a)
        if SHOT != "J6":
            P.look(a, pitch=-8)
        people.append(a)
        if SHOT == "J6":
            s, _ = P.silaban(location=(x2 + 0.8, 0.95, 0), rot_z=math.radians(15))
            H.relax_arms(s); people.append(s)
        else:
            for k, (dx, dy, rz) in enumerate(((-3.6, -0.3, 170), (-2.4, -1.0, 200), (2.2, -0.6, 160))):
                j, _ = P.official(f"juri{k}", seed=k + 3, location=(x2 + dx, dy, 0), rot_z=math.radians(rz))
                H.relax_arms(j); people.append(j)
    if SHOT == "J1":
        cam.data.lens = 24
        C.key_cam(cam, [(1, (-6.5, -5.0, 1.75), (-0.5, 1.5, 1.3)), (n, (-5.6, -4.6, 1.7), (-0.3, 1.5, 1.3))])
    elif SHOT == "J2":
        cam.data.lens = 35
        C.key_cam(cam, [(1, (es[2][0] - 1.4, -2.6, 1.6), (es[2][0] - 0.4, 1.2, 1.35)), (n, (es[2][0] - 1.2, -2.0, 1.6), (es[2][0] - 0.35, 1.3, 1.35))])
        dof(3.2, 4.0)
    elif SHOT == "J3":
        # slow truck across the winning entry: drawing bottom + its motto tag (entries carry only a sandi)
        cam.data.lens = 28
        x2 = es[2][0]
        C.key_cam(cam, [(1, (x2 - 0.75, 0.75, 1.02), (x2 - 0.2, 1.93, 0.98)), (n, (x2 - 0.05, 0.85, 1.0), (x2 + 0.02, 1.93, 0.96))])
        dof(1.15, 5.6)
    else:
        cam.data.lens = 24
        C.key_cam(cam, [(1, (es[2][0], -4.6, 1.6), (es[2][0], 1.4, 1.25)), (n, (es[2][0], -4.0, 1.58), (es[2][0], 1.4, 1.25))])
        dof(5.0, 5.6)
    C.set_linear(cam, cam.data)

elif SHOT == "J5":
    SP.jury_hall()
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3
    # props on the jury table (table top z 0.78 at y -2.1)
    import bpy as _b
    env, cd = SP.envelope_props()
    for ob in (env, cd):
        ob.location = (0, -2.1, 0)
    cam.data.lens = 50
    C.key_cam(cam, [(1, (0.05, -2.62, 1.30), (0.05, -2.18, 0.78)), (n, (0.06, -2.48, 1.16), (0.07, -2.20, 0.78))])
    dof(0.5, 4.0)
    C.set_linear(cam, cam.data)

C.render(o, SHOT, 1, n)
