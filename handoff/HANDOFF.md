# SERAH-TERIMA — channel "Kisah dari Bumi" (diperbarui 6 Des 2026 pagi)

Mulai dari `AGENTS.md` di root repo. Kronologi lengkap ada di `handoff/RIWAYAT.md`. Kode semua episode ada di `handoff/arsip/`.

Tempel file ini ke AI/akun baru. Semua bahan ada di repo GitHub publik
`miracleboyboost/rintis-media`, branch `kisahdaribumi`:

- `handoff/HANDOFF.md`: file ini.
- `handoff/KISAHDARIBUMI.md`: aturan lengkap channel. **Wajib dibaca.**
- `handoff/STANDAR_VIDEO.md`: standar kualitas 3D.
- `handoff/istiqlal07/`: naskah, voice-over, dan timing kata untuk video #07.
- `handoff/template_seulawah_video/`: proyek Remotion #06 sebagai template (src + config, tanpa node_modules).
- `colab/istiqlal/`: semua script Blender #07, tekstur, dan data MakeHuman (CC0).
- `colab/render_istiqlal.ipynb`: notebook render di Google Colab.

---

## 1. Channel & gaya (ringkas; detail di KISAHDARIBUMI.md)

**Akun dan template**
- Akun: **Kisah dari Bumi**. Bahasa Indonesia santai. Template "Cerita Teknik", tanpa kuis.
- Header: pita krem dengan tepi tegas (TANPA kabut putih/"putih lap-lap"). Di dalamnya kicker mono, judul tebal dengan 1 kata kunci hijau, dan logo pill "Kisah dari Bumi". Caption 2 baris di kotak gelap, kata yang sedang diucapkan digaris bawah hijau.

**Isi cerita**
- Hook kuat di detik 0–3.
- Ending harus menjawab hook (callback ke hook).
- **Feedback user:** ending tidak boleh berhenti mendadak. Setelah kalimat callback, beri penutup ±3–5 detik: kalimat penenang, kamera mundur pelan, musik memudar.
- **Feedback user:** kalau narasi menyebut tokoh (misal Soekarno), figur orangnya WAJIB muncul. Proporsi manusia normal, pakaian sesuai zaman.

**Visual**
- Harus terlihat NYATA, meniru foto referensi asli. Foto internet hanya untuk referensi.
- Aturan QC:
  - 39: tidak ada objek utama yang terpotong kiri/kanan.
  - 40: tidak ada objek tembus pandang seperti hantu.
  - 41: close-up di bawah 15 m dicek bentuknya di resolusi penuh.
  - 42: cat putih maksimal #d8d8d2, dan piksel hampir-putih (min channel ≥216) maksimal 3% frame.
  - 43: QC minimal 540×960, seluruh frame, dicek per detik.

**Suara**
- ElevenLabs voice "Senandika" `eESTQeTcGUli0jYysKtx`, model `eleven_v4`, stability 0.5, similarity 0.75.
- Jangan pakai multilingual_v2 (jadi logat Jawa).
- Setelah tiap video, laporkan sisa kredit ElevenLabs.

**Audio final**
- loudnorm 2-pass `I=-15:TP=-2:LRA=11`.
- File di bawah 100 MB, 1080×1920, 24 fps.

**Posting (lewat Repliz)**
- JANGAN posting sebelum user lihat dan setuju.
- `isAiGenerated: false`.
- 1 video/hari jam **17.00 WIB**.
- Caption pendek: 1 hook, 1 ajakan komentar, 3 hashtag.
- Jangan ubah video yang sudah diposting/terjadwal kecuali diminta.
- Kalau kena limit 5 jam, lanjutkan nanti.
- Akun Repliz Kisah:

| Platform | ID akun |
|---|---|
| TikTok | 6b1258328a21479a80e192ac |
| FB | 6b1219398a21479a80db663c |
| IG | 6b117eab8a21479a80d893cc |
| Threads | 6b117eb88a21479a80d893fe |
| YouTube | 6b117ed28a21479a80d89465 |

- Jangan campur dengan akun @duniavibetech (khusus tech). Jangan spam komentar.

**Lain-lain**
- Kirim notifikasi ke HP user di tiap tahap penting.

**Keamanan**
- Jangan minta token/API key di chat.
- Token GitHub hanya disimpan di Colab Secrets bernama `GH_TOKEN` (fine-grained, repo rintis-media, Contents read/write). User SUDAH punya secret ini.

**Hosting media**
- Repo publik `miracleboyboost/rintis-media`, branch `kisahdaribumi`, lewat raw.githubusercontent.com.
- File harus di bawah 100 MB.

## 2. Jadwal & status (per 6 Des 2026 pagi) — jangan diubah

| Video | Jadwal tayang | Status |
|---|---|---|
| #06 Seulawah RI-001 | Min 6 Des, 06.00 WIB | TAYANG di 5 platform (semua success) |
| #07 Istiqlal | Min 6 Des, 17.00 WIB | TAYANG di 5 platform (semua success) |
| #04 Gimli Glider | Sen 7 Des, 17.00 WIB | TAYANG di 4 platform (tanpa YouTube), semua success |
| #03 Palapa | **Rab 9 Des, 17.00 WIB** (digeser dari Sel 8 Des atas permintaan user) | TAYANG di 5 platform, semua success |
| #08 Jakarta tenggelam | belum dijadwalkan | produksi mulai Kamis 10 Des, gaya kota baru |

ID jadwal tiap video ada di `kisahdaribumi/<nn-slug>/POSTING.md`.

- Setelah tiap jadwal tayang, cek statusnya di Repliz (`repliz_get_schedule`). Kalau `error`, retry sekali.
- Kredit ElevenLabs 6 Des: sisa 20.455 dari 30.931 karakter.
- Video #07 final: `kisahdaribumi/07-istiqlal/istiqlal.mp4`. Source Remotion-nya: `handoff/istiqlal07/video/`.

## 3. ARSIP (SUDAH SELESAI): cara #07 dibuat, dipakai sebagai resep untuk #08. Proyek #07 "Masjid terbesar di Asia Tenggara dirancang anak pendeta" (Istiqlal)

**Sudah selesai**

- **Naskah:** disetujui user (`handoff/istiqlal07/NASKAH.md`), 17 paragraf, beserta sumbernya.
- **Voice-over:** `handoff/istiqlal07/audio/voice.mp3` (86,18 dtk). Timing per kata di `words.json`, per paragraf di `paras.json`.
- **Adegan 3D Blender:** 25 adegan dibangun dan dicek lewat still (fotoreal: hutan, kampung, Monas, Katedral, interior 12 tiang + kubah, figur Soekarno, Silaban dan Soeharto dari MakeHuman).
- **Notebook render:** `colab/render_istiqlal.ipynb`.
  - Langkahnya: clone sparse `colab/istiqlal` → install Blender 5.2 → unduh aset Poly Haven (CC0) → tes 1 frame → render semua adegan ke Google Drive `MyDrive/istiqlal_render`. Render bisa dilanjutkan kalau terputus.
  - Hasil akhirnya: mp4 per adegan di-push ke branch **`istiqlal-render`** dengan nama file `ext_H1.mp4`, `people_S1.mp4`, `hist_K1.mp4`, `int_I1.mp4`, dan seterusnya.

**Catatan Colab**
- Pilih runtime **L4**. Di T4 sel 2–3 sempat gagal.
- Tab Colab bisa ter-discard oleh Chrome Memory Saver kalau user pindah tab. Solusi: masukkan colab.research.google.com ke "Always keep these sites active" di pengaturan Chrome.
- Render bisa dilanjutkan: Run all lagi, frame yang sudah ada di Drive dilewati.

**Daftar adegan, urut naskah (24 fps; total 2.197 frame, video ±90,3 dtk)**

| Waktu (dtk) | Adegan | Isi |
|---|---|---|
| 0–2,4 | ext_H1 | aerial siang |
| 2,4–5,13 | ext_H2 | dari jalan menatap kubah |
| 5,13–7,6 | people_S1 | Silaban di meja gambar |
| 7,6–10,33 | people_S2 | over-shoulder ke gambar |
| 10,33–13,0 | people_J1 | ruang juri 1955 |
| 13,0–16,19 | people_J2 | Soekarno |
| 16,19–19,56 | people_J3 | tag sandi KETUHANAN |
| 19,56–23,25 | people_J4 | dorong ke "SANDI: KETUHANAN" |
| 23,25–26,2 | people_J5 | amplop + kartu "F. SILABAN" |
| 26,2–29,34 | people_J6 | Soekarno + Silaban |
| 29,34–32,3 | hist_C1 | Citadel Prins Frederik |
| 32,3–34,78 | hist_C2 | pembongkaran, buldoser |
| 34,78–38,94 | hist_K1 | Soekarno, Katedral di seberang |
| 38,94–44,3 | hist_G1 | tiang pertama 24-8-1961 |
| 44,3–49,35 | ext_D1 | kubah 45 m |
| 49,35–55,05 | int_I1 | interior 12 tiang |
| 55,05–58,27 | hist_CO1 | konstruksi |
| 58,27–61,0 | hist_SW | Soekarno sore |
| 61,0–64,0 | hist_R2 | peresmian 1978 |
| 64,0–66,19 | hist_R1 | Soeharto di prasasti |
| 66,19–70,51 | hist_E1 | jamaah salat Id |
| 70,51–73,5 | hist_T1A | paviliun terowongan |
| 73,5–76,52 | ext_K1 | aerial; overlay garis terowongan Istiqlal↔Katedral |
| 76,52–82,62 | ext_F1 | Istiqlal + Katedral satu frame |
| 82,62–90,3 | ext_F2 | senja, kamera mundur = PENUTUP; musik fade |

**Langkah perakitan (untuk #07 semuanya SUDAH dikerjakan; ikuti pola yang sama untuk video baru)**

1. **Tunggu render selesai.** Cek dengan `git ls-remote https://github.com/miracleboyboost/rintis-media istiqlal-render`; harus berisi 25 mp4.
2. **Rakit di Remotion (20%).** Salin `handoff/template_seulawah_video/` → `video/`, lalu `npm i` (remotion 4.0.545). Isi `public/`:
   - `voice.mp3`, `words.json`, folder `shots/`
   - font: Space Grotesk, Plus Jakarta Sans, JetBrains Mono
   - musik + SFX dari Mixkit, gratis (daftar file lama di `sfx_list.txt`)

   Lalu ubah file-file ini:
   - `theme.ts`: `EPISODE = 7`, `SCENES` = 25 adegan di atas, `TOTAL_FRAMES = ceil(90.3*24)`, `AUDIO_SECONDS = 86.178`.
   - `Shots.tsx`: View memutar `shots/<id>.mp4`; buang komponen peta.
   - `Main.tsx`: volume musik turun pelan di 86–90,3 dtk.

   Usulan header (kicker / judul / kata hijau):

   | Adegan | Kicker | Judul | Kata hijau |
   |---|---|---|---|
   | H1 | JAKARTA PUSAT | Masjid | terbesar |
   | H2 | ASIA TENGGARA | Dirancang | anak pendeta |
   | S1 | ARSITEK | Friedrich | Silaban |
   | S2 | KRISTEN PROTESTAN | Dari tanah | Batak |
   | J1 | 1955 | Sayembara | desain |
   | J2 | KETUA JURI: SOEKARNO | Masjid | nasional |
   | J3 | TANPA NAMA | Cuma | sandi |
   | J4 | SANDI SILABAN | Sandi: | Ketuhanan |
   | J5 | 5 JULI 1955 | Sandinya | dibuka |
   | J6 | PEMENANG | Silaban | menang |
   | C1 | CITADEL PRINS FREDERIK | Bekas benteng | Belanda |
   | C2 | BENTENG 1837 | Benteng | dibongkar |
   | hist_K1 | SENGAJA | Di seberang | Katedral |
   | G1 | 24 AGUSTUS 1961 | Tiang pertama | dipancang |
   | D1 | KUBAH | 45 meter, | untuk 1945 |
   | I1 | 12 TIANG | 12 Rabiul | Awal |
   | CO1 | 1961–1978 | Makan | 17 tahun |
   | SW | SOEKARNO WAFAT 1970 | Belum | sempat lihat |
   | R2 | 22 FEBRUARI 1978 | Akhirnya | diresmikan |
   | R1 | PRESIDEN SOEHARTO | Soeharto | meresmikan |
   | E1 | SEKARANG | 200 ribu | jamaah |
   | T1A | SEJAK 2024 | Terowongan | Silaturahim |
   | ext_K1 | DI BAWAH JALAN | Masjid ↔ | Katedral |
   | F1 | BERDAMPINGAN | Di seberang | gereja |
   | F2 | ISTIQLAL | Artinya: | merdeka |

   Usulan overlay:
   - D1: BigNum "45 M" lalu "1945".
   - I1: hitungan 1→12.
   - CO1: timeline 1961→1978 dengan "17 tahun".
   - R1/R2: DataTag "22.02.1978".
   - G1: DataTag "24.08.1961".
   - E1: BigNum "200.000 jamaah".
   - ext_K1: garis terowongan dari paviliun (dunia ±(-150,-125)) ke sisi utara Katedral (±(-150,-163)), plus label "Istiqlal" (kubah di (0,0,61)) dan "Katedral" (pusat (-131,-175)).
   - hist_K1 / F1: label "Gereja Katedral".
   - Posisi layar bisa dihitung dengan mode proyeksi baru di `common.py`: jalankan script adegan dengan `proj=1 out=...`, hasilnya `<out>/<shot>/proj.json` berisi piksel per frame. Atau tempatkan manual dari frame hasil render.
3. **QC per detik** (aturan 39–43) dan loudnorm; file di bawah 100 MB.
4. **Kirim video ke user** + notifikasi HP + laporan kredit ElevenLabs. Siapkan caption (1 hook, 1 CTA komentar, 3 hashtag). Posting baru setelah user setuju → jadwalkan di Repliz Rabu 9 Des 17.00 WIB ke 5 akun di atas, `isAiGenerated false`.

## 4. Catatan teknis Blender (kalau perlu render ulang/edit adegan)

**Cara menjalankan**
- `blender -b -P shots_X.py -- shot=ID engine=CYCLES samples=12 res=0.35 still=N out=DIR`
- Skrip: `shots_ext`, `shots_people`, `shots_hist`, `shots_int`.
- Render penuh: `res=1 fmt=jpg` (bisa dilanjutkan kalau terputus).

**Aset dan data**
- MakeHuman (CC0) hanya dipakai DATA-nya (obj/json/target.gz) lewat kode sendiri (`mh_human.py`, `people.py`). Jangan menjalankan kode MPFB2.
- Aset Poly Haven diunduh lewat `ph_get.py`:
  - tekstur: leafy_grass, asphalt_02, dark_wooden_planks, patterned_concrete_pavers_03
  - HDRI: rooitou_park
- User-Agent riset: "KisahBumiResearch/1.0 (educational video research)".

**Hasil QC still terakhir**
- Semua adegan orang: 0% putih.
- D1: 2,0%. F2: 1,2%. C2: 0% (sudah dirombak: tembok barak setengah runtuh + buldoser).
- J3 dan J4 sudah dibetulkan framing-nya.

## 5. Ide yang pernah ditawarkan dan belum dijawab
- Rintis Kekayaan "Bedah ACES".
