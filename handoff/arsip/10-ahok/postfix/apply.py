"""Replace the beige 'outside the map' strip (and the silver sea glint) under the sky with horizon haze.
usage: apply.py SHOT F0 ranges... ; streams rr/SHOT.mp4 -> fixed/SHOT.mp4"""
import sys, subprocess, numpy as np
sys.path.insert(0, '/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/fix')
from fixband import bad_mask
from scipy.ndimage import binary_dilation, gaussian_filter, gaussian_filter1d
shot, f0 = sys.argv[1], int(sys.argv[2])
R = [tuple(map(int, r.split('-'))) for r in sys.argv[3:]]
W, H = 1080, 1920
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'rr/{shot}.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                        '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', f'fixed/{shot}.mp4'], stdin=subprocess.PIPE)
prev = None; n = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = f0 + n; n += 1
    a = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    rng = [r for r in R if r[0] <= fr <= r[1]]
    if rng:
        glint = fr >= 1650
        m, _ = bad_mask(a, glint, 118 if fr >= 1667 else 165)
        if m.mean() > 0.0005:
            f = a.astype(np.float32)
            ref = np.zeros((W, 3), np.float32); ok = np.zeros(W, bool)
            for x in np.nonzero(m.any(0))[0]:
                y0 = np.nonzero(m[:, x])[0][0]
                if y0 >= 10: ref[x] = np.median(f[y0 - 10:y0 - 3, x], 0); ok[x] = True
            if ok.sum() > 20:
                xs = np.arange(W)
                for c in range(3):
                    ref[:, c] = gaussian_filter1d(np.interp(xs, xs[ok], ref[ok, c]), 80)
                if prev is not None: ref = 0.6 * prev + 0.4 * ref
                prev = ref
                # haze: slightly lighter and greyer towards the city edge
                ys = np.arange(H)[:, None]
                top = np.where(m.any(1))[0]; t0, t1 = top.min(), top.max() + 1
                g = np.clip((ys - t0) / max(1, t1 - t0), 0, 1)[..., None]
                grey = ref.mean(1, keepdims=True)
                fill = ref[None] * (1 - 0.35 * g) + (0.65 * ref[None] + 0.35 * grey[None] + 6) * 0.35 * g
                md = binary_dilation(m, np.ones((5, 1)))
                al = np.clip(gaussian_filter(md.astype(np.float32), 1.5) * 1.3, 0, 1)[..., None]
                a = np.clip(f * (1 - al) + fill * al, 0, 255).astype(np.uint8)
    else:
        prev = None
    enc.stdin.write(np.ascontiguousarray(a).tobytes())
enc.stdin.close(); enc.wait(); print(shot, n, 'frames')
