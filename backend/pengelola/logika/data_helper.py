# data_helper.py
# Kumpulan fungsi untuk membaca dan menyimpan data. Hanya file ini yang menyentuh file data.
#
# Ada dua jenis tempat data:
# 1. File JSON : katalog database/vendors.json (daftar vendor & menu) milik backend pengguna.
# 2. Database  : file SQLite database/sekejap.db milik server pembeli (backend/app).
#                Pesanan dibuat oleh server pembeli. Panel pengelola menambahkan tabel arsip
#                dan aktivitas di database yang sama (lihat arsip.py).

import json
import os
import sqlite3

import config


def baca_json(nama_file, nilai_awal):
    """Membaca file JSON; jika file belum ada atau rusak, kembalikan nilai_awal."""
    if not os.path.exists(nama_file):
        return nilai_awal
    try:
        with open(nama_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        print(f"[data] File {nama_file} tidak bisa dibaca, memakai data kosong.")
        return nilai_awal


def tulis_json(nama_file, data):
    """Menyimpan data ke file JSON. Folder dibuat otomatis jika belum ada."""
    os.makedirs(os.path.dirname(nama_file), exist_ok=True)
    with open(nama_file, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def database_tersedia():
    """True jika database pembeli sudah dibuat (server pembeli pernah dijalankan)."""
    return os.path.exists(config.FILE_DATABASE)


def ambil_data(perintah_sql, nilai=()):
    """Menjalankan perintah SELECT dan mengembalikan hasilnya sebagai list of dict."""
    if not database_tersedia():
        return []
    try:
        koneksi = sqlite3.connect(config.FILE_DATABASE, timeout=5)
        koneksi.row_factory = sqlite3.Row  # supaya tiap baris bisa diubah menjadi dict
        semua_baris = koneksi.execute(perintah_sql, nilai).fetchall()
        koneksi.close()
    except sqlite3.Error as galat:
        print("[database] Gagal membaca data:", galat)
        return []
    hasil = []
    for baris in semua_baris:
        hasil.append(dict(baris))
    return hasil


def ubah_data(perintah_sql, nilai=()):
    """Menjalankan perintah UPDATE/INSERT lalu menyimpannya. Mengembalikan True jika berhasil."""
    if not database_tersedia():
        return False
    try:
        koneksi = sqlite3.connect(config.FILE_DATABASE, timeout=5)
        koneksi.execute(perintah_sql, nilai)
        koneksi.commit()
        koneksi.close()
    except sqlite3.Error as galat:
        print("[database] Gagal menyimpan data:", galat)
        return False
    return True


def jalankan_skrip(skrip_sql):
    """Menjalankan beberapa perintah SQL sekaligus (dipakai untuk membuat tabel). True jika berhasil."""
    if not database_tersedia():
        return False
    try:
        koneksi = sqlite3.connect(config.FILE_DATABASE, timeout=5)
        koneksi.executescript(skrip_sql)  # executescript() menjalankan banyak perintah yang dipisah ;
        koneksi.close()
    except sqlite3.Error as galat:
        print("[database] Gagal menjalankan skrip:", galat)
        return False
    return True


def baca_katalog():
    """Membaca isi vendors.json (daftar vendor beserta menunya)."""
    return baca_json(config.FILE_KATALOG, {"vendors": []})


def simpan_katalog(katalog):
    """Menyimpan isi katalog kembali ke vendors.json."""
    tulis_json(config.FILE_KATALOG, katalog)
