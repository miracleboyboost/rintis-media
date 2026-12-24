# AGENTS.md: Kisah dari Bumi (save-an proyek)

Kamu (AI agent: Antigravity, Gemini, Claude, atau yang lain) melanjutkan proyek
channel video pendek **"Kisah dari Bumi"**. File ini adalah titik masuk. Baca
seluruhnya dulu, lalu buka file lain sesuai urutan di bawah. Jangan minta user
menjelaskan dari awal; semua yang pernah terjadi ada di repo ini.

Diperbarui: **16 Des 2026** (pindah dari Claude Code ke Antigravity karena limit).

## 1. Urutan baca (wajib)

1. `AGENTS.md` (file ini): ringkasan, status terkini, aturan inti.
1b. **`handoff/PANDUAN_LENGKAP.md`: SEMUA aturan + cara bikin konten langkah demi langkah dalam satu file (baca ini kalau mau langsung kerja).**
2. `handoff/HANDOFF.md`: status lengkap, jadwal, cara kerja, langkah video berikutnya.
3. `handoff/KISAHDARIBUMI.md`: aturan lengkap channel, feedback user, semua daftar ide.
4. `handoff/STANDAR_VIDEO.md`: standar kualitas 3D (aturan 1–43).
5. `handoff/RIWAYAT.md`: kronologi semua video #01–#07 dan pelajaran dari tiap video.
6. Kalau perlu kode: `handoff/arsip/<episode>/`. Ini kode sumber semua episode (Blender, Remotion, skrip), tanpa file render.

## 2. Tentang user dan cara bicara

- Bahasa: **Indonesia santai** (nggak, gini, aja). Jawaban singkat dan jelas.
- User sering mengetik dari HP, kadang typo. Pahami maksudnya, jangan dikoreksi.
- Kata kunci **"acc"** berarti bagian itu disetujui. Langsung lanjut ke tahap berikutnya tanpa bertanya lagi.
- User mau dikabari di setiap tahap penting (naskah siap, render selesai, video jadi).

## 3. Aturan yang TIDAK boleh dilanggar

**Posting**
- **JANGAN posting atau menjadwalkan sebelum user melihat video dan setuju.**
- Jangan mengubah video yang sudah diposting atau terjadwal, kecuali diminta.

**Visual**
- Visual harus terlihat **NYATA**, meniru foto asli. Foto internet hanya referensi, tidak pernah tampil di video.
- **TANPA "putih lap-lap"**: tidak boleh ada kabut putih, bloom, glare, DOF, atau gradasi krem dari header ke gambar.
- Batas header ke gambar dipotong tegas.
- Aturan QC 39–43 (detail di STANDAR_VIDEO.md):
  - 39: tidak ada objek terpotong kiri atau kanan.
  - 40: tidak ada objek transparan seperti hantu.
  - 41: close-up di bawah 15 m dicek bentuknya di resolusi penuh.
  - 42: cat putih maksimal #d8d8d2, piksel hampir putih maksimal 3% per frame.
  - 43: QC minimal 540×960, seluruh frame, per detik.
- **Tokoh yang disebut di narasi WAJIB tampil** sebagai figur manusia proporsional dengan pakaian sesuai zaman.

**Cerita**
- **Transisi antar adegan WAJIB smooth, tidak boleh kepotong (teguran user 10 Des, #08).** Kamera zoom masuk/mundur menyambung, perubahan waktu terjadi di dalam adegan (misalnya air surut/naik), lokasi info tetap di tempat cerita. Detail: STANDAR_VIDEO.md aturan 44.
- **Kamera TIDAK boleh muter-muter (teguran user 14 Des, #11).** Gerak lurus dan pelan: dorong maju, mundur, naik/turun, geser. Tidak boleh mengorbit, berputar, atau whip pan. Adegan pendukung ditaruh DEKAT objek utama (contoh: latihan nembak di samping pesawat, bukan lapangan jauh), kamera geser santai. Yaw ≤ 20°/dtk, ≤ 60° per 5 dtk, kecepatan ÷ jarak objek ≤ 0,35/dtk, dicek `handoff/arsip/tools/camcheck.py` sebelum preview. Detail: STANDAR_VIDEO.md aturan 46.
- **Gaya edit sejak 14 Des (contoh LRT Kuningan, `handoff/referensi_gaya/README.md` contoh 4):** satu objek utama sepanjang video, kamera hampir diam, ganti sudut dengan potongan bersih tiap ±3 dtk di jeda kalimat (ke sudut lain objek yang sama), info digambar di objek. Full 3D, TANPA header/judul putih di atas. Detail: STANDAR_VIDEO.md aturan 46.
- **Kamera NYAMBUNG zoom in/out, tidak patah-patah (permintaan user 17 Des, #14).** Tanpa cut: satu jalur kamera, zoom out pelan lalu zoom in pelan ke titik cerita berikutnya, ease ≥ 1,5 dtk, kecepatan ÷ jarak ≤ 0,20/dtk, yaw ≤ 10°/dtk. Menggantikan potongan bersih gaya LRT. Detail: STANDAR_VIDEO.md aturan 47.
- **Cara kerja WAJIB diperagakan jelas + latar tidak gelap (feedback user 22 Des, #17/#18).** Proses bergerak langsung di layar (sebab → akibat, cutaway, skala, ≥ 4–6 dtk per langkah), bukan label di adegan diam. Luar angkasa: Bumi terang ≥ 40% frame; QC kecerahan rata-rata ≥ 70 dan piksel < 20 ≤ 30%. Detail: STANDAR_VIDEO.md aturan 48–49.
- **Alur naskah MASALAH → PENANGANAN → SOLUSI dengan klimaks (feedback user #10, 13 Des).** Bukan sekadar cerita kejadian + daftar tindakan. Detail: KISAHDARIBUMI.md bagian Naskah.
- **Ending tidak boleh berhenti mendadak.** Setelah kalimat callback ke hook, beri penutup sekitar 3–5 detik: kalimat yang "mengendap", kamera mundur pelan, musik memudar.
- Tanpa kuis (default sejak #06). Ajakan komentar cukup di caption.
- Semua angka dan klaim dicek ke sumber sebelum masuk naskah.
- Naskah dikirim ke user dulu, baru dibuat suaranya (TTS).

**Suara**
- ElevenLabs voice **Senandika** `eESTQeTcGUli0jYysKtx`, model **`eleven_v4`**, stability 0.5, similarity 0.75, language_code `id`.
- **Jangan pakai multilingual_v2**, hasilnya jadi logat Jawa.
- Setelah tiap video, laporkan sisa kredit ElevenLabs.

**Keamanan**
- **Jangan pernah minta atau menulis API key, token, atau password di chat atau di file repo.**
- Token GitHub hanya disimpan di Colab Secrets bernama `GH_TOKEN`; user sudah punya.
- Email dan data pribadi user tidak boleh dikirim ke layanan luar.
- Akun @duniavibetech (tech) terpisah, jangan dicampur.
- Jangan spam komentar.

## 4. Status sekarang (6 Des 2026)

| # | Video | Status |
|---|---|---|
| #06 | Seulawah RI-001 | **Tayang** 6 Des 06.00 WIB di 5 platform (semua `success`) |
| #07 | Masjid Istiqlal | **Tayang** 6 Des 17.00 WIB di 5 platform (semua `success`) |
| #04 | Gimli Glider | **Tayang** 7 Des 17.00 WIB di 4 platform, semua `success`. YouTube Shorts menyusul jam 18.07 WIB atas permintaan user (jadwal `6b169296faaba3c3deee1c52`) |
| #03 | Palapa | **Tayang** Rab 9 Des 17.00 WIB di 5 platform, semua `success` (digeser dari Sel 8 Des atas permintaan user) |
| #08 | Jakarta tenggelam | **Tayang** Jum 11 Des 06.00 WIB di 5 platform, semua `success` (link di POSTING.md). Video jadi 10 Des, dicek user: "gpapa, nggak perlu diedit". File: `kisahdaribumi/08-jakarta-tenggelam/kisahdaribumi_08_jakarta.mp4`, thumbnail `thumb_08_jakarta.jpg`. Kode: `colab/jakarta/`, `handoff/arsip/08-jakarta/`. Catatan user: transisi kepotong di detik 5–6, 9–10, 21–22, 34–35 → aturan 44 untuk video berikutnya |
| #09 | N250 Gatotkaca | **Tayang** Sab 12 Des 17.00 WIB di 5 platform, semua `success` (digeser dari 06.00 atas permintaan user; link di POSTING.md). File: `kisahdaribumi/09-n250-gatotkaca/kisahdaribumi_09_n250.mp4`, thumbnail `thumb_09_n250.jpg`. Kode: `colab/n250/`, `handoff/arsip/09-n250/`. Render Colab L4 ±7 jam (pakai `use_persistent_data`). Highlight shot dikompres `curves 1/0.84` agar lolos aturan 42 |
| #10 | Ahok & 2.200 titik banjir | **Tayang** Min 13 Des 09.18 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). Feedback user: kurang klimaks → aturan alur naskah. File: `kisahdaribumi/10-ahok-banjir/kisahdaribumi_10_ahok.mp4`, thumbnail `thumb_10_ahok.jpg`. Kode: `colab/ahok/`, `handoff/arsip/10-ahok/`. Pita krem cakrawala ditambal pasca-render; perbaikan permanen: clamp vektor dunia z di world_light |
| #11 | Operasi Woyla 1981 | **Tayang** Sen 14 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/11-woyla/kisahdaribumi_11_woyla.mp4`, thumbnail `thumb_11_woyla.jpg`, caption di POSTING.md. Kode: `colab/woyla/`, `handoff/arsip/11-woyla/`. QC v1 gagal (rumput berpola ubin, kamera tembus hanggar) → render ulang sebagian + aturan 45 (preview seluruh jalur kamera sebelum Colab) |
| #12 | Kuil Abu Simbel dipindah (1964–68) | **Tayang** Sel 15 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/12-abu-simbel/kisahdaribumi_12_abusimbel.mp4` (130 dtk, 76 MB, −15 LUFS), thumbnail `thumb_12_abusimbel.jpg`, caption di POSTING.md. Kode: `colab/abusimbel/`, `handoff/arsip/12-abu-simbel/`. Gaya LRT pertama: 31 sudut, still + push pelan, label di titik 3D. QC per detik lolos (putih maks 2,94%) |
| #13 | Masjid Raya Baiturrahman (tsunami Aceh 2004) | **Tayang** Rab 16 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/13-baiturrahman/kisahdaribumi_13_baiturrahman.mp4` (115,7 dtk, 71 MB, −15 LUFS), thumbnail `thumb_13_baiturrahman.jpg`, caption di POSTING.md. Kode: `colab/baiturrahman/`, `handoff/arsip/13-baiturrahman/`. Render Colab L4 di branch `baiturrahman-render`; shot AA hitam di Colab (kamera di dalam blok kota), dirender ulang lokal sebagai still. QC per detik lolos (putih maks 2,94%) |
| #14 | Kok bisa lumpur Lapindo menyembur terus sejak 2006? | **Tayang** Kam 17 Des 18.44 WIB di 5 platform dengan thumbnail, semua `success` (user: "tayangkan sekarang"; link di POSTING.md). File: `kisahdaribumi/14-lapindo/kisahdaribumi_14_lapindo.mp4` (107 dtk, 66 MB, −15 LUFS), thumbnail `thumb_14_lapindo.jpg`. Kode: `colab/lapindo/` (Blender, SATU kamera nyambung zoom in/out, aturan 47), `colab/render_lapindo.ipynb`, Remotion `handoff/arsip/14-lapindo/video/`. Render Colab L4 satu proses 2.568 frame. QC per detik lolos (putih maks 2,72%). Pelajaran: kaki gunung z=0 sebidang tanah → bayangan hitam (turunkan 3 m); permukaan air glossy memantulkan langit jadi putih (roughness ≥0,6); label `At` dihitung per frame, cek titik masih di layar |
| #15 | Kok bisa api gambut Kalimantan menyala berbulan-bulan? | **Tayang** Jum 18 Des 19.31 WIB di 5 platform dengan thumbnail, semua `success` (user: "okay post sekarang"; link di POSTING.md). File: `kisahdaribumi/15-gambut/kisahdaribumi_15_gambut.mp4` (114 dtk, 67 MB, −15 LUFS), thumbnail `thumb_15_gambut.jpg`, caption di POSTING.md. Kode: `colab/gambut/`, `colab/render_gambut.ipynb`, Remotion `handoff/arsip/15-gambut/video/`. QC per detik lolos (putih maks 2,75%). Pelajaran: Blender 5 wajib `volume_biased=True` (lihat 4b) |
| #16 | Kok bisa sampah jadi gunung? (Bantargebang) | **Tayang** Sab 19 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/16-bantargebang/kisahdaribumi_16_bantargebang.mp4` (116,5 dtk, 71 MB, −15 LUFS), thumbnail `thumb_16_bantargebang.jpg`. Kode: `colab/bantargebang/` (Blender, satu kamera nyambung, camcheck 0), `colab/render_bantargebang.ipynb`, Remotion `handoff/arsip/16-bantargebang/video/`. QC per detik lolos (putih maks 2,44%). Pelajaran: time-lapse tumbuh pakai Geometry Nodes cap + kembaran statis di luar jendela; solidify slab longsor baru aktif saat bergerak (kalau statis, dindingnya tembus = retakan); kolam bentuk elips sempurna terlihat seperti lubang hitam |
| #17 | Kok bisa teleskop James Webb melihat masa lalu? | **Tayang** Sen 21 Des 17.47 WIB di 5 platform dengan thumbnail, semua `success` (user: "posting sekarang ya"; link di POSTING.md). File: `kisahdaribumi/17-jameswebb/kisahdaribumi_17_jameswebb.mp4` (121 dtk, 74 MB, −15 LUFS), thumbnail `thumb_17_jameswebb.jpg`. Kode: `colab/jameswebb/` (Blender, model JWST lipat/buka, satu kamera nyambung, camcheck 0), `colab/render_jameswebb.ipynb`, Remotion `handoff/arsip/17-jameswebb/video/`. QC per detik lolos (putih maks 2,06%). Pelajaran: `vis_keys` CONSTANT hanya untuk fcurve `hide_render` (kalau semua, animasi beku); adegan luar angkasa: hindari lampu Rim (kapton jadi putih), cek ukuran Bumi/galaksi di preview |
| #18 | Kok bisa kapal raksasa "naik bukit" di Terusan Panama? | **Tayang** Sel 22 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/18-panama/kisahdaribumi_18_panama.mp4` (174,6 dtk, 91 MB, −15 LUFS), thumbnail `thumb_18_panama.jpg`, caption di POSTING.md. Kode: `colab/panama/`, `colab/render_panama.ipynb` (render di branch `panama-render`), Remotion `handoff/arsip/18-panama/video/`. QC per detik lolos (putih maks 2,26%). Pelajaran di `handoff/arsip/18-panama/README.md` |
| #19 | Kok bisa GPS tahu posisi HP-mu dari satelit 20.000 km di atas? | **Tayang** Rab 23 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/19-gps/kisahdaribumi_19_gps.mp4` (144 dtk, 84 MB, −15 LUFS), thumbnail `thumb_19_gps.jpg`. Kode: `colab/gps/` (Blender kota Thamrin + luar angkasa), `colab/render_gps.ipynb` + `render_gps_fix.ipynb`, Remotion `handoff/arsip/19-gps/video/` (portal zoom peta HP ↔ Bumi di `portal.py`). QC per detik lolos (putih maks 1,52%, kecerahan min 70,2). Pelajaran: satelit asli cuma titik saat kamera ribuan km jauhnya, jadi diperbesar sementara selama zoom (`tl19.BOOST`); vignette Remotion menurunkan kecerahan latar luar angkasa di bawah 70 |
| #20 | Kok bisa Taipei 101 setinggi 508 m tetap tenang dihantam topan? | **Tayang** Kam 24 Des 17.00 WIB di 5 platform dengan thumbnail, semua `success` (link di POSTING.md). File: `kisahdaribumi/20-taipei101/kisahdaribumi_20_taipei101.mp4` (124 dtk, 76 MB, −15 LUFS), thumbnail `thumb_20_taipei101.jpg`, caption di POSTING.md. Kode: `colab/taipei/` (Blender: kota Taipei asli Overture + DEM, potongan tanah, menara tumbuh, bola peredam 660 ton), `colab/render_taipei.ipynb` + `render_taipei_fix.ipynb` (peredam), Remotion `handoff/arsip/20-taipei101/video/`. QC per detik lolos (putih maks 1,49%). Pelajaran: Blender 5.2 input GN modifier lewat `m.properties.inputs.<Socket_n>.value` (bukan `m["Socket_n"]`); cek close-up resolusi penuh menemukan batang peredam kurang panjang → render ulang sebagian |
| #21 | Kok bisa Piramida Giza dibangun 4.500 tahun lalu tanpa mesin? | **Terjadwal** Jum 25 Des 17.00 WIB di 5 platform dengan thumbnail (ID di POSTING.md). File: `kisahdaribumi/21-piramida/kisahdaribumi_21_piramida.mp4` (149,6 dtk, 88 MB, −15 LUFS), thumbnail `thumb_21_piramida.jpg`, caption di POSTING.md. Kode: `colab/piramida/` (Blender: inti piramida ±46.000 balok lapuk cokelat keemasan, kulit batu kapur dipasang lalu rontok di ending; satu kamera nyambung, camcheck 0), `colab/render_piramida.ipynb` (branch `piramida-render`), Remotion `handoff/arsip/21-piramida/video/`. QC per detik lolos (putih maks 0,82%, kecerahan min 102). Pelajaran: potongan mp4 render bisa >100 MB, notebook sekarang 10 dtk per file + cek ukuran; user minta piramida seperti aslinya (bukan krem mulus) |
| #22 | Kok bisa Autograph Tower (±383 m, tertinggi di Indonesia) berdiri di tanah lunak Jakarta? | **Menunggu render di laptop user** (24 Des; kuota Colab habis, pakai `colab/autograph/render_laptop.py` yang dijalankan Blender 5.2: download, render dengan persen + sisa jam, video per 10 dtk, push ke branch `autograph-render`). Naskah + TTS di `kisahdaribumi/22-autograph/` (suara 145 dtk, `words.json`, `paras.json`). Kode: `colab/autograph/` (Blender: kota Jakarta asli Thamrin + Luminary + Monas, potongan tanah lempung lunak, tiang bor 85 m diperagakan: bor → bentonit → keranjang besi → cor tremie, galian 6 basement + raft, inti beton naik dengan cetakan panjat, belt truss lantai 34–36, goyangan angin/gempa; satu kamera nyambung, camcheck 0), notebook `colab/render_autograph.ipynb` (hasil ke branch `autograph-render`). Pratinjau 540×960 lolos QC (putih maks 1,37%, kecerahan min 97). Pelajaran: GN `cap` dulu membaca posisi di tengah face, jadi boks tinggi (inti, kolom, tiang) muncul tiba-tiba di setengah tinggi; sekarang flag dievaluasi per titik dulu (perbaikan juga untuk proyek berikutnya). Langkah berikutnya: user render → Remotion (salin `handoff/arsip/21-piramida/video/`) → QC → thumbnail → kirim → jadwal setelah acc |

- Kredit ElevenLabs per 23 Des (setelah TTS #21): terpakai 20.441 dari 30.931, **sisa 10.490 karakter** (paket starter, bulanan). Naskah satu video ±100–170 kata, jadi sisa kredit cukup untuk banyak video lagi.
- Thumbnail custom YouTube belum bisa dipasang karena channel belum diverifikasi nomor HP di youtube.com/verify. Videonya sendiri aman.
- 7 Des: user minta thumbnail untuk 4 Shorts yang sudah tayang. File siap pasang manual di YouTube Studio ada di `kisahdaribumi/thumbnail_youtube/`. Istiqlal dan Seulawah baru dibuat; Krakatau dan Kabel Laut memakai desain lama. Mulai sekarang setiap upload wajib pakai thumbnail desain (lihat alur langkah 10).

**GAYA BARU untuk #08 (keputusan user 8 Des, uji coba 1 video):** ikuti `handoff/referensi_gaya/README.md`.
- Pita krem dihapus.
- Kota malam sinematik, terlihat nyata.
- Kamera drone dinamis.
- Info di dalam 3D.
- Caption 1 baris dengan kata kunci kuning.
- Orang tetap real.

**Langkah berikutnya (16 Des):**
1. **Rab 16 Des setelah 17.00 WIB:** cek 5 jadwal #13 Baiturrahman di Repliz (ID di `kisahdaribumi/13-baiturrahman/POSTING.md`). Kalau `error`, retry sekali. Isi kolom Link, ubah status #13 di tabel ini jadi Tayang, commit + push, kabari user.
2. **Video #14:** user minta ide format **"Kok bisa…?"**. 10 ide ada di `handoff/IDE_KOKBISA.md`. Rekomendasi: Garuda mendarat di Bengawan Solo 2002, atau Jembatan Ampera yang dulu bisa diangkat. Tunggu user pilih, riset + cek angka, kirim naskah, tunggu "acc".
3. **Alur kerja yang dipakai #12–#13 (ikuti lagi):** naskah → TTS (paragraf p00..pNN + `words.json`) → Blender (`colab/<slug>/blender/`: world/props/scene/tl/shots) → preview lokal kecil (res 0.3, 12 sampel) semua sudut + QC putih + camcheck → notebook Colab (`colab/render_<slug>.ipynb`, hasil di branch `<slug>-render`) → user render → Remotion (salin `handoff/arsip/13-baiturrahman/video/`: SCENES dari tl, label `At` dari proj.json, BigNum, Pill, Tag ILUSTRASI) → QC per detik → loudnorm → thumbnail → kirim → jadwal setelah acc.
4. **Pelajaran #13 (wajib dicek):** setelah ubah tata letak global (grid kota dsb.), preview ulang SEMUA sudut, karena gedung bisa jatuh di posisi kamera (shot AA hitam total di Colab). Boks bertumpuk dengan atap sama tinggi jadi kotak hitam. Dinding putih di bawah matahari: base color ±(166,162,152). Angka BigNum putih besar bisa lewat 3%, pakai `#d8d8d2`. Detail: `handoff/arsip/13-baiturrahman/README.md`.
4b. **Pelajaran #15 (render volume):** Blender 5 memakai volume octree unbiased: asap/api volume prosedural jadi ±100× lebih lambat (35 jam di L4). WAJIB `sc.cycles.volume_biased = True` di shots/pv. Tes kecepatan lokal (res 0.06, 2 sampel) sebelum kirim notebook.
5. **Hemat kuota:** satu sesi per video, jangan satu sesi panjang untuk banyak video.

## 5. Alur produksi satu video (ringkas)

1. **Topik:** user memilih topik.
2. **Naskah:** riset dan naskah ±100–170 kata (60–100 detik). Kirim ke user, tunggu "acc".
3. **Suara:** TTS ElevenLabs, lalu ambil timing per kata (`words.json`).
4. **Referensi:** kumpulkan foto referensi, simpan di `refs/` beserta `CREDITS.tsv`.
5. **Adegan 3D:** bangun di **Blender** (porsi ±80%). Render di **Google Colab GPU L4** lewat notebook. Hasilnya mp4 per adegan di-push ke GitHub.
6. **Perakitan:** rakit di **Remotion** (porsi ±20%): template "Cerita Teknik" berisi header krem, caption, label, angka besar, SFX, dan musik.
7. **QC:** cek per detik (aturan 39–43 dan putih lap-lap).
8. **Audio final:** loudnorm 2-pass `I=-15:TP=-2:LRA=11`.
9. **File:** 1080×1920, 24 fps, ukuran di bawah 100 MB.
10. **Thumbnail WAJIB (perintah user 7 Des):** jangan cuma potongan adegan. Desainnya:
    - background frame 3D terbaik, objek utama utuh (tidak terpotong);
    - gradasi gelap di bawah;
    - tag putih mono "KISAH DARI BUMI #NN · TOPIK";
    - judul besar putih dengan 1 kata kunci kuning besar;
    - pill merah di bawahnya.

    Contoh kode: `handoff/istiqlal07/video/src/Thumbs.tsx`. Hasil contoh: `kisahdaribumi/thumbnail_youtube/`.
11. **Kirim ke user:** video, thumbnail, dan caption. Tunggu setuju.
12. **Jadwalkan di Repliz:** 17.00 WIB, `isAiGenerated: false`, caption pendek (1 hook, 1 ajakan komentar, 3 hashtag; Threads tanpa hashtag; YouTube boleh 1 baris kredit).
    - **Thumbnail WAJIB ikut di setiap upload (perintah user 13 Des):** di `medias[0]` isi `thumbnail` = URL GitHub raw `thumb_NN_*.jpg` dan `customThumbnail: true`, di semua 5 platform. Setelah tayang, cek apakah thumbnail terpasang; YouTube bisa menolak sampai channel diverifikasi nomor HP.

Contoh lengkap yang paling baru:
- Kode Blender: `colab/istiqlal/`
- Notebook: `colab/render_istiqlal.ipynb`
- Remotion: `handoff/istiqlal07/video/`

## 6. Hosting media dan akun

- **Media:** repo publik `miracleboyboost/rintis-media`, branch `kisahdaribumi`, folder `kisahdaribumi/<nn-slug>/`. Video dipakai lewat URL `https://raw.githubusercontent.com/miracleboyboost/rintis-media/kisahdaribumi/kisahdaribumi/<nn-slug>/<file>`. Ukuran file di bawah 100 MB.
- **Repliz:** storage-nya kuota 0, jadi selalu pakai URL GitHub raw.
- **Akun Repliz "Kisah dari Bumi":**

| Platform | accountId |
|---|---|
| TikTok @kisahdaribumi | `6b1258328a21479a80e192ac` |
| Facebook Page | `6b1219398a21479a80db663c` (type `reel`) |
| Instagram | `6b117eab8a21479a80d893cc` (`isShareToFeed: true`) |
| Threads | `6b117eb88a21479a80d893fe` (caption tanpa hashtag) |
| YouTube | `6b117ed28a21479a80d89465` (judul + `#shorts`) |

- ID jadwal tiap video ada di `kisahdaribumi/<nn-slug>/POSTING.md`.

## 7. Tools yang dibutuhkan agent

Agent butuh akses ke:
- **Repliz** (MCP): untuk menjadwalkan dan cek status posting.
- **ElevenLabs** (MCP atau API): untuk TTS dan cek kredit.
- **git/GitHub**.
- **Node 18+, ffmpeg, Python 3.**
- **Blender 4.2+** (opsional, untuk tes still). Render berat tetap di Colab L4.

Cara memasangnya untuk user ada di `handoff/SETUP_ANTIGRAVITY.md`. Kalau tool belum terpasang, bilang ke user apa yang kurang. Jangan minta key-nya dikirim di chat.
