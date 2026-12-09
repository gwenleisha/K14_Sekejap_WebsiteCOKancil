# pesanan.py
# Logika pesanan: membaca pesanan dari arsip dan menentukan status yang ditampilkan di panel.
#
# Pesanan dibuat oleh server pembeli (backend/app). Trigger di arsip.py menyalin
# setiap pesanan ke tabel arsip_pesanan, jadi pesanan tetap bisa dilihat di panel walaupun
# server pembeli sudah menghapusnya.
#
# Vendor tidak membuka website. Alur satu pesanan:
# 1. Pembeli membayar lewat QRIS lalu mengisi nama. Server pembeli membuat kode verifikasi
#    dan mengirim pesanannya ke WhatsApp vendor (status "Menunggu diambil").
# 2. Saat mengambil, pembeli membuka kode di HP-nya dan vendor mencocokkannya dengan kode
#    di WhatsApp (status "Sedang diambil").
# 3. 30 detik setelah kode dibuka, server pembeli menghapus pesanan (status "Selesai").
#
# Setiap pesanan punya nomor arsip (angka 1, 2, 3, ... yang tampil sebagai P001, P002, ...).
# Nomor inilah yang dipakai di alamat halaman. Token pesanan milik pembeli (kolom ref)
# tidak pernah ditampilkan, karena token itu adalah kunci pembeli untuk membuka pesanannya.

from logika import data_helper
from logika.bantuan import tanggal_hari_ini, waktu_sekarang

SQL_SEMUA_PESANAN = """
    SELECT arsip_pesanan.*, vendors.code AS kode_vendor, vendors.name AS nama_vendor,
           vendors.whatsapp AS wa_vendor
    FROM arsip_pesanan JOIN vendors ON vendors.id = arsip_pesanan.id_vendor
"""

# Pesanan yang sudah dibayar dan diberi nama (submitted), atau kodenya sedang dibuka (revealed),
# tetapi belum selesai.
SQL_PESANAN_AKTIF = SQL_SEMUA_PESANAN + """
    WHERE arsip_pesanan.status IN ('submitted', 'revealed') AND arsip_pesanan.waktu_selesai IS NULL
    ORDER BY arsip_pesanan.waktu_kirim
"""

SQL_SATU_PESANAN = SQL_SEMUA_PESANAN + " WHERE arsip_pesanan.nomor = ?"

SQL_SELESAI_PADA_TANGGAL = SQL_SEMUA_PESANAN + """
    WHERE arsip_pesanan.waktu_selesai LIKE ? ORDER BY arsip_pesanan.waktu_selesai DESC
"""

SQL_ITEM_PESANAN = "SELECT nama, harga, jumlah, subtotal FROM arsip_item WHERE ref = ? ORDER BY id"

# Tulisan yang tampil di label status pesanan
LABEL_STATUS = {
    "menunggu": "Menunggu bayar",
    "batal": "Batal",
    "dibayar": "Dibayar",
    "di_vendor": "Menunggu diambil",
    "diambil": "Sedang diambil",
    "selesai": "Selesai",
}

# Tulisan singkat status WhatsApp ke vendor (kolom wa_status, diisi oleh server pembeli)
LABEL_WA = {
    "terkirim": "WA terkirim",
    "gagal": "WA gagal",
    "tanpa_nomor": "WA: nomor vendor kosong",
    "nonaktif": "WA otomatis belum aktif",
}

# Status yang berarti pesanan sudah dibayar tetapi belum diambil
STATUS_AKTIF = ["dibayar", "di_vendor", "diambil"]


# ---------- menyusun data pesanan ----------

def ambil_item_pesanan(ref):
    """Mengambil isi satu pesanan: nama menu, harga, jumlah, dan subtotal."""
    return data_helper.ambil_data(SQL_ITEM_PESANAN, (ref,))


def tentukan_status(baris):
    """Menentukan status pesanan yang ditampilkan di panel, misalnya 'di_vendor' atau 'selesai'."""
    if baris["waktu_selesai"] is not None:
        return "selesai"
    if baris["status"] == "revealed":
        return "diambil"  # pembeli sedang menunjukkan kode di depan vendor
    if baris["status"] == "submitted":
        return "di_vendor"  # pesanan sudah dikirim ke WhatsApp vendor, menunggu pembeli datang
    if baris["status"] == "paid":
        return "dibayar"
    if baris["status"] == "pending_payment" and str(baris["batas_bayar"]) > waktu_sekarang():
        return "menunggu"
    return "batal"  # tidak dibayar sampai batas waktu


def susun_pesanan(baris):
    """Melengkapi satu baris arsip dengan nomor, status, dan isi pesanan untuk template."""
    pesanan = dict(baris)  # salinan semua kolom: nama, total, jam_ambil, catatan, waktu_pesan, ...
    pesanan["id"] = baris["nomor"]  # angka asli (7), dipakai di alamat halaman
    pesanan["nomor"] = "P" + str(baris["nomor"]).zfill(3)  # 7 -> "P007", untuk ditampilkan
    pesanan["status"] = tentukan_status(baris)
    pesanan["label_status"] = LABEL_STATUS[pesanan["status"]]
    pesanan["label_wa"] = LABEL_WA.get(baris["wa_status"], "")
    pesanan["item"] = ambil_item_pesanan(baris["ref"])
    if pesanan["nama"] is None:
        pesanan["nama"] = "-"  # nama baru diisi pembeli setelah membayar
    return pesanan


def susun_daftar(semua_baris):
    """Menyusun banyak baris arsip sekaligus menjadi list pesanan."""
    hasil = []
    for baris in semua_baris:
        hasil.append(susun_pesanan(baris))
    return hasil


# ---------- membaca pesanan ----------

def ambil_pesanan_aktif():
    """Pesanan semua vendor yang sudah dibayar dan diberi nama, tetapi belum selesai."""
    return susun_daftar(data_helper.ambil_data(SQL_PESANAN_AKTIF))


def cari_pesanan(nomor):
    """Mencari satu pesanan berdasarkan nomor arsipnya (7 atau "7"); None jika tidak ada."""
    teks_nomor = str(nomor).strip()
    if not teks_nomor.isdigit():  # isian yang bukan angka langsung ditolak
        return None
    hasil = data_helper.ambil_data(SQL_SATU_PESANAN, (int(teks_nomor),))
    if len(hasil) == 0:
        return None
    return susun_pesanan(hasil[0])


def ambil_selesai_hari_ini():
    """Pesanan yang selesai hari ini, yang terbaru di atas."""
    return susun_daftar(data_helper.ambil_data(SQL_SELESAI_PADA_TANGGAL, (tanggal_hari_ini() + "%",)))


def saring_per_vendor(daftar_pesanan, kode_vendor):
    """Mengambil pesanan milik satu vendor saja. Kode kosong berarti semua vendor."""
    if kode_vendor == "":
        return daftar_pesanan
    hasil = []
    for pesanan in daftar_pesanan:
        if pesanan["kode_vendor"] == kode_vendor:
            hasil.append(pesanan)
    return hasil


def hitung_per_vendor(daftar_pesanan):
    """Menghitung jumlah pesanan tiap vendor, misalnya {"E3": 2, "B1": 1}."""
    hasil = {}
    for data in daftar_pesanan:
        kode = data["kode_vendor"]
        hasil[kode] = hasil.get(kode, 0) + 1
    return hasil
