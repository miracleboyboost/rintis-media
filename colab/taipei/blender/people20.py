"""#20: visitors on the floor-89 gallery next to the damper void ("orang di atas bisa pusing dan mual").
MakeHuman base (CC0 data files only), East Asian adults in everyday clothes. Parented to the swaying tower."""
import random
import bpy
import mh_human as H
import people as PP
import tower20 as TW
import tl20 as T

# gallery: north side of floor 89 (y > 8.6, railing at y 8.6), behind the ball; default facing -Y (to the ball/camera)
SPOTS = [((-5.2, 9.5), 0.25, "dizzy"), ((-2.0, 9.4), -0.1, "look"), ((3.4, 9.5), 0.15, "look"),
         ((6.8, 10.6), -0.35, "look"), ((-8.6, 10.8), 0.4, "look")]
COLS = [(0.42, 0.10, 0.10), (0.12, 0.20, 0.34), (0.50, 0.46, 0.40), (0.16, 0.24, 0.18), (0.30, 0.28, 0.32)]


def build(tw):
    z = TW.zf(89)
    out = []
    for i, ((x, y), rz, kind) in enumerate(SPOTS):
        rnd = random.Random(70 + i)
        arm, parts = H.build_person(f"vis{i}", age=rnd.randint(22, 55), weight=rnd.uniform(0.35, 0.6),
                                    gender=rnd.choice([0.0, 1.0]), tone=(0.44, 0.29, 0.20), height=rnd.uniform(1.58, 1.76),
                                    outfit="shirt", shirt_color=COLS[i], trouser_color=(0.06, 0.06, 0.07), tie=False,
                                    location=(x, y, z), rot_z=rz)
        H.relax_arms(arm)
        if kind == "dizzy":
            # hand to the forehead, head tilted
            PP.reach(arm, "R", (x + 0.16, y - 0.02, z + 1.62))
            PP.look(arm, yaw=8.0, pitch=-14.0)
        else:
            PP.look(arm, yaw=rnd.uniform(-10, 10), pitch=rnd.uniform(-4, 6))
        arm.parent = tw.root
        for ik in [o for o in bpy.data.objects if o.name.startswith(f"vis{i}_rig_ik")]:
            ik.parent = tw.root
        for p in parts:
            TW.vis_keys(p, [(T.T_GROW[1] + 0.6, T.END + 1)])
        out.append(arm)
    return out
