import bpy, time, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
# ocean
bpy.ops.mesh.primitive_plane_add(size=2)
o = bpy.context.object
m = o.modifiers.new("Ocean", "OCEAN"); m.size = 4; m.spatial_size = 200; m.resolution = 12; m.repeat_x = m.repeat_y = 4
mat = bpy.data.materials.new("water"); mat.use_nodes = True
b = mat.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.12, 0.16, 1); b.inputs["Roughness"].default_value = 0.05; b.inputs["Transmission Weight"].default_value = 0.0
o.data.materials.append(mat)
# island
bpy.ops.mesh.primitive_cone_add(radius1=60, depth=40, location=(0, 300, 0), vertices=64)
# sky
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new("ShaderNodeTexSky")
nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0])
# sun + cam
bpy.ops.object.light_add(type="SUN", rotation=(0.9, 0, 0.6)); bpy.context.object.data.energy = 3
bpy.ops.object.camera_add(location=(0, -120, 25), rotation=(1.45, 0, 0)); sc.camera = bpy.context.object
eng = sys.argv[-1]
sc.render.engine = eng
if eng == "CYCLES":
    sc.cycles.device = "CPU"; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.render.filepath = f"/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/speed_{eng}.png"
t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER", eng, round(time.time() - t, 1), "s")
