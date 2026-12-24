"""split road/green/water triangles exactly along the cutaway edges (so the section and the pit get clean borders).
in: data/tpe.npz (npz metres) -> out: data/tpe_cut.npz (same keys; triangles crossing the edges split)."""
import numpy as np, shapely
from shapely.geometry import box
TW = np.array([-30.0, 40.0])           # tower centre (npz) = city20.TW_NPZ
CUT = box(-140 + TW[0], -400 + TW[1], 140 + TW[0], -30 + TW[1])
PIT = box(-45 + TW[0], -30 + TW[1], 45 + TW[0], 45 + TW[1])
REG = CUT.union(PIT)
d = dict(np.load("../data/tpe.npz"))
for k in ("road_major", "road_minor", "green", "water"):
    v, f = d[k + "_v"].astype(np.float64), d[k + "_f"]
    V, F = [], []
    n_split = 0
    for t in f:
        P = v[t]
        tri = shapely.Polygon(P)
        if not tri.is_valid or tri.area < 1e-4:
            continue
        if not tri.intersects(REG.boundary):
            b = len(V); V.extend(P.tolist()); F.append((b, b + 1, b + 2)); continue
        n_split += 1
        for part in (tri.intersection(REG), tri.difference(REG)):
            for g in getattr(part, "geoms", [part]):
                if g.geom_type != "Polygon" or g.area < 1e-3:
                    continue
                for tt in shapely.constrained_delaunay_triangles(g).geoms:
                    c = np.asarray(tt.exterior.coords)[:3]
                    b = len(V); V.extend(c.tolist()); F.append((b, b + 1, b + 2))
    d[k + "_v"] = np.asarray(V, np.float32); d[k + "_f"] = np.asarray(F, np.int32)
    print(k, len(f), "->", len(F), "split", n_split)
np.savez_compressed("../data/tpe_cut.npz", **d)
