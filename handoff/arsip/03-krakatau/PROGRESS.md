# Krakatau #02 — progres (dibaca saat melanjutkan setelah jeda/limit)

User (4 Des): Blender render terlalu lama → PAKAI REMOTION SAJA (three.js), render di container ini.
JANGAN POSTING — user mau lihat dulu. Target selesai ±15.00–17.00 WIB.
Aturan visual: nyata, tanpa putih-putih/blur/lap-lap (no haze veil, no glare, no DOF, no white foam/cloud blobs).

## Aset 3D (video/public/k3d/) — SUDAH ADA
- smoke_{F,T,L,R,B}.png: sprite asap Cycles 4x2 sel (512px), 6-way lighting (blender/sprites.py)
- krk_h_{before,collapse,today}.bin (float32 metres, grid di krk_meta.json), krk_c_*.jpg warna, krk_s_*.png shallow mask
  krk_meta.json: crop, center_u, size_u (1 u = 10 m), places, before_coast (polyline u). x=timur, z=-utara.
- sunda_h.bin + sunda_c.jpg + sunda_meta.json (1 u = 100 m)
- GLB (blender/glb_export.py, animasi ikut): gauge, ship, barograph, tsunami (+tsu_WX/WY/WG/TURB/TURB2.bin grid 429x300), redsky, post
  Material prosedural hilang di GLB → set ulang di three.js berdasarkan nama material.

## Langkah berikut
1. video/src/k3d/: Stage (ThreeCanvas+Post dari kabel v2), Terrain (morph 2 state), Sea (three Water+Sky), Smoke (sprite 6-way), GLB loader + AnimationMixer by frame.
2. Ganti <Plate> di Main.tsx dengan scene 3D per SCENES id; overlay pakai proyeksi kamera three.js.
3. Render: npx remotion render (lihat kabel v2: ±34 mnt / 75 dtk). QC, thumbnail, kirim file + notifikasi HP + laporan kredit ElevenLabs.

## Update 4 Des (sore)
- Semua 15 adegan sudah jadi di Remotion 3D (video/src/k3d/scenes/*). Kamera per-frame dari Blender (blender/cam_export.py → public/k3d/cam_*.json).
- Asap: puff yang memudar sekarang "terkikis" dari pinggir (uniform `erode`), tidak lagi transparan → tidak ada gumpalan biru. Final pakai erode 0.
- Thumbnail: src/Thumb.tsx (adegan Hook frame 110) → video/out/thumbnail_krakatau.jpg.
- Render full: `npx remotion bundle src/index.ts --out-dir build && npx remotion render build Main out/krakatau.mp4 --concurrency=3 --crf=18` (±45 mnt).
- POSTING.md siap. BELUM DIPOSTING (user mau lihat dulu).
- SELESAI 4 Des: video/out/krakatau_final.mp4. Bagian Anak (frame 1640–1820) dirender ulang dan disambung (jet asap mengecil sampai 0 dengan opasitas penuh). Audio: loudnorm I=-15 TP=-1.5, hasilnya -18,1 LUFS / -1,5 dBTP. Video dan thumbnail sudah dikirim ke user. BELUM DIPOSTING, tunggu keputusan user.

## Review cacat (4 Des). User: "banyak cacatnya, jangan dibenahi". Dicatat sebagai pelajaran, TIDAK diperbaiki.
- Asap di semua adegan kelihatan seperti stiker kapas: pinggirnya tajam, warnanya krem seragam, dan kolomnya melayang tidak nyambung ke gunung (detik 9–11, kapal 12–18).
- Hook: cincin bola-bola krem berjajar di kaki gunung. Tekstur medannya molor bergaris.
- Kapal: lambung terpotong di pinggir frame, tidak ada layar, tidak ada awak, tidak ada gelombang kejut. Kapal diam.
- Alat ukur: pemberat jarum kelihatan seperti poros kedua. Grafik batang 170 dB menimpa muka jam, sehingga labelnya tidak terbaca.
- Gelombang tekanan: hanya satu cincin, lalu jadi garis kuning yang melayang di luar globe (40–41 dtk). "Berkali-kali" tidak terlihat.
- Barograf: latar abu-abu berawan seperti ruang kosong, durasinya cuma 2,5 dtk.
- Tsunami: gelap, coklat butek, ombaknya tidak terbaca sebagai tsunami. Rumah jadi bentuk gelap yang melayang, pohon kelapa tidak terdampak.
- Debu di globe: tambalan kotak dengan sisi lurus (58 dtk), kelihatan seperti lap.
- Langit merah: kereta pemadam berupa ketel gelap di atas roda, tanpa kuda dan diam. Jalan batunya mirip tanah retak.
- Anak Krakatau: pulau lama tampak seperti kertas timah lecek. Kerucut mulus tanpa kawah. Ada lubang di awan asap.
- Pos Pasauran: seismograf seperti mainan atau tisu gulung. Ada lempeng coklat aneh di ujung meja. Langit di jendela hampir putih. Anak Krakatau cuma titik di pojok.
- Penutup: garis-garis aliasing di air dekat cakrawala.
- Umum: gradasi krem di bawah header seperti kabut putih. Pantulan di air bergerigi.
- "Masih banyak putih lap-lapnya" (user, 4 Des). Sumber putih/kabut:
  1. Pudaran header krem ke gambar (±100 px) di semua adegan. Di adegan globe jadi pita abu-abu di atas hitam.
  2. Langit Sky.js memutih di dekat cakrawala, lalu dipantulkan Water.js. Akibatnya air jadi susu putih di Hook, Plume, kapal, dan Anak.
  3. Jendela pos Pasauran hampir putih polos.
  4. Langit tsunami abu-abu susu.
  5. Tambalan debu di globe.
  Pelajaran: pakai langit tanpa pemutihan cakrawala, air jangan memantulkan langit pucat, dan header dipotong tegas tanpa gradasi.
