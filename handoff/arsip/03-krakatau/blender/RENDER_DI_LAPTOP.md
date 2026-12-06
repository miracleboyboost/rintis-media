# Render Krakatau di laptop (Blender + GPU)

**Butuh Blender 5.x (paling aman versi yang sama dengan file: 5.3).** Versi 4.x tidak bisa membuka file ini dengan benar.

Semua adegan sudah disimpan sebagai file `.blend` di folder `blend/` (tekstur sudah dimasukkan ke dalam file).
Hasil render otomatis masuk ke `renders/final/<nama_adegan>/0001.png, 0002.png, ...`.

## 1. Sekali jalan, semua adegan
Buka terminal / PowerShell di folder `blender/` ini, lalu:

Windows (PowerShell):
```
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"   # sesuaikan versinya
Get-ChildItem blend\*.blend | ForEach-Object { & $B -b -y $_.FullName -P render_gpu.py -a }
```

Mac / Linux:
```
B=/Applications/Blender.app/Contents/MacOS/Blender   # Linux: B=blender
for f in blend/*.blend; do "$B" -b -y "$f" -P render_gpu.py -a; done
```

- `-y` wajib (adegan tsunami pakai script air yang ikut tersimpan di file).
- Kalau render terhenti, jalankan lagi perintah yang sama: frame yang sudah ada dilewati (lanjut otomatis).
- Baris `RENDER DEVICE: GPU OPTIX` (atau CUDA/HIP/METAL) di log artinya GPU terpakai.

## Perkiraan waktu
±2.160 frame total. Pengaturan sudah dipangkas (48–64 sampel + denoiser OptiX/OIDN, data scene disimpan antar-frame),
jadi di GPU kelas RTX 3060 kira-kira 6–10 jam total (adegan asap paling lama). Paling enak dijalankan malam hari.
Laptop jangan sleep: colokkan charger dan matikan sleep otomatis dulu.

## 2. Kirim balik
Zip folder `renders/final/` lalu kirim / taruh di folder yang bisa saya akses. Setelah itu saya gabungkan dengan
teks, suara, dan SFX di Remotion, cek kualitas, dan bikin thumbnail.

## Urutan prioritas (kalau mau dicicil)
Ringan dulu: s05_gauge, s02_map, s07b_barograph, s12_post, s10b_redsky, s06_rodrigues, s07_wave, s10a_ash, s04_ship, s08_tsunami.
Berat (asap volumetrik): s01_hook, s03_plume, s09_collapse, s11_anak, s13_final.
