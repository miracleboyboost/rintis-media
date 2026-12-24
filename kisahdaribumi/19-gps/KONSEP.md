# #19 Kok bisa GPS tahu posisi HP-mu dari satelit 20.000 km di atas?

Status: naskah dikirim ke user 22 Des, tunggu "acc".

## Konsep visual (aturan 47–49)
- Satu kamera nyambung, latar TERANG: siang hari di Jakarta (orang memegang HP, peta dengan titik biru), lalu zoom out pelan ke Bumi sisi siang (biru-hijau terang mengisi ≥ 40% frame) dengan cincin orbit satelit.
- 1983: peta 3D lautan Jepang/Sakhalin siang, garis rute Boeing 747 melenceng ke wilayah Soviet (garis merah), tanpa adegan ledakan.
- **Peragaan kirim & terima sinyal (detail, aturan 48):**
  1. Hook: dari HP ada panah ke atas yang dicoret ✕ ("HP tidak mengirim"), lalu panah dari satelit ke bawah ✓.
  2. Satelit GPS close-up (panel surya, antena menghadap Bumi). Dinding dibelah (cutaway) memperlihatkan jam atom dengan angka jam berjalan.
  3. Antena memancarkan "detak": cincin gelombang bergaris tegas (bukan kabut) berlabel "Satelit 07 · jam 10:00:00,000". Cincin menjalar ke bawah.
  4. Kamera ikut turun bersama cincin (zoom nyambung). Penghitung waktu berjalan 0,000 → 0,067 dtk, dengan garis jarak 20.000 km.
  5. Cincin sampai di HP. Close-up HP: antena GPS kecil di dalam HP menyala (cutaway), layar menulis "terima 10:00:00,067".
  6. Hitungan muncul di layar: 0,067 dtk × 300.000 km/dtk ≈ 20.000 km → jadi lingkaran jarak pertama.
  7. Bagian koreksi: stasiun darat (antena parabola) mengirim sinar ke atas ke satelit ("jam disetel"), satu-satunya arah kirim dari Bumi.
- **Peragaan inti (bagian terpanjang):** satelit memancarkan "detak" jam (angka jam di tiap satelit). Gelombang sinyal berupa cincin garis tegas menjalar ke Bumi. Tiap satelit menggambar lingkaran tegas di permukaan peta sekitar orang tadi: 1 lingkaran → 2 lingkaran bertemu 2 titik → 3 lingkaran bertemu 1 titik → satelit ke-4: lingkaran yang "meleset" mengencang jadi pas (koreksi jam HP). Tiap langkah ≥ 5 dtk, tepat saat kata diucapkan.
- Relativitas: dua jam berdampingan (Bumi vs satelit), angka satelit pelan-pelan maju lebih cepat; titik biru di peta merayap menjauh, penggaris 10 km. Lalu jam disetel → titik kembali ke orang.
- Penutup: kamera mundur pelan dari orang + peta ke langit siang dengan satelit kecil, musik memudar.

## Sumber angka
- 31 satelit operasional, ketinggian ±20.200 km, 2 putaran/hari: gps.gov (Space Segment)
- HP GPS akurat ±4,9 m di tempat terbuka: gps.gov (GPS Accuracy), NIST
- Relativitas: satelit −7 µs/hari (kecepatan), +45 µs/hari (gravitasi), bersih +38 µs/hari; tanpa koreksi ±10–11 km/hari; jam disetel lebih lambat sebelum peluncuran: Penn State GEOG 862 (The Satellite Clock), ESA Navipedia (Relativistic Clock Correction), Ashby (arXiv gr-qc/0507121)
- 1 µs × kecepatan cahaya = 300 m; sinyal dari 20.200 km ±0,067 dtk
- KAL 007, 1 Sep 1983, 269 tewas; 16 Sep 1983 Amerika umumkan GPS untuk penerbangan sipil: Time, Smithsonian Time and Navigation (catatan: sebagian sejarawan bilang dampaknya dibesar-besarkan, jadi naskah hanya menyebut urutan kejadian, bukan "karena")
