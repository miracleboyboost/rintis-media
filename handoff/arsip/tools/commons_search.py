import json, sys, time, urllib.request, urllib.parse
UA = "KisahBumiResearch/1.0 (educational video research)"
def get(url):
    for k in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30)
            return json.load(r)
        except Exception as e:
            time.sleep(3 * (k + 1))
    return {}
for q in sys.argv[1:]:
    p = {"action": "query", "generator": "search", "gsrsearch": q, "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "size|extmetadata|mime", "format": "json"}
    d = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    print("==", q)
    for pg in (d.get("query", {}).get("pages", {}) or {}).values():
        ii = pg["imageinfo"][0]; m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "?")
        print(f"  {pg['title']} | {ii['width']}x{ii['height']} | {ii['mime']} | {lic}")
    time.sleep(2)
