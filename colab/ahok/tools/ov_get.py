"""Read Overture Maps GeoParquet straight from public S3 with a bbox filter. usage: ov_get.py theme type xmin ymin xmax ymax out.parquet"""
import sys, time
import pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.fs as fs, pyarrow.parquet as pq
theme, typ, x0, y0, x1, y1, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7]
s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", connect_timeout=30, request_timeout=120)
d = ds.dataset(f"overturemaps-us-west-2/release/2026-11-18.0/theme={theme}/type={typ}/", filesystem=s3, format="parquet")
f = (pc.field("bbox", "xmin") < x1) & (pc.field("bbox", "xmax") > x0) & (pc.field("bbox", "ymin") < y1) & (pc.field("bbox", "ymax") > y0)
t0 = time.time()
cols = [c for c in d.schema.names if c in ("id", "geometry", "bbox", "height", "num_floors", "class", "subtype", "names", "level", "is_salt", "road_class")]
t = d.to_table(filter=f, columns=cols)
pq.write_table(t, out)
print(typ, t.num_rows, "rows", round(time.time() - t0), "s", cols)
