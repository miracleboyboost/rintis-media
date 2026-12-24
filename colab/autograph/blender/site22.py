"""#22: the ground section (cutaway) in front of the Autograph Tower site. Jakarta = deep river/sea deposits, no
bedrock within reach: soft grey clay on top, then alternating stiffer clay and sand layers, getting firmer with
depth. The pit (6 basement floors, -30 m) is filled by a "spoil" block that is dug out during tl22.T_DIG.
Visible only during tl22.T_CUT and T_CUT2."""
import bpy, bmesh
import numpy as np
import env_ph as E
import jkt_lib as J
import tower22 as TW
import tl22 as T


def lin(c):
    return tuple((x / 255.0) ** 2.2 for x in c)


# depth bands (fraction of 0..-120 m) -> tint multiplied on the soil photo texture
LAYERS = [(0.000, (1.10, 0.96, 0.80)), (0.025, (1.10, 0.96, 0.80)),      # fill / topsoil, brown
          (0.035, (0.86, 0.90, 0.92)), (0.120, (0.86, 0.90, 0.92)),      # soft grey clay ("lumpur")
          (0.130, (1.28, 1.16, 0.92)), (0.180, (1.28, 1.16, 0.92)),      # silty sand
          (0.190, (1.00, 0.98, 0.94)), (0.330, (1.00, 0.98, 0.94)),      # stiff clay, grey
          (0.340, (1.34, 1.20, 0.94)), (0.400, (1.34, 1.20, 0.94)),      # sand
          (0.410, (1.08, 1.00, 0.88)), (0.580, (1.08, 1.00, 0.88)),      # stiff clay, brown-grey
          (0.590, (1.30, 1.16, 0.90)), (0.650, (1.30, 1.16, 0.90)),      # dense sand
          (0.660, (1.04, 0.96, 0.84)), (1.000, (1.04, 0.96, 0.84))]      # very stiff clay


def soil_mat():
    m = E.pbr("soil", "excavated_soil_wall", scale=15.0, tint=(1.0, 1.0, 1.0), macro=0.4, box=True)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    base = b.inputs["Base Color"].links[0].from_socket
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.035; nz.inputs["Detail"].default_value = 3
    L.new(geo.outputs["Position"], nz.inputs["Vector"])
    wav = N.new("ShaderNodeMath"); wav.operation = "MULTIPLY_ADD"; wav.inputs[1].default_value = 4.0; wav.inputs[2].default_value = -2.0
    L.new(nz.outputs["Fac"], wav.inputs[0])
    zz = N.new("ShaderNodeMath"); zz.operation = "ADD"; L.new(sep.outputs["Z"], zz.inputs[0]); L.new(wav.outputs[0], zz.inputs[1])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = -120.0
    L.new(zz.outputs[0], mr.inputs["Value"])
    tint = N.new("ShaderNodeValToRGB"); tint.color_ramp.interpolation = "LINEAR"
    L.new(mr.outputs["Result"], tint.inputs["Fac"])
    el = tint.color_ramp.elements
    el[0].position, el[0].color = LAYERS[0][0], (*LAYERS[0][1], 1)
    el[1].position, el[1].color = LAYERS[-1][0], (*LAYERS[-1][1], 1)
    for pp, c in LAYERS[1:-1]:
        e = el.new(pp); e.color = (*c, 1)
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.45; hs.inputs["Value"].default_value = 0.78
    L.new(base, hs.inputs["Color"])
    L.new(hs.outputs[0], mix.inputs[6]); L.new(tint.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def quad(bm, a, b, c, d):
    bm.faces.new([bm.verts.new(p) for p in (a, b, c, d)])


def build():
    x0, x1, y0, y1, zb = TW.CUT_BOX
    P, pz = TW.PIT
    sm = soil_mat()
    bm = bmesh.new()
    # section face at y = y1 with the pit opening (pit is behind the plane)
    for xa, xb, za, zb_ in ((x0, -P - 1.2, zb, 0.0), (P + 1.2, x1, zb, 0.0), (-P - 1.2, P + 1.2, zb, pz)):
        quad(bm, (xa, y1, za), (xb, y1, za), (xb, y1, zb_), (xa, y1, zb_))
    quad(bm, (x0, y0, zb), (x0, y1, zb), (x0, y1, 0.0), (x0, y0, 0.0))
    quad(bm, (x1, y1, zb), (x1, y0, zb), (x1, y0, 0.0), (x1, y1, 0.0))
    quad(bm, (x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb))
    # pit floor + walls behind the diaphragm walls (seen only at the top edge)
    Q = P + 1.2
    quad(bm, (-Q, y1, pz), (Q, y1, pz), (Q, Q, pz), (-Q, Q, pz))
    quad(bm, (-Q, Q, pz), (Q, Q, pz), (Q, Q, 0.0), (-Q, Q, 0.0))
    quad(bm, (-Q, y1, pz), (-Q, Q, pz), (-Q, Q, 0.0), (-Q, y1, 0.0))
    quad(bm, (Q, Q, pz), (Q, y1, pz), (Q, y1, 0.0), (Q, Q, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("soil"); bm.to_mesh(me); bm.free()
    o = J.link(bpy.data.objects.new("soil", me)); me.materials.append(sm)
    TW.vis_keys(o, TW.CUT_SPANS)
    # spoil: the soil inside the pit (incl. the diaphragm-wall strips), dug out top-down in T_DIG
    sp = J.box("spoil", (0.0, (y1 + Q) / 2, pz / 2), (2 * Q, Q - y1, -pz), sm)
    TW.add_cap(sp)
    k0, k1 = T.T_DIG
    TW.key_cap(sp, [(0, -pz / 2 + 0.01), (T.fr(k0), -pz / 2 + 0.01), (T.fr(k1), pz / 2 + 0.02)], "Cap")
    TW.vis_keys(sp, [(T.T_CUT[0], T.T_DIG[1] + 0.1)])
    # the cap removes the spoil's top face while digging: a dirt surface rides down with it
    top = J.box("spoil_top", (0.0, (y1 + Q) / 2, 0.0), (2 * Q - 0.02, Q - y1 - 0.02, 0.05), sm)
    for t, z in ((0, 0.0), (k0, 0.0), (k1, pz + 0.04)):
        top.location.z = z; top.keyframe_insert("location", index=2, frame=T.fr(t))
    for fc in J.fcurves(top.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    TW.vis_keys(top, [(T.T_CUT[0], T.T_DIG[1] + 0.1)])
    return o, sp
