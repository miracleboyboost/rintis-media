"""#14 Lapindo timeline: ONE continuous camera (rule 47, no cuts). Times in seconds of voice (audio/paras.json).
Story states are keyed on these times; camera keys live in cam14.py."""
FPS = 24
VOICE_END = 102.69
END = 107.0                      # + quiet ending (camera pulls back, music fades)
NF = int(round(END * FPS))       # 2568 frames

P = [0.0, 6.56, 10.98, 18.2, 25.96, 32.68, 37.73, 46.77, 51.09, 57.58, 68.21, 73.81, 81.34, 90.7, 95.01, 99.09]


def fr(t):
    return int(round(t * FPS))


# geometry constants (metres). Vent at the origin, +y north, +x east. Camera mostly looks WEST.
POND = (-1200.0, 1200.0, -1100.0, 1200.0)     # inside the main dyke (x0, x1, y0, y1) ~ 5.5 km2
RING_R = 350.0                                # 2006 emergency ring dyke around the vent
SLICE = (0.0, 900.0, -800.0, 800.0)           # "cake slice" removed for the cross-section (x0, x1, y0, y1)
TRENCH_Z = -815.0                             # slice top rests here (trench floor)
ZS = 0.25                                     # depth exaggeration in the cross-section: real depth * ZS
RIVER_Y = -1600.0                             # Kali Porong centre line
RIG = (-170.0, 80.0)                          # Banjar Panji-1 style rig (2006 only)
CRANE = (-34.0, 10.0)                         # crane on the west lip of the vent (2007)

# state schedule (seconds)
T_REWIND = (10.6, 13.2)        # present -> 2006 (mud sinks, rig rises)
T_SPREAD = (18.2, 32.0)        # mud spreads, villages buried
T_RING = (24.0, 32.0)          # ring dyke rises 0 -> 6 m
T_FIRE = (32.6, 38.0)          # gas pipe fire on the ring dyke (ILUSTRASI)
T_BALLS = (39.0, 44.5)         # concrete balls lowered into the vent
T_SLICE_DOWN = (47.4, 50.8)    # slice sinks (mask on at start)
T_CRACK = (57.8, 65.0)         # crack + hot water rising through the clay
T_MAGMA = (68.2, 71.5)         # magma glow fades in
T_SLICE_UP = (76.2, 79.6)      # slice comes back (mask off at end)
T_DYKE = (81.4, 89.5)          # main dyke raised 6 -> 12 m
T_DREDGE = (90.7, 107.0)       # dredger + outflow to Kali Porong

# mud surface states z(r) = a - b*r  (r = distance from vent, metres; ground is z=0, below ground is hidden)
MUD = {"S0": (-6.0, 0.0), "S1": (1.5, 0.030), "S2": (5.0, 0.016), "S3": (13.0, 0.012), "S4": (14.0, 0.012), "S5": (12.5, 0.003)}
# (time, state): the surface blends linearly between consecutive entries
MUD_KEYS = [(0.0, "S5"), (T_REWIND[0], "S5"), (T_REWIND[1], "S1"), (18.2, "S1"), (25.9, "S2"), (32.0, "S3"),
            (46.0, "S4"), (81.4, "S4"), (89.5, "S5")]
# main dyke height (m) and ring dyke height
DYKE_KEYS = [(0.0, 12.0), (T_REWIND[0], 12.0), (T_REWIND[1], 0.0), (26.0, 0.0), (32.0, 5.0), (81.4, 5.0), (89.5, 12.0)]
RING_KEYS = [(0.0, 0.0), (24.0, 0.0), (32.0, 6.0)]
RIG_KEYS = [(0.0, -60.0), (T_REWIND[0], -60.0), (T_REWIND[1], 0.0), (26.0, 0.0), (32.0, -45.0)]
