# Kisah dari Bumi #11: Operasi Woyla 1981

- **File:** kisahdaribumi_11_woyla.mp4 (1080×1920, 24 fps, 149 dtk, 91 MB, −15 LUFS), thumbnail thumb_11_woyla.jpg
- **Status:** **TAYANG** Senin 14 Des 2026, 17.00 WIB (10.00 UTC) di 5 platform, semua `success` (dicek 17.20 WIB), dengan thumbnail (`customThumbnail: true`). User: "acc, jadwalkan jam 17.00 hari ini".

| Platform | ID jadwal | Link |
|---|---|---|
| TikTok | 6b1f8e87e523dfa8291420be | https://www.tiktok.com/@kisahdaribumi/video/7719097638016142612 |
| FB reel | 6b1f8e883a437f18cc363cc3 | https://www.facebook.com/1438151139386793_122109674349569198 |
| IG (share ke feed) | 6b1f8e89e523dfa82914215b | https://www.instagram.com/reel/Dg7MUocqKLx/ |
| Threads (tanpa hashtag) | 6b1f8e8ae523dfa829142179 | https://www.threads.com/@kisahdaribumi/post/Dg7MUqjA6n_ |
| YouTube Shorts | 6b1f8e8ae523dfa82914219a | https://www.youtube.com/shorts/b3xUILPBZSE |
- **Media:** raw.githubusercontent.com/miracleboyboost/rintis-media/kisahdaribumi/kisahdaribumi/11-woyla/{kisahdaribumi_11_woyla.mp4, thumb_11_woyla.jpg}

## Judul YouTube
Woyla 1981: 3 Hari Disandera, Selesai dalam 3 Menit #shorts

## Caption
Pesawat Garuda dibajak, 48 penumpang disandera di negeri orang. Hampir 3 hari, lalu diselesaikan dalam 3 menit ✈️ Menurutmu, langkah mana yang paling menentukan: latihan di DC-9, ganti senjata, atau menunggu izin Thailand? Tulis di komentar 👇 #woyla #sejarahindonesia #kisahdaribumi

Threads: sama tanpa hashtag.
YouTube: tambah 1 baris kredit "Visual 3D buatan sendiri (Blender), bukan rekaman asli. Sumber: Kompas, Liputan6, Historia, Tirto."

## Catatan produksi
- Satu dunia 3D (Sumatra, Penang, Don Mueang, hanggar Kemayoran, lapangan tembak), satu jalur kamera tanpa potongan. Render Colab L4 (3.570 frame, Cycles 16 sampel), hasil di branch `woyla-render`.
- QC v1 menemukan rumput berpola ubin, apron abu rata dari udara, kamera tembus dinding hanggar, pesawat terpotong. Diperbaiki (anti-tiling, slabs, kunci kamera baru) dan ±880 frame dirender ulang (REDO2). Pelajaran jadi aturan 45 (preview seluruh jalur kamera sebelum Colab).
- Detik 78–79 (frame 1871–1904) kamera lewat terlalu dekat kaki penembak; jalur dibelokkan (DETOURS di world11.py) dan 34 frame dirender lokal resolusi penuh lalu disisipkan ke shot D.
- Semua shot dikompres sorotan `curves 0/0 0.7/0.68 1/0.84` agar lolos aturan 42.

## Kredit
Visual 3D buatan sendiri (Blender). Peta: ESA WorldCover (CC BY 4.0), Mapzen Terrain Tiles. Tokoh: MakeHuman (CC0). Tekstur dan langit: Poly Haven (CC0). Musik dan SFX: Mixkit. Narasi: ElevenLabs Senandika, eleven_v4.
