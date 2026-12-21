import sys, json, numpy as np
sys.path.insert(0, "/home/user/rintis-media/colab/panama/blender")
import tl18 as T, cam18
import importlib
# anchors from scene18.PROJ without building the scene (scene18 imports bpy-free modules only at top?)
import scene18 as S
pts = {k: np.array([float(x) for x in v.split(",")]) for k, v in S.PROJ.items()}
pts.update({"swampc": np.array([730, 520, 2.0]), "slide": np.array([960, 40, 10.0]), "campUSh": np.array([610, -420, 8.0]),
            "damc": np.array([-360, -560, 34.0]), "newl": np.array([360, -641, 30.0]), "lakec": np.array([-300, -1250, 24.5])})
names = list(pts)
P = np.stack([pts[k] for k in names])
out = {k: [] for k in names}
for f in range(T.NF):
    p, g, lens = cam18.sample(f / T.FPS)
    fw = g - p; fw /= np.linalg.norm(fw)
    r = np.cross(fw, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, fw)
    q = P - p; z = q @ fw
    x = 0.5 + (q @ r) / np.maximum(z, 1e-6) * lens / 13.5
    y = 0.5 - (q @ u) / np.maximum(z, 1e-6) * lens / 24.0
    for i, k in enumerate(names):
        out[k].append([int(round(x[i] * 1080)), int(round(y[i] * 1920)), int(z[i] > 0)])
open(sys.argv[1], "w").write("// generated from cam18.sample (VERTICAL sensor 24 mm): per frame [x, y, inFront] px in 1080x1920\nexport const PROJ: Record<string, [number, number, number][]> = " + json.dumps(out, separators=(",", ":")) + ";\n")
print("ok", len(names))
