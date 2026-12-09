# config.py
# Pengaturan panel pengelola Sekejap.
# Semua lokasi file dan angka yang mungkin perlu diubah dikumpulkan di sini,
# supaya bagian lain cukup menulis config.NAMA_PENGATURAN.
#
# Nilai rahasia (password dan kunci session) TIDAK ditulis di kode. Nilainya dibaca dari
# environment variable dengan os.environ.get(). Supaya mudah, isi environment variable itu
# di file .env (salinan dari .env.example). File .env tidak ikut ke git.

import os

from dotenv import load_dotenv

# Folder tempat file ini berada, yaitu backend/pengelola
FOLDER_PENGELOLA = os.path.dirname(os.path.abspath(__file__))
# Folder utama proyek (dua tingkat di atas backend/pengelola)
FOLDER_PROYEK = os.path.normpath(os.path.join(FOLDER_PENGELOLA, "..", ".."))

# load_dotenv() memasukkan isi file .env ke environment variable (jika file itu ada).
load_dotenv(os.path.join(FOLDER_PENGELOLA, ".env"))

# Data milik backend pengguna (server FastAPI di backend/app) yang juga dibaca/diubah pengelola
FILE_DATABASE = os.path.join(FOLDER_PROYEK, "database", "sekejap.db")    # pesanan, vendor, menu
FILE_KATALOG = os.path.join(FOLDER_PROYEK, "database", "vendors.json")   # daftar vendor & menu
FOLDER_GAMBAR = os.path.join(FOLDER_PROYEK, "frontend", "assets", "img")  # foto menu

# Arsip pesanan dan catatan aktivitas disimpan sebagai tabel tambahan di FILE_DATABASE yang sama
# (dibuat otomatis oleh logika/arsip.py). Nomor WhatsApp asli vendor disimpan di kolom
# vendors.whatsapp database itu. File database tidak ikut ke git, jadi nomor asli aman di sana.

# Akun pengelola. Untuk demo boleh memakai nilai bawaan,
# tetapi saat dipakai sungguhan isi SEKEJAP_PASSWORD di file .env.
USERNAME_PENGELOLA = os.environ.get("SEKEJAP_USERNAME", "admin")
PASSWORD_PENGELOLA = os.environ.get("SEKEJAP_PASSWORD", "sekejap123")

# Kunci rahasia untuk mengamankan session login (isi SEKEJAP_SECRET_KEY untuk dipakai sungguhan)
KUNCI_RAHASIA = os.environ.get("SEKEJAP_SECRET_KEY", "kunci-demo-sekejap-ganti-saya")

# Server
PORT = 5000
MODE_DEBUG = True                          # True = server menyala ulang otomatis saat kode diubah
ALAMAT_PEMBELI = "http://127.0.0.1:8000"   # alamat website pembeli (server FastAPI)
DETIK_REFRESH_PESANAN = 30                 # halaman pesanan & aktivitas memuat ulang tiap 30 detik
ZONA_WAKTU = "Asia/Jakarta"                # WIB, sama dengan TIMEZONE server pembeli

# Batas isian
HARGA_MINIMUM = 500
HARGA_MAKSIMUM = 1000000
PANJANG_NAMA_MAKS = 60
PANJANG_DESKRIPSI_MAKS = 120

# Gambar ilustrasi bawaan tampilan pembeli yang tidak punya file foto (lihat frontend/js/art.js)
GAMBAR_ILUSTRASI = ["nasi", "teh", "tarik", "kopi", "tahu", "gado"]
