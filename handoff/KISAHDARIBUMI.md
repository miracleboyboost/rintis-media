# Kisah dari Bumi (@kisahdaribumi) — konsep akun

Akun baru (terpisah dari @duniavibetech). TikTok, Instagram, Facebook Page, YouTube Shorts.
Niche luas: KISAH & FAKTA NYATA yang terdengar mustahil, divisualkan dengan animasi 3D bersih.
Standar kualitas 3D: ikuti /home/user/STANDAR_VIDEO.md (anti kedip, objek utuh, model proporsi asli, cek sendiri sebelum kirim).

## Pilar (rotasi mingguan)
- Tempat aneh & misterius 30% (Centralia, Danau Natron, Son Doong, Derinkuyu)
- Alam & bencana nyata 25% (Tambora, Krakatau, Toba, Lumpur Lapindo)
- Sejarah & peradaban 20% (Borobudur, Pompeii, Titanic)
- Luar angkasa 15% (Voyager, Mata Sahara dari orbit)
- Teknologi sebagai KISAH 10% (kabel bawah laut, komputer pertama) — bukan "cara kerja" (itu Dunia Vibe Tech)

## Durasi: MENYESUAIKAN CERITA, maksimal 3 menit (tidak dipaksa 1 menit). Tiap menit harus ada momen baru, tanpa isian.

## Struktur video (contoh 60 dtk; diperpanjang proporsional bila cerita panjang)
1. HOOK 0–3 dtk: fakta mustahil-tapi-nyata + visual klimaks + teks besar 3–6 kata. Tanpa "halo/tahukah kamu".
2. LOKASI 3–10 dtk: bola dunia -> zoom peta ke tempat.
3. DULU 10–20 dtk: kondisi awal (normal, ramai).
4. KEJADIAN 20–40 dtk: rekonstruksi 3D + timeline tahun.
5. KENAPA 40–55 dtk: potongan melintang / mekanisme / pembanding skala (jawaban hook di sini).
6. SEKARANG 55–65 dtk: kondisi saat ini.
7. PENUTUP: pertanyaan komentar. Tanpa ajakan follow.

## Identitas
- Warna brand: arang #111418 + amber #ffb703; warna label ikut tema topik.
- Header: pita gelap + tab amber "KISAH #01" + judul.
- Suara: narator tenang, misterius, gaya bercerita (bukan berita).
- Semua angka diverifikasi ke sumber sebelum dipakai; tulis sumber di caption bila perlu.

## Jadwal
1 video/hari, jam 19.00 WIB. Seri bernomor "KISAH #01, #02, ...".

## Antrian awal
01 Centralia (kota terbakar sejak 1962)
02 Tambora 1815 (tahun tanpa musim panas)
03 Derinkuyu (kota bawah tanah ditemukan dari renovasi rumah)
04 Lubang Kola (12 km dalam, selebar sejengkal)
05 Danau Natron
06 Krakatau 1883 (suara terdengar ribuan km)
07 Gua Son Doong
08 Voyager 1
09 Danau Toba (supervolcano)
10 Kawah Darvaza

## Alur review (wajib)
1. Storyboard 1 gambar per adegan -> user cek.
2. Render per bagian ±30–45 dtk -> user cek tiap bagian -> lanjut.
3. Gabung, posting.
- Kata kunci user: "acc" = bagian ini disetujui -> LANGSUNG lanjut ke bagian/tahap berikutnya tanpa bertanya lagi.
- Durasi tidak dipaksa panjang; cerita pendek = video pendek. Maks 3 menit.
- Suara: ElevenLabs voice "Senandika" voice_id eESTQeTcGUli0jYysKtx, model eleven_v4 (DISETUJUI USER: stability 0.5, similarity 0.75, clone strength/style 0, language_code id, MP3 44.1kHz 128kbps; JANGAN multilingual_v2 = logat Jawa), via API api.elevenlabs.io (key disuntik proxy, header xi-api-key: proxy-injected). Key hanya punya izin TTS (bukan voices_read).
- Notifikasi HP setiap tahap/bagian selesai (storyboard, tiap render) agar user bisa ketik "acc" dari HP.
- Visual: 3D harus terlihat nyata, sesuai foto asli (tidak mengarang), latar menyesuaikan cerita (Centralia: senja/mendung, asap, tanah retak), NOL cacat: tanpa kedip, tanpa segitiga/bidang putih, tanpa objek terpotong.
- Setiap video selesai: laporkan sisa kredit ElevenLabs (GET /v1/user/subscription: character_limit - character_count).

## Naskah (feedback user Centralia #01)
- Naskah v1 Centralia (277 kata, 2:20) dinilai "jelek, kepanjangan, bertele-tele". Target: ±100–130 kata (45–70 dtk), kalimat pendek & padat, tiap kalimat bawa fakta/momen baru, tanpa deskripsi pengisi (mis. "ada gereja, sekolah, toko"), tanpa angka berderet. Kirim naskah ke user dulu sebelum TTS.
- **Feedback user #10 Ahok (13 Des): "kurang klimaks".** Naskah wajib berstruktur MASALAH → PENANGANAN → SOLUSI/HASIL dengan klimaks. Jangan cuma menceritakan kejadiannya (banjir) lalu daftar tindakan datar ("sungai dikeruk", dst). Tiap masalah harus jelas dulu (kenapa terjadi, seberapa parah, siapa terdampak), lalu penanganannya menjawab masalah itu satu per satu, ada ketegangan/hambatan (penolakan, kegagalan, momen kritis), dan puncaknya bukti hasil yang terasa (angka/momen ujian). Cek naskah sebelum dikirim: apakah penonton merasa masalahnya genting dan solusinya memuaskan?

## Status
- #01 Centralia: DIBATALKAN user (cerita & suara lama jelek), tidak diupload. Suara v4 disetujui. Cari ide baru.
- #01 Kabel Laut — v2 full 3D Remotion + thumbnail (v2/video/out/thumbnail_kabel_laut.jpg) terkirim; user POSTING SENDIRI (3 Des).
- #01 Kabel Laut juga DIUPLOAD ke FB Page "Kisah dari Bumi" (Repliz account 6b1219398a21479a80db663c) atas permintaan user, 4 Des. Reel postId 1438151139386793_122100715557569198.
  - Hosting media: storage Repliz kuotanya 0 (init_file 402). Video di-push ke GitHub miracleboyboost/rintis-media, branch `kisahdaribumi`, folder kisahdaribumi/<slug>/, lalu dipakai via raw.githubusercontent.com.
  - Akun Repliz Kisah dari Bumi: YouTube 6b117ed28a21479a80d89465, Instagram 6b117eab8a21479a80d893cc, Threads 6b117eb88a21479a80d893fe, FB Page 6b1219398a21479a80db663c. TikTok Kisah dari Bumi = @kisahdaribumi 6b1258328a21479a80e192ac (tersambung 4 Des siang). TikTok betauthentic/rintiskekayaan BUKAN akun ini.
- #02 Krakatau 1883 (naskah + suara Senandika v4 disetujui, "acc B"): user bilang Blender terlalu lama (20–30 jam) → SEMUA adegan dibuat ulang di Remotion 3D (three.js), dirender di container. Blender hanya untuk ekspor aset (GLB, heightmap, kamera per-frame). Folder /home/user/kisahdaribumi/03-krakatau/video. Aturan: NYATA, tanpa putih-putih/blur/lap-lap. JANGAN POSTING, user mau lihat dulu (POSTING.md siap).
- Mulai video berikutnya: kerja lewat Claude Desktop, 3D dibuat & DIRENDER DI LAPTOP USER pakai Blender (Cycles); Remotion tetap untuk template (header, caption, label, SFX).


## Ide baru (diusulkan 3 Des, setelah Kabel Laut; tunggu user pilih)
1. Lubang Kola: dibor 12 km ke dalam bumi, lebarnya cuma sejengkal, berhenti karena panas.
2. GPS & Einstein: jam satelit harus dikoreksi; tanpa koreksi, Maps meleset sekitar 10 km per hari.
3. Krakatau 1883: suara paling keras dalam sejarah, terdengar sekitar 4.800 km jauhnya.
4. Lift Otis 1854: tali lift putus, kamu tetap selamat karena rem pengaman.
5. Jendela pesawat bulat: Comet 1954 pecah di udara karena kelelahan logam di sudut tajam.
6. Voyager 1: sekitar akhir 2026 jaraknya mencapai 1 hari cahaya (CEK DULU ke NASA).
7. Tambora 1815: tahun tanpa musim panas di Eropa, dan lahirnya novel Frankenstein.
8. Derinkuyu: renovasi rumah menemukan kota bawah tanah sekitar 85 m.

## TEMPLATE WAJIB (dari contoh user, 3 Des 2026, gaya "Cerita Teknik")
Referensi: /root/.claude/uploads/.../8603f877-ssstik.io_1796315227467.mp4 (80 dtk, ±25 shot).
VISUAL
- 100% 3D buatan sendiri di Remotion. DILARANG foto/video stok/internet. Tanpa label "FOTO ASLI/VIDEO ASLI".
- Look: siang terang, bersih, semi-realistis ala game engine; kamera selalu bergerak pelan; ganti shot tiap ±3 dtk.
- Tunjukkan yang tersembunyi dengan potongan (cutaway/cross-section) + analogi benda sehari-hari (mis. kantong kresek di baskom).
LAYOUT 1080x1920
- Header: pita krem terang di atas (±0–260px), gradasi halus ke adegan. Baris kecil mono abu-abu kapital
  ("HARBOUR ROAD II · TOL DI ATAS TOL") + judul tebal gelap, kata kunci HIJAU. Logo pill kanan atas ("Kisah dari Bumi").
- Caption: putih tebal besar, tiap baris dalam kotak gelap transparan rounded, kata aktif digaris bawah hijau; posisi bawah-tengah; maks 2 baris.
- Label objek: pill rounded + garis penunjuk + titik (gelap default; merah = A, biru = B, oranye = peringatan, hijau = positif).
- Tag data/sumber: pill putih teks mono hitam kiri atas adegan ("HITUNGAN · 38 M ≈ 12 LANTAI", "ILUSTRASI · ... DISEDERHANAKAN").
- Angka besar: kuning (atau merah/hijau) outline gelap tebal, satuan kecil, sub-judul di pill gelap.
- Kuis: pertanyaan di pill gelap + opsi A/B/C (bulatan huruf berwarna); pill kecil "❓ TEBAKANMU: A, B, ATAU C?" tetap tampil;
  jawaban dibuka belakangan dengan ✓ hijau / ✗ merah + coret.
- Penutup: kotak komentar putih "💬 Tebakanmu tadi A, B, atau C? Ngaku di komentar" + kalimat terakhir NYAMBUNG ke kalimat pertama (video loop).
NASKAH
- Bahasa lisan santai (nggak, gini, aja), kalimat sangat pendek, angka spesifik + sumber.
- Pola: hook → fakta → KUIS (±20%) → "Jawabannya nanti" → isi + analogi → jawaban kuis → penutup yang loop ke awal.
AUDIO: suara dominan (mean ±-18 dB), musik tipis.

## PELAJARAN dari #01 Kabel Laut v2 (feedback user 3 Des: "udah bagus, tapi ada yang masih cacat/konyol")
User sudah oke, tidak perlu diperbaiki. Video berikutnya HARUS lebih bagus di poin-poin ini:
- **Potongan melintang (cross-section) jangan datar.** Contoh gagal: parit kabel yang dikubur berupa segitiga V krem polos tanpa tekstur, garis air yang aneh, dan kabel yang cuma berupa lingkaran target. Perbaikannya:
  - Isian pasir harus pakai tekstur butiran dan bayangan, sama seperti dinding tanah, ditambah garis batas yang jelas.
  - Air digambar sebagai volume biru dengan permukaan yang benar.
  - Kabel tampil dengan lapisan yang realistis.
  - Kamera agak miring supaya kelihatan berdimensi.
- **Peralatan harus berbentuk benda aslinya.** Contoh gagal: grapnel kelihatan seperti pipa karet yang dibengkokkan, dan kabel tembus menembus kait, tidak tersangkut. Perbaikannya:
  - Kait dimodelkan sebagai baja tempa: lengan pipih, ujung runcing, dan bahan PBR logam.
  - Kontak fisiknya masuk akal, yaitu kabel benar-benar duduk di lekuk kait dan ikut terangkat.
  - Tali tambang tebal dengan tekstur pilinan.
- **Titik label harus tepat di objek**, bukan di ruang kosong. Cek titik label di setiap still.
- **Manusia bentuk kapsul (pekerja, penyelam) terlihat seperti mainan.** Pakai figur yang proporsional dan berdetail (baju, wajah, tangan), atau framing yang menghindari close-up manusia.
- **Cek dulu "konyol atau tidak" dengan mata awam** di setiap still, bukan cuma cek teknis (overlap, terpotong, exposure). Kalau sebuah objek tidak langsung dikenali sebagai benda nyata, perbaiki sebelum render penuh.
- **Ending harus tuntas** (feedback user 4 Des): jangan menggantung seperti Kabel Laut ("kayak nggak tau kalau..."). Cerita ditutup dengan resolusi plus callback ke hook di kalimat terakhir. Ajakan komentar cukup di caption.
- **Gambar internet = REFERENSI SAJA** (perintah user, 4 Des): cari foto/arsip di internet sebagai contoh bentuk, warna, dan suasana, lalu BUAT ULANG sebagai animasi 3D. Gambar asli tidak pernah tampil di video. Data nyata seperti elevasi SRTM, citra satelit sebagai tekstur, dan HDRI boleh dipakai di dalam 3D.

## ATURAN QC WAJIB: "tanpa putih-putih blur lap-lap" (user sudah mengingatkan sejak awal Krakatau, tapi tetap lolos di #02)
Sebelum bilang video lolos, cek SETIAP adegan pada frame per detik, khusus untuk:
- Batas header ke gambar: harus dipotong tegas. Tidak boleh ada gradasi atau pudaran krem ke gambar.
- Cakrawala: langit dan laut tidak boleh memutih atau jadi pita susu.
- Air: tidak boleh jadi bidang putih pucat karena memantulkan langit.
- Jendela/langit polos: tidak boleh putih silau.
- Asap/debu: tidak boleh jadi tambalan kabur atau kotak lap-lap. Tidak boleh ada kabut, glare, atau DOF.
Kalau satu saja ditemukan, video BELUM lolos. Jangan bilang "tidak ada putih-putih" sebelum semua poin ini dicek.
- WAJIB TIRU DUNIA NYATA (user, 4 Des: "kan bisa niru gambar di dunia nyata"):
  - Setiap adegan punya minimal 1 foto nyata sebagai patokan (hanya referensi, tidak ditampilkan; simpan di refs/ + CREDITS).
  - QC = render ditaruh berdampingan dengan foto patokan. Bandingkan warna langit dekat cakrawala, warna air, bentuk dan pinggiran asap, dan bentuk benda.
  - Kalau beda jauh, atau ada putih/kabut yang tidak ada di foto asli, adegan BELUM lolos.
- CACAT PUTIH di #04 Gimli (teguran user 4 Des, detik 19–38: "bukan putih-putih lagi, lebih ke cacat parah"). Video sudah dijadwalkan (Minggu 6 Des 06.00 WIB), user bilang tidak usah diperbaiki. Detail lengkapnya ada di STANDAR_VIDEO.md aturan 40–43. Ringkasnya:
  - Sayap dibuat transparan ("hantu") supaya tangki kelihatan, jadinya putih susu dan isinya melayang. DILARANG. Pakai potongan solid atau grafis 2D.
  - Close-up kamera di bawah sayap memperlihatkan bagian tipis tanpa ketebalan (lembaran putih mencuat). Close-up < 15 m wajib cek bentuk di resolusi penuh.
  - Tangki truk putih di latar depan jadi bidang putih rata.
  - QC salah: cek putih cuma di pita langit, lihat thumbnail kecil. Mulai sekarang cek piksel putih di SELURUH frame dan lihat tiap detik minimal di 540×960.

- 4 Des: Kabel Laut #01 diupload ke TikTok @kisahdaribumi + FB Page (ulang, user bilang belum ada) jam 13.10 WIB. Krakatau #02 dijadwalkan 5 Des 06.00 WIB ke TikTok, FB, IG, Threads, YouTube.
- CAPTION PENDEK (user, 4 Des: "caption secukupnya saja, yang dilihat videonya"):
  - Isi: 1 kalimat hook + 1 ajakan komentar + 3 hashtag.
  - Jangan ringkas isi video di caption.
  - YouTube boleh tambah 1 baris kredit.

## Ide baru (diusulkan 4 Des sore, setelah Krakatau; tunggu user pilih)
Dipilih topik yang visualnya bisa ditiru dari foto nyata dan tidak bergantung pada asap, kabut, atau ombak besar (kelemahan #02).
1. Banjir Molase Boston 1919: tangki pecah, gelombang molase ±7,6 m, ±56 km/jam, 21 orang tewas.
2. Bulan menjauh ±3,8 cm/tahun: diukur dengan laser ke cermin yang ditinggal Apollo 11.
3. Jembatan Tacoma Narrows 1940: baru 4 bulan, runtuh karena angin cuma ±64 km/jam.
4. Danau Nyos 1986: danau melepaskan CO₂ dalam semalam, ±1.700 orang meninggal tanpa suara.
5. Mona Lisa dicuri 1911: hilang 2 tahun, dan justru jadi lukisan paling terkenal di dunia.
6. Borobudur: terkubur abu dan hutan, ditemukan lagi tahun 1814.
7. Kotak hitam pesawat sebenarnya oranye: tahan benturan dan api.
8. Tunguska 1908: ledakan di udara meratakan ±80 juta pohon, tanpa kawah.
Semua angka WAJIB dicek ulang ke sumber sebelum naskah.

## Ide TEKNOLOGI sebagai kisah (diusulkan 4 Des sore; tunggu user pilih). Bukan "cara kerja", itu porsi Dunia Vibe Tech.
1. Mars Climate Orbiter 1999: hilang di Mars karena satu tim pakai satuan Inggris, satu tim metrik (±US$125 juta).
2. Kamera digital pertama 1975 (Kodak, Steve Sasson): 0,01 MP, 23 dtk per foto. Kodak menyimpannya, lalu bangkrut 2012.
3. Satelit Palapa 1976: Indonesia jadi negara ke-3 yang punya sistem satelit komunikasi domestik.
4. Bug komputer pertama 1947: ngengat beneran di Harvard Mark II, ditempel di buku log.
5. Ariane 5 1996: roket meledak 37 dtk setelah meluncur karena 1 baris konversi angka.
6. Hard disk pertama IBM 1956: ±5 juta karakter (±3,75 MB), beratnya lebih dari 1 ton.
7. Kode QR 1994: dibuat untuk pabrik mobil Jepang, terinspirasi papan Go.
8. Jendela pesawat bulat: Comet 1954 pecah di udara karena sudut jendela kotak.
9. GPS & Einstein: tanpa koreksi relativitas, meleset ±10 km per hari.
10. Lift Otis 1854: memotong tali lift sendiri di depan penonton untuk membuktikan rem pengaman.
Semua angka WAJIB dicek ulang ke sumber sebelum naskah.

## #03 Palapa — PERINTAH USER (4 Des sore): "buatkan seperti real, jangan aneh-aneh, JANGAN ADA PUTIH LAP-LAP, tiru dunia asli 3D (three.js), suara ElevenLabs Senandika seperti biasa, JANGAN CACAT"
- Konsep di 04-palapa/KONSEP.md dianggap acc. Kerjakan sampai selesai. Kirim notifikasi HP tiap tahap. JANGAN POSTING sebelum user lihat.
- Langit: gradien tanpa pemutihan cakrawala. Tidak ada kabut, bloom, glare, atau DOF. Header krem dipotong TEGAS (tanpa gradasi).
- Asap roket: hindari (tampilkan landasan + api singkat, lalu potong ke luar angkasa).
- Setiap adegan dibandingkan dengan foto nyata sebelum lolos. Daftar cek "putih lap-lap" wajib dijalankan per detik.

## Ide baru (diusulkan 4 Des malam, setelah Palapa; tunggu user pilih)
1. Teleskop Hubble 1990: cermin salah 2,2 mikron (±1/50 tebal rambut), foto pertamanya buram. 1993 astronot memasangkan "kacamata" di luar angkasa.
2. N250 Gatotkaca: terbang perdana 10 Agustus 1995, pesawat buatan IPTN di Bandung. Programnya berhenti saat krisis 1998.
3. Gedung Citicorp 1978: pertanyaan seorang mahasiswa membongkar cacat desain. Sambungannya dilas diam-diam tiap malam sebelum musim badai.
4. Menara Pisa: miringnya dikurangi ±45 cm (1990–2001) dengan cara mengeruk tanah di sisi utara, bukan didorong.
5. Menara Eiffel: tahun 1909 izinnya habis dan menara hampir dibongkar. Antena radio membuatnya selamat.
6. Apollo 13 1970: astronot memasang filter kotak ke lubang bulat pakai karton, plastik dan lakban.
7. Mercusuar Anyer: menara lama hancur karena Krakatau 1883. Belanda membangun yang baru dari besi, dan masih berdiri sampai sekarang.
8. Rumah Gadang: dibangun tanpa paku, sambungan pasak dan tiang di atas batu, tahan gempa.
Semua angka WAJIB dicek ulang ke sumber sebelum naskah.

## Ide LANGKA (diusulkan 4 Des malam; user minta yang jarang dibahas; tunggu user pilih)
1. Palapa B2 "dipungut" dari angkasa: gagal ke orbit Feb 1984, diambil astronot pesawat ulang-alik Discovery Nov 1984 (dipegang tangan), dibawa pulang ke Bumi, diluncurkan lagi 1990 sebagai Palapa B2R.
2. Project West Ford 1963: AS menebar ±480 juta jarum tembaga kecil di orbit untuk membuat "cincin" pemantul radio. Sebagian gumpalannya masih mengorbit.
3. Danau Peigneur 1980: bor minyak menembus tambang garam di bawah danau. Danau terkuras jadi pusaran, 11 tongkang tersedot, dan aliran kanal berbalik jadi air terjun. Tidak ada korban jiwa.
4. Bom balon Fu-Go 1944–45: Jepang menerbangkan ±9.300 balon bom menyeberangi Pasifik lewat arus jet. Satu balon menewaskan 6 orang piknik di Oregon.
5. Starfish Prime 1962: bom nuklir diledakkan ±400 km di atas Pasifik. Lampu jalan di Hawaii (±1.400 km jauhnya) padam, beberapa satelit rusak, muncul aurora buatan.
6. Pohon Ténéré: satu-satunya pohon dalam radius ±400 km di Sahara, ditabrak truk tahun 1973.
7. Gimli Glider 1983: Boeing 767 kehabisan bahan bakar di udara karena salah hitung pon vs kg, meluncur tanpa mesin dan mendarat di bekas landasan yang sedang dipakai balapan.
Semua angka WAJIB dicek ulang ke sumber sebelum naskah.

## Ide CAMPURAN per konsep (diusulkan 4 Des malam; tunggu user pilih)

### Teknologi
- Alarm 1202 di Apollo 11: komputer pendarat Bulan kelebihan beban dan nyaris membatalkan pendaratan. Software Margaret Hamilton yang menyelamatkannya.
- Palapa B2 dipungut dari angkasa (1984).
- West Ford: ±480 juta jarum di orbit (1963).

### Sejarah
- Pulau Run di Banda ditukar dengan Manhattan (Perjanjian Breda 1667). Pala lebih berharga dari New York.
- Kapal VOC Batavia (1629): karam di Australia dalam perjalanan ke Batavia, lalu terjadi pemberontakan di pulau karang.
- Bom balon Fu-Go (1944–45).

### Indonesia
- Telaga Said, Langkat (1885): sumur minyak komersial pertama di Hindia Belanda, cikal bakal perusahaan Royal Dutch Shell.

### Alam & Bumi (dokumenter)
- Danau Peigneur (1980).
- Migrasi ±40–50 juta kepiting merah di Pulau Christmas, dekat Jawa.
- Pohon Ténéré.

### Sains & misteri
- Percobaan tetes aspal sejak 1927: baru ±9 tetes, dan belum ada yang pernah melihat tetesnya jatuh langsung.
- Kilogram resmi dunia ternyata sebuah silinder logam di Paris yang beratnya berubah. Definisinya diganti tahun 2019.
- Kapal hantu Ourang Medan di Selat Malaka: legenda awak tewas semua, yang mungkin tidak pernah terjadi.

Semua angka WAJIB dicek ulang ke sumber sebelum naskah.

## Ide CERITA INDONESIA untuk render Blender/Colab (diusulkan 4 Des malam; user minta "cerita dari Indonesia"; tunggu user pilih)
1. Pesawat RI-001 Seulawah (1948): rakyat Aceh patungan emas untuk membeli pesawat Dakota, cikal bakal Garuda Indonesia. Blender: DC-3, hanggar, langit.
2. Palapa B2 dipungut dari angkasa (1984): gagal ke orbit, diambil astronot Discovery, diluncurkan lagi 1990.
3. Pulau Run ditukar dengan Manhattan (Perjanjian Breda 1667): pala lebih berharga dari New York. Blender: laut tropis, kapal VOC.
4. Telaga Said, Langkat (1885): sumur minyak komersial pertama di Hindia Belanda, cikal bakal Royal Dutch Shell.
5. Kereta api pertama Indonesia (Semarang, 1867): jalur Samarang–Tanggung. Blender: lokomotif uap, rel, sawah.
6. Borobudur ditemukan lagi (1814): terkubur abu vulkanik dan hutan, ratusan orang membersihkannya.
7. Mercusuar Anyer: menara lama hancur oleh Krakatau 1883, diganti menara besi yang masih berdiri.
8. Tambora 1815 dan "tahun tanpa musim panas" 1816 di Eropa. HATI-HATI: banyak abu/asap (risiko putih lap-lap), wajib Blender volumetrik dan dicek ekstra.
Semua angka dan klaim WAJIB dicek ulang ke sumber sebelum naskah.
- 4 Des malam: user pilih topik (rekomendasi) Seulawah RI-001 → naskah v1 di 06-seulawah/NASKAH.md, dikirim, tunggu acc sebelum TTS. Render direncanakan Blender di Colab (user punya 200 unit Colab, tes notebook sedang dijalankan user).
- PERINTAH USER 4 Des: naskah "ga usah dikasih kuis" → Seulawah TANPA KUIS (tanpa opsi A/B/C, tanpa "jawabannya nanti"; CTA caption bukan "A, B, atau C"). Anggap default untuk video berikutnya kecuali user minta kuis lagi.

### Catatan Blender (Seulawah, Des 2026)
- Framing kamera WAJIB pakai C.key_fit(..., center_box=True, safe=(0.27, 0.83)) untuk shot close-up: objek harus di antara header (atas 290 px) dan caption (mulai y=1452), bukan cuma di dalam frame.
- Cek logika fisika di setiap still: timbangan → piring yang berisi emas harus lebih RENDAH; isi piring tidak boleh tembus dasar piring; tali harus nempel di bibir piring.
- Benda kertas/kain putih di meja: key light 120 W bikin putih meletup → pakai exposure -0.6 dan albedo kertas tua (~0.26,0.21,0.13 linear). Selalu jalankan qc_white.py.
- Hasil simulasi rigid body bisa ada benda yang menggelinding jauh → keluarkan dari daftar objek framing (radius < 0.16 m).
- Label peta juga kena aturan 39 (nggak boleh kepotong kiri/kanan) dan nggak boleh tabrakan dengan DataTag.
- Script yang dijalankan di Blender Colab: jangan import PIL di level atas (Python bawaan Blender nggak punya PIL).
- Background job: jangan pakai `&` di dalam perintah background (job anak ikut mati / jadi yatim).

### Catatan Colab render (Seulawah, 5 Des 2026)
- EEVEE di Colab (headless) jatuh ke CPU → sangat lambat. Selalu pakai CYCLES + OptiX GPU (`engine=CYCLES samples=64`, denoise).
- Hasil nyata T4: ±8 detik/frame (1080×1920), 1.404 frame ≈ ±4,5 jam ≈ ±8–9 unit. 200 unit ≈ ±22 video seberat Seulawah.
- User minta video BERIKUTNYA pakai **L4 GPU** (±2–3x lebih cepat, unit total kurang lebih sama). Set notebook baru ke L4.
- Jadwal posting Kisah dari Bumi: 1 video per hari, jam 17.00 WIB.

## Ide baru (diusulkan 5 Des pagi; user minta yang bikin penasaran; tunggu user pilih)
Indonesia:
1. Emas di puncak Monas: sebagian besar dari saudagar Aceh Teuku Markam (lanjutan alami Seulawah).
2. Hari bayanganmu hilang di Tugu Khatulistiwa Pontianak (kulminasi, Maret & September).
3. Jam Gadang: mesinnya "saudara" Big Ben, angka 4 ditulis IIII.
4. KM Van der Wijck 1936: kapal di novel Hamka itu nyata dan tenggelam di Laut Jawa.
5. Masjid Istiqlal dirancang Friedrich Silaban, arsitek Kristen ("Ketuhanan" jadi sayembara).
Dunia:
6. Kapal Vasa 1628: tenggelam ±1,3 km setelah berlayar, diangkat utuh 1961.
7. Terowongan Channel 1990: dua tim menggali dari Inggris & Prancis, meleset cuma ±35 cm.
8. Mesin Antikythera: "komputer" 2.000 tahun dari bangkai kapal.
9. Kiruna, Swedia: satu kota dipindah (gereja diangkut utuh) karena tambang di bawahnya.
10. Danau Peigneur 1980 (dari daftar lama, masih belum dibuat).
Semua angka WAJIB dicek ke sumber sebelum naskah. Target porsi Blender ±40–50% (hemat unit Colab), render L4.

## FEEDBACK #06 Seulawah (user, 5 Des; Seulawah sudah dijadwalkan, TIDAK diperbaiki, berlaku untuk video berikutnya)
- **Penutup jangan langsung habis.** Setelah kalimat callback ke hook, kasih beat penutup ±3–5 dtk:
  - kalimat penutup yang "mengendap" (makna/refleksi singkat);
  - shot penutup yang tenang dan lebar (kamera mundur pelan / establishing), suara musik turun pelan;
  - baru selesai. Jangan berhenti tepat di kata terakhir narasi.
- **Kalau narasi menyebut tokoh/orang (mis. "Soekarno datang ke Banda Aceh"), sosok orangnya WAJIB tampil** di adegan itu. Pakai figur manusia proporsional dan berpakaian sesuai era (lihat foto asli sebagai referensi). Jangan cuma tampilkan tempat atau benda.

## #07 Istiqlal (perintah user 5 Des)
- Topik: Masjid terbesar di Asia Tenggara dirancang arsitek Kristen, Friedrich Silaban, pemenang sayembara desain.
- Porsi: **80% Blender (render Colab L4), 20% Remotion.**
- Visual NYATA: tiru foto asli Masjid Istiqlal (banyak di internet, referensi saja).

## THUMBNAIL WAJIB (perintah user 7 Des)
- Setiap upload wajib pakai thumbnail desain, jangan cuma potongan adegan. Thumbnail Istiqlal dan Seulawah dulu cuma frame adegan + caption, dan di YouTube kelihatan lemah.
- Gaya (sama seperti Krakatau, Palapa, Gimli):
  - frame 3D terbaik, objek utama utuh;
  - gradasi gelap di bawah;
  - tag putih mono "KISAH DARI BUMI #NN · TOPIK";
  - 2 baris judul putih besar + 1 kata kunci KUNING besar;
  - pill merah.
- Kode: handoff/istiqlal07/video/src/Thumbs.tsx (komposisi "T-<nama>").
- Thumbnail dipasang lewat `medias[].thumbnail` + `customThumbnail: true` di Repliz.
- YouTube menolak thumbnail custom sampai channel diverifikasi (youtube.com/verify). Setelah diverifikasi, untuk video lama dipasang manual dari kisahdaribumi/thumbnail_youtube/.

## REFERENSI GAYA BARU (user, 8 Des): video contoh "kota malam" (lihat handoff/referensi_gaya/)
- User menilai gayanya "bagus banget" dan minta fokus ke gaya itu.
- Ciri gaya dan perbandingannya dengan video kita ada di handoff/referensi_gaya/README.md.
- **Figur orang tetap HARUS REAL** (MakeHuman realistis, pakaian sesuai). Jangan pakai boneka kuning seperti di contoh.
- **KEPUTUSAN USER (8 Des):** video berikutnya (#08) dicoba 1 video dulu dengan gaya contoh.
  - Pita krem atas DIHAPUS. Gambar penuh layar, cukup watermark kecil "Kisah dari Bumi".
  - Kota atau lokasi tampil seperti nyata, suasana malam sinematik.
  - Kamera drone dinamis.
  - Info ditaruh di dalam 3D: penanda, jalur menyala, warna.
  - Label pill putih dengan titik warna dan garis tipis.
  - Caption 1 baris, kata kunci kuning.
  - Orang tetap real.
  - User menganggap gaya contoh itu juga "nyata". Glow boleh asal berwarna dan tipis di objek utama, TIDAK boleh jadi kabut putih.

## Ide baru (diusulkan 11 Des, setelah #09 N250; tunggu user pilih)
Indonesia (cocok gaya #08/#09: Blender, kamera drone, info di 3D):
1. Jembatan Ampera, Palembang (1965): bagian tengahnya dulu bisa diangkat supaya kapal lewat. Sekitar 1970 berhenti diangkat, bandul pemberatnya kemudian diturunkan.
2. Emas di puncak Monas: sebagian besar sumbangan saudagar Aceh Teuku Markam (lanjutan Seulawah).
3. Kereta rel gigi Ambarawa–Bedono: lokomotif uap bergigi untuk mendaki tanjakan curam, salah satu yang tersisa di dunia.
4. Jam Gadang, Bukittinggi: mesinnya sejenis Big Ben, angka 4 ditulis IIII.
5. Tugu Khatulistiwa Pontianak: hari ketika bayanganmu hilang (kulminasi Maret & September).
Dunia:
6. Gedung Citicorp 1978: pertanyaan mahasiswa membongkar cacat desain, dilas diam-diam tiap malam.
7. Kiruna, Swedia: satu kota dipindah (gereja diangkut utuh) karena tambang di bawahnya.
8. Terowongan Channel 1990: dua tim menggali dari Inggris & Prancis, bertemu meleset cuma ±35 cm.
Semua angka WAJIB dicek ke sumber sebelum naskah.

## Ide baru (diusulkan 14 Des, setelah #11 Woyla; gaya edit baru "satu objek" ala contoh LRT; tunggu user pilih)
Syarat: SATU objek jadi panggung sepanjang video (kamera hampir diam, ganti sudut tiap ±3 dtk), alur MASALAH → PENANGANAN → SOLUSI + klimaks.
1. Gedung Citicorp, New York (1978): pertanyaan mahasiswa membongkar cacat desain, gedung bisa roboh kena angin samping; sambungan dilas diam-diam tiap malam, lalu badai datang. Objek: satu gedung.
2. Menara Pisa diselamatkan (1990–2001): miringnya terus bertambah, ditutup, pemberat timah, percobaan yang malah bikin menara bergerak, lalu tanah di bawahnya dikorek sedikit demi sedikit. Objek: satu menara.
3. Kuil Abu Simbel dipindah (1964–1968): mau tenggelam oleh danau bendungan Aswan, dipotong jadi ribuan blok lalu disusun lagi lebih tinggi. Objek: satu kuil.
4. Borobudur dipugar (1970-an, UNESCO): air merusak dari dalam, teras dibongkar batu demi batu untuk dipasang saluran air lalu disusun lagi. Objek: satu candi.
5. Jembatan Ampera, Palembang: bagian tengahnya dulu bisa diangkat supaya kapal lewat, lalu berhenti diangkat. Objek: satu jembatan.
6. Kereta rel gigi Ambarawa–Bedono: tanjakan terlalu curam untuk roda biasa, solusinya rel bergerigi. Objek: satu lokomotif di satu tanjakan.
Semua angka WAJIB dicek ke sumber sebelum naskah.

## Ide CERITA INDONESIA (diusulkan 14 Des malam, setelah #12 Abu Simbel; gaya "satu objek" + alur MASALAH → PENANGANAN → SOLUSI; tunggu user pilih)
1. Terowongan Kawah Kelud (1919–1920-an): letusan 1919 menumpahkan danau kawah jadi lahar, ribuan korban. Insinyur Belanda menggali terowongan menembus dinding kawah untuk mengurangi air danau. Objek: satu kawah.
2. Borobudur dipugar (1973–1983, UNESCO): air merembes dari dalam bukit, dinding miring dan hampir runtuh. Teras dibongkar batu demi batu, diberi fondasi beton dan saluran air, lalu disusun lagi. Objek: satu candi.
3. PLTD Apung, Aceh (2004): kapal pembangkit listrik ribuan ton terseret tsunami jauh ke tengah kota dan tidak pernah bisa kembali ke laut, lalu jadi monumen. Objek: satu kapal.
4. Jembatan Ampera, Palembang (1965): bagian tengahnya bisa diangkat supaya kapal lewat, lalu berhenti diangkat dan bandul pemberatnya diturunkan. Objek: satu jembatan.
5. Kereta rel gigi Ambarawa–Bedono: tanjakan terlalu curam untuk roda biasa, solusinya rel bergerigi. Objek: satu lokomotif di satu tanjakan.
6. Masjid Raya Baiturrahman, Banda Aceh (2004): tetap berdiri saat tsunami menyapu kota di sekitarnya, jadi tempat berlindung. Objek: satu masjid.
Semua angka WAJIB dicek ke sumber sebelum naskah.

## FEEDBACK #21 Piramida (user, 24 Des, setelah terjadwal): "udah bagus sebenernya, cuma masih ada yang cacat"
- Kampung pekerja jelek: rumah cuma kotak polos berjejer, ada yang sampai ke tepi sungai/pelabuhan. Rumah harus terlihat seperti rumah (atap, halaman, pintu, jarak), tidak menyentuh air.
- Cara memasang balok TIDAK diperagakan: video cuma menunjukkan balok ditarik naik di jalan landai. User mau proses dari 0 sampai terpasang, boleh dipercepat (time-lapse): balok sampai di atas → turun dari kereta luncur → digeser/diungkit ke tempatnya → lapisan demi lapisan naik. Berlaku untuk semua video "cara bangun": langkah pemasangan inti WAJIB tampil, bukan hanya pengangkutan.

## FEEDBACK #22 Autograph Tower (user, 24 Des, setelah render): "udah bagus, cuma salahnya satu"
- Naskah menyebut "Taipei 101" (konten kita sebelumnya, #20) sebagai pembanding. JANGAN menyebut atau merujuk video/konten sebelumnya di narasi; tiap video berdiri sendiri. Kalau butuh pembanding, pakai bentuk umum ("banyak gedung tinggi pakai bandul peredam").
- User memilih #22 TIDAK diperbaiki ("next video aja"); aturan ini berlaku mulai video berikutnya.
