"""cut the #10 Jakarta data (Overture/OSM, ODbL; origin Monas, x east, y north, m) down to a disc around the
#19 spot on Jl. MH Thamrin. Output thamrin.npz, re-centred on the spot."""
import numpy as np, sys, os
SRC = sys.argv[1] if len(sys.argv) > 1 else "../../ahok/data"
P = np.array([-440.0, -1800.0])          # east sidewalk of Thamrin, between Kebon Sirih and Bundaran HI
R_BLD, R_BASE = 1400.0, 4200.0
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
ok = np.hypot(first[:, 0] - P[0], first[:, 1] - P[1]) < R_BLD
fm = ok[bid]
st2, ln2, bid2, roof2 = st[fm], ln[fm], bid[fm], roof[fm]
nl = int(ln2.sum())
idx = np.repeat(st2 - np.concatenate([[0], np.cumsum(ln2)[:-1]]), ln2) + np.arange(nl)
lp = loops[idx]; used, inv = np.unique(lp, return_inverse=True)
keep_ids = np.flatnonzero(ok); remap = -np.ones(len(ok), np.int64); remap[keep_ids] = np.arange(len(keep_ids))
vv = v[used].copy(); vv[:, :2] -= P
out.update(b_v=vv.astype(np.float32), b_loops=inv.astype(np.int32), b_start=np.concatenate([[0], np.cumsum(ln2)[:-1]]).astype(np.int32),
           b_len=ln2.astype(np.int32), b_id=remap[bid2].astype(np.int32), b_roof=roof2, b_h=bh[keep_ids].astype(np.float32))
print("buildings", len(keep_ids), "faces", len(st2))
np.savez_compressed("thamrin.npz", **out)
print(os.path.getsize("thamrin.npz") // 1024, "KB")
