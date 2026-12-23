"""Download OSM data (ODbL) around Taipei 101 from the Overpass API -> data/osm_raw.json."""
import json, sys, urllib.request, urllib.parse
LAT, LON, R = 25.03364, 121.56481, 2600
q = f"""[out:json][timeout:180];
(
  way["building"](around:{R},{LAT},{LON});
  relation["building"](around:{R},{LAT},{LON});
  way["highway"~"motorway|trunk|primary|secondary|tertiary|residential|unclassified|service|living_street|pedestrian|footway"](around:{R + 1500},{LAT},{LON});
  way["natural"~"wood|water|scrub|grassland"](around:{R + 3000},{LAT},{LON});
  way["landuse"~"forest|grass|park|recreation_ground|cemetery"](around:{R + 3000},{LAT},{LON});
  way["leisure"~"park|garden|pitch|playground"](around:{R + 1500},{LAT},{LON});
  way["waterway"~"river|canal"](around:{R + 3000},{LAT},{LON});
  relation["natural"~"water|wood"](around:{R + 3000},{LAT},{LON});
);
out body; >; out skel qt;"""
req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(),
                             headers={"User-Agent": "kdb-blender-scene/1.0"})
d = urllib.request.urlopen(req, timeout=300).read()
open(sys.argv[1] if len(sys.argv) > 1 else "../data/osm_raw.json", "wb").write(d)
print(len(d) // 1024, "KB")
