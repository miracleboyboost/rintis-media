"""project story anchors through the continuous camera -> ../video/src/proj.ts (per frame [x, y] in 1080x1920)"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
import common as C
sc = C.reset({"engine": "EEVEE", "res": 1, "samples": 0, "frames": None, "out": "/tmp", "still": None})
import world10 as W
cam = C.camera("Cam", lens=24)
tgt = bpy.data.objects.new("CamTarget", None); bpy.context.scene.collection.objects.link(tgt)
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
W.camera_path(cam, tgt)
sc.camera = cam
kp = lambda x, y, z: W.to_world(W.KP, W.KP_T, x, y, z)
bk = lambda x, y, z: W.to_world(W.BK, W.BK_T, x, y, z)
P = {
    "monas": (0, 0, 60),
    "kp": kp(0, 20, 0),
    "ahok": kp(-10.2, 14.5, 1.75),
    "turap": kp(9.5, 30, 0.5),
    "rusun": kp(-40, 60, 20),
    "protest": kp(-19, 32, 1.9),
    "waduk": (-3100, 6450, 0),
    "pump": (W.PC[0], W.PC[1], 9),
    "istana": (W.IST[0], W.IST[1], 10),
    "bk": bk(0, 18, 8),
    "culvert": bk(1.0, 6.0, -0.6),
    "ppsu": bk(-3.0, 1.5, 1.6),
    "cm": (W.CM[0], W.CM[1], 1),
}
from mathutils import Vector
out = {k: [] for k in P}
for f in range(W.NF):
    sc.frame_set(f)
    for k, p in P.items():
        v = world_to_camera_view(sc, cam, Vector(p))
        x, y = v.x * 1080, (1 - v.y) * 1920
        out[k].append([round(x, 1), round(y, 1)] if v.z > 0 else [-9999, -9999])
open(os.path.join(os.path.dirname(__file__), "..", "video_proj.json"), "w").write(json.dumps(out))
print("ok")
