"""#15 Gambut Kalimantan timeline: ONE continuous camera (rule 47, no cuts). Times in seconds of voice
(kisahdaribumi/15-gambut/audio/paras.json). Story states are keyed on these times; camera keys live in cam15.py.

World (metres): +y north, +x east, ground z=0. The cross-section wall is the plane y=0 (faces south, -y);
the removable "slice" south of it is lowered while we look at the peat profile. A drainage canal runs north-south
at x=CANAL_X through the degraded (cleared) peatland; intact swamp forest starts east of FOREST_X. The fire front
comes from the north (hook) and reaches the wall at ~48 s."""
FPS = 24
VOICE_END = 109.82
END = 114.0                      # + quiet ending (camera pulls back, music fades)
NF = int(round(END * FPS))       # 2736 frames

P = [0.0, 8.078, 11.767, 20.811, 32.494, 41.146, 44.444, 55.891, 63.656, 67.815, 81.274, 87.21, 96.907, 104.671]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- geometry
CANAL_X = -28.0                  # canal centre line (runs along y)
CANAL_W = 8.0                    # top width
CANAL_D = 3.4                    # depth below ground
FOREST_X = 45.0                  # intact forest east of this
DEGR_X0 = -900.0                 # degraded zone west edge (forest again beyond)
DEGR_Y = 1800.0                  # degraded zone spans |y| < DEGR_Y
SLICE = (-46.0, 16.0, -26.0, 0.0)   # removed block (x0, x1, y0, y1): wall at y=0 faces south
PEAT_D = 10.5                    # peat thickness at the wall (m)
TRENCH_Z = -13.0                 # trench floor (slice top rests here)
DAM_Y = -60.0                    # sekat kanal (canal block), downstream (south) of the section
WELL = (-9.0, 0.0)               # sumur bor pipe, half in the wall face so the section shows it going down
HELI_DROP = (-15.0, 22.0)        # where the bucket releases
IGN_X = -15.0                    # where the fire enters the peat at the wall (embers spread from here)
SMOKE2 = (2.0, 9.0)              # "beberapa hari kemudian, asap muncul lagi di tempat lain"

# ---------------------------------------------------------------- state schedule (seconds)
T_SLICE_DOWN = (21.6, 24.6)
T_SLICE_UP = (97.6, 100.6)
T_DRAIN = (34.6, 40.6)           # canal drains: canal water + water table drop
T_FLAMES = (44.0, 59.6)          # surface flames at the site (out after the water drop)
T_EMBER = (47.0, 95.0)           # embers in the wall (fade as the peat is rewetted)
T_HELI = (51.5, 66.0)            # helicopter in the scene
T_DROP = (57.2, 59.4)            # bucket release
T_SMOKE2 = (63.9, 112.0)
T_DAM = (87.4, 90.6)             # canal block rises
T_WELL = (86.0, 102.0)           # workers + pump visible
T_SPRAY = (90.4, 101.0)          # water jet
T_REWET = (89.0, 96.0)           # water table + canal (north of the dam) rise again

# water table depth below ground far from the canal (m, negative) and canal water level (z)
WT_KEYS = [(0.0, -0.25), (T_DRAIN[0], -0.25), (T_DRAIN[1], -1.7), (T_REWET[0], -1.7), (T_REWET[1], -0.3)]
CANAL_KEYS = [(0.0, -0.55), (T_DRAIN[0], -0.55), (T_DRAIN[1], -2.75), (T_REWET[0], -2.75), (T_REWET[1], -0.6)]

# fire front (y of the front line in the degraded zone, north -> south)
FRONT_KEYS = [(0.0, 236.0), (20.0, 160.0), (44.0, 30.0), (48.4, 0.8), (END, 0.8)]
# ember spread radius in the wall from IGN_X (m)
EMBER_KEYS = [(0.0, 0.0), (T_EMBER[0], 0.0), (55.0, 9.0), (63.0, 17.0), (80.0, 30.0), (89.0, 34.0)]


def interp(keys, t):
    """linear, same as the LINEAR shader/socket keys"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a) if b > a else 1.0
            return va + (vb - va) * u
    return keys[-1][1]


def front_time(y):
    """first time the fire front reaches latitude y (None if never)."""
    for (a, va), (b, vb) in zip(FRONT_KEYS, FRONT_KEYS[1:]):
        if vb <= y <= va and va != vb:
            return a + (b - a) * (va - y) / (va - vb)
    return 0.0 if y > FRONT_KEYS[0][1] else None
