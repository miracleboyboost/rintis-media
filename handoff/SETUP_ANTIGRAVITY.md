# Cara pindah proyek "Kisah dari Bumi" ke Antigravity

Panduan ini untuk kamu (user). Ikuti sekali saja.

## Langkah 1: Ambil proyeknya ke laptop

Di Antigravity, buka Terminal lalu jalankan (atau pakai menu "Clone Repository"):

```bash
git clone -b kisahdaribumi https://github.com/miracleboyboost/rintis-media.git kisahdaribumi
```

Lalu buka foldernya lewat **File → Open Folder → kisahdaribumi**.

Kalau laptopmu belum punya Git, bilang ke agent Antigravity: "tolong install git".

## Langkah 2: Kalimat pertama ke agent Antigravity

Salin dan tempel ini di chat agent:

```
Ini proyek channel video "Kisah dari Bumi" yang sebelumnya dikerjakan Claude.
Baca dulu AGENTS.md di root folder, lalu handoff/HANDOFF.md, handoff/KISAHDARIBUMI.md,
handoff/STANDAR_VIDEO.md, dan handoff/RIWAYAT.md. Ikuti semua aturan di sana.
Setelah selesai baca, ringkas ke aku status sekarang dan langkah berikutnya, pakai bahasa Indonesia santai.
```

Antigravity juga otomatis membaca aturan di `.agent/rules/` dan `AGENTS.md`. Kalimat di atas tetap dikirim supaya agent pasti membacanya.

## Langkah 3: Sambungkan Repliz dan ElevenLabs (supaya agent bisa posting dan bikin suara)

Di Antigravity, buka panel Agent → menu **⋯** → **MCP Servers** → **Manage MCP Servers** → **View raw config**.

- **Repliz:** ambil alamat MCP dan API key dari dashboard Repliz (sama seperti waktu menyambungkan ke Claude).
- **ElevenLabs:** pakai server resmi `elevenlabs-mcp`, lalu isi API key dari elevenlabs.io → Profile → API Keys.

**Penting:**
- Isi API key **langsung di config itu**, jangan ditempel di chat dan jangan disimpan di repo GitHub (repo ini publik).
- Kalau bingung, minta agent Antigravity: "bantu aku pasang MCP Repliz dan ElevenLabs". Tetap kamu sendiri yang mengetik key-nya ke config.

## Langkah 4: Render 3D tetap di Google Colab

Render 3D tetap jalan di Google Colab, tidak berubah:
- Notebook ada di folder `colab/`. Pilih GPU **L4**.
- Token GitHub tetap ada di Colab Secrets bernama `GH_TOKEN` (sudah ada, tidak perlu dibuat lagi).

## Catatan

- Video yang sudah terjadwal (Istiqlal 6 Des, Gimli 7 Des, Palapa 8 Des) akan tayang otomatis lewat Repliz, tidak bergantung ke AI mana pun.
- Pengingat cek status yang dibuat Claude mungkin tidak jalan kalau limit Claude habis. Jadi minta Antigravity cek status di Repliz setelah jam 17.00 WIB.
- Kalau nanti balik ke Claude, cukup bilang "baca AGENTS.md di branch kisahdaribumi".
