"""#17: small mesh/material helpers (subset of the #08 jkt_lib)."""
import math, random
import bpy, bmesh, mathutils
import numpy as np


def lin(rgb):
    return tuple((c / 255.0) ** 2.2 for c in rgb)


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh_obj(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat:
        o.data.materials.append(mat)
    return o


def box(name, c, s, mat=None, rot_z=0.0):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")          # UVs give the normal maps a tangent space (flat tops rendered black without)
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.scale(bm, vec=s, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = c; o.rotation_euler = (0, 0, rot_z)
    if mat:
        o.data.materials.append(mat)
    return o


def cyl(name, c, r, h, mat=None, verts=12, rot=(0, 0, 0)):
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h, calc_uvs=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = c; o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return o


def flat(name, rgb, rough=0.8, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(rgb), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


# ---------------------------------------------------------------- water
def fcurves(action):
    """all fcurves of an action (Blender 4.4+ slotted actions and legacy)."""
    out = []
    try:
        for ly in action.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    out += list(cb.fcurves)
    except Exception:
        pass
    if not out:
        try:
            out = list(action.fcurves)
        except Exception:
            pass
    return out


def interp(obj, kind="LINEAR"):
    for a in (getattr(obj.animation_data, "action", None),):
        if a:
            for fc in fcurves(a):
                for k in fc.keyframe_points:
                    k.interpolation = kind


# ---------------------------------------------------------------- seawall
