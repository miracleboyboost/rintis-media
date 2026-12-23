# #21 Piramida Giza (Blender)

Satu adegan, satu kamera nyambung (aturan 47), 3.590 frame @24 fps (149,6 dtk).

| File | Isi |
|---|---|
| `blender/tl21.py` | timeline (awal paragraf TTS, event), tata letak lokasi (gnomon, tambang, pelabuhan, jalur kereta luncur, ramp Hatnub, kampung, Khufu) |
| `blender/cam21.py` | key kamera + interpolasi (dari cam20) + `check()` camcheck (FLOW 0,35, YAW 12): `python3 cam21.py` |
| `blender/world21.py` | terrain dataran Giza + tebing ke dataran Nil, pelabuhan + kanal Khufu, tambang bertingkat, lapisan pasir yang dikupas, batuan kasar yang diratakan, dermaga, pohon kurma |
| `blender/pyr21.py` | piramida: inti per lapis (1 m), selubung per lapis, ramp spiral, ramp curam Hatnub + tangga + tiang. Tumbuh/dibongkar pakai GN `zkfilter` (atribut `zk` per face) |
| `blender/props21.py` | balok 2,5 t, kereta luncur + tali, perahu kargo, gnomon + penanda bayangan (matahari ekuinoks lintang 30°) + tali U–S, kampung (rumah lumpur, oven, cetakan roti, guci bir), tambang |
| `blender/people21.py` | pekerja Mesir (rok linen), Khufu (nemes, jenggot, kalung), wazir, `walk3`, `hold_rope` |
| `blender/shots21.py` | merakit semua + render (`f0/f1/step`, `still=`, `views=json`, `proj=1`, `norender=1`, `nopeople=1`) |
| `../render_piramida.ipynb` | notebook Colab L4, hasil ke branch `piramida-render` |

Tes lokal (CPU):

```bash
cd colab/piramida/blender
MH_DATA=../../istiqlal/data/mh /home/user/bpyenv/bin/python shots21.py -- res=0.25 samples=8 views=views.json out=/tmp/pv
```

Tekstur Poly Haven (CC0) diunduh `ph_get.py` ke `data/ph` (tidak di-commit).

Pelajaran:
- Tangga dari kotak yang saling tumpuk menghasilkan sisi hitam, jadi dibuat satu kolom per anak tangga.
- Tekstur planar di dinding vertikal jadi belang, jadi pakai `box=True`.
- Selubung piramida terang di bawah matahari: albedo (176,160,130) + roughness tinggi, putih 0%.
- Anak objek (balok di kereta luncur) tidak ikut `vis_keys` induk, jadi pakai `vis_tree`.
