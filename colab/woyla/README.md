# #11 Woyla — Blender world (satu kamera menerus, peta asli)

- Render: `colab/render_woyla.ipynb` (Colab L4, Run all). Hasil mp4 per adegan A–G di-push ke branch `woyla-render`.
- Lokal (cek still): `bpy` 5.2 → `cd blender && python shots11.py -- shot=F engine=CYCLES samples=8 res=0.25 still=2622,2966 out=/tmp/w11`
- Timeline/frame: `blender/tl11.py` (24 fps, 3.570 frame = 148,75 s; suara 143,91 s + penutup).
- Kamera: `blender/world11.py` CAM (pl = relatif pesawat, dm = Don Mueang, km = Kemayoran, gp = geo).
- Peta: `data/map` dibuat `tools/fetch_map.py` (ESA WorldCover 2021 + Terrarium DEM). Aset Poly Haven diunduh di notebook (data/ph tidak di-commit).
- Perakitan: kompres highlight `curves=all='0/0 0.75/0.72 1/0.86'` sebelum QC aturan 42 (sama seperti #09).
- Label 3D: `shots11.py -- shot=X proj=1 out=...` menulis proj.json per adegan.
