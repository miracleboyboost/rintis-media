"""#20: the ground section (cutaway) in front of the Taipei 101 site: soft soil layers over bedrock, the excavation
pit (basement, 21 m) and its floor where the pile tops show. Visible only during tl20.T_CUT."""
import bpy, bmesh
import numpy as np
import env_ph as E
import jkt_lib as J
import tower20 as TW
import tl20 as T


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


def soil_mat():
    """layered by depth: brown fill / grey-brown clay / silt / sandy gravel band / bedrock (sandstone-shale),
    texture from excavated_soil_wall (soil) and dark_rock (bedrock), box-projected."""
    m = E.pbr("soil", "excavated_soil_wall", scale=6.0, tint=(1.0, 1.0, 1.0), macro=0.25, box=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    base = b.inputs["Base Color"].links[0].from_socket
    rock = E.pbr("rock_tmp", "dark_rock", scale=8.0, tint=(1.0, 1.0, 1.0), macro=0.2, box=True)
    # copy the rock image node into this material
    rimg = [n for n in rock.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage" and n.image.colorspace_settings.name != "Non-Color"][0]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 8.0,) * 3
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    ri = N.new("ShaderNodeTexImage"); ri.image = rimg.image; ri.projection = "BOX"; ri.projection_blend = 0.25
    L.new(mp.outputs["Vector"], ri.inputs["Vector"])
    bpy.data.materials.remove(rock)
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    # wavy layer boundaries
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.03; nz.inputs["Detail"].default_value = 3
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    wav = N.new("ShaderNodeMath"); wav.operation = "MULTIPLY_ADD"; wav.inputs[1].default_value = 6.0; wav.inputs[2].default_value = -3.0
    L.new(nz.outputs["Fac"], wav.inputs[0])
    zz = N.new("ShaderNodeMath"); zz.operation = "ADD"; L.new(sep.outputs["Z"], zz.inputs[0]); L.new(wav.outputs[0], zz.inputs[1])
    tint = N.new("ShaderNodeValToRGB"); tint.color_ramp.interpolation = "LINEAR"
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -60.0; mr.inputs["From Max"].default_value = 0.0
    L.new(zz.outputs[0], mr.inputs["Value"]); L.new(mr.outputs["Result"], tint.inputs["Fac"])
    el = tint.color_ramp.elements
    layers = [(0.0, (1.05, 1.0, 0.92)), (0.12, (1.05, 1.0, 0.92)), (0.14, (0.95, 0.92, 0.86)), (0.24, (0.95, 0.92, 0.86)),
              (0.26, (1.2, 1.12, 0.98)), (0.38, (1.2, 1.12, 0.98)), (0.40, (0.82, 0.84, 0.84)), (0.62, (0.82, 0.84, 0.84)),
              (0.64, (0.98, 0.9, 0.78)), (0.8, (0.98, 0.9, 0.78)), (0.82, (1.1, 0.98, 0.84)), (1.0, (1.1, 0.98, 0.84))]
    el[0].position, el[0].color = layers[0][0], (*layers[0][1], 1)
    el[1].position, el[1].color = layers[-1][0], (*layers[-1][1], 1)
    for pp, c in layers[1:-1]:
        e = el.new(pp); e.color = (*c, 1)
    soilc = N.new("ShaderNodeMix"); soilc.data_type = "RGBA"; soilc.blend_type = "MULTIPLY"; soilc.inputs["Factor"].default_value = 1
    L.new(base, soilc.inputs[6]); L.new(tint.outputs["Color"], soilc.inputs[7])
    # rock below Z_ROCK (wavy), greyer and harder
    rk = N.new("ShaderNodeMath"); rk.operation = "LESS_THAN"; rk.inputs[1].default_value = TW.Z_ROCK
    L.new(zz.outputs[0], rk.inputs[0])
    # bedrock: grey sandstone/shale, kept mid-grey (rule 49: no black band)
    rockc = N.new("ShaderNodeMix"); rockc.data_type = "RGBA"; rockc.blend_type = "MIX"; rockc.inputs["Factor"].default_value = 0.6
    L.new(ri.outputs["Color"], rockc.inputs[6]); rockc.inputs[7].default_value = (*lin((100, 94, 86)), 1)
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"; L.new(rk.outputs[0], fin.inputs["Factor"])
    L.new(soilc.outputs[2], fin.inputs[6]); L.new(rockc.outputs[2], fin.inputs[7])
    L.new(fin.outputs[2], b.inputs["Base Color"])
    return m


def quad(bm, a, b, c, d):
    bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])


def build():
    x0, x1, y0, y1, zb = TW.CUT_BOX
    P, pz = TW.PIT
    bm = bmesh.new()
    # section face at y = y1 (normal -y, towards the camera) with the pit opening
    for xa, xb, za, zb_ in ((x0, -P, zb, 0.0), (P, x1, zb, 0.0), (-P, P, zb, pz)):
        quad(bm, (xa, y1, za), (xb, y1, za), (xb, y1, zb_), (xa, y1, zb_))
    # side faces (normals inwards) and the bottom
    quad(bm, (x0, y0, zb), (x0, y1, zb), (x0, y1, 0.0), (x0, y0, 0.0))
    quad(bm, (x1, y1, zb), (x1, y0, zb), (x1, y0, 0.0), (x1, y1, 0.0))
    quad(bm, (x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb))
    # pit: floor + 3 walls
    quad(bm, (-P, y1, pz), (P, y1, pz), (P, P, pz), (-P, P, pz))
    quad(bm, (-P, P, pz), (P, P, pz), (P, P, 0.0), (-P, P, 0.0))
    quad(bm, (-P, y1, pz), (-P, P, pz), (-P, P, 0.0), (-P, y1, 0.0))
    quad(bm, (P, P, pz), (P, y1, pz), (P, y1, 0.0), (P, P, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("soil"); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new("soil", me)); me.materials.append(soil_mat())
    # the pit floor reads as packed gravel, not the section texture: separate thin slab on top
    pf = J.box("pit_floor", (0, (y1 + P) / 2, pz + 0.05), (2 * P, P - y1, 0.1),
               E.pbr("pitfloor", "concrete", scale=3.0, tint=(0.72, 0.68, 0.62), macro=0.3, box=True))
    TW.vis_keys(o, [T.T_CUT]); TW.vis_keys(pf, [T.T_CUT])
    return o
