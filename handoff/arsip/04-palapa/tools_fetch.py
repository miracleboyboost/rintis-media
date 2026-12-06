"""fetch terrarium elevation tiles (AWS open data) for a zoom + tile range"""
import sys, os, urllib.request, concurrent.futures as cf
z = int(sys.argv[1]); x0, x1, y0, y1 = map(int, sys.argv[2:6])
out = f"/home/user/kisahdaribumi/04-palapa/data/tiles/{z}"; os.makedirs(out, exist_ok=True)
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
print("done", z, len(os.listdir(out)))
