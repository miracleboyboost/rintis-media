"""cut the #10 Jakarta data (Overture/OSM, ODbL; origin Monas, x east, y north, m) down to a disc around Autograph
Tower (Thamrin Nine). Output agt.npz, re-centred on the tower footprint centre. The tower itself (383 m, id from
the source) and the Luminary Tower footprint are written separately so the scene can model them."""
import numpy as np, sys, os
SRC = sys.argv[1] if len(sys.argv) > 1 else "../../ahok/data"
P = np.array([-654.8, -2615.4])          # Autograph Tower footprint centre (npz metres from Monas)
R_BLD, R_BASE = 2600.0, 6000.0
out = {}
d = np.load(os.path.join(SRC, "jkt_base.npz"))
for k in ("water", "road_major", "road_minor", "green"):
    v, f = d[k + "_v"], d[k + "_f"]
    c = v[f].mean(1)
    m = np.hypot(c[:, 0] - P[0], c[:, 1] - P[1]) < R_BASE
    f = f[m]; used, inv = np.unique(f, return_inverse=True)
    out[k + "_v"] = (v[used] - P).astype(np.float32); out[k + "_f"] = inv.reshape(-1, 3).astype(np.int32)
    print(k, len(out[k + "_f"]))
b = np.load(os.path.join(SRC, "jkt_bld.npz"))
v, loops, st, ln, bid, roof, bh = (b[k] for k in ("b_v", "b_loops", "b_start", "b_len", "b_id", "b_roof", "b_h"))
first = v[loops[st[roof == 1]]]
rid = bid[roof == 1]
cen = np.zeros((len(bh), 2)); cen[rid] = first[:, :2]
ok = np.hypot(cen[:, 0] - P[0], cen[:, 1] - P[1]) < R_BLD
# footprints of the two towers (roof polygons), then drop them from the city
for nm, i in (("agt", 747234), ("lum", 751263)):
    fs = np.flatnonzero((bid == i) & (roof == 1))[0]
    out[nm + "_fp"] = (v[loops[st[fs]:st[fs] + ln[fs]]][:, :2] - P).astype(np.float32)
    ok[i] = False
fm = ok[bid]
st2, ln2, bid2, roof2 = st[fm], ln[fm], bid[fm], roof[fm]
nl = int(ln2.sum())
idx = np.repeat(st2 - np.concatenate([[0], np.cumsum(ln2)[:-1]]), ln2) + np.arange(nl)
lp = loops[idx]; used, inv = np.unique(lp, return_inverse=True)
keep_ids = np.flatnonzero(ok); remap = -np.ones(len(ok), np.int64); remap[keep_ids] = np.arange(len(keep_ids))
vv = v[used].copy(); vv[:, :2] -= P
out.update(b_v=vv.astype(np.float32), b_loops=inv.astype(np.int32), b_start=np.concatenate([[0], np.cumsum(ln2)[:-1]]).astype(np.int32),
           b_len=ln2.astype(np.int32), b_id=remap[bid2].astype(np.int32), b_roof=roof2, b_h=bh[keep_ids].astype(np.float32))
out["monas"] = (-P).astype(np.float32)
print("buildings", len(keep_ids), "faces", len(st2))
np.savez_compressed("agt.npz", **out)
print(os.path.getsize("agt.npz") // 1024, "KB")
# NOTE: after this script, the data was rotated by +5.97 deg (inline step, see colab/autograph/README.md) so the
# tower footprint is axis-aligned; `rot` in the npz holds the angle (rad).
