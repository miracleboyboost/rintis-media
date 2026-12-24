import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, ist_site as SI
o = C.args()
sc = C.reset(o)
SI.build_site(era=o.get("era","modern"), trees=o.get("trees","1")=="1")
C.sky(sun_elev=float(o.get("el",32)), sun_rot=float(o.get("az",230)), strength=0.35, sun_energy=4.0)
cam = C.camera(lens=float(o.get("lens",28)))
p = tuple(float(v) for v in o.get("pos","260,-430,190").split(","))
t = tuple(float(v) for v in o.get("tgt","-60,0,25").split(","))
cam.location = p; C.look_at(cam, t)
sc.render.filepath = o.get("png", "/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/site.png")
bpy.ops.render.render(write_still=True)
