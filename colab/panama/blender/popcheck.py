"""pop check: things that appear/vanish/jump at a given time must be out of frame then (or behind the camera)."""
import numpy as np
import tl18 as T, cam18
from cam18 import sample, project

def box(x0, x1, y0, y1, z0, z1, n=4):
    xs, ys, zs = np.linspace(x0, x1, n), np.linspace(y0, y1, n), np.linspace(z0, z1, 2)
    return np.array([(x, y, z) for x in xs for y in ys for z in zs])

EV = [
    ("T_PAST locks/dam/lake/newlocks", T.T_PAST, np.vstack([box(-60, 60, -520, 520, 0, 30), box(-2300, -66, -580, -540, 0, 32, 8),
                                                             box(-2500, -200, -2000, -600, 3, 26, 6), box(300, 620, -700, 700, 0, 30)])),
    ("T_PAST anchorage", T.T_PAST, box(-1800, 2200, 1500, 3600, 0, 30, 6)),
    ("T_DAM hist", T.T_DAM[0], np.vstack([box(940, 1010, -360, 500, 2, 80), box(740, 880, -220, -100, 0, 12), box(590, 680, -380, -310, 0, 10),
                                          box(750, 910, -440, -420, 0, 3)])),
    ("anchorage back", T.T_DAM[0], box(-1800, 2200, 1500, 3600, 0, 30, 6)),
    ("H appears", T.T_LOCKS[0], box(10, 42, 455, 745, 0, 35)),
    ("lake ships", 88.0, box(-1000, -200, -1900, -1050, 26, 45)),
    ("swarm cam off", 33.1, box(620, 645, 615, 635, 4, 11)),
]
bad = 0
for name, t, pts in EV:
    hit = 0
    for dt in (-1 / 24, 0, 1 / 24):
        p, g, l = sample(t + dt)
        q = project(p, g, l, pts)
        ins = (q[:, 2] > 0) & (q[:, 0] > -0.02) & (q[:, 0] < 1.02) & (q[:, 1] > -0.02) & (q[:, 1] < 1.02)
        hit = max(hit, int(ins.sum()))
    print(f"{'POP ' if hit else 'ok  '} {name:32s} t={t:6.2f} pts in frame {hit}")
    bad += hit > 0
print("popcheck:", bad)
