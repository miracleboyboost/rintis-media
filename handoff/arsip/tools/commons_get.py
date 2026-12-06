import json, sys, time, urllib.request, urllib.parse, os, re
UA = "KisahBumiResearch/1.0 (educational video research)"
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
cred = open(os.path.join(out, "CREDITS.tsv"), "a")
def req(url, js=True):
    for k in range(6):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60)
            return json.load(r) if js else r.read()
        except Exception as e:
            print("retry", e, file=sys.stderr); time.sleep(4 * (k + 1))
    raise SystemExit("fail " + url)
for spec in sys.argv[2:]:
    pre, title = spec.split("=", 1)
    p = {"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1920, "format": "json"}
    d = req("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    pg = list(d["query"]["pages"].values())[0]; ii = pg["imageinfo"][0]; m = ii["extmetadata"]
    if ii["width"] <= 1920:
        w2 = 960 if ii["width"] > 960 else 500
        p["iiurlwidth"] = w2
        d = req("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
        pg = list(d["query"]["pages"].values())[0]; ii = pg["imageinfo"][0]
    url = (ii.get("thumburl") or ii["url"]).split("?")[0].replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/")
    ext = os.path.splitext(url.split("?")[0])[1] or ".jpg"
    fn = os.path.join(out, pre + ext)
    open(fn, "wb").write(req(url, js=False))
    artist = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "?")).strip()
    lic = m.get("LicenseShortName", {}).get("value", "?")
    cred.write(f"{pre}\t{title}\t{artist}\t{lic}\t{ii['descriptionurl']}\n")
    print(fn, ii["width"], ii["height"], lic, artist[:40]); time.sleep(2)
