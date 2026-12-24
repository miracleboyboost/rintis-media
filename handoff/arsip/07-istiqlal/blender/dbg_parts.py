import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_human as H
from mathutils import Vector
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
arm, parts = H.build_person("silaban", age=43, glasses=True, outfit="checked", shirt_color=(0.5,0.48,0.42))
dg = bpy.context.evaluated_depsgraph_get()
for p in parts:
    e = p.evaluated_get(dg); me = e.to_mesh()
    a = np.array([v.co for v in me.vertices]) if len(me.vertices) else np.zeros((1,3))
    print(p.name, len(me.vertices), a.min(0).round(3), a.max(0).round(3))
    e.to_mesh_clear()
