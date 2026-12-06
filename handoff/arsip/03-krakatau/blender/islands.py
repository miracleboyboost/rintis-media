"""Krakatau archipelago from real elevation data (Tilezen/SRTM), with shape keys:
  Basis  = 1883 after the eruption (today's islands minus Anak Krakatau)
  before = Krakatau island before 27 Aug 1883 (Rakata + Danan + Perbuwatan, reconstructed)
  anak   = today, with Anak Krakatau
1 BU = 10 m. DEM pixel = 19 m -> 1.9 BU.
"""
import bpy, os, math
import numpy as np
from scipy import ndimage
import lib

PX = 1.9  # BU per DEM pixel
H0 = lib.load_dem("krakatau_z13")
NY, NX = H0.shape


def px2bu(px, py):
    return ((px - NX / 2) * PX, (NY / 2 - py) * PX)


RAKATA = px2bu(818, 622)
DANAN = px2bu(770, 470)
PERBUWATAN = px2bu(730, 330)
ANAK = px2bu(721, 362)
CENTER = px2bu(780, 470)


def _gauss(cx, cy, s):
    yy, xx = np.mgrid[0:NY, 0:NX]
    return np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * s * s)))


def heights():
    h = H0.astype(np.float64).copy()
    lab, n = ndimage.label(h > 3)
    anak_lab = lab[362, 721]
    land = h > 3
    # clean shallow quantisation stripes: sea floor = smooth negative surface
    sea = ndimage.gaussian_filter(np.minimum(h, 0), 6)
    dist = ndimage.distance_transform_edt(~land)  # px from coast
    seafloor = -2 - np.minimum(dist, 60) * 1.4 + np.minimum(sea, 0) * 0.3
    coast = np.where(land, h, seafloor)
    # Basis: no Anak Krakatau
    no_anak = coast.copy()
    m = lab == anak_lab
    m = ndimage.binary_dilation(m, iterations=6)
    no_anak[m] = -60 - 20 * _gauss(721, 362, 40)[m]
    # before 1883: elongated island from Rakata northwards (NNW), smooth conical volcanoes
    yy, xx = np.mgrid[0:NY, 0:NX]
    ax, ay = 818, 600
    bx, by = 712, 268
    vx, vy = bx - ax, by - ay
    L = math.hypot(vx, vy)
    t = np.clip(((xx - ax) * vx + (yy - ay) * vy) / (L * L), 0, 1)
    px_, py_ = ax + t * vx, ay + t * vy
    d = np.hypot(xx - px_, yy - py_)
    width = 112 * (1 - 0.55 * t ** 1.5)
    rs = np.random.RandomState(4)

    def fn(sig, seed):
        z = ndimage.gaussian_filter(np.random.RandomState(seed).randn(NY, NX), sig)
        return z / z.std()
    wob = fn(22, 1) * 30 + fn(8, 2) * 10 + fn(3, 3) * 3
    e = np.clip(1 - (d + wob) / width, 0, 1)
    c = e * e * (3 - 2 * e)  # smoothstep coast factor
    # include today's Rakata so the cone fades out at its real coastline (no terrace)
    rak_land = (no_anak > 3) & (np.hypot(xx - 818, yy - 640) < 200)
    din = np.clip(ndimage.distance_transform_edt(rak_land) / 40.0, 0, 1)
    c = np.maximum(c, din * din * (3 - 2 * din))

    def radial_gullies(cx, cy, n=46, seed=0):
        """Irregular radial valleys: anisotropic noise in polar space (stretched along the slope)."""
        ang = (np.arctan2(yy - cy, xx - cx) + np.pi) / (2 * np.pi)
        r = np.hypot(xx - cx, yy - cy)
        rr = np.random.RandomState(seed)
        NA, NR = 900, 400
        P = rr.randn(NR, NA)
        P1 = ndimage.gaussian_filter(P, (16, 6.0), mode="wrap"); P1 /= P1.std()
        P2 = ndimage.gaussian_filter(rr.randn(NR, NA), (8, 2.5), mode="wrap"); P2 /= P2.std()
        warp = ndimage.gaussian_filter(rr.randn(NR, NA), (20, 30), mode="wrap"); warp /= warp.std()
        ai = ang * NA
        ri = np.clip(r, 0, NR - 1)
        wv = ndimage.map_coordinates(warp, [ri, ai], order=1, mode="wrap")
        ai2 = ai + wv * 18
        g1 = ndimage.map_coordinates(P1, [ri, ai2], order=1, mode="wrap")
        g2 = ndimage.map_coordinates(P2, [ri, ai2 * 1.0 + 7], order=1, mode="wrap")
        ridged = (1 - np.clip(np.abs(g1), 0, 2) / 2) * 0.7 + (1 - np.clip(np.abs(g2), 0, 2) / 2) * 0.3
        return 1 - 0.09 * (1 - ridged) * np.clip(r / 30, 0, 1)

    def cone(cx, cy, hgt, R, p=1.5, seed=0):
        r = np.hypot(xx - cx, yy - cy) / R
        return hgt * np.clip(1 - r, 0, 1) ** p * radial_gullies(cx, cy, seed=seed)
    peaks = np.maximum.reduce([cone(818, 622, 813, 250, 1.45, 1), cone(770, 470, 450, 150, 1.5, 2), cone(728, 330, 122, 70, 1.2, 3)])
    land_bump = 4 + 25 * c
    ridge = np.maximum(peaks, land_bump) * np.clip(c * 2.2, 0, 1) ** 0.7 + ndimage.gaussian_filter(rs.randn(NY, NX), 1.5) * 1.5
    ridge = np.where(c > 0.01, ridge, -100)
    before = np.maximum(no_anak, ridge)
    before = np.where(c > 0.02, ndimage.gaussian_filter(before, 1.2), before)
    return no_anak, before, coast


def build(nx=760, z_scale=0.115, keys=("before", "anak"), ash=0.0):
    no_anak, before, full = heights()
    base = lib.resample(no_anak, nx)
    kd = {}
    if "before" in keys:
        kd["before"] = lib.resample(before, nx)
    if "anak" in keys:
        kd["anak"] = lib.resample(full, nx)
    o, size_y = lib.grid_mesh("Krakatau", base, NX * PX, z_scale=z_scale, keys=kd)
    lib.link(o, lib.terrain_material(z_scale=z_scale, ash=ash))
    return o


def shallow_mask(path):
    """White where the sea is shallow (coastal turquoise band)."""
    from PIL import Image
    no_anak, before, full = heights()
    land = full > 3
    dist = ndimage.distance_transform_edt(~land)
    v = np.clip(1 - dist / 14.0, 0, 1) ** 1.6
    v[land] = 1
    Image.fromarray((v * 255).astype(np.uint8)).save(path)
    return path


def sea(size=60000, f0=1, f1=200, shallow=True, deep=(0.006, 0.035, 0.05), wave_scale=0.08, bump=0.22):
    o = lib.plane("Sea", size)
    img = None
    if shallow:
        img = shallow_mask(os.path.join(lib.HERE, "data", "krakatau_shallow.png"))
    m = lib.sea_material(deep=deep, wave_scale=wave_scale, bump=bump)
    if img:
        n, l = m.node_tree.nodes, m.node_tree.links
        tc = n.new("ShaderNodeTexCoord")
        mp = n.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / (NX * PX), 1 / (NY * PX), 1)
        mp.inputs["Location"].default_value = (0.5, 0.5, 0)
        l.new(tc.outputs["Object"], mp.inputs["Vector"])
        im = n.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(img); im.extension = "CLIP"
        im.image.colorspace_settings.name = "Non-Color"
        l.new(mp.outputs[0], im.inputs["Vector"])
        mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = (*deep, 1); mx.inputs[7].default_value = (0.03, 0.17, 0.15, 1)
        l.new(im.outputs["Color"], mx.inputs[0])
        l.new(mx.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    lib.animate_noise_w(m, f0, f1, 0.01)
    lib.link(o, m)
    return o


def haze(sc, density=0.00022, color=(0.78, 0.84, 0.93), size=14000, height=1800, center=(0, 0)):
    """Aerial perspective: a big homogeneous scattering box (world volume would black out the sky)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(center[0], center[1], height / 2 - 50))
    o = bpy.context.object
    o.name = "Haze"
    o.scale = (size, size, height)
    m, n, l = lib.mat("Haze")
    n.remove(n["Principled BSDF"])
    vs = n.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value = density
    vs.inputs["Color"].default_value = (*color, 1)
    l.new(vs.outputs[0], n["Material Output"].inputs["Volume"])
    lib.link(o, m)
    o.visible_shadow = False
    return o, vs
