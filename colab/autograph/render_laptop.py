"""#22 Autograph Tower: render di LAPTOP (pengganti Colab). Dijalankan oleh Blender sendiri:

    Windows (PowerShell, di folder tempat file ini disimpan):
        & "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b -P render_laptop.py
    Mac:
        /Applications/Blender.app/Contents/MacOS/Blender -b -P render_laptop.py
    Linux:
        blender -b -P render_laptop.py

Yang dikerjakan (otomatis):
  1. download script + data adegan dari GitHub (±50 MB) dan tekstur Poly Haven (CC0) ke folder autograph_work/
  2. tes 1 frame pakai GPU -> perkiraan total jam
  3. render 3.600 frame; tiap 30 detik muncul:  PROGRES  42.3%  (1523/3600)  sisa ~3.1 jam
     (juga ditulis ke autograph_work/PROGRES.txt)
  4. gabung jadi video per 10 detik (16 Mbps, tiap file ~20 MB) + posisi label (proj.json)
  5. coba kirim ke GitHub (branch autograph-render) pakai login git di laptop; kalau gagal, ada petunjuk upload manual
Kalau berhenti / laptop mati: jalankan perintah yang sama lagi. Frame yang sudah jadi dilewati.
Laptop jangan sleep: colok charger, matikan sleep otomatis.
"""
import os, sys, json, time, glob, shutil, subprocess, urllib.request

REPO = "miracleboyboost/rintis-media"
BRANCH = "kisahdaribumi"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"
UA = {"User-Agent": "KisahBumiRender/1.0"}
SAMPLES = int(os.environ.get("SAMPLES", "32"))
PART = 240

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "autograph_work")
SRC = os.path.join(WORK, "repo")
BL = os.path.join(SRC, "colab", "autograph", "blender")
FR = os.path.join(WORK, "frames")
PUSH = os.path.join(WORK, "push")
try:
    import bpy
    BLENDER = bpy.app.binary_path
except Exception:
    BLENDER = os.environ.get("BLENDER", "blender")
PY = sys.executable
os.makedirs(FR, exist_ok=True)


def log(*a):
    print(*a, flush=True)


try:
    import ssl, certifi
    _CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _CTX = None


def get(url, dst, tries=4):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120, context=_CTX) as r, open(dst + ".part", "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            os.replace(dst + ".part", dst)
            return
        except Exception as e:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


# ------------------------------------------------------------------ 1. download
log("=" * 60); log("1/5 download script + data adegan"); log("=" * 60)
man = os.path.join(WORK, "laptop_files.txt")
if os.path.exists(man):
    os.remove(man)                      # selalu ambil daftar terbaru
get(RAW + "colab/autograph/laptop_files.txt", man)
files = [l.strip() for l in open(man) if l.strip()]
for i, rel in enumerate(files):
    dst = os.path.join(SRC, *rel.split("/"))
    if rel.startswith("colab/autograph/blender/") and os.path.exists(dst):
        os.remove(dst)                  # script selalu versi terbaru
    get(RAW + rel, dst)
    if (i + 1) % 50 == 0 or i + 1 == len(files):
        log(f"  {i + 1}/{len(files)} file")
ph = os.path.join(SRC, "colab", "autograph", "data", "ph")
subprocess.run([PY, os.path.join(BL, "ph_get.py"), ph, "tex:excavated_soil_wall:1k", "tex:concrete:1k", "tex:asphalt_02:1k",
                "tex:aerial_grass_rock:1k", "tex:concrete_pavers_02:1k", "tex:large_grey_tiles:1k"], check=True)
log("download OK")

sys.path.insert(0, BL)
import tl22
NT = tl22.NF
ENV = dict(os.environ, MH_DATA=os.path.join(SRC, "colab", "istiqlal", "data", "mh"))


def cmd(extra):
    return [BLENDER, "-b", "--python-exit-code", "1", "-P", os.path.join(BL, "shots22.py"), "--",
            "engine=CYCLES", f"samples={SAMPLES}", "res=1"] + extra


def done():
    n = 0
    for f in glob.glob(os.path.join(FR, "f_*.jpg")):
        if os.path.getsize(f) == 0:
            try:
                os.remove(f)                # setengah jadi -> dirender ulang
            except OSError:
                pass
        else:
            n += 1
    return n


def fmt_h(h):
    return f"{h:.1f} jam" if h >= 1 else f"{h * 60:.0f} menit"


# ------------------------------------------------------------------ 2. test frame
log("=" * 60); log("2/5 tes 1 frame (menyusun adegan ±1-5 menit dulu)"); log("=" * 60)
est_file = os.path.join(WORK, "test_seconds.txt")
if done() == 0 and not os.path.exists(est_file):
    vj = os.path.join(WORK, "test_views.json")
    json.dump([["tes_tiang", 37.5], ["tes_belt", 112.0]], open(vj, "w"))
    p = subprocess.run(cmd(["views=" + vj, "out=" + os.path.join(WORK, "test")]), env=ENV, capture_output=True, text=True)
    out = p.stdout + p.stderr
    dev = [l for l in out.splitlines() if "CYCLES device" in l]
    log(dev[-1] if dev else "device: ?")
    if p.returncode != 0:
        log(out[-3000:]); log("TES GAGAL. Screenshot tulisan di atas, kirim ke Claude."); sys.exit(1)
    if dev and "GPU" not in dev[-1]:
        log("!! GPU TIDAK TERPAKAI (render pakai CPU, bisa puluhan jam).")
        log("   Cek: driver NVIDIA/AMD terbaru, atau Blender > Edit > Preferences > System > Cycles Render Devices.")
    rt = [float(l.split()[-1].rstrip("s")) for l in out.splitlines() if l.startswith("rendered ")]
    per = max(rt) if rt else 60.0
    log("gambar tes ada di: " + os.path.join(WORK, "test"))
    open(est_file, "w").write(str(per))
    log(f"TES OK. ±{per:.0f} detik per frame  ->  perkiraan total ±{fmt_h(per * NT / 3600)} untuk {NT} frame")
else:
    log("tes dilewati (render sudah pernah jalan)")

# ------------------------------------------------------------------ 3. render
log("=" * 60); log(f"3/5 RENDER {NT} frame (biarkan jalan; Ctrl+C untuk berhenti, nanti bisa lanjut)"); log("=" * 60)
t0 = time.time(); start = done()
prog = os.path.join(WORK, "PROGRES.txt")
for attempt in range(6):
    if done() >= NT:
        break
    lf = open(os.path.join(WORK, f"log_{attempt}.txt"), "w")
    proc = subprocess.Popen(cmd(["out=" + FR]), env=ENV, stdout=lf, stderr=subprocess.STDOUT)
    while proc.poll() is None:
        time.sleep(30)
        cur = done(); new = cur - start; pct = 100.0 * cur / NT
        if new > 0:
            eta = (time.time() - t0) / new * (NT - cur) / 3600
            sisa = "sisa ~" + fmt_h(eta) + "  (selesai ±" + time.strftime("%H:%M", time.localtime(time.time() + eta * 3600)) + ")"
        else:
            sisa = "sisa: menghitung... (menyusun adegan)"
        bar = "#" * int(pct / 4) + "." * (25 - int(pct / 4))
        line = f"PROGRES [{bar}] {pct:5.1f}%  ({cur}/{NT})  {sisa}"
        log(line)
        open(prog, "w").write(time.strftime("%d %b %H:%M  ") + line + "\n")
    lf.close()
    if proc.returncode != 0 and done() < NT:
        log(open(os.path.join(WORK, f"log_{attempt}.txt")).read()[-1500:]); log("Blender berhenti, lanjut lagi otomatis...")
if done() < NT:
    log("Belum lengkap. Jalankan perintah yang sama lagi."); sys.exit(1)
log("RENDER SELESAI")

# ------------------------------------------------------------------ 4. video parts + label positions
log("=" * 60); log("4/5 gabung jadi video per 10 detik"); log("=" * 60)
os.makedirs(PUSH, exist_ok=True)
if not os.path.exists(os.path.join(PUSH, "proj.json")):
    subprocess.run(cmd(["proj=1", "out=" + PUSH]), env=ENV, capture_output=True, text=True)
enc = os.path.join(WORK, "encode_part.py")
open(enc, "w").write('''import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
fr, f0, n, out = a[0], int(a[1]), int(a[2]), a[3]
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.fps = 24
ed = sc.sequence_editor_create()
coll = ed.strips if hasattr(ed, "strips") else ed.sequences
first = fr + "/f_%04d.jpg" % f0
s = coll.new_image("seq", first, 1, 1)
for k in range(1, n):
    s.elements.append("f_%04d.jpg" % (f0 + k))
sc.frame_start, sc.frame_end = 1, n
sc.view_settings.view_transform = "Standard"
r = sc.render
try:
    r.image_settings.media_type = "VIDEO"     # Blender 5.x
except Exception:
    pass
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "NONE"; r.ffmpeg.video_bitrate = 16000; r.ffmpeg.maxrate = 20000; r.ffmpeg.buffersize = 8000
r.ffmpeg.gopsize = 24; r.ffmpeg.audio_codec = "NONE"
r.filepath = out
bpy.ops.render.render(animation=True)
''')
index = []
for a0 in range(0, NT, PART):
    n = min(PART, NT - a0)
    out = os.path.join(PUSH, f"autograph_{a0:04d}.mp4")
    if not (os.path.exists(out) and os.path.getsize(out) > 0):
        tmp = os.path.join(WORK, "enc_tmp_")
        for f in glob.glob(tmp + "*"):
            os.remove(f)
        subprocess.run([BLENDER, "-b", "--factory-startup", "-P", enc, "--", FR, str(a0), str(n), tmp], capture_output=True, text=True)
        made = glob.glob(tmp + "*.mp4")
        if not made:
            log("gagal bikin video", out); sys.exit(1)
        shutil.move(made[0], out)
    index.append({"file": os.path.basename(out), "f0": a0, "n": n})
    log(f"  {os.path.basename(out)}  {os.path.getsize(out) // 2**20} MB")
json.dump(index, open(os.path.join(PUSH, "parts.json"), "w"), indent=1)

# ------------------------------------------------------------------ 5. push
log("=" * 60); log("5/5 kirim ke GitHub (branch autograph-render)"); log("=" * 60)
ok = False
if shutil.which("git"):
    g = lambda *a: subprocess.run(["git"] + list(a), cwd=PUSH, capture_output=True, text=True)
    if not os.path.isdir(os.path.join(PUSH, ".git")):
        g("init", "-q"); g("checkout", "-q", "-b", "autograph-render")
    g("add", "."); g("-c", "user.name=laptop", "-c", "user.email=laptop@localhost", "commit", "-q", "-m", "Autograph Tower: rendered shot from laptop")
    r = g("push", "-q", "--force", f"https://github.com/{REPO}.git", "autograph-render")
    ok = r.returncode == 0
    if not ok:
        log(r.stderr[-800:])
if ok:
    log("TERKIRIM ke GitHub. Bilang ke Claude: render sudah")
else:
    log("Belum bisa kirim otomatis (git belum ada / belum login GitHub).")
    log("Upload manual: buka https://github.com/" + REPO + " , buat branch 'autograph-render',")
    log("lalu Add file > Upload files: semua isi folder ini ->  " + PUSH)
    log("Setelah itu bilang ke Claude: render sudah")
