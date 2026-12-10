"""Download Poly Haven (CC0) assets. usage: python3 ph_get.py <outdir> hdri:<id>:<res> tex:<id>:<res> model:<id>:<res> jpg:<id>"""
import json, os, sys, urllib.request
UA = {"User-Agent": "KisahBumiResearch/1.0 (educational video research)"}
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def get(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(dst + ".part", "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b)
    os.replace(dst + ".part", dst)
    print("got", dst, os.path.getsize(dst) // 1024, "KB", flush=True)
for spec in sys.argv[2:]:
    kind, aid, *rest = spec.split(":")
    res = rest[0] if rest else "2k"
    if kind == "jpg":
        get(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{aid}.jpg", f"{out}/hdri/{aid}_bg.jpg"); continue
    files = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{aid}", headers=UA)))
    if kind == "hdri":
        get(files["hdri"][res]["hdr"]["url"], f"{out}/hdri/{aid}_{res}.hdr")
    elif kind == "tex":
        for m in ("Diffuse", "nor_gl", "Rough", "Displacement", "AO"):
            if m in files and res in files[m]:
                f = files[m][res]["jpg"] if "jpg" in files[m][res] else files[m][res]["png"]
                get(f["url"], f"{out}/tex/{aid}/{m}.{f['url'].rsplit('.',1)[1]}")
    elif kind == "model":
        g = files["gltf"][res]["gltf"]
        get(g["url"], f"{out}/model/{aid}/{aid}.gltf")
        for rel, inc in g.get("include", {}).items():
            get(inc["url"], f"{out}/model/{aid}/{rel}")
