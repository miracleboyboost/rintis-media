# #10 contoh visual (11 Des)

- `contoh_P1.jpg`: Jakarta dari udara, peta ASLI dari data Overture Maps (gedung ±480 rb + tinggi, jalan, sungai, laut). Titik merah = ilustrasi sebaran titik banjir 2012 (posisi bukan daftar resmi).
- `contoh_P2.jpg`: penampang Ciliwung, Kampung Pulo sebelum normalisasi.
- `contoh_P3.jpg`: gorong-gorong depan Balai Kota, pasukan oranye menarik kulit kabel.

Kode: `colab/ahok/blender/prev.py` (shot=P1/P2/P3), `city.py` (kota dari data peta), `kampung2.py` (rumah bantaran).
Data peta: `colab/ahok/tools/ov_get.py` (unduh Overture dari S3 publik, release 2026-11-18.0) → `osm2npz.py` (konversi ke meter, origin Monas).
Overpass API (OSM) diblokir dari server ini, jadi pakai Overture.

Kredit wajib (ODbL): "Data peta © OpenStreetMap contributors, Overture Maps Foundation".
QC aturan 42: near-white 0,00–0,01% (lolos).
