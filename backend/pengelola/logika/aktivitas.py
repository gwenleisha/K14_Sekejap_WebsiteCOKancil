# aktivitas.py
# Logika halaman Aktivitas: membaca catatan aktivitas dari tabel aktivitas (lihat arsip.py),
# lalu mengubahnya menjadi kalimat yang mudah dibaca, misalnya "Budi membayar pesanan lewat QRIS".
#
# Aktivitas berasal dari dua tempat:
# - Pembeli dan sistem : dicatat otomatis oleh trigger database (arsip.py) saat pesanan berubah
#                        dan saat server pembeli selesai mengirim WhatsApp ke vendor.
# - Pengelola          : panel ini (perubahan vendor dan menu).
# Vendor tidak membuka website, jadi tidak ada aktivitas yang dilakukan vendor di sini.

from logika import data_helper
from logika.bantuan import ambil_jam, format_tanggal

SQL_AKTIVITAS = """
    SELECT aktivitas.id, aktivitas.waktu, aktivitas.jenis, aktivitas.kode_vendor, aktivitas.ref,
           aktivitas.keterangan, vendors.name AS nama_vendor,
           arsip_pesanan.nomor, arsip_pesanan.nama AS nama_pembeli
    FROM aktivitas
    LEFT JOIN vendors ON vendors.code = aktivitas.kode_vendor
    LEFT JOIN arsip_pesanan ON arsip_pesanan.ref = aktivitas.ref
"""

SQL_AKTIVITAS_TERBARU = SQL_AKTIVITAS + " ORDER BY aktivitas.id DESC LIMIT 500"
SQL_AKTIVITAS_PESANAN = SQL_AKTIVITAS + " WHERE aktivitas.ref = ? ORDER BY aktivitas.id"

# jenis aktivitas -> (pihak yang melakukan, kalimat)
JENIS_AKTIVITAS = {
    "dipesan": ("Pembeli", "membuat pesanan dan menunggu pembayaran QRIS"),
    "paid": ("Pembeli", "membayar lewat QRIS, bukti bayar lolos pemeriksaan otomatis"),
    "submitted": ("Pembeli", "mengisi nama pemesan, kode verifikasi dibuat"),
    "revealed": ("Pembeli", "membuka kode verifikasi di depan vendor"),
    "wa_terkirim": ("Sistem", "mengirim pesanan ke WhatsApp vendor"),
    "wa_gagal": ("Sistem", "gagal mengirim pesanan ke WhatsApp vendor"),
    "expired": ("Sistem", "membatalkan pesanan karena tidak dibayar"),
    "dihapus": ("Sistem", "menyelesaikan pesanan 30 detik setelah kode dibuka"),
    "vendor_baru": ("Pengelola", "menambah vendor baru"),
    "vendor_diubah": ("Pengelola", "mengubah informasi vendor"),
    "vendor_buka": ("Pengelola", "membuka vendor"),
    "vendor_tutup": ("Pengelola", "menutup vendor"),
    "menu_baru": ("Pengelola", "menambah menu"),
    "menu_diubah": ("Pengelola", "mengubah menu"),
    "menu_habis": ("Pengelola", "menandai menu habis"),
    "menu_tersedia": ("Pengelola", "menandai menu tersedia lagi"),
    "menu_dihapus": ("Pengelola", "menghapus menu"),
}

DAFTAR_PIHAK = ["Pembeli", "Pengelola", "Sistem"]


def tentukan_pelaku(pihak, baris):
    """Nama yang melakukan aktivitas: nama pembeli, atau nama pihaknya saja."""
    if pihak == "Pembeli" and baris["nama_pembeli"] is not None:
        return baris["nama_pembeli"]
    return pihak


def susun_aktivitas(baris):
    """Mengubah satu baris tabel aktivitas menjadi dict yang siap ditampilkan."""
    pihak, kalimat = JENIS_AKTIVITAS.get(baris["jenis"], ("Sistem", baris["jenis"]))
    data = {
        "tanggal": format_tanggal(baris["waktu"]),
        "jam": ambil_jam(baris["waktu"]),
        "pihak": pihak,
        "pelaku": tentukan_pelaku(pihak, baris),
        "kalimat": kalimat,
        "keterangan": baris["keterangan"],
        "kode_vendor": baris["kode_vendor"],
        "nama_vendor": baris["nama_vendor"],
        "id_pesanan": baris["nomor"],  # angka untuk tautan ke detail pesanan (None jika bukan pesanan)
        "nomor": None,
    }
    if baris["nomor"] is not None:
        data["nomor"] = "P" + str(baris["nomor"]).zfill(3)
    return data


def cocok_saringan(data, kode_vendor, pihak):
    """True jika aktivitas cocok dengan saringan vendor dan pihak (kosong berarti semua)."""
    if kode_vendor != "" and data["kode_vendor"] != kode_vendor:
        return False
    if pihak != "" and data["pihak"] != pihak:
        return False
    return True


def ambil_aktivitas(kode_vendor, pihak):
    """Aktivitas terbaru (paling baru di atas), bisa disaring per vendor dan per pihak."""
    hasil = []
    for baris in data_helper.ambil_data(SQL_AKTIVITAS_TERBARU):
        data = susun_aktivitas(baris)
        if cocok_saringan(data, kode_vendor, pihak):
            hasil.append(data)
    return hasil


def ambil_aktivitas_pesanan(ref):
    """Semua aktivitas satu pesanan (dicari dari token pesanannya), urut dari yang paling awal."""
    hasil = []
    for baris in data_helper.ambil_data(SQL_AKTIVITAS_PESANAN, (ref,)):
        hasil.append(susun_aktivitas(baris))
    return hasil
