"""#20 Taipei 101: timeline (s). Voice 119.41 s + quiet ending. ONE Blender shot, one continuous camera (rule 47).
Paragraph starts from kisahdaribumi/20-taipei101/audio/paras.json."""
FPS = 24
VOICE_END = 119.41
END = 124.0
NF = int(round(END * FPS))       # 2976

P = [0.0, 8.881, 12.071, 24.156, 28.595, 36.239, 43.987, 56.306, 63.571, 72.007, 79.007, 84.169, 92.856, 99.891, 107.0,
     113.842]


def fr(t):
    return int(round(t * FPS))


# ---------------------------------------------------------------- construction (time-lapse inside the shot)
T_REWIND = (11.4, 14.2)          # finished tower "un-builds" to the ground (cap 508 -> 0), camera goes down
T_CUT = (11.9, 42.0)             # ground section cutaway in front of the site (soil layers, pit, piles)
T_PILES = (15.2, 21.8)           # piles drive down, staggered, from the pit floor into the bedrock
T_MAT = (24.4, 27.2)             # mat foundation poured (rises 4.7 m)
T_COLS = (28.8, 35.0)            # 8 mega columns + core rise to ~ 70 m; concrete fill follows the steel
T_GROW = (36.4, 43.4)            # the tower grows to the roof + spire; outriggers every 8 floors flash on
T_FACADE_LAG = 18.0              # glass curtain wall trails the steel by this many metres
# ---------------------------------------------------------------- sway (rule 48: shown, exaggerated, tagged in Remotion)
T_SWAY0 = (44.6, 55.6)           # no damper: wind, the tower swings back and forth
T_OPEN = (49.6, 51.2)            # facade cutaway at floors 85-93 opens (south face)
T_VOID = (57.6, 60.6)            # floors 88-91 slabs removed -> atrium void between 87 and 92
T_PLATES = (64.0, 69.6)          # 41 plates lowered + stacked into the ball
T_CABLES = (72.4, 74.8)          # 8 cables + cradle
T_DAMP = (75.6, 77.6)            # 8 hydraulic dampers below
T_WIND = (79.4, 84.0)            # wind pushes the tower to the right (+x)
T_SWING = (84.2, 92.4)           # ball lags and swings opposite; sway dies out
T_HEAT = (93.0, 98.6)            # dampers glow (energy -> heat)
T_STORM = (99.4, 112.6)          # Soudelor: overcast, gusts, ball swings 1 m; tower stays calm
T_CLOSE = (114.6, 116.2)         # facade cutaway closes again
