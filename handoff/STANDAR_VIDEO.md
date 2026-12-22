# Standar kualitas video teknologi (@duniavibetech)

Wajib dicek sebelum render penuh (contact sheet tiap adegan):

1. Objek utama utuh di layar portrait (globe, kapal, bangunan) — beri margin, jangan over-zoom.
2. Kartu info / label tidak menutupi objek utama.
3. Tidak berkedip: tidak ada geometri sub-piksel (kabel, rel, pohon kecil jauh), shadow camera tetap, FXAA + MSAA HalfFloat.
4. Latar/ruangan putih diredupkan (exposure rendah, abu lembut) — jangan bikin sakit mata. Pantulan matahari di air jangan silau.
5. Sunset/kabut menyatu dengan horizon (tidak ada dinding kabut cokelat).
6. Rumah/bangunan detail: jendela berbingkai, pintu, atap genteng/seng, warna dinding bervariasi; kampung padat & acak (jemuran, terpal, tiang listrik, motor) — bukan kotak putih rapi.
7. Kapal detail: lambung berlekuk, jendela, pagar dek, tangga, sekoci, lampu, nama kapal; buih haluan + jejak buih; ikut bergoyang di ombak.
8. Laut/air: variasi warna, bayangan awan, buih di puncak ombak; langit berawan. Sungai kota keruh & tidak rata.
9. Bawah laut: partikel melayang, kaustik cahaya, jangan terlalu gelap; ikan berbentuk nyata (sirip, mata, warna, gerak bergelombang).
10. Objek spesifik (mis. Interceptor) harus mirip aslinya — kalau model belum bagus, jangan tampilkan dekat.
11. Kamera seperti drone (goyang halus), ritme potong: lebar → close-up detail → lebar.
12. Pencahayaan lembut & natural; golden hour hanya jika cocok.
13. Akhir video: pertanyaan untuk komentar, tanpa ajakan follow.
14. Hanya posting ke akun teknologi (TikTok/IG/Threads duniavibetech).
15. Saat posting via Repliz: label AI (isAiGenerated) SELALU dimatikan di semua akun.
16. Posting ke 4 akun: TikTok 6b02a564fc43f81b78b58d87, Instagram 6b02a553fc43f81b78b58d4d (isShareToFeed), Threads 6b02a5e3fc43f81b78b58f24, Facebook Page 'Dunia Vibe Tech' 6b051035fc43f81b78c31d4d (type reel).
17. Mode kerja: sesi WEBSITE (cloud) = full Remotion (render di server). Sesi Claude DESKTOP = boleh pakai laptop user untuk render + Blender (lebih realistis).

## Gaya visual acuan (video referensi "Cerita Teknik" MRT/LRT/KRL) — terapkan ke semua video
18. Gaya 3D BERSIH & TERSTILISASI (bukan foto-realistis berisik): bentuk rapi, warna datar/lembut, tanpa tekstur noise, tanpa objek sub-piksel. Kesan "perfect" datang dari kebersihan, bukan detail berlebih.
19. Cahaya siang merata & lembut (high-key tapi tidak silau), bayangan halus, langit biru muda gradasi, rumput hijau cerah rata. Tanpa kabut tebal/dinding kabut.
20. Header: pita krem di atas (±12% layar) menyatu ke adegan dengan gradasi; kicker kecil font mono abu + judul tebal hitam dengan kata kunci warna teal; badge merek kecil di kanan atas.
21. Label: pill kecil oranye (isi putih teks) atau pill putih bergaris, dengan garis penunjuk tipis ke titik kecil di objek. Tag "ILUSTRASI" kecil di kiri atas. Satu tag pertanyaan yang menetap di kanan atas sepanjang video (mis. "LISTRIK LRT: ?") sebagai hook.
22. Subtitle: tengah-bawah (±65–72% tinggi layar), tiap baris kotak gelap membulat, teks putih tebal, kata kunci DIGARISBAWAHI warna teal (bukan kotak kuning).
23. Ritme: potong adegan tiap ±3–6 detik (±16 potongan / 80 detik), satu ide per shot; kamera diam atau dorong pelan.
24. Variasi shot: adegan 3D, peta 2D bersih (abu muda + laut biru + garis rute beranimasi), potongan melintang tanah (lapisan berwarna) untuk menjelaskan bawah tanah, metafora visual (mis. tiang bom-bom car), infografis 3D (kolom ikon orang + angka).
25. Angka/data dalam font mono pada pill kecil; ikon "?" bulat di objek yang dipertanyakan.
26. SOROTAN WARNA: bagian yang sedang dibahas diwarnai ORANYE, sisanya abu/natural (mis. fondasi oranye, balok oranye) — mata langsung tahu fokusnya.
27. KUIS: kartu pertanyaan pilihan ganda di awal (mis. "Berapa balok? 100 ribu / 500 ribu / 1 juta"), tag "BALOK: ?" menetap di kanan atas, lalu jawaban dibuka di akhir (pilihan benar disorot oranye + angka besar). Menahan penonton sampai habis.
28. TEMBUS PANDANG/HANTU: lapisan luar dibuat transparan (hijau/abu tipis) untuk memperlihatkan isi di dalam; transisi sebelum→sesudah dengan dissolve. ⚠️ DIUBAH 4 Des (lihat aturan 40): JANGAN untuk permukaan besar (sayap, badan pesawat, lambung kapal). Pakai potongan solid (cutaway) atau grafis 2D di atas gambar.
29. PEMBANDING SKALA: objek sehari-hari di samping objek besar (koper kabin di sebelah balok, manusia kecil di sebelah dinding).
30. PENGHITUNG & TIMELINE: badge "TINGKAT 2/10", bar timeline tahun (±780 M → ±830 M) dengan label mono kecil.
31. Close-up mekanis untuk menjelaskan cara kerja (sambungan ekor burung, tonjolan & lubang), partikel sederhana (hujan, aliran air) hanya bila perlu.
32. Header & identitas: BEDA dari referensi (jangan krem+teal persis). Warna utama header/label MENYESUAIKAN tema topik (mis. laut = biru, hutan/IKN = hijau, gurun = pasir/oranye, robot/industri = oranye/abu). Yang dipetik dari referensi hanya KERAPIAN visual.
33. Kuis TIDAK wajib (boleh tanpa kuis).
34. TANPA KEDIP SAAT GANTI ADEGAN: jangan pakai overlay hitam/blur di transisi (SceneIn/Cut). Pakai potongan bersih (boleh zoom halus 1.03→1).
35. ANTI Z-FIGHTING: near plane kamera otomatis = jarak/250 (0.2–20) di CameraRig; jangan menumpuk dua permukaan sejajar berjarak <1 m yang terlihat dari jauh (mis. pelampung putih di bawah pelat panel). Cek kedip dengan analisis beda-frame sebelum render penuh.

## Aturan kerja (wajib, dari teguran user 2 Des)
36. SEKALI PERINTAH LANGSUNG BENAR: jangan pernah kirim placeholder/model kasar. Semua objek nyata (pesawat, kapal, gedung, kendaraan) dibuat dengan PROPORSI & UKURAN ASLI dari awal (cari dimensi aslinya dulu), lengkap detail pengenalnya (jendela, pintu, roda, mesin, dsb).
37. Sebelum kirim gambar/video: cek sendiri tiap frame vs foto asli — "apakah orang langsung kenal ini objek apa? ada yang aneh/kotak/melayang/terpotong/kosong?" Kalau ada, perbaiki dulu, baru kirim. User tidak boleh jadi tukang QC.
38. Target tampilan: 3D yang terlihat NYATA (bentuk, skala, material, konteks: kru, kendaraan, marka), tetap bersih tanpa kedip.

## Framing kamera (teguran user 4 Des, Palapa #03)
39. JANGAN ZOOM KEBANYAKAN: objek utama (satelit, roket, panel surya, antena) harus UTUH, tidak boleh terpotong kiri-kanan. Lebar layar portrait itu sempit: setengah lebar pandang = tan(fov/2)×0,5625×jarak (fov 34 → 0,17×jarak). Jarak kamera minimal ≈ (lebar objek/2) ÷ (0,17 × 0,8), sisakan margin ±10% di kiri dan kanan. Objek lebar (sayap panel surya) difoto dari sudut miring atau dijauhkan. Cek tiap adegan di QC: tepi kiri dan kanan bersih, tidak ada objek terpotong.

## Cacat putih di adegan 3D (teguran user 4 Des, Gimli #04 detik 19–38)
Kejadian: adegan Drip (close-up dripstick di bawah sayap) dan Calc/Quiz (pesawat dari atas, tangki bahan bakar terlihat) penuh bentuk putih yang terlihat rusak/cacat. Videonya sudah dijadwalkan, user bilang tidak usah diperbaiki. Penyebabnya:
- Sayap "hantu" transparan (opacity 0,3, depthWrite mati) supaya tangki kelihatan. Hasilnya: sayap jadi putih susu, tepinya dobel, dan bagian padat di bawahnya (fairing rel flap, pylon, mesin) kelihatan menembus sayap seperti gumpalan putih melayang.
- Bagian tipis tanpa ketebalan (ujung belakang sayap yang setipis pisau, sambungan sayap ke badan, fairing bola gepeng) dilihat dari dekat. Dari jauh tidak kelihatan, tapi di close-up 3–8 m bentuknya jadi lembaran putih datar yang mencuat seperti kertas.
- Objek putih besar di latar depan (tangki truk bahan bakar, perut sayap) kena cahaya penuh. Hasilnya bidang putih rata tanpa detail.
- QC-ku sendiri gagal:
  - Cek otomatis "putih" cuma menghitung piksel pucat di pita langit atas (cari kabut). Bentuk putih di tengah/bawah frame tidak dicek.
  - Frame dilihat di ukuran 216×384, terlalu kecil untuk lihat cacat bentuk.
  - Aturan 28 (tembus pandang) malah menyuruh pakai efek hantu.

40. DILARANG material transparan/hantu pada permukaan besar (sayap, badan, lambung, dinding). Untuk memperlihatkan isi (tangki, ruang, mesin):
    - Pakai potongan solid (cutaway): bagian atas sayap dibuang, dalamnya dimodelkan padat.
    - Atau pakai warna/garis langsung di permukaan yang tetap opaque.
    - Atau pakai grafis 2D (kotak, diagram) di atas gambar.
    Kalau terpaksa transparan: hanya untuk objek kecil, tanpa benda padat di belakang/di dalamnya, dan opacity ≥ 0,6.
41. CLOSE-UP = CEK BENTUK: setiap kamera yang jaraknya < 15 m ke objek wajib dicek di resolusi penuh (1080×1920), khusus mencari:
    - lembaran tipis tanpa ketebalan;
    - ujung/tepi yang terbuka;
    - bagian melayang atau tembus;
    - sambungan yang bolong.
    Semua part yang terlihat dari dekat harus punya ketebalan nyata dan tepi membulat. Kalau model belum cukup detail untuk jarak itu, kamera dijauhkan atau sudutnya diganti, jangan dipaksa.
42. OBJEK PUTIH TIDAK BOLEH JADI BIDANG PUTIH RATA: warna dasar cat putih maksimal ±#d8d8d2, wajib ada tekstur/panel/kotoran. Cek tiap frame: area piksel hampir putih (R, G, B > 235 dan saturasi rendah) di MANA PUN di dalam frame 3D (bukan cuma di langit) tidak boleh lebih dari ±3% layar. Kalau lebih, turunkan exposure/cahaya atau ganti sudut kamera.
43. QC PER DETIK YANG BENAR:
    - Lihat tiap detik minimal di 540×960, bukan thumbnail.
    - Jalankan cek piksel putih di seluruh area 3D, bukan pita langit saja.
    - Bandingkan tiap adegan dengan foto asli: "Kalau difoto sungguhan, apakah ada bentuk putih aneh seperti ini?"
    - Adegan yang pakai efek khusus (transparan, potongan, partikel) wajib dicek paling teliti.


## Transisi antar adegan (teguran user 10 Des, #08 Jakarta: detik 5–6, 9–10, 21–22, 34–35 "kayak kepotong, jelek")
44. DILARANG POTONG LANGSUNG (hard cut) antar adegan. Setiap perpindahan wajib nyambung di dalam 3D:
    - Kamera bergerak terus: zoom masuk ke detail yang jadi adegan berikutnya, atau mundur/naik keluar ke gambaran besar. Akhir kamera adegan A = awal kamera adegan B (posisi, arah, lensa sama), jadi tidak terasa pindah.
    - Perubahan waktu terjadi DI DALAM adegan, bukan dengan ganti gambar. Contoh: masa kini (terendam) ke masa lalu (kering) = air surut pelan sampai tanah kering terlihat; masa lalu ke sekarang = air naik pelan.
    - Info/pengukuran ditaruh di lokasi cerita yang sama. Contoh #08: alat ukur air harusnya di dekat masjid itu, kamera turun ke situ, bukan tiba-tiba di tempat lain.
    - Masuk ke bawah tanah/penampang: kamera turun dari rumah dekat lokasi cerita lalu menembus tanah (potongan tanah terbuka), bukan ganti gambar.
    - Kalau satu adegan memang harus beda tempat, pakai gerak kamera yang menyambung (whip pan searah, atau zoom ke objek lalu keluar dari objek serupa), bukan cut.
    - Saat merancang storyboard: tulis untuk tiap batas adegan "kamera dari ... ke ...". Batas tanpa rencana transisi = belum boleh dirender.
    - TAMBAHAN 11 Des (teguran #09 detik 1:18 dan 1:24, plus video contoh user "kita bedah" ekskavator, handoff/referensi_gaya/contoh_ekskavator_contactsheet.jpg):
      - DILARANG pakai langit kosong / blur sebagai jembatan transisi. Di #09 kamera mendongak ke langit, warna langit ganti (cerah ke mendung), lalu menunduk ke truk: terasa "menghilang", bukan nyambung.
      - Setiap transisi wajib punya OBJEK JANGKAR yang kelihatan di awal dan akhir gerak (pesawat, truk, dokumen, drum). Kamera tidak pernah lepas dari objek.
      - "Ikuti bendanya": kamera menempel pada benda yang bergerak/mengalir ke adegan berikutnya (contoh: oli dari pompa lewat selang ke tabung; di #09 seharusnya truk keluar dari hangar yang sama lalu diikuti sampai museum).
      - Satu panggung sebanyak mungkin: cerita sejarah lintas tempat ditaruh di satu dunia (hangar/bandara yang sama), lompatan waktu ditunjukkan di dalamnya (cahaya berubah pelan, benda muncul/pergi).
      - Info/diagram ditaruh DI PERMUKAAN benda di dunia itu (contoh: ilustrasi suntikan di tutup drum biru; kamera zoom ke tutup drum, lalu mundur lagi). Tokoh di tempat lain bisa lewat layar TV/koran/foto berbingkai di dalam adegan: kamera zoom masuk ke layar.
      - Whip/blur hanya ±0,3–0,5 dtk dan hanya antara dua sudut pandang di tempat yang SAMA. Langit/HDRI tidak boleh berubah selama whip.
      - Ending kembali ke komposisi pembuka (video loop mulus).
      - Contoh kedua user (11 Des, "galian pipa PAM Jakarta", handoff/referensi_gaya/contoh_galian_pam_contactsheet.jpg): PANGGUNG PENAMPANG TETAP. Satu potongan samping jalan yang sama (fasad gedung di atas, lapisan tanah + air tanah di bawah) dipakai untuk hampir semua info. Kamera cuma geser pelan / zoom ke pipa lalu mundur; yang berubah adalah isinya (air tanah turun, pipa baru tumbuh, pipa tua bocor), bukan gambarnya. Pembuka dan penutup = jalan galian yang sama dari atas (loop).

## Preview seluruh jalur kamera SEBELUM Colab (teguran user 14 Des, #11 Woyla: "nextnya jangan sampai salah ya")
45. Render Colab HANYA boleh dikirim ke user setelah PREVIEW PENUH lolos. Tes beberapa frame pilihan TIDAK cukup (di #11 lolos tes tapi gagal di frame antara kunci kamera).
    - Preview = render lokal SETIAP 12 FRAME (±0,5 dtk) dari frame 0 sampai akhir, semua adegan, res 0.25, samples 8 (`blender/preview11.py`). Lihat contact sheet-nya SATU PER SATU.
    - Yang wajib dicari di preview: (a) kamera menembus dinding/lantai/orang (frame isi tekstur dinding/lantai saja, atau kepala menutup layar); (b) frame kosong abu-abu/langit saja; (c) objek utama terpotong kiri/kanan (aturan 39); (d) tampilan dari udara: tekstur tanah berpola petak berulang, bidang abu-abu polos (apron/landasan tanpa sambungan), batas set yang kelihatan kotak; (e) putih > 3% (qc_white.py).
    - Titik rawan = frame DI ANTARA dua kunci kamera (interpolasi bisa melewati dinding atau menunduk ke lantai) dan setiap kamera naik ke ketinggian > 30 m di atas set buatan.
    - Set buatan (bandara, lapangan) yang terlihat dari udara wajib pakai tekstur anti-pola (dua sampel skala besar + variasi warna besar) dan sambungan beton; cek dari ketinggian 50–300 m.
    - Baru setelah preview bersih: commit, push, kirim link Colab ke user.

## Kamera tenang, TIDAK muter-muter (teguran user 14 Des, #11 Woyla: "kamera dronenya terlalu aneh muter muter ga jelas, bikin orang pusing")
46. Aturan 44 (nyambung tanpa cut) TETAP berlaku, tapi caranya dengan gerak LURUS dan PELAN, bukan memutar. Di #11, 79 dari 148 detik memutar > 20°/dtk atau > 60° per 5 dtk (sampai 164° dalam 1 detik).
    - Gerak yang boleh: dorong maju (push-in), mundur (pull-back), naik/turun lurus, geser samping lurus (truck), dan panning pelan. Satu kalimat narasi = satu jenis gerak.
    - DILARANG: mengorbit/mengelilingi objek, putaran spiral, whip pan, arah pandang bolak-balik kiri-kanan, kamera berputar sambil terbang. Arah pandang hampir sejajar dengan arah terbang (seperti drone sungguhan yang maju), bukan menyamping sambil memutar.
    - Batas angka (dicek otomatis `handoff/arsip/tools/camcheck.py`, wajib 0 pelanggaran sebelum preview aturan 45):
      - putaran arah pandang (yaw) ≤ 20°/dtk, dan ≤ 60° dalam 5 dtk;
      - tidak bolak-balik kiri-kanan dalam 3 dtk;
      - perubahan menunduk/mendongak (pitch) ≤ 15°/dtk.
    - Pindah lokasi jauh (kota ke kota, peta): naik lurus → terbang lurus menghadap tujuan → turun lurus. Arah pandang diputar sekali saja, pelan, saat masih tinggi.
    - Pindah sudut di lokasi yang sama: lebih baik kamera DIAM / bergerak sedikit dan objeknya yang bergerak (orang jalan, pesawat taxi), daripada kamera mengitari objek.
    - Kunci kamera lebih sedikit dan berjarak lebih jauh (≥ 3 dtk antar kunci); setiap kunci baru dicek camcheck dulu.
    - PANGGUNG DEKAT (penjelasan user 14 Des: "contoh latihan nembak itu harusnya di dekat pesawat saja, nggak usah jauh-jauh, dibuat smooth"): semua adegan pendukung ditaruh di sebelah objek utama (pesawat/gedung/benda cerita), bukan di lokasi lain. Contoh #11 yang benar: meja senjata, uji tembak, dan peti peluru di samping DC-9 di hanggar yang sama; kamera cukup geser beberapa meter dari pesawat ke meja lalu balik ke pesawat. Pindah kota/peta maksimal 1–2 kali per video.
    - SANTAI = gerak pelan relatif ke jarak objek. "Aliran" (kecepatan kamera ÷ jarak ke objek yang dilihat) ≤ 0,35 per detik: 3 m dari orang → maks ±1 m/dtk; 30 m dari pesawat → maks ±10 m/dtk. Di #11 latihan nembak 1,2–2,6/dtk dan lompatan ke Bangkok 7–13/dtk. Dicek camcheck juga.
    - GAYA EDIT BARU (keputusan user 14 Des, dari contoh LRT Kuningan, `handoff/referensi_gaya/` contoh 4): "editannya kayak gitu, tapi tanpa tulisan putih di atas, full". Artinya:
      - Potongan bersih (cut) BOLEH lagi, menggantikan larangan cut di aturan 44, ASAL: pindah ke sudut lain dari objek/panggung yang SAMA, tepat di jeda kalimat/frasa, tiap shot ±2,5–4 dtk, dan kamera di dalam shot hampir diam (dorong/geser sangat pelan). Cut ke tempat atau waktu lain yang lompat (masalah #08) tetap dilarang.
      - Video FULL 3D dari atas sampai bawah: tanpa pita/header krem dan tanpa judul bagian di atas. Yang tampil di atas 3D hanya caption 1 baris, label/pill di objek, angka besar, dan kredit kecil.
      - Info digambar di objeknya (sorot warna, panah, label jarak, tanda X), sisipan penjelas singkat (gambar teknik, analogi) lalu balik ke objek. Ending kembali ke shot pembuka.


## Kamera nyambung zoom in/out, tidak patah-patah (permintaan user 17 Des, #14 Lapindo)
47. Mulai #14, MENGGANTIKAN potongan bersih gaya LRT (aturan 46 bagian "GAYA EDIT BARU"): "kamera yang zoom in zoom out, jangan patah-patah, yang enak dilihat, kecepatan zoom diatur biar nggak pusing".
    - Satu jalur kamera NYAMBUNG sepanjang video (tanpa cut). Pindah dari satu titik cerita ke titik berikutnya dengan zoom out pelan lalu zoom in pelan (dolly lurus, boleh naik/turun), di panggung yang sama.
    - Kecepatan: setiap gerak pakai ease in/out 1,5 dtk; jarak kamera ke objek berubah geometris (laju zoom tampak rata); rata-rata per detik kecepatan ÷ jarak ≤ 0,33 (sebagian besar ≤ 0,25); yaw ≤ 12°/dtk; tidak ada orbit/putar. Di antara gerak ada jeda diam/geser sangat pelan ±1 dtk supaya mata istirahat. Ganti target jauh→dekat pakai pan sudut rata (bukan kamera terbang mengejar target).
    - Tawarkan VIDEO PREVIEW kasar gerak kamera ke user sebelum Colab (boleh dilewati kalau user bilang langsung render, seperti #14).
    - Perubahan waktu (sawah 2006 → danau lumpur sekarang) terjadi DI DALAM shot (lumpur naik), bukan dipotong.
    - Penampang bawah tanah: kamera turun pelan menembus bidang potong, lalu naik lagi.
    - Tetap full 3D tanpa header; caption 1 baris, label di objek, angka besar.
    - Cahaya (permintaan user 17 Des): jangan terang menyilaukan. Siang dibuat teduh: matahari lembut (energi ±3), langit biru kalem, exposure ±−0,45, tanpa glare.

## Cara kerja WAJIB diperagakan, latar tidak boleh gelap (feedback user 22 Des, setelah #17 dan #18)
48. **Peragaan cara kerja harus kelihatan jelas (teguran #18 Panama: "kayak nggak ada pengangkatan prakteknya, angkat kapalnya gimana").** Bagian "cara kerja" adalah inti video, bukan latar.
    - Tunjukkan prosesnya bergerak LANGSUNG di layar, sebab → akibat: misalnya air masuk → permukaan naik → kapal naik. Jangan cuma label di atas adegan diam.
    - Pakai potongan (cutaway) atau dinding transparan berbatas tegas, panah arah, dan skala/penanda (garis ketinggian, meteran) supaya perubahan bisa diukur mata.
    - Perubahan harus BESAR dan cukup lama: minimal 4–6 dtk per langkah, kamera diam/dekat dan sejajar objek yang berubah, objek utama ≥ 30% tinggi frame.
    - Tiap langkah narasi ("satu satelit… dua… tiga…") punya visual sendiri yang muncul tepat saat kata itu diucapkan.
    - Sebelum Colab: buat preview khusus bagian peragaan dan tanya diri sendiri "kalau suaranya dimatikan, apakah orang paham caranya?" Kalau tidak, ulang.
49. **Latar tidak boleh terlalu gelap (teguran #17 James Webb: "background luar angkasa terlalu gelap").**
    - Adegan luar angkasa: Bumi/planet yang tersinari matahari mengisi ≥ 40% frame, atau latar diberi cahaya (bukan hitam pekat).
    - QC per detik: rata-rata kecerahan frame (0–255) ≥ 70 dan piksel sangat gelap (< 20) ≤ 30% frame. Frame yang gagal harus diperbaiki sebelum kirim ke user.
