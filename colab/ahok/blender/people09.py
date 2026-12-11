"""#09 N250 characters (period dress 1995-1998) + poses."""
import math, random
import bpy
import mh_human as H
import people as P

ASIAN = (0.30, 0.18, 0.11)


def habibie(name="habibie", **kw):
    """1995 (age 59): short and slim, large glasses, dark grey-blue suit, tie, black-grey hair combed back."""
    return H.build_person(name, age=59, weight=0.38, muscle=0.4, tone=(0.33, 0.20, 0.125), height=1.62, glasses=True,
                          hair="salt", outfit="suit", suit_color=(0.055, 0.06, 0.075), shirt_color=(0.42, 0.42, 0.41), tie=True, **kw)


def soeharto98(name="soeharto", **kw):
    """15 Jan 1998 signing photo: black peci, dark suit, white shirt, age 76, grey at the temples."""
    return H.build_person(name, age=76, weight=0.6, tone=(0.30, 0.18, 0.11), height=1.70, peci=True, hair="grey",
                          outfit="suit", suit_color=(0.03, 0.03, 0.035), shirt_color=(0.42, 0.42, 0.41), tie=True, **kw)


def camdessus(name="camdessus", **kw):
    """IMF MD Michel Camdessus, 64, French: grey hair, glasses, dark suit, arms crossed (the famous photo)."""
    return H.build_person(name, age=64, weight=0.5, race={"caucasian": 1.0}, tone=(0.58, 0.40, 0.31), height=1.76,
                          glasses=True, hair="grey", outfit="suit", suit_color=(0.035, 0.037, 0.045),
                          shirt_color=(0.42, 0.42, 0.41), tie=True, **kw)


def engineer(name, seed, **kw):
    """IPTN engineer 1990s: light shirt (blue/white/khaki), dark trousers, some with glasses."""
    rnd = random.Random(seed)
    sh = rnd.choice([(0.30, 0.38, 0.48), (0.42, 0.42, 0.40), (0.26, 0.32, 0.42), (0.38, 0.35, 0.28), (0.34, 0.40, 0.44)])
    return H.build_person(name, age=rnd.randint(26, 50), weight=rnd.uniform(0.35, 0.6), muscle=0.5,
                          tone=(0.29 + rnd.uniform(-0.03, 0.03), 0.17, 0.10), height=rnd.uniform(1.62, 1.74),
                          outfit="shirt", shirt_color=sh, trouser_color=rnd.choice([(0.05, 0.05, 0.06), (0.12, 0.11, 0.09), (0.08, 0.09, 0.12)]),
                          tie=False, hair="black", glasses=rnd.random() < 0.35, **kw)


def arms_crossed(arm, chest):
    """IK both hands to the opposite elbow area in front of the chest (chest = world point ~ 1.25 m high in front)."""
    import mathutils
    c = mathutils.Vector(chest)
    P.reach(arm, "L", c + mathutils.Vector((0.10, 0, 0)))
    P.reach(arm, "R", c + mathutils.Vector((-0.10, 0, 0.03)))


def sit(arm, seat_h=0.47):
    """seated pose: thighs forward ~90 deg, shins down; drops the rig so the pelvis sits on the seat."""
    import people08 as P8
    ax, sg = P8._leg_axis(arm)
    for side in "LR":
        r = [0, 0, 0]; r[ax] = sg * 86; H.pose(arm, {"upperleg01." + side: tuple(r)})
        k = [0, 0, 0]; k[ax] = -sg * 88; H.pose(arm, {"lowerleg01." + side: tuple(k)})
    bpy.context.view_layer.update()
    hip = (arm.matrix_world @ arm.pose.bones["upperleg01.L"].head).z
    arm.location.z -= hip - (seat_h + 0.07)
