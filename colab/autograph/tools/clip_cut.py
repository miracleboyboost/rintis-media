"""split road/green/water triangles exactly along the cutaway edges (clean borders for the section and the pit).
in/out: data/agt.npz (tower frame, metres). Edges = tower22.CUT_BOX / PIT."""
import numpy as np, shapely
from shapely.geometry import box
CUT = box(-150, -420, 150, -31)
PIT = box(-38, -31, 38, 38)
REG = CUT.union(PIT)
d = dict(np.load("../data/agt.npz"))
for k in ("road_major", "road_minor", "green", "water"):
    v, f = d[k + "_v"].astype(np.float64), d[k + "_f"]
    c = v[f].mean(1)
    near = (np.abs(c[:, 0]) < 900) & (c[:, 1] > -900) & (c[:, 1] < 500)
    V, F = [v[f[~near]].reshape(-1, 2)], []
    nfar = int((~near).sum()); F.append(np.arange(nfar * 3).reshape(-1, 3))
    VV, FF = [], []
    base = nfar * 3; n_split = 0
    for t in f[near]:
        P = v[t]
        tri = shapely.Polygon(P)
        if not tri.is_valid or tri.area < 1e-4:
            continue
        if not tri.intersects(REG.boundary):
            b = base + len(VV); VV.extend(P.tolist()); FF.append((b, b + 1, b + 2)); continue
        n_split += 1
        for part in (tri.intersection(REG), tri.difference(REG)):
            for g in getattr(part, "geoms", [part]):
                if g.geom_type != "Polygon" or g.area < 1e-3:
                    continue
                for tt in shapely.constrained_delaunay_triangles(g).geoms:
                    cc = np.asarray(tt.exterior.coords)[:3]
                    b = base + len(VV); VV.extend(cc.tolist()); FF.append((b, b + 1, b + 2))
    d[k + "_v"] = np.vstack([V[0], np.asarray(VV).reshape(-1, 2)]).astype(np.float32)
    d[k + "_f"] = np.vstack([F[0], np.asarray(FF, np.int64).reshape(-1, 3)]).astype(np.int32)
    print(k, len(f), "->", len(d[k + "_f"]), "split", n_split)
np.savez_compressed("../data/agt.npz", **d)
