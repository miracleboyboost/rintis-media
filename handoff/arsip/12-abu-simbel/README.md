# Arsip #12 Abu Simbel

- Blender: `colab/abusimbel/` (tl12.py timeline 31 shot, scene12.py, world12.py, props12.py, colossus.py), notebook `colab/render_abusimbel.ipynb`, hasil render di branch `abusimbel-render`.
- Remotion: `video/` (gaya LRT: still + push 3%, label pada titik 3D dari `shots12.py proj=1` → `src/proj.ts`).
- Shot AA: `ffmpeg -vf "trim=start_frame=50,setpts=(PTS-STARTPTS)*175/125,fps=24"` → `AA_cut.mp4` (buang awal yang hitam).
- public/ butuh: shots/ (isi branch abusimbel-render + AA_cut.mp4), voice.mp3 (kisahdaribumi/12-abu-simbel/audio), words.json, fonts/, sfx/ (music, m2658, m1177, s1061, s1486), thumbbg/abusimbel.png (= AC_still_2822.png).
