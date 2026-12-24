# #18 Terusan Panama — arsip kode

- Blender: `colab/panama/blender/` (satu kamera nyambung, camcheck 0, popcheck 0), notebook `colab/render_panama.ipynb`, hasil render di branch `panama-render` (9 part, 4.188 frame).
- Remotion: `video/` (salinan #17). Aset yang tidak ikut di-commit: `public/fonts` + `public/sfx` (salin dari `colab/gimli-video/public/` dan `handoff/arsip/09-n250/video/public/sfx/`; `music_long.mp3` = `music.mp3` 2× dengan `acrossfade=d=8`), `public/voice.mp3` + `words.json` dari `kisahdaribumi/18-panama/audio/`, `public/shots/full.mp4` = gabungan part dari branch `panama-render`.
- Label `At`: `gen_proj.py` menghitung posisi layar dari `cam18.sample` (sensor VERTIKAL 24 mm → x pakai lens/13,5, y pakai lens/24). `atcheck.py` memastikan tiap label tetap di layar.
- `final.sh` render + loudnorm; bitrate diturunkan ke 4000k agar < 100 MB (174,6 dtk).

## Pelajaran #18
- `apply_transform` harus pakai `matrix_basis` (matrix_world belum update setelah set lokasi/rotasi) — tanpa itu tabung air terowongan berdiri tegak di tengah pintu air (tiang cyan).
- `bpy.data.materials.new("x")` lalu `copy()` dengan nama sama → yang dipakai material default putih. Jangan buat dulu baru copy.
- Longsor sebagai lempeng kaku terlihat melayang; pakai shape key gundukan yang mengempis + gundukan baru yang tumbuh, basis disembunyikan di bawah tanah.
- Laut: Specular 0,05, roughness 0,78 (kalau 0,22 → silau di sudut rendah).
- Kanopi voronoi dari dekat terlihat seperti low-poly; tambah noise daun.
- Bangunan/kapal putih di bawah matahari: maks ±(160,158,150); beton tint 0,66.
- `cam18.project` (popcheck) pakai FOV lebih lebar dari kamera asli → aman untuk cek pop, tapi jangan untuk label.
