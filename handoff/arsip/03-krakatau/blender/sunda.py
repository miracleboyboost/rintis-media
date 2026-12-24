"""Sunda Strait regional terrain (Tilezen z9, ~303 m/px). Map scale: 1 BU = 100 m."""
import os, math
import numpy as np
from scipy import ndimage
import bpy, lib

H = lib.load_dem("sunda_z9")          # rows=806 (lat -5..-7.2), cols=946 (lon 104.2..106.8)
NY, NX = H.shape
PXM = 303.0
PX = PXM / 100.0                     # BU per pixel
LON0, LAT0 = 104.2, -5.0


def ll2px(lon, lat, z=9):
    n = 2 ** z * 256
    tx = lambda L: (L + 180) / 360 * n
    ty = lambda A: (1 - math.log(math.tan(math.radians(A)) + 1 / math.cos(math.radians(A))) / math.pi) / 2 * n
    return tx(lon) - tx(LON0), ty(lat) - ty(LAT0)


def px2bu(px, py):
    return ((px - NX / 2) * PX, (NY / 2 - py) * PX)


def ll2bu(lon, lat):
    return px2bu(*ll2px(lon, lat))


def _patch_1883(h):
    """Replace today's Krakatau group with the reconstructed pre-1883 island (z13 -> z9 = 1/16)."""
    import islands
    no_anak, before, coast = islands.heights()
    ox, oy = ll2px(105.30, -6.04)
    small = ndimage.zoom(before, 1 / 16.0, order=1)
    ys, xs = small.shape
    x0, y0 = int(round(ox)), int(round(oy))
    reg = h[y0:y0 + ys, x0:x0 + xs].copy()
    small = small[:reg.shape[0], :reg.shape[1]]
    out = np.where(small > 1, small, np.minimum(reg, -20))
    h = h.copy(); h[y0:y0 + ys, x0:x0 + xs] = out
    return h


H = _patch_1883(H)


def color_maps(path_col, path_rough):
    from PIL import Image
    h = H.astype(np.float64)
    land = h > 0.5
    rs = np.random.RandomState(2)
    def fn(sig, seed):
        z = ndimage.gaussian_filter(np.random.RandomState(seed).randn(NY * 2, NX * 2), sig)
        return z / z.std()
    hu = ndimage.zoom(h, 2, order=1)
    landu = hu > 0.5
    n1, n2, n3, n4 = fn(6, 1), fn(14, 2), fn(1.2, 3), fn(3, 4)
    # land: mosaic of plantation/farmland (patchy, mid green-brown) and forest (dark green); forest grows with elevation
    farm = np.array([0.075, 0.095, 0.042]); farm2 = np.array([0.095, 0.10, 0.055]); forest = np.array([0.028, 0.058, 0.022])
    bare = np.array([0.10, 0.09, 0.075])
    tf = np.clip((hu - 80) / 450 + n2 * 0.35 + 0.15, 0, 1)[..., None]
    fm = np.where((n4 > 0.3)[..., None], farm2, farm)
    col = fm * (1 - tf) + forest * tf
    col = col * (1 + 0.06 * n3[..., None] + 0.1 * n1[..., None])
    tb = np.clip((hu - 1800) / 400, 0, 1)[..., None]
    col = col * (1 - tb) + bare * tb
    # water by depth
    dep = np.clip(-hu, 0, 4000)
    dist = ndimage.distance_transform_edt(~landu)
    shallow_t = np.clip(1 - dep / 45, 0, 1) * np.clip(1 - dist / 7, 0.0, 1)
    deep = np.array([0.004, 0.022, 0.06]); shelf = np.array([0.012, 0.06, 0.085]); tq = np.array([0.03, 0.14, 0.13])
    ts = np.clip(1 - (dep - 40) / 900, 0, 1)[..., None]
    w = deep * (1 - ts) + shelf * ts
    w = w * (1 - shallow_t[..., None] * 0.8) + tq * shallow_t[..., None] * 0.8
    w = w * (1 + 0.04 * n1[..., None])
    coast = np.clip(1 - ndimage.distance_transform_edt(landu) / 2.5, 0, 1)[..., None] * landu[..., None]
    col = col * (1 - coast * 0.6) + np.array([0.16, 0.15, 0.11]) * coast * 0.6
    out = np.where(landu[..., None], col, w)
    srgb = np.where(out <= 0.0031308, out * 12.92, 1.055 * np.power(np.clip(out, 0, 1), 1 / 2.4) - 0.055)
    Image.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(path_col)
    Image.fromarray(np.where(landu, 230, 25).astype(np.uint8)).save(path_rough)


def build(z_exag=2.5, nx=946):
    hs = np.maximum(H.astype(np.float64), 0)
    hs = lib.resample(hs, nx)
    z_scale = z_exag / 100.0
    o, size_y = lib.grid_mesh("Sunda", hs, NX * PX, z_scale=z_scale)
    d = os.path.join(lib.HERE, "data")
    pc, pr = os.path.join(d, "sunda_col.png"), os.path.join(d, "sunda_rough.png")
    if not os.path.exists(pc):
        color_maps(pc, pr)
    m, n, l = lib.mat("SundaMat")
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    ic = n.new("ShaderNodeTexImage"); ic.image = bpy.data.images.load(pc); ic.interpolation = "Cubic"
    ir = n.new("ShaderNodeTexImage"); ir.image = bpy.data.images.load(pr); ir.image.colorspace_settings.name = "Non-Color"
    l.new(tc.outputs["UV"], ic.inputs["Vector"]); l.new(tc.outputs["UV"], ir.inputs["Vector"])
    l.new(ic.outputs["Color"], b.inputs["Base Color"])
    rm = n.new("ShaderNodeMapRange"); rm.inputs[3].default_value = 0.22; rm.inputs[4].default_value = 0.95
    l.new(ir.outputs["Color"], rm.inputs[0]); l.new(rm.outputs[0], b.inputs["Roughness"])
    # water ripples (only where rough is low)
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8
    l.new(tc.outputs["Object"], nz.inputs["Vector"])
    inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    l.new(ir.outputs["Color"], inv.inputs[1])
    bump = n.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = 0.05
    l.new(inv.outputs[0], bump.inputs["Strength"]); l.new(nz.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs[0], b.inputs["Normal"])
    lib.link(o, m)
    return o
