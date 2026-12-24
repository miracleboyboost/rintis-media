# Kisah dari Bumi #08: Jakarta Tenggelam (KONSEP, tunggu "acc")

**Gaya:** uji coba gaya baru (lihat `handoff/referensi_gaya/`).
- Tanpa pita krem; gambar penuh layar dengan watermark kecil.
- Kamera drone dinamis dengan transisi whip.
- Info ditaruh di dalam 3D.
- Caption 1 baris, kata kunci kuning.
- Orang real.
- Pencahayaan: **siang terik** untuk sebagian besar adegan, **sore keemasan** untuk penutup. Tidak wajib malam (permintaan user).

**Durasi target:** ±80 detik. Naskah ±150 kata.

## Fakta yang dipakai (sudah dicek)

| Fakta | Sumber |
|---|---|
| Masjid Wal Adhuna (Waladuna), Muara Baru: dibangun 1996 untuk pekerja pelabuhan, mulai terendam air laut tahun 2000-an, sekarang ditinggalkan dan berada di balik tanggul (sisi laut) | NU Online (LPBINU), Kumparan 2025 |
| Muara Baru dulu turun ±20–26 cm per tahun, lalu melambat ke ±10–12 cm (2019) | Heri Andreas ITB, via Jakarta Post 2019 |
| 2023: 255 titik ukur GPS, turun maksimal ±10 cm, rata-rata 3,9 cm per tahun | Dinas SDA DKI (kerja sama FITB ITB) |
| Penyebab utama: pengambilan air tanah berlebihan | Abidin dkk. (GPS Solutions), ITB |
| Cakupan air perpipaan Jakarta ±82% (Juli 2026); air tanah di sejumlah wilayah mulai terisi lagi | Katadata 2026, Akurat (ESDM) |
| Kenaikan muka laut global ±3–4 mm per tahun, jauh lebih kecil dari penurunan tanah | IPCC AR6 |

**SENGAJA TIDAK DIPAKAI:**
- "40% Jakarta di bawah laut": angkanya diperdebatkan. Ada data resmi lain yang menyebut 12,1% (2013).
- Proyeksi "Jakarta Utara 90–95% tenggelam 2050": metodenya tidak jelas.

## Alur adegan

| Waktu | Adegan | Visual (3D, Blender) | Info di dalam 3D |
|---|---|---|---|
| 0–4 | **HOOK** | Drone terbang rendah di atas laut, lalu menemukan bangunan masjid tanpa atap berdiri di dalam air. Ombak masuk lewat jendela. | Label "Masjid Wal Adhuna" |
| 4–10 | **1996** | Lokasi yang sama, tapi masih daratan kering. Pekerja pelabuhan (figur real, kaos dan sarung) berjalan ke masjid. Kapal di Sunda Kelapa. | Tag tahun "1996" melayang |
| 10–17 | **Air masuk** | Time-lapse: genangan naik, cat mengelupas, warga pergi. Tahun berganti 2000 → 2012. | Penghitung tahun |
| 17–27 | **Twist** | Di tepi air ada dua tiang ukur. Tiang "laut" naik sedikit (mm), tiang "tanah" amblas jauh (cm). | Panah cyan "+3–4 mm/thn", panah merah "−20 cm/thn" |
| 27–42 | **Penyebab** | Potongan melintang di bawah kota: pipa sumur dari gedung, pabrik, dan rumah menyedot air. Lapisan tanah liat kempes seperti spons diperas, dan gedung di atasnya ikut turun. | Aliran air tanah biru menyala tersedot ke atas |
| 42–54 | **Sekarang** | Aerial Jakarta Utara siang (Muara Baru–Pluit, data OpenStreetMap). Permukiman berada di bawah garis air laut, ditahan tanggul. | Tanggul menyala sebagai garis tegas; zona lebih rendah dari laut diberi warna |
| 54–68 | **Titik balik** | Jaringan pipa air bersih menyala menyebar ke rumah-rumah; warga membuka keran. | Angka "82% air pipa", lalu "rata-rata 3,9 cm (2023)" |
| 68–80 | **Penutup (callback)** | Kembali ke masjid di sore keemasan. Drone mundur pelan, terlihat masjid, tanggul, dan kota di belakangnya. Musik memudar ±4 detik. | Tanpa info, tenang |

**Penutup peta (opsional, gaya contoh):** peta Jakarta Utara dari atas dengan garis pantai dan tanggul berwarna biru. Dipakai di detik 42–54 sebagai pembuka adegan "Sekarang".

## Draf naskah (±150 kata, bahasa santai)

> Masjid ini dulu dibangun di daratan. Sekarang, dia berdiri di tengah laut.
>
> Ini Masjid Wal Adhuna, di Muara Baru, Jakarta Utara. Dibangun tahun 1996, buat pekerja pelabuhan.
>
> Tapi sejak tahun 2000-an, air laut mulai masuk. Pelan-pelan, warga meninggalkannya.
>
> Anehnya, lautnya nggak naik banyak. Cuma beberapa milimeter per tahun.
>
> Yang turun justru tanahnya. Di Muara Baru, dulu bisa lebih dari dua puluh senti, setiap tahun.
>
> Penyebabnya ada di bawah kaki kita. Puluhan tahun, gedung, pabrik, dan rumah menyedot air tanah. Lapisan tanah di bawahnya kempes, kayak spons yang diperas.
>
> Sekarang, sebagian Jakarta Utara lebih rendah dari laut. Yang menahan air, cuma tembok tanggul ini.
>
> Kabar baiknya, makin banyak warga pakai air pipa. Sekarang sudah lebih dari delapan puluh persen. Dan turunnya mulai melambat. Tahun 2023, rata-rata tinggal sekitar empat senti.
>
> Masjid itu sudah terlambat diselamatkan.
>
> Tapi Jakarta belum. Asal kita berhenti menyedot tanahnya sendiri.

## Rencana produksi

**Blender (±80%), render Colab L4**
- Medan dan garis pantai dari OpenStreetMap. Kredit "© OpenStreetMap contributors".
- Masjid rusak dimodelkan dari foto referensi. Air laut nyata (bukan putih).
- Figur MakeHuman berpakaian pekerja dan warga.
- Potongan tanah untuk adegan penyebab.

**Remotion (±20%)**
- Caption 1 baris dengan kata kunci kuning.
- Label pill putih dengan titik warna.
- Watermark.
- SFX dan musik.

**Thumbnail:** masjid di tengah laut, teks "MASJID INI DULU DI DARAT", kata kunci kuning "TENGGELAM", pill merah "BUKAN LAUTNYA YANG NAIK".

**QC:** aturan 39–43. Air dan langit siang tidak boleh memutih (putih lap-lap).
