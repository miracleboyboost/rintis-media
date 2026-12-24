"""#22 Autograph Tower: timeline (s). Voice 145.32 s + quiet ending. ONE Blender shot, one continuous camera
(rule 47). Paragraph starts from kisahdaribumi/22-autograph/audio/paras.json."""
FPS = 24
VOICE_END = 145.32
END = 150.0
NF = int(round(END * FPS))       # 3600

P = [0.0, 8.574, 17.148, 22.666, 28.68, 32.683, 43.228, 52.586, 58.84, 62.451, 72.579, 78.018, 85.469, 96.048,
     104.363, 110.455, 117.174, 126.989, 135.678, 140.569]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- problem: soft soil
T_CUT = (17.6, 93.0)             # ground section in front of the site opens (soft soil layers)
T_SINK = (23.2, 27.6)            # the finished tower on a shallow footing sinks + tilts into the mud (exaggerated)
T_REWIND = (28.0, 30.2)          # tower "un-builds" to the empty site (tilt undone on the way)
# ---------------------------------------------------------------- 1: bored piles (hero pile on the section plane)
T_RIG = (28.6, 57.6)             # drilling rig + crane stand at the hero pile
T_BORE = (29.6, 35.2)            # auger goes down to -85, the hole (filled with slurry) follows
T_SLURRY_HI = (33.0, 36.4)       # slurry highlighted (label in Remotion)
T_CAGE = (36.0, 38.6)            # rebar cage lowered into the hole
T_POUR = (38.8, 42.6)            # tremie: concrete rises from the bottom, slurry pushed up and out
T_PILES = (45.6, 51.6)           # all other piles (time-lapse), staggered
T_GRIP = (53.0, 57.6)            # friction arrows along the front-row piles, top -> bottom
# ---------------------------------------------------------------- 2: basement + raft
T_DWALL = (58.4, 59.6)           # diaphragm walls around the pit
T_DIG = (59.6, 63.4)             # soil inside the pit dug out to -30 (6 basement floors), pile heads appear
T_RAFT_BAR = (63.6, 65.4)        # raft rebar mat over the pile heads
T_RAFT = (65.4, 70.0)            # raft poured (-30 -> -26)
T_BASE = (72.8, 77.4)            # basement floors B6..B1 + ground slab, core rises from the raft to the ground
# ---------------------------------------------------------------- 3: core + climbing formwork, floors follow
T_CLIMB = (78.2, 85.0)           # stepwise: rig climbs one floor, core poured to it (5 cycles)
T_GROW = (85.4, 94.6)            # time-lapse to the roof (345 m); crown + spire at the end
SLAB_LAG = 6                     # floors the slabs/columns trail the core
FACADE_LAG = 13                  # floors the curtain wall trails the core
# ---------------------------------------------------------------- climax: wind + quake, belt truss
T_SWAY0 = (96.4, 103.6)          # without the belt: wind + quake, top sways (exaggerated, tagged in Remotion)
T_OPEN = (105.0, 107.4)          # curtain wall at floors 32-38 opens on the camera sides
T_BELT = (110.8, 115.6)          # belt truss panels appear around the perimeter (flash)
T_SWAY1 = (117.4, 124.6)         # with the belt: same push, much smaller sway; perimeter columns glow
T_CLOSE = (126.4, 128.4)         # curtain wall closes
# ---------------------------------------------------------------- ending
T_CUT2 = (137.0, 151.0)          # section opens again under the finished tower (piles 85 m below "your feet")
