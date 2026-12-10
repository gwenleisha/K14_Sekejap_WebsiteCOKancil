# menu.py
# Logika menu di halaman detail vendor: melihat menu, menambah menu baru, mengubah
# nama/harga/gambar, menandai habis atau tersedia, dan menghapus menu.
#
# Seperti vendor.py, setiap perubahan disimpan ke database (langsung terlihat pembeli)
# dan ke vendors.json (supaya tidak hilang saat server pembeli dinyalakan ulang).
# Menu yang dihapus hanya disembunyikan (is_active = 0), supaya riwayat pesanan lama tetap aman.
# Setiap perubahan yang berhasil juga dicatat di halaman Aktivitas (arsip.catat_aktivitas).

import config
from logika import arsip, data_helper
from logika.bantuan import format_rupiah, gambar_valid
from logika.vendor import cari_vendor

SQL_ID_VENDOR = "SELECT id FROM vendors WHERE code = ?"

SQL_MENU = """
    SELECT menu_items.id, menu_items.name, menu_items.price, menu_items.image_key,
           menu_items.is_available
    FROM menu_items JOIN vendors ON vendors.id = menu_items.vendor_id
    WHERE vendors.code = ? AND menu_items.is_active = 1
    ORDER BY menu_items.sort_order, menu_items.id
"""

SQL_SEMUA_NAMA = """
    SELECT menu_items.id, menu_items.name, menu_items.is_active
    FROM menu_items JOIN vendors ON vendors.id = menu_items.vendor_id
    WHERE vendors.code = ?
"""

SQL_TAMBAH_MENU = """
    INSERT INTO menu_items
        (vendor_id, name, price, image_key, is_available, is_active, sort_order, order_count)
    VALUES (?, ?, ?, ?, 1, 1, (SELECT COUNT(*) FROM menu_items WHERE vendor_id = ?), 0)
"""

# Menu yang pernah dihapus lalu ditambahkan lagi: baris lamanya diaktifkan dan dipindah ke urutan terakhir.
SQL_AKTIFKAN_LAGI = """
    UPDATE menu_items
    SET is_active = 1, is_available = 1, name = ?, price = ?, image_key = ?,
        sort_order = (SELECT COUNT(*) FROM menu_items AS lain WHERE lain.vendor_id = menu_items.vendor_id)
    WHERE id = ?
"""

SQL_UBAH_MENU = "UPDATE menu_items SET name = ?, price = ?, image_key = ? WHERE id = ?"
SQL_KETERSEDIAAN = "UPDATE menu_items SET is_available = ? WHERE id = ?"
SQL_HAPUS_MENU = "UPDATE menu_items SET is_active = 0 WHERE id = ?"


# ---------- membaca data ----------

def ambil_menu(kode_vendor):
    """Mengambil semua menu aktif milik satu vendor dari database."""
    hasil = []
    for baris in data_helper.ambil_data(SQL_MENU, (kode_vendor,)):
        hasil.append({
            "id": baris["id"],
            "nama": baris["name"],
            "harga": baris["price"],
            "gambar": baris["image_key"],
            "tersedia": baris["is_available"] == 1,
        })
    return hasil


def cari_menu(kode_vendor, teks_id_menu):
    """Mencari menu milik vendor ini berdasarkan id dari form; None jika tidak ada."""
    if not teks_id_menu.isdigit():
        return None
    for menu in ambil_menu(kode_vendor):
        if menu["id"] == int(teks_id_menu):
            return menu
    return None


def cari_nama_menu(kode_vendor, nama):
    """Mencari menu (termasuk yang sudah dihapus) dengan nama sama; None jika tidak ada."""
    for baris in data_helper.ambil_data(SQL_SEMUA_NAMA, (kode_vendor,)):
        if baris["name"].lower() == nama.lower():
            return baris
    return None


def periksa_menu(nama, teks_harga, gambar):
    """Memeriksa isian menu. Mengembalikan (harga, pesan_error); harga None jika ada error."""
    if nama == "":
        return None, "Nama menu tidak boleh kosong."
    if len(nama) > config.PANJANG_NAMA_MAKS:
        return None, f"Nama menu maksimal {config.PANJANG_NAMA_MAKS} huruf."
    if not gambar_valid(gambar):
        return None, "Pilih gambar dari daftar yang tersedia."
    teks_harga = teks_harga.strip().replace(".", "")  # "15.000" -> "15000"
    if not teks_harga.isdigit():
        return None, "Harga harus berupa angka, misalnya 15000."
    harga = int(teks_harga)
    if harga < config.HARGA_MINIMUM or harga > config.HARGA_MAKSIMUM:
        batas = format_rupiah(config.HARGA_MINIMUM) + " dan " + format_rupiah(config.HARGA_MAKSIMUM)
        return None, f"Harga harus antara {batas}."
    return harga, ""


# ---------- menyimpan ke vendors.json ----------

def ambil_menu_katalog(katalog, kode_vendor):
    """Mengembalikan list menu milik vendor di dalam isi vendors.json."""
    for vendor in katalog["vendors"]:
        if vendor["code"] == kode_vendor:
            return vendor["menu"]
    return []


def ubah_menu_di_katalog(kode_vendor, nama_lama, perubahan):
    """Mengubah satu menu di vendors.json, mencarinya berdasarkan nama lama."""
    katalog = data_helper.baca_katalog()
    for menu in ambil_menu_katalog(katalog, kode_vendor):
        if menu["name"] == nama_lama:
            menu.update(perubahan)
    data_helper.simpan_katalog(katalog)


def tambah_menu_ke_katalog(kode_vendor, menu_baru):
    """Menambahkan satu menu baru ke vendors.json."""
    katalog = data_helper.baca_katalog()
    ambil_menu_katalog(katalog, kode_vendor).append(menu_baru)
    data_helper.simpan_katalog(katalog)


def hapus_menu_dari_katalog(kode_vendor, nama):
    """Menghapus satu menu dari vendors.json berdasarkan namanya."""
    katalog = data_helper.baca_katalog()
    daftar_menu = ambil_menu_katalog(katalog, kode_vendor)
    for menu in daftar_menu:
        if menu["name"] == nama:
            daftar_menu.remove(menu)
            break
    data_helper.simpan_katalog(katalog)


# ---------- aksi dari halaman detail vendor ----------

def simpan_menu_baru(kode_vendor, nama, harga, gambar):
    """Menyimpan menu baru ke database. Mengembalikan pesan error, atau '' jika berhasil."""
    id_vendor = data_helper.ambil_data(SQL_ID_VENDOR, (kode_vendor,))
    if len(id_vendor) == 0:
        return "Vendor belum ada di database. Nyalakan ulang server pembeli."
    menu_lama = cari_nama_menu(kode_vendor, nama)
    if menu_lama is not None and menu_lama["is_active"] == 1:
        return f"Menu \"{nama}\" sudah ada."
    if menu_lama is not None:
        # Nama ini pernah dihapus: aktifkan lagi baris lamanya.
        berhasil = data_helper.ubah_data(SQL_AKTIFKAN_LAGI, (nama, harga, gambar, menu_lama["id"]))
    else:
        nomor_vendor = id_vendor[0]["id"]
        berhasil = data_helper.ubah_data(SQL_TAMBAH_MENU, (nomor_vendor, nama, harga, gambar, nomor_vendor))
    if not berhasil:
        return "Menu gagal disimpan. Coba lagi."
    return ""


def tambah_menu(kode_vendor, isian):
    """Menambah menu baru ke database dan vendors.json."""
    nama = isian.get("nama", "").strip()
    gambar = isian.get("gambar", "")
    harga, pesan_error = periksa_menu(nama, isian.get("harga", ""), gambar)
    if harga is None:
        return False, pesan_error
    pesan_error = simpan_menu_baru(kode_vendor, nama, harga, gambar)
    if pesan_error != "":
        return False, pesan_error
    tambah_menu_ke_katalog(kode_vendor, {"name": nama, "price": harga, "image": gambar})
    arsip.catat_aktivitas("menu_baru", kode_vendor, None, f"{nama} ({format_rupiah(harga)})")
    return True, f"Menu \"{nama}\" ditambahkan dengan harga {format_rupiah(harga)}."


def jelaskan_perubahan(menu_lama, nama, harga, gambar):
    """Kalimat singkat untuk catatan aktivitas, misalnya 'harga Rp5.000 menjadi Rp6.000'."""
    bagian = []
    if menu_lama["nama"] != nama:
        bagian.append("nama menjadi " + nama)
    if menu_lama["harga"] != harga:
        bagian.append("harga " + format_rupiah(menu_lama["harga"]) + " menjadi " + format_rupiah(harga))
    if menu_lama["gambar"] != gambar:
        bagian.append("gambar menjadi " + gambar)
    return ", ".join(bagian)  # "" jika tidak ada yang berubah


def ubah_menu(kode_vendor, isian):
    """Mengubah nama, harga, dan gambar satu menu."""
    menu = cari_menu(kode_vendor, isian.get("id_menu", ""))
    if menu is None:
        return False, "Menu tidak ditemukan."
    nama = isian.get("nama", "").strip()
    gambar = isian.get("gambar", "")
    harga, pesan_error = periksa_menu(nama, isian.get("harga", ""), gambar)
    if harga is None:
        return False, pesan_error
    menu_sama = cari_nama_menu(kode_vendor, nama)
    if menu_sama is not None and menu_sama["id"] != menu["id"]:
        return False, f"Nama \"{nama}\" sudah dipakai menu lain (termasuk menu yang pernah dihapus)."
    if not data_helper.ubah_data(SQL_UBAH_MENU, (nama, harga, gambar, menu["id"])):
        return False, "Perubahan menu gagal disimpan. Coba lagi."
    ubah_menu_di_katalog(kode_vendor, menu["nama"], {"name": nama, "price": harga, "image": gambar})
    perubahan = jelaskan_perubahan(menu, nama, harga, gambar)
    if perubahan != "":
        arsip.catat_aktivitas("menu_diubah", kode_vendor, None, menu["nama"] + ": " + perubahan)
    return True, f"Menu \"{nama}\" disimpan ({format_rupiah(harga)})."


def ganti_ketersediaan(kode_vendor, isian):
    """Mengganti status menu: tersedia menjadi habis, atau sebaliknya."""
    menu = cari_menu(kode_vendor, isian.get("id_menu", ""))
    if menu is None:
        return False, "Menu tidak ditemukan."
    if menu["tersedia"]:
        nilai_baru, jenis = 0, "menu_habis"
        pesan = f"\"{menu['nama']}\" ditandai habis. Pembeli tidak bisa memesannya."
    else:
        nilai_baru, jenis = 1, "menu_tersedia"
        pesan = f"\"{menu['nama']}\" tersedia lagi."
    if not data_helper.ubah_data(SQL_KETERSEDIAAN, (nilai_baru, menu["id"])):
        return False, "Status menu gagal disimpan. Coba lagi."
    arsip.catat_aktivitas(jenis, kode_vendor, None, menu["nama"])
    return True, pesan


def hapus_menu(kode_vendor, isian):
    """Menghapus menu dari daftar (disembunyikan dari pembeli, riwayat pesanan tetap aman)."""
    menu = cari_menu(kode_vendor, isian.get("id_menu", ""))
    if menu is None:
        return False, "Menu tidak ditemukan."
    vendor = cari_vendor(kode_vendor)
    if vendor["buka"] and vendor["menu_total"] == 1:
        return False, "Ini menu terakhir. Tutup vendor dulu sebelum menghapusnya."
    if not data_helper.ubah_data(SQL_HAPUS_MENU, (menu["id"],)):
        return False, "Menu gagal dihapus. Coba lagi."
    hapus_menu_dari_katalog(kode_vendor, menu["nama"])
    arsip.catat_aktivitas("menu_dihapus", kode_vendor, None, menu["nama"])
    return True, f"Menu \"{menu['nama']}\" dihapus."
