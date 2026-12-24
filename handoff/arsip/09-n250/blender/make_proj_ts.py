# proj/shot_X/proj.json (absolute frames) -> video/src/proj.ts (frames relative to shot start)
import json, glob, os, sys
root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..")
out = {}
for p in sorted(glob.glob(os.path.join(root, "proj", "shot_*", "proj.json"))):
    sid = p.split("shot_")[1].split(os.sep)[0]
    d = json.load(open(p))
    fs = sorted(map(int, d))
    names = sorted({n for f in fs for n in d[str(f)]})
    out[sid] = {n: [[round(d[str(f)][n][0], 1), round(d[str(f)][n][1], 1)] for f in fs] for n in names}
with open(os.path.join(root, "video", "src", "proj.ts"), "w") as fh:
    fh.write("// generated from Blender cameras (proj/shot_*/proj.json): per frame [x, y] px in 1080x1920\n")
    fh.write("export const PROJ: Record<string, Record<string, [number, number][]>> = " + json.dumps(out, separators=(",", ":")) + ";\n")
print({k: list(v) for k, v in out.items()})
