"""I1: inside the main hall, 12 columns + lattice dome."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, interior as IN

o = C.args()
SHOT = o.get("shot", "I1")
sc = C.reset(o)
info = IN.build_interior()
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.33, 0.30, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15
sc.view_settings.exposure = float(o.get("exposure", -0.35))
cam = C.camera(lens=16)
n = 137
if SHOT == "I1":
    # from the balcony edge, slow rise + tilt up from the columns to the dome crown
    C.key_cam(cam, [(1, (-17.0, -29.5, 1.7), (0, 0, 17)), (n, (-15.0, -26.0, 3.2), (0, 0, 40))])
    C.set_linear(cam, cam.data)
C.render(o, SHOT, 1, n)
