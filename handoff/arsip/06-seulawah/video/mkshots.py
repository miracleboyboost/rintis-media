"""copy Blender outputs into public/ and write src/shotfiles.ts (mp4 from Colab if present, else preview still)"""
import os, shutil, glob, json
H = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(H, "..", "blender", "out")
os.makedirs(f"{H}/public/stills", exist_ok=True); os.makedirs(f"{H}/public/shots", exist_ok=True)
ids = ["F1","F2","G1","G2","K1","K2","G3","G4","A1","A2","A3","A4","A5","F3","P1"]
kinds = {}
for i in ids:
    if os.path.exists(f"{H}/public/shots/{i}.mp4"):
        kinds[i] = "mp4"
    elif os.path.exists(f"{B}/{i}/still_0001.png"):
        shutil.copy(f"{B}/{i}/still_0001.png", f"{H}/public/stills/{i}.png"); kinds[i] = "png"
    else:
        kinds[i] = "none"
open(f"{H}/src/shotfiles.ts", "w").write("export const SHOT_FILES: Record<string, \"mp4\" | \"png\" | \"none\"> = " + json.dumps(kinds) + ";\n")
print(kinds)
