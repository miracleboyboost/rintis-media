"""replace frames 1656-1668 (camera passes the ground slab edge, void below) with a push-in dissolve 1655 -> 1669"""
import subprocess, numpy as np
from PIL import Image
W, H = 1080, 1920
def frames(path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
def enc(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-',
                             '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
def zoom(a, s):
    im = Image.fromarray(a); w, h = int(W * s), int(H * s)
    im = im.resize((w, h), Image.BICUBIC); x, y = (w - W) // 2, (h - H) // 2
    return np.asarray(im.crop((x, y, x + W, y + H))).astype(np.float32)
D = list(frames('fixed/D.mp4')); E_it = frames('rr/E.mp4')
E0 = [next(E_it) for _ in range(3)]
A = D[1655 - 1405]; B = E0[1669 - 1667]
def mix(f):
    t = (f - 1655) / (1669 - 1655); t = t * t * (3 - 2 * t)
    return np.clip(zoom(A, 1 + 0.10 * t) * (1 - t) + zoom(B, 1.10 - 0.10 * t) * t, 0, 255).astype(np.uint8)
e = enc('fixed/D2.mp4')
for i, a in enumerate(D):
    f = 1405 + i
    e.stdin.write((mix(f) if f >= 1656 else a).tobytes())
e.stdin.close(); e.wait()
e = enc('fixed/E2.mp4')
for i, a in enumerate(E0):
    f = 1667 + i
    e.stdin.write((mix(f) if f <= 1668 else a).tobytes())
for a in E_it: e.stdin.write(a.tobytes())
e.stdin.close(); e.wait(); print('ok')
