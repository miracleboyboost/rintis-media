"""merge proj/shot_X/proj.json (from shots11.py proj=1) into video/src/proj.ts: name -> per GLOBAL frame [x, y]"""
import json, glob, os
NF = 3570
H = os.path.dirname(os.path.abspath(__file__))
tab = {}
for f in sorted(glob.glob(f"{H}/shot_*/proj.json")):
    d = json.load(open(f))
    for fr, row in d.items():
        for n, (x, y, vis) in row.items():
            tab.setdefault(n, [[-9999, -9999]] * NF)
            tab[n] = tab[n] if isinstance(tab[n], list) else tab[n]
            tab[n][int(fr)] = [x, y] if vis else [-9999, -9999]
out = "// generated from the Blender camera (shots11.py proj=1): per GLOBAL frame [x, y] px in 1080x1920, -9999 = hidden\n"
out += "export const PROJ: Record<string, [number, number][]> = " + json.dumps(tab, separators=(",", ":")) + ";\n"
open(f"{H}/../video/src/proj.ts", "w").write(out)
print({k: sum(1 for v in t if v[0] > -9999) for k, t in tab.items()})
