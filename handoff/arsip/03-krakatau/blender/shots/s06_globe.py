"""S6/S7/S10a globe shots. Usage: s06_globe.py <quality> <frames> --part rodrigues|wave|ash"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy, mathutils, lib, globe

part = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "rodrigues"
KRA = (105.42, -6.10)
ROD = (63.42, -19.72)
ANTI = (KRA[0] - 180, -KRA[1])
SPEC = {
    "rodrigues": dict(shot="s06_rodrigues", f1=238, t0=27.35),
    "wave": dict(shot="s07_wave", f1=113, t0=37.21),
    "ash": dict(shot="s10a_ash", f1=93, t0=57.26),
}[part]
SHOT, F0, F1 = SPEC["shot"], 1, SPEC["f1"]
q, fr = lib.args()
sc = lib.reset()
sc.frame_start, sc.frame_end = F0, F1
lib.setup_render(sc, q, samples_final=64, samples_preview=16, vol_step=1.0)
sc.cycles.volume_step_rate = 1.0
globe.space(sc)
earth, clouds, atmo = globe.build(cloud_seed={"rodrigues": 1.0, "wave": 2.3, "ash": 3.1}[part], f0=F0, f1=F1)
# slow cloud drift: rotate the shell a little
clouds.rotation_euler = (0, 0, 0); clouds.keyframe_insert("rotation_euler", frame=F0)
clouds.rotation_euler = (0, 0, math.radians(-0.6)); clouds.keyframe_insert("rotation_euler", frame=F1)
lib.linear(clouds)


def cam_at(lon, lat, alt):
    return globe.ll2xyz(lon, lat, globe.R + alt)


cam, tgt = lib.camera(lens=70, clip_end=5000)
cam.data.clip_start = 1.0
paths, points = {}, {"krakatau": KRA}
if part == "rodrigues":
    globe.sun_dir(150, 10, energy=4.5)
    lib.key_path(cam, [(F0, cam_at(102, -9, 230)), (90, cam_at(88, -12, 400)), (F1, cam_at(84, -13, 430))])
    lib.key_path(tgt, [(F0, globe.ll2xyz(103, -7, 0)), (90, globe.ll2xyz(85, -13, 0)), (F1, globe.ll2xyz(84, -13, 0))])
    arc, km = globe.great_circle(KRA, ROD, 96)
    points["rodrigues"] = ROD
    paths["arc"] = lambda f: arc
    paths["reach"] = lambda f: globe.small_circle(KRA, 4780 / 6371.0, 160)
elif part == "wave":
    globe.sun_dir(130, 15, energy=4.5)
    lib.key_path(cam, [(F0, cam_at(108, -4, 600)), (F1, cam_at(40, 8, 680))])
    lib.key_path(tgt, [(F0, (0, 0, 0)), (F1, (0, 0, 0))])
    points["antipode"] = ANTI
    # ring angular radius: out to the antipode and back again (two passes in the shot)
    def ring(f):
        u = (f - F0) / (F1 - F0) * 1.6          # 1.6 half-trips over the shot
        k = u % 2.0
        ang = (k if k <= 1 else 2 - k) * math.pi
        ang = min(max(ang, 0.02), math.pi - 0.02)
        return globe.small_circle(KRA, ang, 180)
    paths["ring"] = ring
else:
    globe.sun_dir(125, 10, energy=4.5)
    lib.key_path(cam, [(F0, cam_at(95, -2, 560)), (F1, cam_at(60, 2, 580))])
    lib.key_path(tgt, [(F0, (0, 0, 0)), (F1, (0, 0, 0))])
    # stratospheric ash veil spreading west along the equatorial belt
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=globe.R * 1.012)
    v = bpy.context.object; v.name = "AshVeil"; bpy.ops.object.shade_smooth()
    m, n, l = lib.mat("AshVeil")
    b = n["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.32, 0.27, 0.2, 1); b.inputs["Roughness"].default_value = 1
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    at = n.new("ShaderNodeMath"); at.operation = "ARCTAN2"; l.new(sep.outputs[1], at.inputs[0]); l.new(sep.outputs[0], at.inputs[1])
    # degrees west of Krakatau (0..360)
    sub = n.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = math.radians(KRA[0])
    l.new(at.outputs[0], sub.inputs[1])
    wr = n.new("ShaderNodeMath"); wr.operation = "WRAP"; wr.inputs[1].default_value = -0.3; wr.inputs[2].default_value = math.tau - 0.3
    l.new(sub.outputs[0], wr.inputs[0])
    front = n.new("ShaderNodeMath"); front.operation = "LESS_THAN"
    l.new(wr.outputs[0], front.inputs[0])
    lib.key_value(front.inputs[1], [(F0, 0.15), (F1, math.radians(150))])
    lat = n.new("ShaderNodeMath"); lat.operation = "DIVIDE"; lat.inputs[1].default_value = globe.R * 1.012
    l.new(sep.outputs[2], lat.inputs[0])
    band = n.new("ShaderNodeMapRange"); band.interpolation_type = "SMOOTHSTEP"
    band.inputs[1].default_value = 0.42; band.inputs[2].default_value = 0.1
    ab = n.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; l.new(lat.outputs[0], ab.inputs[0]); l.new(ab.outputs[0], band.inputs[0])
    nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.06; nz.inputs["Detail"].default_value = 12; nz.inputs["Roughness"].default_value = 0.6
    mpn = n.new("ShaderNodeMapping"); mpn.inputs["Scale"].default_value = (1, 1, 4)   # zonal streaks
    l.new(tc.outputs["Object"], mpn.inputs["Vector"]); l.new(mpn.outputs[0], nz.inputs["Vector"])
    st = n.new("ShaderNodeMapRange"); st.inputs[1].default_value = 0.35; st.inputs[2].default_value = 0.7; st.inputs[3].default_value = 0.25; st.inputs[4].default_value = 0.8
    l.new(nz.outputs["Fac"], st.inputs[0])
    m1 = n.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; l.new(front.outputs[0], m1.inputs[0]); l.new(band.outputs[0], m1.inputs[1])
    m2 = n.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; l.new(m1.outputs[0], m2.inputs[0]); l.new(st.outputs[0], m2.inputs[1])
    l.new(m2.outputs[0], b.inputs["Alpha"])
    lib.link(v, m)
for o in (cam, tgt):
    for fc in lib.fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"
globe.export_geo(sc, SHOT, F0, F1, points=points, paths=paths)
if "--save" in sys.argv:
    lib.save_blend(SHOT)
lib.out_and_render(sc, SHOT, q, fr)
