"""Overture (OSM-derived, ODbL) around Taipei 101 -> local-metre meshes (npz). Origin = tower centre, x east, y north.
usage: python3 ov2npz.py ../data ../data/tpe.npz -3000 3000 -2800 2800"""
import sys, math, random, collections
import numpy as np, shapely, pyarrow.parquet as pq
from shapely.geometry import box as sbox
from shapely.ops import unary_union
D = sys.argv[1]; OUT = sys.argv[2]
X0, X1, Y0, Y1 = [float(v) for v in sys.argv[3:7]]
LON0, LAT0 = 121.56481, 25.03364   # Taipei 101
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574.0
def proj(g):
    return shapely.transform(g, lambda c: np.c_[(c[:, 0] - LON0) * KX, (c[:, 1] - LAT0) * KY])
CLIP = sbox(X0, Y0, X1, Y1)
def load(name):
    t = pq.read_table(f"{D}/{name}.parquet").to_pylist()
    for r in t:
        r["g"] = proj(shapely.from_wkb(r["geometry"]))
    return [r for r in t if r["g"].intersects(CLIP)]
def tri(geom):
    """constrained triangulation of (multi)polygons -> verts, faces"""
    V, F = [], []
    polys = [geom] if geom.geom_type == "Polygon" else [p for p in getattr(geom, "geoms", []) if p.geom_type == "Polygon"]
    for p in polys:
        if p.area < 1: continue
        ts = shapely.constrained_delaunay_triangles(p)
        for t in ts.geoms:
            c = np.asarray(t.exterior.coords)[:3]
            b = len(V); V.extend(c.tolist()); F.append((b, b + 1, b + 2))
    return np.asarray(V, np.float32).reshape(-1, 2), np.asarray(F, np.int32).reshape(-1, 3)
res = {}
# ---- water: polygons + buffered lines
W = load("ov_water")
WIDTH = {"river": 14, "canal": 10, "stream": 4, "drain": 3, "ditch": 2.5}
parts, ocean = [], []
names = {}
for r in W:
    g = r["g"]; cl = r["class"]; st = r["subtype"]
    if cl in ("swimming_pool", "wastewater", "waterfall", "spring"): continue
    if g.geom_type in ("LineString", "MultiLineString"):
        w = WIDTH.get(st, WIDTH.get(cl, 3))
        nm = (r["names"] or {}).get("primary") or ""
        parts.append(g.buffer(w / 2, cap_style="flat"))
    elif g.geom_type in ("Polygon", "MultiPolygon"):
        (ocean if st == "ocean" or cl in ("ocean", "bay") else parts).append(g.buffer(0))
        nm = (r["names"] or {}).get("primary")
        if nm: names[nm] = g.representative_point().coords[0]
water = unary_union(parts).intersection(CLIP)
sea = unary_union(ocean).intersection(CLIP) if ocean else shapely.Polygon()
res["water_v"], res["water_f"] = tri(water.difference(sea))
res["sea_v"], res["sea_f"] = tri(sea)
print("water tris", len(res["water_f"]), "sea", len(res["sea_f"]))
# ---- roads
S = load("ov_segment")
RW = {"motorway": 26, "trunk": 22, "primary": 18, "secondary": 13, "tertiary": 9, "residential": 5.5, "unclassified": 5, "living_street": 4, "service": 3.5}
segs = collections.defaultdict(list)
for r in S:
    if r["subtype"] != "road" or r["class"] not in RW: continue
    segs[r["class"]].append(r["g"].buffer(RW[r["class"]] / 2, cap_style="round", quad_segs=2))
for grp, cls in (("road_major", ("motorway", "trunk", "primary", "secondary")), ("road_minor", ("tertiary", "residential", "unclassified", "living_street", "service"))):
    u = unary_union([g for c in cls for g in segs[c]]).intersection(CLIP).difference(sea).simplify(0.5)
    res[grp + "_v"], res[grp + "_f"] = tri(u)
    print(grp, len(res[grp + "_f"]))
# ---- green (parks, grass, cemetery, forest)
G = load("ov_land_use") + load("ov_land_cover")
GREEN = {"park", "grass", "cemetery", "golf_course", "garden", "forest", "meadow", "recreation_ground", "village_green", "shrub", "wood", "pitch", "nature_reserve", "wetland", "mangrove", "farmland", "crop"}
gp = [r["g"].buffer(0) for r in G if (r.get("class") in GREEN or r.get("subtype") in GREEN) and r["g"].geom_type in ("Polygon", "MultiPolygon")]
green = unary_union(gp).intersection(CLIP).difference(water).difference(sea).simplify(1.0)
res["green_v"], res["green_f"] = tri(green)
print("green tris", len(res["green_f"]))
# ---- buildings: extruded footprints (walls + flat roof), per-building height + seed
B = pq.read_table(f"{D}/ov_building.parquet", columns=["geometry", "height", "num_floors"]).to_pydict()
rnd = random.Random(5)
bv, bf_start, bf_len, bloops, bid, broof = [], [], [], [], [], []
hs = []
nb = 0
for wkb, h, fl in zip(B["geometry"], B["height"], B["num_floors"]):
    g = proj(shapely.from_wkb(wkb))
    c = g.centroid
    if not (X0 < c.x < X1 and Y0 < c.y < Y1): continue
    if math.hypot(c.x, c.y) < 95: continue          # Taipei 101 tower + podium: modelled by hand
    if g.geom_type == "MultiPolygon": g = max(g.geoms, key=lambda p: p.area)
    if g.geom_type != "Polygon" or g.area < 6: continue
    a = g.area
    if h: H = float(h)
    elif fl: H = float(fl) * 3.3
    elif a < 70: H = rnd.choice((3.6, 3.8, 4.2, 6.8, 7.2))
    elif a < 350: H = rnd.choice((4.0, 7.0, 7.4, 10.2))
    elif a < 3000: H = rnd.uniform(8, 14)
    else: H = rnd.uniform(10, 18)
    ring = np.asarray(g.simplify(0.4).exterior.coords)[:-1]
    if len(ring) < 3: continue
    n = len(ring); b0 = len(bv)
    for x, y in ring: bv.append((x, y, 0.0))
    for x, y in ring: bv.append((x, y, H))
    for i in range(n):
        j = (i + 1) % n
        bloops.extend((b0 + i, b0 + j, b0 + n + j, b0 + n + i)); bf_start.append(len(bloops) - 4); bf_len.append(4); bid.append(nb); broof.append(0)
    bloops.extend(b0 + n + i for i in range(n)); bf_start.append(len(bloops) - n); bf_len.append(n); bid.append(nb); broof.append(1)
    hs.append(H); nb += 1
res["b_v"] = np.asarray(bv, np.float32); res["b_loops"] = np.asarray(bloops, np.int32)
res["b_start"] = np.asarray(bf_start, np.int32); res["b_len"] = np.asarray(bf_len, np.int32)
res["b_id"] = np.asarray(bid, np.int32); res["b_roof"] = np.asarray(broof, np.int8); res["b_h"] = np.asarray(hs, np.float32)
print("buildings", nb, "verts", len(bv), "faces", len(bf_start), "tall>40m", int((res["b_h"] > 40).sum()))
np.savez_compressed(OUT, **res)
import json; json.dump(names, open(OUT.replace(".npz", "_names.json"), "w"), ensure_ascii=False, indent=0)
