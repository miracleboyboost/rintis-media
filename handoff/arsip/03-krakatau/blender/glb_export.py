"""Build a shot's scene (DRY, no render) and export its models as GLB for three.js.
usage: python glb_export.py <shot.py> <out_name> [--keep name,prefix*,...] [--drop name,prefix*,...]
Lights, cameras, empties without children, volumes (haze/puffs) and big sea planes are dropped."""
import sys, os, runpy, fnmatch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["DRY"] = "1"
shot, out = sys.argv[1], sys.argv[2]
opt = sys.argv[3:]
keep = opt[opt.index("--keep") + 1].split(",") if "--keep" in opt else None
drop = opt[opt.index("--drop") + 1].split(",") if "--drop" in opt else []
sys.argv = [shot, "preview", "1"]
G = runpy.run_path(os.path.join(HERE, "shots", shot), run_name="__main__")
import bpy

sc = bpy.context.scene
bpy.app.handlers.frame_change_pre.clear()


def is_volume(o):
    for s in getattr(o, "material_slots", []):
        m = s.material
        if m and m.use_nodes and m.node_tree.nodes.get("Material Output") and m.node_tree.nodes["Material Output"].inputs["Volume"].is_linked \
                and not m.node_tree.nodes["Material Output"].inputs["Surface"].is_linked:
            return True
    return False


def match(name, pats):
    return any(fnmatch.fnmatch(name, p) for p in pats)


sel = []
for o in sc.objects:
    o.select_set(False)
    if o.type in ("LIGHT", "CAMERA"):
        continue
    root = o
    while root.parent:
        root = root.parent
    if keep and not (match(o.name, keep) or match(root.name, keep)):
        continue
    if match(o.name, drop) or match(root.name, drop):
        continue
    if o.hide_render and not (o.animation_data and o.animation_data.action):
        continue
    if o.type in ("MESH", "CURVE", "EMPTY") and not is_volume(o):
        sel.append(o)
for o in sel:
    o.hide_set(False)
    o.select_set(True)
print("exporting", len(sel), "objects")
dst = os.path.join(os.path.dirname(HERE), "video", "public", "k3d", out + ".glb")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_apply=True,
                          export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
                          export_frame_range=True, export_yup=True, export_materials="EXPORT",
                          export_image_format="JPEG", export_extras=True)
# material + object names for the three.js side
names = sorted({s.material.name for o in sel for s in getattr(o, "material_slots", []) if s.material})
print("MATERIALS:", names)
print("wrote", dst, os.path.getsize(dst) // 1024, "KB")

if out == "tsunami":
    import numpy as np
    d = os.path.join(os.path.dirname(HERE), "video", "public", "k3d")
    for k in ("WX", "WY", "WG", "TURB", "TURB2"):
        np.asarray(G[k], np.float32).tofile(os.path.join(d, f"tsu_{k}.bin"))
    print("tsunami grid", G["WX"].shape)
