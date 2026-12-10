# Sekejap — Pre-order Kantin Fasilkom UI

Website pre-order kantin Fakultas Ilmu Komputer UI oleh **Kelompok 14** (co-kancil).
Mahasiswa memesan makanan dari kelas atau lab, membayar lewat QRIS, lalu tinggal
mengambil bungkusannya begitu sampai di kantin — tanpa ikut antre saat jam istirahat.

Vendor **tidak membuka website**: setiap pesanan yang sudah dibayar dikirim otomatis ke
**WhatsApp vendor** lengkap dengan kode verifikasi, nama pembeli, isi pesanan, dan jam ambil.
Pengelola kantin mengatur vendor, menu, harga, stok, dan memantau semua pesanan dari panel admin.

## Cara kerja singkat

1. Pembeli membuka web → pilih vendor & menu → atur jumlah dan jam ambil
2. Bayar QRIS → unggah bukti bayar (diverifikasi otomatis dengan OCR lokal)
3. Isi nama → dapat kode pesanan
4. Kode verifikasi tampil **30 detik**, lalu pesanan dianggap lunas & dihapus
5. Pesanan diteruskan ke **WhatsApp vendor**; pengelola memantau semuanya dari panel admin

## Komponen proyek

| Komponen | Teknologi | Alamat | Keterangan |
| --- | --- | --- | --- |
| **Frontend** | HTML, CSS, JavaScript | disajikan di `:8000` | Landing page + aplikasi pemesanan untuk pembeli |
| **Backend pembeli** | Python, FastAPI | `http://127.0.0.1:8000` | API pesanan, verifikasi bukti bayar (OCR), kirim WhatsApp, sekaligus menyajikan frontend |
| **Backend pengelola** | Python, Flask | `http://127.0.0.1:5000` | Panel admin: kelola vendor, menu, harga, stok; pantau pesanan, aktivitas, dan laporan |

## Fitur

**Sisi pembeli (frontend + backend pembeli)**
- Landing page beranimasi, lalu masuk ke aplikasi pemesanan
- Pilih vendor dan menu, atur jumlah dan jam ambil
- Pembayaran QRIS + unggah bukti bayar, diverifikasi otomatis dengan OCR
- Kode pesanan yang hanya tampil 30 detik, lalu pesanan lunas & dihapus
- Pesanan diteruskan ke WhatsApp vendor (via Fonnte)
- Tema panda, mode gelap, dan tampilan responsif untuk HP

**Sisi pengelola (panel admin)**
- Login satu akun pengelola
- Ringkasan: vendor buka, menu tersedia, pesanan aktif, dan pendapatan hari ini
- Kelola vendor & menu: tambah/ubah/hapus, atur harga, gambar, stok, buka/tutup warung, nomor WhatsApp
- Pantau semua pesanan beserta status WhatsApp-nya
- Catatan aktivitas pembeli, pengelola, dan sistem
- Laporan pendapatan per hari / 7 hari / 30 hari, per vendor, dan menu terlaris

## Teknologi

| | |
| --- | --- |
| Backend pembeli | Python, FastAPI, SQLAlchemy, SQLite, Pydantic, Uvicorn |
| OCR bukti bayar | Pillow + rapidocr (lokal) |
| WhatsApp | Fonnte API |
| Backend pengelola | Python, Flask, Jinja2 |
| Frontend | HTML, CSS, JavaScript (tanpa framework) |

## Struktur proyek

```
backend/
  app/                   Server pembeli (FastAPI) — API + penyaji frontend
    pengguna/            Logika pesanan, OCR bukti bayar, WhatsApp ke vendor
    config.py, models.py, database.py, seed.py, main.py
  pengelola/             Panel pengelola (Flask) — lihat README di dalamnya
    logika/              Logika vendor, menu, pesanan, laporan, aktivitas
    templates/, static/
  requirements.txt       Dependensi server pembeli
  .env.example           Contoh konfigurasi server pembeli
database/
  vendors.json           Data vendor & menu (sumber awal / seed)
frontend/
  index.html             Landing page (halaman pertama)
  app.html               Aplikasi pemesanan
  css/                   style.css, decoration.css, motif.svg
  js/                    app.js, api.js, art.js, panda.js
  assets/img/            Foto menu & aset gambar
  README.txt             Dokumentasi bagian frontend
run.sh / run.bat         Jalankan server pembeli
```

Database (SQLite) berisi tabel: `vendors`, `menu_items`, `orders`, `order_items`, `used_receipts`.

API pembeli (prefix `/api/pengguna`): daftar vendor & menu, menu favorit, buat pesanan,
lihat status pesanan, unggah & ambil bukti bayar, isi nama, buka kode verifikasi, selesaikan pesanan.

## Cara menjalankan

Syarat: **Python 3.10+** terpasang dan ada di PATH. Kedua server berjalan terpisah
(buka dua terminal jika ingin keduanya aktif).

### 1. Server pembeli (wajib)

Dari folder utama proyek:
- **Windows:** `run.bat`
- **macOS / Linux:** `sh run.sh`

Lalu buka **http://127.0.0.1:8000** — landing page langsung tampil.

### 2. Panel pengelola (opsional)

Dari folder `backend/pengelola`:
- **Windows:** `run_pengelola.bat`
- **macOS / Linux:** `sh run_pengelola.sh`

Lalu buka **http://127.0.0.1:5000/pengelola/login**.

Setiap skrip otomatis membuat virtual environment, memasang dependensi, menyalin
`.env.example` menjadi `.env`, lalu menjalankan server. Tekan `Ctrl+C` untuk berhenti.

## Konfigurasi

- Server pembeli: `backend/.env` — durasi kode verifikasi, batas pembayaran, pengaturan OCR,
  dan token Fonnte untuk WhatsApp
- Panel pengelola: `backend/pengelola/.env` — username & password pengelola

Keduanya disalin otomatis dari file `.env.example` masing-masing saat pertama dijalankan.

## Kontribusi anggota

Kelompok 14 — Fakultas Ilmu Komputer UI

| Nama | NPM | Kontribusi |
| --- | --- | --- |
| Gwendie Aleisha Fazila | 2606859244 | UI/UX & Frontend |
| Bimo Adipati Iskandar | 2606805550 | Backend & Database (pengguna/pembeli) |
| Mario Timothy Aiburian | 2606888036 | Backend & Database (vendor & pengelola) |

## Dokumentasi lanjutan

- `frontend/README.txt` — bagian frontend
- `backend/pengelola/README.md` — panel pengelola
