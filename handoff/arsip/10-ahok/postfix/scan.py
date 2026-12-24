import sys, subprocess, numpy as np
sys.path.insert(0, '/tmp/claude-0/-home-user-rintis-media/e631a8b6-0536-51cd-92f7-2b5aaf4049e0/scratchpad/fix')
from band import band_mask
W, H = 270, 480
starts = dict(A=0, B=450, C=936, D=1405, E=1667, F=2040)
for s, f0 in starts.items():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'rr/{s}.mp4', '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    i = 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        a = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        bm = band_mask(a).mean() * 100
        up = a[: int(H * 0.6)].astype(int)
        gl = ((up.min(2) >= 190) & (up.max(2) - up.min(2) < 20)).mean() * 100
        print(f0 + i, s, round(bm, 2), round(gl, 2), flush=True)
        i += 1
