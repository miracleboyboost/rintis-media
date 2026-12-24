# Arsip #13 Masjid Raya Baiturrahman (tsunami Aceh 2004)

- Blender: `colab/baiturrahman/blender/` (world13 masjid + kota, props13 air/puing/orang/gedung evakuasi, scene13 33 sudut, coast13 pantai + potongan fondasi, tl13 timeline, shots13 runner). Notebook: `colab/render_baiturrahman.ipynb`, hasil render di branch `baiturrahman-render`.
- Remotion: `video/` (src, skrip final.sh + qc.sh). Aset publik (shots, suara, font, SFX) tidak diarsip; shots ada di branch render, suara di `kisahdaribumi/13-baiturrahman/audio/`.
- Pelajaran:
  - Grid kota yang diubah setelah preview bisa menaruh gedung di posisi kamera. Shot AA jadi hitam total di Colab. Cek ulang semua sudut setelah mengubah tata letak global, atau bersihkan jalur pandang kamera (`_clear_view`).
  - Atap hitam: boks bertumpuk dengan atap koplanar, dan normal map tangent-space di permukaan datar tanpa UV. Atasi dengan satu bangunan per kuadran, tinggi baris ruko berbeda, dan bump untuk seng.
  - Dinding putih masjid di bawah matahari pagi melanggar aturan 42 sampai base color diturunkan ke ±(166,162,152). Angka BigNum putih besar juga bisa mendorong frame lewat 3%; pakai #d8d8d2.
