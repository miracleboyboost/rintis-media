"""#19: one 144 s base video (3456 frames) from the Colab parts + the two map portals.
usage: python3 build_base.py RENDER_DIR [FIX_DIR] -> public/shots/full.mp4
city A 0..portalA-1 | portal A | space | portal B | city B ; frames in FIX_DIR (gps-render-fix) replace the space ones."""
import sys, os, json, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import portal as PT            # noqa: E402
T = PT.T
W, H = 1080, 1920
NB = W * H * 3


class Part:
    """sequential reader of one mp4 part (frames f0 .. f0+n-1)."""
    def __init__(self, path, f0, n):
        self.path, self.f0, self.n, self.p, self.next = path, f0, n, None, None

    def read(self, f):
        if self.p is None or f != self.next:
            if self.p:
                self.p.kill()
            skip = f - self.f0
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", self.path, "-vf", f"select=gte(n\\,{skip})", "-vsync", "0",
                                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        b = self.p.stdout.read(NB)
        assert len(b) == NB, (self.path, f)
        self.next = f + 1
        return b


def parts(d):
    return [Part(f"{d}/{q['file']}", q["f0"], q["n"]) for q in json.load(open(f"{d}/parts.json"))]


def main():
    rdir = sys.argv[1]
    fix = parts(sys.argv[2]) if len(sys.argv) > 2 else []
    base = parts(rdir)
    pa = (T.fr(PT.PORTALS["A"]["t0"]), T.fr(PT.PORTALS["A"]["t1"]))
    pb = (T.fr(PT.PORTALS["B"]["t0"]), T.fr(PT.PORTALS["B"]["t1"]))
    out = f"{HERE}/public/shots/full.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    from PIL import Image
    # city shot: the lit phone screen and sunlit pavers clip to near-white (QC rule 42: <= 3 % per frame);
    # compress the top of the range (linear up to 178, then 178..255 -> 178..209), as on #09
    lut = np.arange(256, dtype=np.float32)
    lut = np.where(lut <= 178, lut, 178 + (lut - 178) * (209 - 178) / (255 - 178)).round().astype(np.uint8)
    for f in range(T.NF):
        if pa[0] <= f <= pa[1] or pb[0] <= f <= pb[1]:
            d = "portalA" if f <= pa[1] else "portalB"
            b = Image.open(f"{HERE}/out/{d}/f_{f:04d}.jpg").convert("RGB").tobytes()
        else:
            src = next((p for p in fix if p.f0 <= f < p.f0 + p.n), None) or next(p for p in base if p.f0 <= f < p.f0 + p.n)
            b = src.read(f)
            if f < pa[0] or f > pb[1]:
                b = lut[np.frombuffer(b, np.uint8)].tobytes()
        enc.stdin.write(b)
        if f % 480 == 0:
            print("frame", f, flush=True)
    enc.stdin.close(); enc.wait()
    print("ok", out, os.path.getsize(out) // 2**20, "MB")


if __name__ == "__main__":
    main()
