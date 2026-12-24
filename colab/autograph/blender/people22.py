"""#22: people on the plaza in front of the tower for the ending ("85 meter di bawah kakimu"), standing on the
ground slab right behind the section edge, and two site workers by the drilling rig. MakeHuman (CC0 data files)."""
import random
import bpy
import mh_human as H
import people as PP
import tower22 as TW
import tl22 as T

PLAZA = [((-24.0, -28.4), -0.2), ((-19.5, -29.3), 0.4), ((-14.0, -28.6), -0.3), ((-10.5, -29.2), 0.2), ((-9.4, -27.9), 2.8),
         ((-6.2, -28.2), 0.5), ((-2.0, -29.4), -0.6), ((3.5, -29.0), -0.2), ((5.0, -27.6), 3.3), ((8.0, -28.4), 0.3),
         ((13.0, -29.3), -0.4), ((17.5, -28.1), 0.1), ((22.0, -29.0), -0.5), ((26.0, -28.3), 0.6)]
COLS = [(0.42, 0.12, 0.12), (0.14, 0.22, 0.36), (0.50, 0.46, 0.40), (0.16, 0.26, 0.20), (0.32, 0.30, 0.34), (0.46, 0.36, 0.20)]


def build():
    out = []
    for i, ((x, y), rz) in enumerate(PLAZA):
        rnd = random.Random(90 + i)
        arm, parts = H.build_person(f"ped{i}", age=rnd.randint(20, 55), weight=rnd.uniform(0.35, 0.6),
                                    gender=rnd.choice([0.0, 1.0]), tone=(0.29 + rnd.uniform(-0.03, 0.02), 0.17, 0.10),
                                    height=rnd.uniform(1.56, 1.74), outfit="shirt", shirt_color=COLS[i % len(COLS)],
                                    trouser_color=(0.06, 0.06, 0.07), tie=False, location=(x, y, 0.0), rot_z=rz)
        H.relax_arms(arm)
        PP.look(arm, yaw=rnd.uniform(-12, 12), pitch=rnd.uniform(-6, 4))
        for p in parts:
            TW.vis_keys(p, [(T.T_CUT2[0] - 1.0, T.END + 1)])
        out.append(arm)
    # site workers beside the drilling rig (orange shirts), during the rig phase
    for i, ((x, y), rz) in enumerate((((-3.6, -27.0), 0.6), ((3.8, -26.4), -0.5))):
        arm, parts = H.build_person(f"wk{i}", age=30 + 6 * i, weight=0.45, muscle=0.7, gender=1.0, tone=(0.27, 0.15, 0.085),
                                    height=1.66, outfit="shirt", shirt_color=(0.62, 0.26, 0.06), trouser_color=(0.08, 0.08, 0.1),
                                    tie=False, location=(x, y, 0.0), rot_z=rz)
        H.relax_arms(arm)
        for p in parts:
            TW.vis_keys(p, [(T.T_RIG[0], T.T_PILES[0])])
        out.append(arm)
    return out
