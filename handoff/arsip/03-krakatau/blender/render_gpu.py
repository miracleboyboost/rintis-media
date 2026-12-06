"""Run inside Blender on the render machine:  blender -b blend/s05_gauge.blend -P render_gpu.py -a
Picks the fastest GPU backend available (OptiX > CUDA > HIP > Metal > oneAPI), falls back to CPU."""
import bpy
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
dev = "CPU"
for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
    try:
        prefs.compute_device_type = t
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == t]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == t
            dev = "GPU"
            break
    except Exception:
        pass
sc.cycles.device = dev
try:
    sc.cycles.denoising_use_gpu = dev == "GPU"
except Exception:
    pass
if dev == "GPU" and prefs.compute_device_type == "OPTIX":
    try:
        sc.cycles.denoiser = "OPTIX"
    except Exception:
        pass
sc.render.use_persistent_data = True   # keep BVH/textures between frames: big speed-up on animations
# skip frames that already exist so a stopped render can simply be restarted
sc.render.use_overwrite = False
sc.render.use_placeholder = True
print("SAMPLES:", sc.cycles.samples, "RES:", sc.render.resolution_x, sc.render.resolution_y)
print("RENDER DEVICE:", dev, prefs.compute_device_type)
