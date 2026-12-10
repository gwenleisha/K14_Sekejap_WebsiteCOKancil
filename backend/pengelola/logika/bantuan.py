# bantuan.py
# Fungsi-fungsi kecil yang dipakai di banyak tempat:
# format rupiah, waktu sekarang (WIB), format tanggal, dan daftar gambar yang bisa dipilih.

import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import config

NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def format_rupiah(angka):
    """Mengubah angka menjadi teks rupiah, misalnya 15000 menjadi 'Rp15.000'."""
    teks = f"{angka:,}"  # 15000 -> "15,000"
    return "Rp" + teks.replace(",", ".")


def waktu_sekarang():
    """Mengembalikan tanggal dan jam sekarang (WIB) sebagai teks 'YYYY-MM-DD HH:MM:SS'."""
    # Zona waktu dibuat sama dengan server pembeli, supaya jam di panel tidak berbeda.
    sekarang = datetime.now(ZoneInfo(config.ZONA_WAKTU))
    return sekarang.strftime("%Y-%m-%d %H:%M:%S")


def tanggal_hari_ini():
    """Mengembalikan tanggal hari ini sebagai teks 'YYYY-MM-DD'."""
    return waktu_sekarang()[:10]


def tanggal_mundur(jumlah_hari):
    """Tanggal beberapa hari yang lalu sebagai teks 'YYYY-MM-DD'. 0 berarti hari ini."""
    hari = datetime.now(ZoneInfo(config.ZONA_WAKTU)) - timedelta(days=jumlah_hari)
    return hari.strftime("%Y-%m-%d")


def ambil_jam(teks_waktu):
    """Mengambil bagian jam dari teks waktu, '2026-12-09 11:58:03' menjadi '11:58'."""
    if teks_waktu is None or len(teks_waktu) < 16:
        return "-"
    return teks_waktu[11:16]


def format_tanggal(teks_waktu):
    """Mengubah teks waktu '2026-12-09 11:58:03' menjadi '9 Des 2026'."""
    if teks_waktu is None or len(teks_waktu) < 10:
        return "-"
    bulan = NAMA_BULAN[int(teks_waktu[5:7]) - 1]
    hari = str(int(teks_waktu[8:10]))  # "09" -> "9"
    return hari + " " + bulan + " " + teks_waktu[0:4]


def daftar_gambar():
    """Daftar gambar yang bisa dipakai vendor/menu: foto .webp di frontend + ilustrasi bawaan."""
    hasil = []
    if os.path.isdir(config.FOLDER_GAMBAR):
        for nama_file in sorted(os.listdir(config.FOLDER_GAMBAR)):
            if nama_file.endswith(".webp"):
                hasil.append({"kunci": nama_file[:-5], "ada_foto": True})  # "sate.webp" -> "sate"
    for kunci in config.GAMBAR_ILUSTRASI:
        hasil.append({"kunci": kunci, "ada_foto": False})
    return hasil


def daftar_kunci_foto():
    """List nama gambar yang punya file foto, misalnya ['ayambakar', 'sate']."""
    hasil = []
    for gambar in daftar_gambar():
        if gambar["ada_foto"]:
            hasil.append(gambar["kunci"])
    return hasil


def gambar_valid(kunci):
    """True jika kunci gambar ada di daftar gambar yang bisa dipilih."""
    for gambar in daftar_gambar():
        if gambar["kunci"] == kunci:
            return True
    return False
