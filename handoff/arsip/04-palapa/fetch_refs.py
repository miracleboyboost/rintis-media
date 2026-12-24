"""slow, polite Commons reference fetcher (rate limited): search -> list, then download chosen titles"""
import json, urllib.request, urllib.parse, time, sys, os
UA = "KisahBumiResearch/1.0 (educational video research)"
def api(p):
    for k in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p), headers={"User-Agent": UA}), timeout=60))
        except Exception as e:
            print("wait", e, flush=True); time.sleep(30 * (k + 1))
    return {}
out = "/home/user/kisahdaribumi/04-palapa/refs"
for q in sys.argv[1:]:
    d = api({"action": "query", "generator": "search", "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "size|url", "iiurlwidth": 1280, "format": "json"})
    print("==", q, flush=True)
    for pg in d.get("query", {}).get("pages", {}).values():
        ii = pg["imageinfo"][0]; print(" ", ii["width"], ii["height"], pg["title"], flush=True)
    time.sleep(20)
