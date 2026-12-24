"""Douglas DC-3 / C-47 key dimensions (metres). x forward, y left, z up.
Fuselage reference: centreline z=0 in the cabin, nose tip at x=NOSE_X.
Real: length 19.66, span 28.96, height 5.16 (on ground), prop dia 3.51."""
import math

L = 19.66
NOSE_X = 8.0
TAIL_X = NOSE_X - L

def lerp_table(tab, s):
    for (s0, v0), (s1, v1) in zip(tab, tab[1:]):
        if s0 <= s <= s1:
            t = (s - s0) / (s1 - s0) if s1 > s0 else 0
            t = t * t * (3 - 2 * t) if False else t
            return v0 + (v1 - v0) * t
    return tab[0][1] if s < tab[0][0] else tab[-1][1]

# s = distance from nose tip (m)
# half width (y), half height (z), centre z
HW = [(0, 0.0), (0.12, 0.42), (0.4, 0.70), (0.9, 0.93), (1.6, 1.08), (2.6, 1.19), (3.6, 1.245), (4.5, 1.25),
      (9.8, 1.25), (11.5, 1.13), (13.5, 0.92), (15.5, 0.68), (17.5, 0.43), (19.0, 0.22), (19.5, 0.10), (19.66, 0.0)]
HH = [(0, 0.0), (0.12, 0.40), (0.4, 0.66), (0.9, 0.90), (1.6, 1.07), (2.6, 1.22), (3.6, 1.32), (4.5, 1.35),
      (9.8, 1.35), (11.5, 1.23), (13.5, 1.01), (15.5, 0.76), (17.5, 0.50), (19.0, 0.28), (19.5, 0.14), (19.66, 0.0)]
ZC = [(0, -0.30), (0.9, -0.22), (1.6, -0.15), (2.6, -0.06), (3.6, -0.01), (4.5, 0.0), (9.8, 0.0), (11.5, 0.10),
      (13.5, 0.28), (15.5, 0.50), (17.5, 0.72), (19.0, 0.88), (19.66, 0.92)]

def section(s):
    return lerp_table(HW, s), lerp_table(HH, s), lerp_table(ZC, s)

def s_of_x(x):
    return NOSE_X - x

# wing
WING_LE_S = 5.6            # root leading edge, distance from nose
ROOT_CHORD = 4.40
CENTRE_HALF = 3.90          # centre section half span (flat)
TIP_Y = 14.48
TIP_CHORD = 1.55
DIHEDRAL = math.radians(5.0)
WING_Z = -0.80              # chord plane at the root (low wing)
NACELLE_Y = 3.35
PROP_R = 1.755
