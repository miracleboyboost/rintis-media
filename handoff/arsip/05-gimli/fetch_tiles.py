"""fetch terrarium tiles covering a lon/lat box: python3 fetch_tiles.py z lon0 lon1 lat0 lat1"""
import sys, os, math, urllib.request, concurrent.futures as cf
z = int(sys.argv[1]); lon0, lon1, lat0, lat1 = map(float, sys.argv[2:6])
def tx(lon): return int((lon + 180) / 360 * 2**z)
def ty(lat):
    r = math.radians(lat); return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2**z)
x0, x1, y0, y1 = tx(lon0), tx(lon1), ty(lat1), ty(lat0)
out = f"data/tiles/{z}"; os.makedirs(out, exist_ok=True)
UA = "KisahBumiResearch/1.0 (educational video research)"
def get(xy):
    x, y = xy; fn = f"{out}/{x}_{y}.png"
    if os.path.exists(fn) and os.path.getsize(fn) > 100: return
    for k in range(5):
        try:
            d = urllib.request.urlopen(urllib.request.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", headers={"User-Agent": UA}), timeout=60).read()
            open(fn, "wb").write(d); return
        except Exception as e: err = e
    print("fail", xy, err)
with cf.ThreadPoolExecutor(12) as ex: list(ex.map(get, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]))
print("z", z, "x", x0, x1, "y", y0, y1, "n", (x1 - x0 + 1) * (y1 - y0 + 1))
