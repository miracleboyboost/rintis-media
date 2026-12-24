# PANDUAN LENGKAP: Kisah dari Bumi (ringkasan semua aturan + cara bikin konten)

Ditulis 16 Des 2026 saat pindah dari Claude Code ke Antigravity. File ini merangkum semua yang
tersebar di AGENTS.md, HANDOFF.md, KISAHDARIBUMI.md, STANDAR_VIDEO.md, dan RIWAYAT.md. Kalau ada yang
bertentangan, aturan TERBARU (tanggal paling akhir) yang berlaku. Contoh kerja paling baru: #13 Baiturrahman.

---

## A. Tentang channel dan user

- Channel video pendek vertikal **"Kisah dari Bumi"** (@kisahdaribumi): kisah nyata teknik, sejarah, alam, dan Indonesia, divisualkan full 3D.
- 5 platform lewat Repliz: TikTok, Facebook Reel, Instagram, Threads, YouTube Shorts.
- Akun **@duniavibetech** (tech) TERPISAH, jangan dicampur.
- User bicara **Indonesia santai**, sering dari HP, kadang typo. Pahami maksudnya, jangan dikoreksi. Jawab singkat.
- **"acc"** = disetujui, langsung lanjut tahap berikutnya tanpa bertanya lagi.
- User mau dikabari di tiap tahap penting: naskah siap, render siap, video jadi. Untuk proses panjang: kabari progres per 10% (di chat, plus notifikasi HP kalau ada).

## B. Aturan yang TIDAK boleh dilanggar

### Posting
1. **JANGAN posting/menjadwalkan sebelum user melihat video dan bilang setuju.**
2. Jangan mengubah video yang sudah diposting/terjadwal kecuali diminta.
3. Jangan spam komentar.

### Keamanan
4. **Jangan pernah minta atau menulis API key, token, password** di chat atau di file repo. Repo ini PUBLIK.
5. Token GitHub hanya di Colab Secrets `GH_TOKEN` (user sudah punya).
6. Email dan data pribadi user tidak boleh dikirim ke layanan luar.

### Naskah
7. Alur wajib **MASALAH → PENANGANAN → SOLUSI dengan KLIMAKS** (feedback #10): masalah jelas dulu (kenapa, seberapa parah, siapa terdampak), lalu penanganan yang menjawab masalahnya, ada ketegangan atau hambatan, puncaknya bukti hasil yang terasa. Bukan sekadar kejadian + daftar tindakan.
8. Panjang ±100–170 kata (60–120 dtk). Kalimat pendek dan padat, tiap kalimat bawa fakta atau momen baru, tanpa kalimat pengisi, tanpa angka berderet.
9. Hook di kalimat pertama. Ending = callback ke hook + penutup ±3–5 dtk yang "mengendap" (kamera mundur pelan, musik memudar). **Tidak boleh berhenti mendadak.**
10. Tanpa kuis. Ajakan komentar cukup di caption.
11. **Semua angka dan klaim dicek ke sumber** (catat di RISET.md: klaim | angka | sumber | catatan). Angka yang beda antarsumber jangan dipakai.
12. **Naskah dikirim ke user dulu, tunggu "acc", baru TTS.**
13. Tokoh yang disebut di narasi **WAJIB tampil** sebagai figur manusia proporsional dengan pakaian sesuai zaman.
14. Topik bencana: jangan tampilkan jenazah. Pakai tag "ILUSTRASI" untuk adegan rekonstruksi.

### Suara (ElevenLabs)
15. Voice **Senandika** `eESTQeTcGUli0jYysKtx`, model **`eleven_v4`**, stability 0.5, similarity 0.75, `language_code: id`.
16. **JANGAN pakai `eleven_multilingual_v2`** (jadi logat Jawa).
17. Setelah tiap video, laporkan sisa kredit ElevenLabs (paket starter ±30.931/bulan; sisa per 15 Des: 15.989).

### Visual (paling sering ditegur)
18. Harus terlihat **NYATA** seperti foto asli. Foto internet hanya referensi, tidak pernah tampil di video.
19. **TANPA "putih lap-lap"**: tidak boleh ada kabut putih, bloom, glare, DOF/blur, atau gradasi krem.
20. QC 39: tidak ada objek utama terpotong kiri/kanan (label juga jangan keluar frame).
21. QC 40: tidak ada objek transparan seperti hantu.
22. QC 41: close-up di bawah 15 m dicek bentuknya di resolusi penuh.
23. QC 42: cat putih maksimal **#d8d8d2**; piksel hampir putih (min channel ≥ 216) **maksimal 3% per frame**. Termasuk teks overlay: angka besar putih bisa bikin frame lolos 3% → pakai warna `#d8d8d2` atau kuning.
24. QC 43: QC minimal 540×960, seluruh frame, **per detik**.

### Kamera dan editing
25. **Kamera TIDAK boleh muter-muter** (teguran #11): hanya gerak lurus dan pelan (dorong maju, mundur, naik/turun, geser). DILARANG mengorbit, spiral, whip pan. Batas: yaw ≤ 20°/dtk dan ≤ 60° per 5 dtk, pitch ≤ 15°/dtk, kecepatan ÷ jarak objek ≤ 0,35/dtk. Dicek `handoff/arsip/tools/camcheck.py`, wajib 0 pelanggaran.
26. **GAYA EDIT SEKARANG (sejak 14 Des, contoh LRT Kuningan):**
    - Satu objek utama sepanjang video (mis. satu masjid, satu kuil, satu pesawat).
    - Kamera di dalam shot hampir diam (still + push pelan 3%, atau animasi pelan).
    - Ganti sudut dengan **potongan bersih** tiap ±2,5–4 dtk, tepat di jeda kalimat, ke sudut lain dari objek/panggung yang SAMA. Cut ke tempat/waktu yang lompat tetap dilarang.
    - **Full 3D, TANPA header/judul putih di atas.** Yang boleh di atas 3D: caption 1 baris (kata kunci kuning), label/pill yang menempel di objek, angka besar, tag kecil (ILUSTRASI), kredit kecil di akhir, watermark kecil.
    - Info digambar di objek (label titik 3D, sorot, panah). Ending kembali ke komposisi pembuka.
27. Adegan pendukung ditaruh DEKAT objek utama (contoh user: latihan nembak harusnya di samping pesawat, bukan lapangan jauh).
28. Transisi tidak boleh terasa "kepotong" (teguran #08): perubahan waktu terjadi di dalam adegan (air naik/surut), lokasi info tetap di tempat cerita.
29. **Preview seluruh jalur kamera SEBELUM kirim Colab** (aturan 45, teguran #11). Render lokal kecil semua sudut (dan frame-frame animasi), cari: kamera tembus dinding, frame kosong, objek terpotong, tekstur petak berulang, putih > 3%, objek hitam aneh.

### Thumbnail (WAJIB tiap video)
30. Background = frame 3D terbaik dengan objek utama utuh; gradasi gelap di bawah; tag putih mono "KISAH DARI BUMI #NN · TOPIK"; judul besar putih dengan 1 kata kunci KUNING besar; pill merah di bawahnya (mis. "BANDA ACEH · 2004"). Kode: `handoff/arsip/13-baiturrahman/video/src/Thumbs.tsx`.
31. Thumbnail wajib ikut di setiap upload Repliz (`medias[0].thumbnail` + `customThumbnail: true`). YouTube bisa menolak sampai channel diverifikasi nomor HP (youtube.com/verify).

### File akhir
32. 1080×1920, 24 fps, di bawah 100 MB (target ±70–80 MB), audio loudnorm 2-pass `I=-15:TP=-2:LRA=11`.

---

## C. Alur produksi satu video (langkah demi langkah)

Contoh nyata: #13 Baiturrahman. Folder repo `kisahdaribumi/13-baiturrahman/` (naskah, riset, audio, video final, POSTING.md), `colab/baiturrahman/` (Blender), `colab/render_baiturrahman.ipynb` (notebook), `handoff/arsip/13-baiturrahman/` (Remotion + pelajaran).

### 1. Topik
- Usulkan 5–10 ide (format sesuai permintaan user; terakhir: "Kok bisa…?", daftar di `handoff/IDE_KOKBISA.md`). User yang memilih.
- Ide yang bagus: ada masalah genting + solusi/kejutan, satu objek utama yang bisa jadi panggung 3D, angka yang bisa diverifikasi. User suka cerita Indonesia.

### 2. Riset + naskah
- `kisahdaribumi/NN-slug/RISET.md`: tabel klaim, angka, sumber, catatan.
- `NASKAH.md`: tabel per kalimat | naskah | visual (sudut, label), ditandai HOOK / MASALAH / PENANGANAN / KLIMAKS / SOLUSI / PENUTUP.
- Kirim naskah ke user (teks naskahnya saja + rencana visual singkat). Tunggu "acc".

### 3. Suara (TTS)
- `naskah_marked.txt`: satu paragraf per baris. Angka ditulis `{tampil|ucapan}`, contoh `{2004.|dua ribu empat.}`, supaya caption menampilkan angka tapi suara mengucapkan kata.
- Jalankan `python3 handoff/arsip/tools/tts_eleven.py naskah_marked.txt kisahdaribumi/NN-slug/audio 0.45`. Hasilnya `p00..pNN.mp3`, `voice.mp3`, `words.json` (per kata: w, s, e, p), `paras.json`. Kunci API: jangan ditulis di file. Skrip ini dulu memakai proxy; di Antigravity pakai MCP ElevenLabs atau env var lokal yang TIDAK di-commit.
- Cek durasi dan dengarkan sekilas.

### 4. Referensi visual
- Foto referensi (kalau bisa diunduh) di `refs/` + `CREDITS.tsv`. Hanya untuk acuan bentuk, tidak tampil di video.

### 5. Adegan 3D (Blender, ±80% kerja)
Struktur kode (salin dari `colab/baiturrahman/blender/` lalu ganti angka episode):
- `common.py`: reset scene, langit Nishita + gradien kamera, matahari (`_sun()` supaya pantulan tidak glare), kamera, `look_at`, render, `project_points` (posisi label).
- `env_ph.py`: tekstur Poly Haven `pbr(name, tex_id, scale, tint, box, bump)` + import model glTF. `ph_get.py` mengunduh aset ke `data/ph`.
- `mh_human.py`, `people.py`, `people08.py`: figur manusia MakeHuman (data di `colab/istiqlal/data/mh`, dibaca sebagai data saja; jangan impor/eksekusi kode MPFB2). Ada peci, sarung, hijab+rok, kerumunan instance, pelari.
- `worldNN.py`: objek utama + material. `propsNN.py`: properti (air, puing, mobil, tenda, orang). `sceneNN.py`: satu fungsi `shot_X(col, f0, f1, spec)` per sudut, return kamera; `spec["proj"]` = titik 3D untuk label.
- `tlNN.py`: timeline. Potong di awal kata pertama kalimat − 0,15 dtk (dari words.json), 24 fps, jenis `still` (1 frame) atau `anim` (semua frame). Total = durasi suara + ±4 dtk penutup.
- `shotsNN.py`: runner, `python shotsNN.py -- shot=X engine=CYCLES samples=N res=R out=DIR [still=F] [proj=1]`.
- Render: Cycles, still 64 sampel, anim 24 sampel. Tanpa DOF, bloom, kabut.

Pelajaran teknis penting:
- Putih (aturan 42): dinding putih di bawah matahari pagi harus base color ±(166,162,152), bukan (214,208,194).
- Kotak hitam di atap: (a) boks bertumpuk dengan atap koplanar → satu bangunan per kuadran + tinggi baris berbeda; (b) normal map tangent-space di permukaan datar tanpa UV → pakai UV atau `bump=True`.
- Setelah mengubah tata letak global (grid kota dll), **preview ulang SEMUA sudut**: gedung bisa jatuh tepat di posisi kamera (di #13 shot AA hitam total di Colab). Pakai `_clear_view(eye, target)` untuk membersihkan jalur pandang.
- Tekstur "painted_concrete" berwarna hijau; jangan dipakai untuk lantai putih.
- Anim air: grid + displace awan, permukaan naik dari z0 ke level; gelombang jalan = profil halus, bukan dinding batu.

### 6. Preview lokal + QC sebelum Colab (WAJIB)
- Render semua sudut di res 0.3, 12 sampel (anim: beberapa frame atau semuanya). Buat contact sheet, lihat SATU PER SATU.
- QC putih per gambar (min channel ≥ 216 harus < 3%), cek frame hitam, objek terpotong, kamera di dalam bangunan.
- camcheck untuk shot yang kameranya bergerak.
- Baru setelah bersih: commit + push.

### 7. Render di Google Colab (GPU L4)
- Notebook `colab/render_<slug>.ipynb` (salin dari `render_baiturrahman.ipynb`): sparse checkout repo, unduh aset Poly Haven (daftar di sel ph_get harus mencakup SEMUA tekstur/model yang dipakai kode), tes 1 gambar GPU, render semua shot (bisa dilanjut kalau putus; hasil disimpan di Drive), gabung anim jadi mp4, push ke branch `<slug>-render`.
- Kirim link ke user: `https://colab.research.google.com/github/miracleboyboost/rintis-media/blob/kisahdaribumi/colab/render_<slug>.ipynb`. Cara: Runtime → GPU L4 → Run all. Estimasi ±3–5 jam (33 sudut).
- Kalau sel terakhir error "Belum lengkap", jalankan sel render lagi lalu sel gabung.

### 8. Cek hasil render
- Clone branch render, contact sheet semua still + frame awal/tengah/akhir tiap mp4, QC putih + hitam.
- Shot yang rusak bisa dirender ulang lokal sebagai still resolusi penuh 64 sampel (lebih cepat daripada animasi).

### 9. Perakitan (Remotion, ±20%)
Salin `handoff/arsip/13-baiturrahman/video/` (src, package.json, final.sh, qc.sh). Lalu:
- `public/shots/`: semua `X_still_FFFF.png` + `X.mp4`; `public/voice.mp3`, `public/words.json`; `public/sfx/` (music.mp3 + SFX Mixkit); `public/fonts/`; `public/thumbbg/<slug>.png`.
- `src/theme.ts`: `SCENES` dari tlNN (id, f0, n, kind, still), `TOTAL_FRAMES`, `EPISODE`.
- `src/proj.ts`: posisi label dari `proj.json` (jalankan `shotsNN.py ... proj=1` untuk shot yang punya `spec["proj"]`; ambil frame pertama).
- `src/Shots.tsx` → `Overlays`: `At` (label menempel titik 3D), `Pill` (label tengah), `BigNum` (angka besar kuning, atau `#d8d8d2`), `Tag` ("ILUSTRASI"), `Credit` (kredit akhir). Semua waktu = detik suara dari words.json.
- `src/ui/Kit.tsx` → `KEY`: kata kunci caption yang diwarnai kuning (huruf kecil, tanpa tanda baca).
- `src/Main.tsx` → `SFX` (file, detik, volume, durasi) + musik (naik setelah kalimat terakhir, memudar di akhir).
- `src/Thumbs.tsx`: teks thumbnail.
- Cek: `npx tsc --noEmit`, lalu `./qc.sh Main:<frame> ...` untuk still di momen label.
- Render final: `bash final.sh` (render Remotion → loudnorm 2-pass → encode 2-pass ±4700k).
- Thumbnail: `npx remotion still src/index.ts T-<slug> out/thumb_NN_<slug>.png` → jpg.

### 10. QC final per detik
- `ffmpeg -i video.mp4 -vf "fps=1,scale=540:960" s_%03d.png`, hitung putih per frame (< 3%), cek hitam, lihat contact sheet: objek terpotong, label keluar frame, caption sinkron.

### 11. Kirim ke user
- Salin video + thumbnail ke `kisahdaribumi/NN-slug/`, commit + push (cek URL raw GitHub bisa dibuka, status 200).
- Tulis `POSTING.md`: file, status, judul YouTube, caption, catatan produksi, kredit.
- Kirim ke user: video, thumbnail, caption, ringkasan QC, sisa kredit ElevenLabs. Tunggu setuju.

### 12. Jadwalkan (setelah user setuju)
- Repliz, default jam **17.00 WIB** (10.00 UTC) kecuali user minta lain, `isAiGenerated: false`.
- Media = URL raw GitHub: `https://raw.githubusercontent.com/miracleboyboost/rintis-media/kisahdaribumi/kisahdaribumi/<NN-slug>/<file>`. Storage Repliz kuota 0.
- `medias[0]`: `{type: video, url, thumbnail: <url thumb>, customThumbnail: true}`.
- Caption: 1 hook + 1 ajakan komentar + 3 hashtag. Threads tanpa hashtag. YouTube: `title` = judul + `#shorts`, deskripsi + 1 baris kredit "Visual 3D buatan sendiri (Blender), bukan rekaman asli. Sumber: …".

| Platform | accountId | Catatan |
|---|---|---|
| TikTok | `6b1258328a21479a80e192ac` | type video |
| Facebook Page | `6b1219398a21479a80db663c` | type **reel** |
| Instagram | `6b117eab8a21479a80d893cc` | `isShareToFeed: true` |
| Threads | `6b117eb88a21479a80d893fe` | tanpa hashtag |
| YouTube | `6b117ed28a21479a80d89465` | `title` judul + #shorts |

- Catat ID jadwal di POSTING.md dan update tabel status di AGENTS.md.
- Setelah jam tayang: cek status semua jadwal. Kalau `error`, retry sekali. Isi link di POSTING.md, status AGENTS.md jadi Tayang, kabari user.

---

## D. Riwayat singkat (biar paham konteks)

#01 Kabel Laut, #02 Krakatau, #03 Palapa, #04 Gimli Glider (tidak ada #05, nomor dilompati), #06 Seulawah RI-001, #07 Istiqlal, #08 Jakarta tenggelam, #09 N250, #10 Ahok banjir, #11 Woyla, #12 Abu Simbel, #13 Baiturrahman (tayang Rab 16 Des 17.00 WIB). Detail dan link: tabel di AGENTS.md dan `kisahdaribumi/*/POSTING.md`.

Teguran user yang membentuk aturan:
- "Putih lap-lap" (sejak Krakatau/Gimli) → aturan 42.
- Transisi kepotong (#08) → aturan 44.
- "Nextnya jangan sampai salah" (#11, kamera tembus hanggar, rumput berpola) → preview penuh, aturan 45.
- Kamera muter-muter bikin pusing (#11) → aturan 46.
- Kurang klimaks (#10) → alur MASALAH → PENANGANAN → SOLUSI.
- Contoh LRT Kuningan (14 Des) → gaya satu objek, potongan bersih, full 3D tanpa header.
- Thumbnail wajib (7 Des) dan wajib ikut di upload (13 Des).

## E. Tips kerja
- Satu sesi agent per video supaya kuota hemat.
- Render berat jangan di laptop; preview kecil saja (res 0.3, 12 sampel), render final di Colab L4.
- Simpan semua kode ke repo dan push sering. Kode Remotion tiap episode diarsip di `handoff/arsip/<episode>/`.
- Kalau host diblokir/limit (misalnya Wikimedia 429), jangan diakali; kerjakan dari pengetahuan + sumber lain dan bilang ke user.

- Jangan menyebut/merujuk video atau konten sebelumnya di narasi (feedback #22: menyebut Taipei 101). Tiap video berdiri sendiri; pembanding pakai bentuk umum.
