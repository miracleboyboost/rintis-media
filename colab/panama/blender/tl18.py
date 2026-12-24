"""#18 Panama: timeline + layout. Voice 169.9 s + quiet ending; one world, one continuous camera.
Old Gatun-style locks at the origin (sea north, lake south), new locks (2016) east, history sets in the east hills."""
import math

FPS = 24
VOICE_END = 169.91
END = 174.5                      # + quiet ending (camera pulls back, music fades)
NF = int(round(END * FPS))       # 4188 frames
# paragraph starts (s)
P = [0.0, 9.2, 19.84, 31.68, 42.5, 55.46, 68.92, 83.01, 92.78, 108.62, 119.91, 130.0, 142.57, 149.86, 159.87]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- old locks (1914): 3 steps, 2 lanes
LEV = [0.0, 8.67, 17.33, 26.0]          # sea, step 1, step 2, lake
L_CH = 320.0                            # chamber pitch (gate to gate)
W_CH = 33.5                             # chamber width (110 ft)
CW = 18.0                               # centre wall
SW = 16.0                               # side walls
Y0 = 480.0                              # sea gate line; gates at Y0 - j * L_CH
LANE_X = {"W": -(W_CH + CW) / 2, "E": (W_CH + CW) / 2}      # lane centre lines (+-25.75)
X_OUT = W_CH + CW / 2 + SW              # 58.5: outer face of the side walls
DEPTH = 12.8                            # floor below the low water of each chamber


def gate_y(j):
    return Y0 - j * L_CH


def ch_y(k):
    """(north, south, centre) y of chamber k (0 = sea side)."""
    n, s = gate_y(k), gate_y(k + 1)
    return n, s, (n + s) / 2


def floor_z(k):
    return LEV[k] - DEPTH


def wall_top(k):
    return LEV[k + 1] + 2.5


PAD = [3.0, 11.5, 20.0]                 # graded ground beside each chamber
CTRL = (0.0, -150.0)                    # control house on the centre wall (+ flag pole)

# ---------------------------------------------------------------- new locks (Agua Clara, 2016), hidden before
NX = 380.0                              # lane centre
NW = 55.0                               # chamber width
NSW = 20.0                              # walls
NL = 427.0                              # chamber pitch
NY0 = 640.0                             # sea gate; steps at NY0 - j*NL
BAS_X = (NX + NW / 2 + NSW + 8.0, NX + NW / 2 + NSW + 8.0 + 3 * 34.0)   # water-saving basins east of the lane


# ---------------------------------------------------------------- landscape
COAST_Y = 700.0                         # shore line (north); the sea is z < 0 beyond
DAM_Y = -560.0                          # Gatun Dam crest line (west of the locks)
DAM_X = (-2300.0, -66.0)
DAM_CREST = 32.0
CUT_X = 980.0                           # French cut centre line (runs N-S through the east hill)
CUT_Y = (-620.0, 690.0)
CUT_BOT = 2.0                           # the French never got down to sea level
SWAMP1 = (690.0, 560.0, 70.0, 45.0)     # mosquito swamp near the coast (cx, cy, rx, ry)
SWAMP2 = (700.0, -430.0, 60.0, 38.0)    # swamp drained by the Americans
CAMP_F = (800.0, -150.0)                # French huts + cemetery
CAMP_US = (640.0, -350.0)               # American houses with screened verandas
SLIDE = (CUT_X - 34.0, 60.0)            # landslide on the west wall of the cut

# ---------------------------------------------------------------- state schedule (seconds)
T_PAST = 24.2                           # off screen: the present-day works vanish (locks, dam, lake, new locks)
T_DIG = (32.6, 41.6)                    # the French dig the cut (depth grows)
T_SLIDE = (43.4, 46.4)                  # landslide into the cut
T_SICK = (45.0, 50.5)                   # mosquito swarm thick over the camp
T_GRAVES = (48.4, 51.2)                 # crosses appear, row by row
T_RUST = (52.0, 55.0)                   # machines abandoned: rust, workers gone
T_USFLAG = (57.6, 60.0)                 # US flag raised at the camp
T_DRAIN = (61.8, 64.6)                  # swamp water sinks, ditch shows
T_SCREEN = (63.4, 65.4)                 # verandas get their screens
T_MOSQ_END = 66.6                       # swarm gone ("demam kuning hilang")
T_DAM = (72.8, 75.6)                    # dam rises (Chagres dibendung)
T_LAKE = (74.6, 79.0)                   # lake fills 3.5 -> 26
T_LOCKS = (78.6, 82.0)                  # the lock walls rise out of the excavation
T_FILL0 = (80.4, 82.6)                  # chambers fill ("kapalnya yang dinaikkan")
T_SHIPS = 83.4                          # ships in the convoy appear (out of view)
T_ENTER = (83.0, 89.4)                  # hero ship H enters east chamber 0 from the sea
T_GATE0 = (89.6, 91.6)                  # gate 0 closes behind it
T_REVEAL = (90.4, 91.8)                 # cutaway: earth + outer wall skin sink, culvert shows
T_VALVE = (92.6, 93.6)                  # valve rises
T_FLOW = (94.0, 105.5)                  # water rushes through the culvert
T_RISE = (97.4, 104.8)                  # chamber 0 east fills 0 -> 8.67, H rises
T_CLOSE = (105.0, 106.6)                # cutaway closes again
T_DOWN = (115.6, 119.6)                 # ship D (west lane, chamber 1) goes down 17.33 -> 8.67
T_FLAG = (131.4, 134.2)                 # US flag down, Panama flag up
T_NEW = 134.4                           # new locks exist from here (out of view)
T_DRAINOUT = (143.6, 149.2)             # discharge boil at the sea end
T_DROUGHT = (150.6, 155.0)              # lake 26 -> 24.2
T_RAIN = (163.0, 172.0)                 # lake recovers to 26
T_OPEN = (166.6, 169.2)                 # east lane lake gate opens ("membuka pintunya"), tanker S2 moves out
T_NEWDIG = (136.4, 137.6)               # new locks site dug (in view, time-lapse)
T_NEWGROW = (137.6, 140.0)              # new lock walls rise


def interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a) if b > a else 1.0
            return va + (vb - va) * u
    return keys[-1][1]


def lake_keys():
    return [(0.0, 26.0), (T_PAST - 0.1, 26.0), (T_PAST, 3.5), (T_LAKE[0], 3.5), (T_LAKE[1], 26.0),
            (T_DROUGHT[0], 26.0), (T_DROUGHT[1], 24.2), (T_RAIN[0], 24.2), (T_RAIN[1], 26.0)]
