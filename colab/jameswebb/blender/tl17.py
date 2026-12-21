"""#17 James Webb timeline: ONE continuous camera (rule 47, no cuts). Times = seconds of the voice
(kisahdaribumi/17-jameswebb/audio/paras.json). Story states are keyed on these times; camera keys live in cam17.py.

World (metres, real size): Webb at the origin. Sunshield in the XY plane (long axis 21.2 m along x, 14.2 m along y),
bottom (hot) layer at z=0, telescope above it, primary mirror facing +y. The Sun shines from below (D_SUN).
Far objects sit on huge shells: galaxies at 3e7 m, the Earth 2.5e6 m away along D_EARTH (and 2.5 km away during the
launch part, scale 1:100: radius 63.7 km)."""
import math
FPS = 24
VOICE_END = 117.03
END = 121.0                       # + quiet ending (camera pulls back, music fades)
NF = int(round(END * FPS))        # 2904 frames

P = [0.0, 9.44, 13.12, 25.77, 35.86, 45.64, 55.57, 65.5, 76.48, 94.09, 98.33, 106.75]


def fr(t):
    return int(round(t * FPS))


def _n(v):
    l = math.sqrt(sum(c * c for c in v)); return tuple(c / l for c in v)


D_SUN = _n((0.10, 0.40, -1.0))    # towards the Sun (below the sunshield)
D_EARTH = _n((-0.354, -0.122, -0.927))  # towards the Earth: far below the sunshield, near the Sun (as at L2)
D_GAL = _n((-0.30, 1.0, 0.32))    # towards the hero galaxy (in front of the mirror)
D_Z14 = _n((-0.6626, -0.7359, 0.1392))  # MoM-z14: a tiny red galaxy, in the sky above Webb as seen at the "terkunci" view
R_GAL = 3.0e7
R_EARTH = 63710.0                 # 1:100
EARTH_FAR, EARTH_NEAR = 1.0e7, 99100.0   # near: Earth disc radius 40 deg (launch), far: 0.36 deg

# primary mirror: centre, facing +y (tilted up a little)
PM_C = (0.0, -1.6, 4.7)
PM_TILT = 8.0                     # deg, boresight above the horizon
TOWER = 1.2                       # deployable tower stroke (stowed = lowered)

# ---------------------------------------------------------------- story times
T_RIBBON = (16.2, 21.2)           # light from the galaxy travels to Webb
T_RIB_VIS = (15.4, 36.2)
T_HUBBLE_IN, T_HUBBLE_OUT = (40.8, 42.0), (44.6, 45.8)
T_RING_IN, T_RING_OUT = (43.2, 44.3), (57.0, 58.2)
T_FOLD = (53.0, 55.2)             # wings fold back ("dilipat seperti origami")
T_SMFOLD = (53.4, 55.6)           # secondary mirror tripod folds down
T_REWIND = (76.6, 79.2)           # back to Dec 2021: sunshield folds, fairing closes, Earth comes near
T_FAIRING = (80.6, 82.4)          # fairing halves open and drift away
T_SEP = (82.2, 85.0)              # upper stage separates
T_EARTH_OUT = (82.6, 88.0)        # Earth recedes to "1,5 juta km"
T_SOLAR = (82.6, 83.8)
T_PALLET = (85.4, 87.2)           # sunshield pallets fold down
T_BOOM = (87.2, 89.4)             # mid-booms extend, membranes unfurl
T_TENSION = (89.4, 90.8)          # layers separate
T_TOWER = (90.6, 91.8)
T_SMDEP = (91.6, 93.4)            # secondary mirror tripod deploys
T_WINGS = (94.3, 96.6)            # wings unfold ...
T_LOCK = 97.1                     # ... and latch
