# RIWAYAT: semua yang pernah terjadi di "Kisah dari Bumi"

Urut waktu, 3 sampai 6 Des 2026. Nomor folder di `handoff/arsip/` dan `kisahdaribumi/` tidak selalu sama dengan nomor episode. Tabel di bawah memetakan keduanya.

| Episode | Folder arsip | Folder media | Topik |
|---|---|---|---|
| (batal) | 01-centralia | – | Centralia, kota terbakar sejak 1962 |
| #01 | 02-kabel-laut | 01-kabel-laut | Internet lewat kabel dasar laut |
| #02 | 03-krakatau | 02-krakatau | Krakatau 1883, suara paling keras |
| #03 | 04-palapa | 03-palapa | Satelit Palapa 1976 dan Sumpah Palapa |
| #04 | 05-gimli | 04-gimli | Gimli Glider 1983, salah satuan pon/kg |
| #06 | 06-seulawah | 06-seulawah | RI-001 Seulawah, rakyat Aceh patungan emas |
| #07 | 07-istiqlal | 07-istiqlal | Istiqlal dirancang Friedrich Silaban |

Tidak ada #05; nomor dilompati.

## Kronologi

### 3 Des: awal channel
- Akun "Kisah dari Bumi" dibuat, terpisah dari @duniavibetech.
- Konsep awal: kisah nyata yang terdengar mustahil, divisualkan dengan 3D.
- **Centralia** dibatalkan karena user menilai naskah v1 "jelek, kepanjangan, bertele-tele" dan suaranya jelek.
  - Pelajaran: naskah ±100–130 kata, kalimat pendek, tiap kalimat membawa fakta baru.
  - Suara ElevenLabs **Senandika + eleven_v4** disetujui di sini.
- User memberi video contoh, lalu **template "Cerita Teknik"** ditetapkan: header krem, kicker mono, judul dengan 1 kata hijau, caption kotak gelap dengan garis bawah hijau, label pill.
- **#01 Kabel Laut** (v2, full 3D Remotion/three.js). User memposting sendiri.
  - Feedback "udah bagus tapi ada yang cacat/konyol":
    - potongan melintang datar;
    - kait (grapnel) mirip pipa karet;
    - titik label meleset;
    - manusia berbentuk kapsul seperti mainan;
    - ending menggantung.
  - Semua masuk aturan (lihat KISAHDARIBUMI.md, bagian "PELAJARAN dari #01").

### 4 Des
- #01 Kabel Laut diupload juga ke FB Page dan TikTok @kisahdaribumi lewat Repliz.
- Hosting media dipindah ke GitHub raw karena storage Repliz kuotanya 0.
- **#02 Krakatau:** awalnya Blender, tapi user bilang terlalu lama (20–30 jam), jadi semua adegan dibuat di Remotion 3D. Dijadwalkan 5 Des 06.00 WIB ke 5 platform.
  - User: "banyak cacatnya, jangan dibenahi". Asap seperti stiker kapas dan tekstur medan molor.
  - Dari sini lahir **aturan "putih lap-lap"** dan kewajiban membandingkan setiap adegan dengan foto nyata.
- **#03 Palapa** (Remotion/three.js). Perintah user: "seperti real, jangan aneh-aneh, JANGAN ADA PUTIH LAP-LAP, JANGAN CACAT". Akhirnya dijadwalkan **Sel 8 Des 17.00 WIB**.
- **#04 Gimli Glider** (Remotion/three.js, masih ada kuis A/B/C).
  - Teguran user di detik 19–38: "cacat parah". Penyebabnya:
    - sayap dibuat transparan seperti hantu;
    - lembaran tipis tanpa ketebalan saat close-up;
    - tangki putih jadi bidang rata;
    - QC hanya dari thumbnail kecil.
  - Tidak diperbaiki atas permintaan user. Lahir **aturan 40–43** (STANDAR_VIDEO.md).
  - Dijadwalkan **Sen 7 Des 17.00 WIB**, 4 platform, tanpa YouTube atas permintaan user.
- Aturan caption pendek: 1 hook, 1 ajakan komentar, 3 hashtag.
- User minta kuis dihapus ("ga usah dikasih kuis"). Jadi default **tanpa kuis**.

### 5 Des
- **#06 Seulawah RI-001.** Pindah ke **Blender + render Google Colab** (T4, ±8 detik/frame), dirakit di Remotion.
  - Feedback user (berlaku untuk video berikutnya; Seulawah sendiri tidak diubah):
    1. Ending jangan langsung habis. Beri penutup 3–5 detik: kamera mundur dan musik memudar.
    2. Kalau narasi menyebut tokoh (misal Soekarno), figur orangnya WAJIB tampil.
  - Dijadwalkan Min 6 Des 06.00 WIB.
- User minta render berikutnya pakai **GPU L4**.
- **#07 Masjid Istiqlal** (porsi 80% Blender, 20% Remotion).
  - 25 adegan fotoreal, dengan figur Soekarno, Silaban, dan Soeharto dari data MakeHuman (CC0).
  - Render di Colab L4. Notebook sempat gagal di T4, lalu tab Colab ter-discard oleh Chrome Memory Saver. Solusinya: pakai L4 dan masukkan colab.research.google.com ke "Always keep these sites active".
  - Hasil akhir 90,4 detik, 84 MB, -15 LUFS, putih maksimal 1,82%.
  - Disetujui user, dijadwalkan **Min 6 Des 17.00 WIB** ke 5 platform.
- User kena limit mingguan Claude, lalu dibuat file serah-terima (`handoff/HANDOFF.md`).

### 6 Des
- 06.00 WIB: **#06 Seulawah tayang di 5 platform**, semua `success`.
  - YouTube: thumbnail custom ditolak karena channel belum terverifikasi. Videonya aman.
- 17.00 WIB: **#07 Istiqlal tayang di 5 platform**, semua `success`. Thumbnail YouTube kena kendala yang sama (channel belum terverifikasi).
- User pindah ke **Antigravity**. File `AGENTS.md`, `handoff/RIWAYAT.md`, `handoff/SETUP_ANTIGRAVITY.md`, dan `handoff/arsip/` dibuat.

## Pelajaran terpenting (ringkasan; detail di KISAHDARIBUMI.md dan STANDAR_VIDEO.md)

**Visual dan QC**
1. Selalu tiru foto nyata. Taruh render berdampingan dengan foto referensi saat QC.
2. Cek putih di SELURUH frame, per detik, minimal 540×960. Jangan cuma lihat thumbnail.
3. Jangan pakai trik transparan atau "hantu". Pakai potongan solid.
4. Close-up wajib dicek bentuknya di resolusi penuh. Objek harus punya ketebalan.
5. Tidak ada kabut, bloom, glare, atau DOF. Asap atau awan berisiko tinggi, jadi hindari atau buat dengan volumetrik yang benar.
6. Framing: objek utama harus berada di antara header (y < 290 px) dan caption (y > 1452 px), dan tidak terpotong kiri atau kanan.
7. Cek logika fisika di setiap still (contoh: timbangan, benda tembus).
8. Highlight yang terlalu terang (kubah, kertas) diatasi dengan exposure atau albedo yang lebih rendah, atau `curves` ffmpeg per shot.

**Render**
9. Blender di Colab: pakai **CYCLES + OptiX GPU**, karena EEVEE headless jatuh ke CPU. Render bisa dilanjutkan kalau terputus, dan hasilnya disimpan ke Drive.
10. Data MakeHuman boleh dibaca dengan kode sendiri. Jangan menjalankan kode MPFB2.

**Cerita dan narasi**
11. Naskah: kalimat pendek dan padat. Ending menjawab hook, lalu penutup 3–5 detik.
12. Tokoh yang disebut harus tampil.

**Posting**
13. Posting hanya setelah user setuju. Jangan ubah video yang sudah terjadwal.

### 7 Des
- User minta thumbnail desain untuk 4 Shorts YouTube. Hasilnya ada di `kisahdaribumi/thumbnail_youtube/`. Aturan baru: setiap upload wajib pakai thumbnail desain.
- 17.00 WIB: **#04 Gimli tayang di 4 platform**, semua `success`.
- User minta Gimli juga ditayangkan di YouTube Shorts. Dijadwalkan 18.07 WIB (jadwal `6b169296faaba3c3deee1c52`).

### 8 Des
- User mengirim video contoh gaya kota dan memutuskan #08 diuji dengan gaya itu: pita krem dihapus, orang tetap real, pencahayaan boleh siang.
- Topik #08 dipilih: **Jakarta tenggelam**. Kuota terbatas, jadi produksi dilanjutkan **Kamis 10 Des**.
- **Palapa digeser** dari Sel 8 Des ke **Rab 9 Des 17.00 WIB** atas permintaan user (5 jadwal di-update).

### 9 Des
- 17.00 WIB: **#03 Palapa tayang di 5 platform**, semua `success`. Semua video yang sudah jadi kini sudah tayang. Berikutnya #08 Jakarta tenggelam (Kamis).

### #11 Woyla (14 Des) — pelajaran
- Render Colab pertama (3.570 frame) harus diulang sebagian (±880 frame): rumput bandara berpola petak dan apron abu-abu polos saat dilihat dari udara (penutup 14 dtk), kamera menembus dinding hangar (dtk 63–65), pesawat terpotong (dtk ±100). Penyebab: sebelum Colab hanya dites beberapa frame pilihan. Teguran user: "nextnya jangan sampai salah ya" → aturan 45 (preview seluruh jalur kamera tiap 12 frame sebelum Colab).
- Feedback user setelah tayang: "kamera dronenya terlalu aneh muter muter ga jelas, bikin orang pusing". Diukur: 79 dari 148 detik memutar > 20°/dtk atau > 60° per 5 dtk. → aturan 46 (kamera lurus dan pelan, cek `camcheck.py`).
