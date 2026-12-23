"""#21 Piramida Giza: timeline (s) + site layout (m). Voice 145.15 s + quiet ending. ONE Blender shot, one continuous
camera (rule 47). Paragraph starts from kisahdaribumi/21-piramida/audio/paras.json.
Axes: +x east, +y north, z up; pyramid centre at the origin, plateau ground z = 0."""
import math

FPS = 24
VOICE_END = 145.15
END = 149.6
NF = int(round(END * FPS))       # 3590

P = [0.0, 11.526, 17.123, 23.764, 30.641, 39.606, 46.979, 56.546, 64.546, 73.111, 79.752, 85.923, 97.24, 108.756,
     117.384, 128.71, 138.069]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- the Great Pyramid (Khufu)
HALF = 115.2                     # base half side (230.4 m)
HEIGHT = 146.6                   # original height
COURSE = 1.0                     # course height used for the stepped core (real courses 0.5-1.5 m)
SLOPE = HEIGHT / HALF            # tan(51.84 deg)


def half_w(z):
    return HALF * (1.0 - z / HEIGHT)


# ---------------------------------------------------------------- layout (everything the camera visits is close)
KH_HOOK = (120.0, -440.0)        # Khufu + vizier looking at the finished pyramid (hook)
GNOMON = (55.0, -90.0)           # shadow stick on the levelled bedrock (alignment)
KH_GN = (58.5, -94.0)            # Khufu at the cord-stretching (foundation) with the vizier
QUARRY = (15.0, -200.0)          # quarry centre (south of the pyramid, as Khufu's real quarry)
QUARRY_BOX = (-55.0, 85.0, -240.0, -180.0)
QUARRY_Z = -7.0                  # quarry floor
LANE_Y = (-138.0, -128.0)        # two sledge lanes (dry / wet sand) on the causeway, hauling west from the quay
LANE_X = (160.0, 147.0)          # sledge front x at the start / end of the haul
APP_X = (96.0, 103.0)            # steep approach ramp (Hatnub style: slope + stairs + posts) at the south-east
APP_Y = (-172.0, -118.0)
APP_Z = 10.0                     # where it meets the spiral ramp
ESCARP_X = (160.0, 196.0)        # plateau edge down to the floodplain (east)
FLOOD_Z = -20.0
HARBOUR = (250.0, -125.0)        # basin of the Khufu branch harbour
HARB_BOX = (204.0, 330.0, -200.0, -40.0)
WATER_Z = -21.0
QUAY_X = 206.0
QUAY_Z = -17.6
BLOCK_DEMO = (209.0, -118.0)     # the single 2.5 t block with a man beside it (on the quay)
VILLAGE = (147.0, -212.0)        # workers' town (bakeries, beer jars)
VILLAGE_BOX = (118.0, 176.0, -236.0, -188.0)
CROWD = (98.0, -147.0)          # workers gathered near the foot at the end, Khufu with them
KH_END = (96.0, -150.0)

# ---------------------------------------------------------------- events
T_REWIND = (17.4, 20.0)          # finished pyramid un-builds (casing off, core top-down) back to bare sand
T_SAND = (20.2, 23.6)            # sand layer sinks away from the base square, bedrock appears
T_FLAT = (21.8, 25.0)            # rough bedrock flattens
T_GNOMON = (28.6, 43.0)          # gnomon + Khufu/vizier/surveyors visible
T_SHADOW = (31.4, 37.4)          # sun sweeps, the shadow tip is marked with small stones
T_LINE = (36.2, 38.8)            # north-south cord + corner stakes
T_BOATS = (45.6, 55.2)           # boats glide into the harbour
T_GROW1 = (65.0, 71.4)           # first courses (0 -> 16 m), approach ramp built
H1 = 16.0
T_SLEDGE = (73.4, 84.6)          # two sledges hauled side by side (dry vs wet sand)
T_GROW2 = (86.2, 96.2)           # the pyramid grows to the top with the spiral ramp
T_HAUL = (98.6, 107.6)           # sledge up the steep approach ramp, rope round wooden posts
T_CASE = (117.8, 127.0)
T_STRIP = (139.2, 147.4)          # thousands of years in seconds: the casing falls away bottom-up -> the pyramid as it is today          # white casing from the apex down, ramp dismantled with it
