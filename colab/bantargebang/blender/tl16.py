"""#16 Bantargebang timeline: ONE continuous camera (rule 47, no cuts). Times in seconds of the voice
(kisahdaribumi/16-bantargebang/audio/paras.json). Story states are keyed on these times; camera keys live in cam16.py.

World (metres): +x east, +y north, ground z=0. Main mound M centred at the origin (terraced, 48 m = ~16 storeys),
four older mounds around it inside the 110 ha site. The kampung lies south of the site along the access road
(x = ROAD_X); the house of the story is HOUSE. Trucks run a loop: north lane up the road, up the ramp on M's east side
to the top deck, back down the ramp and south again."""
FPS = 24
VOICE_END = 112.43
END = 116.5                      # + quiet ending (camera pulls back, music fades)
NF = int(round(END * FPS))       # 2796 frames

P = [0.0, 8.89, 13.2, 17.86, 24.92, 34.12, 42.62, 48.71, 57.91, 64.0, 72.5, 78.43, 83.48, 93.88, 101.33, 108.31]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- layout
LAYER_H = 6.0                    # one fill lift (soil-covered) per terrace
RUN, BENCH = 9.4, 2.6            # slope run per lift (~33 deg) + bench width
# mounds: (cx, cy, half_x, half_y, corner_r, lifts, rot_deg)
MOUNDS = {
    "M": (0.0, 0.0, 160.0, 130.0, 45.0, 8, 0.0),
    "B": (440.0, 60.0, 170.0, 140.0, 50.0, 7, 8.0),
    "C": (-340.0, 290.0, 170.0, 165.0, 55.0, 6, -6.0),
    "D": (150.0, 460.0, 230.0, 160.0, 55.0, 7, 4.0),
    "E": (-370.0, -40.0, 115.0, 110.0, 45.0, 5, 0.0),
}
SITE = (-580.0, 640.0, -265.0, 650.0)     # 1220 x 915 m = 111.6 ha (110 ha in the sources)
ROAD_X = 60.0
GATE_Y = -272.0
HOUSE = (41.0, -440.0)          # front door faces east (the road); traffic keeps left
PICK = (ROAD_X - 2.4, -441.0)    # where the garbage truck stops for the bag
RDF = (-70.0, -355.0)            # RDF plant (shed centre), next to the kampung
DECK_DUMP = (-10.0, -8.0)          # where the hero load is dumped on M's top deck
SLIDE = (-150.0, -5.0)           # centre of the landslide on M's west face

# ramp centre line (x, y, z): gate -> up M's east flank -> top deck
RAMP = [(ROAD_X, GATE_Y, 0.0), (120.0, -248.0, 0.0), (178.0, -198.0, 5.0), (196.0, -120.0, 15.0), (192.0, -40.0, 25.0),
        (166.0, 22.0, 34.0), (118.0, 44.0, 42.0), (64.0, 36.0, 48.0), (36.0, 22.0, 48.0)]

# ---------------------------------------------------------------- state schedule (seconds)
T_PICK = (18.6, 20.4)            # the bag goes from the kerb into the truck
T_TRUCK_GO = 21.0                # hero truck drives off north
T_DUMP = (36.2, 38.2)            # dump truck on the deck tips its load (bag on top)
T_PUSH = (38.8, 40.2)            # dozer pushes the heap flat
T_COVER = (40.6, 41.9)           # the next load lands on top: bag gone
T_REWIND = (45.2, 47.4)          # "sejak 1989": time runs back, the mounds sink to the ground
T_GROW = (49.6, 57.0)            # lift by lift back to today
T_BOUNDARY = (48.6, 55.4)        # 110 ha outline on the ground
T_VENT = (64.6, 72.6)            # methane: vents + haze wisps
T_SLIDE = (73.0, 76.6)           # west face slides
T_SORT = (88.6, 90.2)            # sorting bins appear at the house
T_RDF = (95.0, 101.5)            # RDF plant busy (conveyor, smoke-free)

# cap height of every mound (Geometry Nodes min(z, cap)): full -> 0 -> full in lifts
CAP_FULL = 60.0


def cap_keys():
    a, b = T_REWIND
    k = [(0.0, CAP_FULL), (a, CAP_FULL), (a + 0.25, 48.0), (b, -0.4), (T_GROW[0], -0.4)]
    g0, g1 = T_GROW
    n = 8
    step = (g1 - g0) / n
    for i in range(n):
        t0 = g0 + i * step
        k += [(t0 + step * 0.70, (i + 1) * LAYER_H)]          # lift spreads, then a short pause (next day's work)
        k += [(t0 + step, (i + 1) * LAYER_H)]
    k += [(g1 + 0.3, CAP_FULL)]
    return k


def interp(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a) if b > a else 1.0
            return va + (vb - va) * u
    return keys[-1][1]
