# vendor.py
# Logika halaman Vendor: daftar vendor, menambah vendor baru, mengubah data vendor
# (nama, deskripsi, nomor WhatsApp, gambar), dan membuka/menutup vendor.
#
# Setiap perubahan disimpan di DUA tempat:
# 1. Database SQLite : supaya langsung terlihat di website pembeli tanpa menyalakan ulang server.
# 2. vendors.json    : supaya tidak hilang, karena server pembeli menyalin isi vendors.json
#                      ke database setiap kali server itu dinyalakan.
# Pengecualian: nomor WhatsApp asli vendor hanya disimpan di database (kolom vendors.whatsapp),
# TIDAK di vendors.json, karena file itu ikut ke git dan repo bisa publik. Server pembeli memakai
# nomor ini untuk mengirim pesanan baru ke WhatsApp vendor.
# Setiap perubahan yang berhasil juga dicatat di halaman Aktivitas (arsip.catat_aktivitas).

import config
from logika import arsip, data_helper, whatsapp
from logika.bantuan import gambar_valid

SQL_STATUS_VENDOR = "SELECT code, is_active, whatsapp FROM vendors"

SQL_MENU_AKTIF = """
    SELECT vendors.code, menu_items.is_available
    FROM menu_items JOIN vendors ON vendors.id = menu_items.vendor_id
    WHERE menu_items.is_active = 1
"""

# Vendor baru dibuat dalam keadaan tutup (is_active = 0) sampai menunya diisi.
SQL_TAMBAH_VENDOR = """
    INSERT INTO vendors (code, name, description, image_key, whatsapp, is_active, sort_order)
    VALUES (?, ?, ?, ?, ?, 0, (SELECT COUNT(*) FROM vendors))
"""

SQL_UBAH_VENDOR = "UPDATE vendors SET name = ?, description = ?, image_key = ?, whatsapp = ? WHERE code = ?"

SQL_BUKA_TUTUP = "UPDATE vendors SET is_active = ? WHERE code = ?"


# ---------- membaca data ----------

def ambil_status_buka():
    """Mengembalikan dict status buka tiap vendor dari database, misalnya {"E3": True}."""
    hasil = {}
    for baris in data_helper.ambil_data(SQL_STATUS_VENDOR):
        hasil[baris["code"]] = baris["is_active"] == 1
    return hasil


def ambil_nomor_wa():
    """Mengembalikan dict nomor WhatsApp tiap vendor dari database, misalnya {"E3": "6281234567890"}."""
    hasil = {}
    for baris in data_helper.ambil_data(SQL_STATUS_VENDOR):
        hasil[baris["code"]] = baris["whatsapp"] or ""  # "or" mengganti None dengan teks kosong
    return hasil


def hitung_menu_per_vendor():
    """Menghitung jumlah menu tiap vendor dalam bentuk {"E3": [total, tersedia]}."""
    hasil = {}
    for baris in data_helper.ambil_data(SQL_MENU_AKTIF):
        kode = baris["code"]
        if kode not in hasil:
            hasil[kode] = [0, 0]
        hasil[kode][0] = hasil[kode][0] + 1
        if baris["is_available"] == 1:
            hasil[kode][1] = hasil[kode][1] + 1
    return hasil


def daftar_vendor():
    """Daftar semua vendor dari vendors.json, dilengkapi status buka, jumlah menu, dan nomor WA."""
    status_buka = ambil_status_buka()
    jumlah_menu = hitung_menu_per_vendor()
    nomor_wa = ambil_nomor_wa()
    hasil = []
    for vendor in data_helper.baca_katalog()["vendors"]:
        kode = vendor["code"]
        angka = jumlah_menu.get(kode, [0, 0])
        hasil.append({
            "kode": kode,
            "nama": vendor["name"],
            "deskripsi": vendor.get("description", ""),
            "whatsapp": nomor_wa.get(kode, ""),
            "gambar": vendor.get("image", "nasi"),
            "buka": status_buka.get(kode, False),
            "menu_total": angka[0],
            "menu_tersedia": angka[1],
        })
    return hasil


def hitung_statistik(daftar_vendor):
    """Menghitung jumlah vendor buka, jumlah menu, dan menu tersedia untuk halaman ringkasan."""
    statistik = {"vendor_total": len(daftar_vendor), "vendor_buka": 0, "menu_total": 0, "menu_tersedia": 0}
    for data in daftar_vendor:
        if data["buka"]:
            statistik["vendor_buka"] = statistik["vendor_buka"] + 1
        statistik["menu_total"] = statistik["menu_total"] + data["menu_total"]
        statistik["menu_tersedia"] = statistik["menu_tersedia"] + data["menu_tersedia"]
    return statistik


def cari_vendor(kode_vendor):
    """Mencari satu vendor berdasarkan kodenya; mengembalikan None jika tidak ada."""
    for vendor in daftar_vendor():
        if vendor["kode"] == kode_vendor:
            return vendor
    return None


# ---------- pemeriksaan isian ----------

def periksa_kode_baru(kode):
    """Memeriksa kode vendor baru, misalnya 'C2'. Mengembalikan pesan error, atau '' jika benar."""
    if len(kode) < 2 or len(kode) > 4 or not kode[0].isalpha() or not kode[1:].isdigit():
        return "Kode vendor harus 1 huruf diikuti angka, misalnya C2 atau A10."
    if cari_vendor(kode) is not None or kode in ambil_status_buka():
        return f"Kode {kode} sudah dipakai vendor lain."
    return ""


def periksa_data_vendor(nama, deskripsi, nomor, gambar):
    """Memeriksa nama, deskripsi, nomor WA, dan gambar vendor. Mengembalikan pesan error atau ''."""
    if nama == "":
        return "Nama vendor tidak boleh kosong."
    if len(nama) > config.PANJANG_NAMA_MAKS:
        return f"Nama vendor maksimal {config.PANJANG_NAMA_MAKS} huruf."
    if len(deskripsi) > config.PANJANG_DESKRIPSI_MAKS:
        return f"Deskripsi maksimal {config.PANJANG_DESKRIPSI_MAKS} huruf."
    if nomor != "" and (len(nomor) < 10 or len(nomor) > 15):
        return "Nomor WhatsApp tidak valid. Contoh: 081234567890."
    if not gambar_valid(gambar):
        return "Pilih gambar dari daftar yang tersedia."
    return ""


def ambil_isian_vendor(isian):
    """Merapikan isian form vendor menjadi dict (spasi dibuang, nomor WA dirapikan)."""
    return {
        "nama": isian.get("nama", "").strip(),
        "deskripsi": isian.get("deskripsi", "").strip(),
        "whatsapp": whatsapp.rapikan_nomor(isian.get("whatsapp", "")),
        "gambar": isian.get("gambar", ""),
    }


# ---------- menyimpan perubahan ----------

def simpan_vendor_ke_katalog(kode_vendor, perubahan):
    """Mengubah data satu vendor di vendors.json, misalnya perubahan = {"name": "Sate Baru"}."""
    katalog = data_helper.baca_katalog()
    for vendor in katalog["vendors"]:
        if vendor["code"] == kode_vendor:
            vendor.update(perubahan)
    data_helper.simpan_katalog(katalog)


def tambah_vendor(isian):
    """Menambah vendor baru (dalam keadaan tutup) ke database dan vendors.json."""
    kode = isian.get("kode", "").strip().upper()
    data = ambil_isian_vendor(isian)
    pesan_error = periksa_kode_baru(kode)
    if pesan_error == "":
        pesan_error = periksa_data_vendor(data["nama"], data["deskripsi"], data["whatsapp"], data["gambar"])
    if pesan_error != "":
        return False, pesan_error
    nilai = (kode, data["nama"], data["deskripsi"], data["gambar"], data["whatsapp"])
    if not data_helper.ubah_data(SQL_TAMBAH_VENDOR, nilai):
        return False, "Vendor gagal disimpan. Pastikan server pembeli pernah dijalankan."
    katalog = data_helper.baca_katalog()
    katalog["vendors"].append({
        "code": kode, "name": data["nama"], "description": data["deskripsi"], "image": data["gambar"],
        "whatsapp": "", "active": False, "menu": [],  # nomor asli tidak ditulis ke vendors.json
    })
    data_helper.simpan_katalog(katalog)
    arsip.catat_aktivitas("vendor_baru", kode, None, None)
    return True, f"Vendor {data['nama']} ({kode}) ditambahkan. Isi menunya, lalu buka vendor ini."


def ubah_vendor(kode_vendor, isian):
    """Mengubah nama, deskripsi, nomor WA, dan gambar vendor."""
    if cari_vendor(kode_vendor) is None:
        return False, "Vendor tidak ditemukan."
    data = ambil_isian_vendor(isian)
    pesan_error = periksa_data_vendor(data["nama"], data["deskripsi"], data["whatsapp"], data["gambar"])
    if pesan_error != "":
        return False, pesan_error
    nilai = (data["nama"], data["deskripsi"], data["gambar"], data["whatsapp"], kode_vendor)
    if not data_helper.ubah_data(SQL_UBAH_VENDOR, nilai):
        return False, "Perubahan gagal disimpan. Coba lagi."
    simpan_vendor_ke_katalog(kode_vendor, {
        "name": data["nama"], "description": data["deskripsi"], "image": data["gambar"],
    })
    arsip.catat_aktivitas("vendor_diubah", kode_vendor, None, None)
    return True, f"Data vendor {data['nama']} disimpan."


def ganti_status_buka(kode_vendor):
    """Membuka atau menutup vendor. Vendor yang tutup tidak tampil di website pembeli."""
    vendor = cari_vendor(kode_vendor)
    if vendor is None:
        return False, "Vendor tidak ditemukan."
    buka_baru = not vendor["buka"]
    if buka_baru and vendor["menu_total"] == 0:
        return False, "Tambahkan minimal satu menu sebelum membuka vendor."
    if not data_helper.ubah_data(SQL_BUKA_TUTUP, (int(buka_baru), kode_vendor)):
        return False, "Status vendor gagal disimpan. Coba lagi."
    simpan_vendor_ke_katalog(kode_vendor, {"active": buka_baru})
    if buka_baru:
        arsip.catat_aktivitas("vendor_buka", kode_vendor, None, None)
        return True, f"{vendor['nama']} dibuka dan tampil di website pembeli."
    arsip.catat_aktivitas("vendor_tutup", kode_vendor, None, None)
    return True, f"{vendor['nama']} ditutup dan disembunyikan dari website pembeli."
