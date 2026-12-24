"""#19 GPS: timeline. Voice 139.83 s + quiet ending. Two Blender shots joined in Remotion through the phone screen
(map-app zoom): CITY (person + phone, start and end) and SPACE (Earth + satellites, the whole explanation)."""
FPS = 24
VOICE_END = 139.83
END = 144.0
NF = int(round(END * FPS))       # 3456

# paragraph starts (s) from kisahdaribumi/19-gps/audio/paras.json
P = [0.0, 10.282, 23.245, 31.323, 44.782, 57.328, 63.455, 69.465, 75.434, 83.948, 92.026, 106.921, 113.254, 126.388,
     137.559]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- shot ranges (s); Remotion cross-fades the joins
CITY_A = (0.0, 10.6)              # push over the shoulder into the phone screen
SPACE = (12.8, 125.2)             # starts above Jakarta (after the map-app zoom out), ends above Jakarta again
CITY_B = (127.0, END)             # pull back out of the phone screen, rise above the street

# ---------------------------------------------------------------- space events
T_KAL_PLAN = (14.2, 17.4)         # planned route (Anchorage -> Seoul, offshore) draws on
T_KAL_ACT = (15.6, 20.4)          # actual track, plane icon flies it, strays over Kamchatka + Sakhalin
T_KAL_DOWN = 20.6                 # shot down: icon gone, red cross
T_KAL_OFF = 27.5                  # routes hidden (out of frame by then)
T_ORBITS = (24.0, 28.8)           # 6 orbit rings draw on
T_SATS = (24.4, 30.4)             # 31 satellites pop in, staggered
T_CUT = (38.8, 40.2)              # hero side panel slides open: atomic clock
T_PING = (40.4, 44.8)             # hero antenna sends pulses (rings)
T_TRAVEL = (44.6, 53.6)           # the pulse travels S1 -> Jakarta (slow motion)
T_RX = 53.6                       # Jakarta receives (glow)
T_C = [(57.8, 60.0), (63.6, 65.8), (69.6, 71.6), (75.6, 77.6)]     # range circles draw on (clock error included)
T_PTS = 66.0                      # C1 x C2: two points
T_PT_OFF = 71.9                   # the wrong point vanishes
T_FIX = (78.0, 80.4)              # 4th satellite: circles shrink to the true ranges
T_PIN = 80.8                      # "Ketemu: kamu" pin
T_CIRC_OFF = 85.0                 # circles hidden (camera left)
T_CLOCK2 = (92.0, 106.5)          # relativity: satellite clock runs fast (Remotion numbers on the cutaway)
T_UPLINK = (115.4, 119.2)         # ground station (Diego Garcia) uplink beam -> S1
T_CUT_CLOSE = (108.0, 109.4)      # hero panel closes again

# dives between the wide views and the hero close-up: S1 is drawn bigger than true scale so it stays a
# satellite (not a dot) on the way in/out. (t0, t1, wide end). Also the frames re-rendered after render 1.
BOOST = [(29.0, 38.4, 0), (87.0, 93.6, 0), (106.6, 114.4, 1)]
RERENDER = [(29.0, 38.4), (83.0, 93.6), (106.6, 114.4)]
