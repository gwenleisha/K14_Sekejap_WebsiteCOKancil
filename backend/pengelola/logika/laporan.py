# laporan.py
# Logika laporan pendapatan: ringkasan angka (pendapatan, jumlah pesanan, rata-rata),
# menu terlaris, pendapatan setiap tanggal, dan pendapatan setiap vendor dalam satu periode
# (hari ini, 7 hari, 30 hari, atau semua).
#
# Pendapatan dihitung dari pesanan yang SUDAH DIBAYAR, karena uangnya sudah diterima lewat QRIS
# walaupun pesanannya belum diambil.

from logika import data_helper
from logika.bantuan import tanggal_mundur
from logika.pesanan import SQL_SEMUA_PESANAN, STATUS_AKTIF, saring_per_vendor, susun_daftar

SQL_PESANAN_SEJAK = SQL_SEMUA_PESANAN + """
    WHERE arsip_pesanan.waktu_pesan >= ? ORDER BY arsip_pesanan.nomor DESC
"""

# kode periode -> (tulisan di tab, berapa hari ke belakang; None berarti semua tanggal)
PERIODE = {
    "hari-ini": ("Hari ini", 0),
    "7-hari": ("7 hari terakhir", 6),
    "30-hari": ("30 hari terakhir", 29),
    "semua": ("Semua", None),
}


def rapikan_periode(kode_periode):
    """Mengembalikan kode periode yang valid; jika tidak dikenal, dipakai 'hari-ini'."""
    if kode_periode in PERIODE:
        return kode_periode
    return "hari-ini"


def tanggal_mulai(kode_periode):
    """Tanggal awal periode, misalnya '2026-12-03'. Teks kosong berarti semua tanggal."""
    jumlah_hari = PERIODE[kode_periode][1]
    if jumlah_hari is None:
        return ""
    return tanggal_mundur(jumlah_hari)


def ambil_pesanan_periode(kode_periode, kode_vendor):
    """Pesanan dalam satu periode (terbaru di atas). Kode vendor kosong berarti semua vendor."""
    semua_baris = data_helper.ambil_data(SQL_PESANAN_SEJAK, (tanggal_mulai(kode_periode),))
    return saring_per_vendor(susun_daftar(semua_baris), kode_vendor)


def ringkas_pesanan(daftar_pesanan):
    """Menghitung pendapatan, jumlah pesanan dibayar/selesai/aktif/menunggu/batal, dan rata-rata."""
    hasil = {"pendapatan": 0, "dibayar": 0, "selesai": 0, "aktif": 0,
             "menunggu": 0, "batal": 0, "rata_rata": 0}
    for pesanan in daftar_pesanan:
        if pesanan["waktu_bayar"] is not None:
            hasil["dibayar"] = hasil["dibayar"] + 1
            hasil["pendapatan"] = hasil["pendapatan"] + pesanan["total"]
        if pesanan["status"] == "selesai":
            hasil["selesai"] = hasil["selesai"] + 1
        elif pesanan["status"] in STATUS_AKTIF:
            hasil["aktif"] = hasil["aktif"] + 1
        elif pesanan["status"] == "menunggu":
            hasil["menunggu"] = hasil["menunggu"] + 1
        elif pesanan["status"] == "batal":
            hasil["batal"] = hasil["batal"] + 1
    if hasil["dibayar"] > 0:
        hasil["rata_rata"] = hasil["pendapatan"] // hasil["dibayar"]  # // = pembagian bulat
    return hasil


def hitung_menu_terjual(daftar_pesanan):
    """Menghitung porsi dan pendapatan tiap menu: {("Sate Pacil", "Nasi"): [3, 15000], ...}."""
    hasil = {}
    for pesanan in daftar_pesanan:
        if pesanan["waktu_bayar"] is None:
            continue  # pesanan yang tidak dibayar tidak dihitung
        for item in pesanan["item"]:
            kunci = (pesanan["nama_vendor"], item["nama"])  # tuple: menu yang sama di vendor yang sama
            if kunci not in hasil:
                hasil[kunci] = [0, 0]
            hasil[kunci][0] = hasil[kunci][0] + item["jumlah"]
            hasil[kunci][1] = hasil[kunci][1] + item["subtotal"]
    return hasil


def menu_terlaris(daftar_pesanan):
    """Lima menu yang paling banyak terjual, yang terbanyak di atas."""
    urutan = []
    for kunci, angka in hitung_menu_terjual(daftar_pesanan).items():
        urutan.append([angka[0], angka[1], kunci[1], kunci[0]])  # [jumlah, pendapatan, menu, vendor]
    urutan.sort(reverse=True)  # list diurutkan dari angka pertama (jumlah) terbesar
    hasil = []
    for data in urutan[:5]:
        hasil.append({"jumlah": data[0], "pendapatan": data[1], "nama": data[2], "vendor": data[3]})
    return hasil


def kelompokkan_per_tanggal(daftar_pesanan):
    """Mengelompokkan pesanan menurut tanggal pesan: {"2026-12-09": [pesanan, ...], ...}."""
    hasil = {}
    for pesanan in daftar_pesanan:
        tanggal = pesanan["waktu_pesan"][:10]  # "2026-12-09 11:58:03" -> "2026-12-09"
        if tanggal not in hasil:
            hasil[tanggal] = []
        hasil[tanggal].append(pesanan)
    return hasil


def laporan_per_tanggal(daftar_pesanan):
    """Ringkasan pendapatan setiap tanggal, tanggal terbaru di atas."""
    kelompok = kelompokkan_per_tanggal(daftar_pesanan)
    hasil = []
    for tanggal in sorted(kelompok, reverse=True):  # sorted() mengurutkan kunci dict
        data = ringkas_pesanan(kelompok[tanggal])
        data["tanggal"] = tanggal
        hasil.append(data)
    return hasil


def laporan_per_vendor(daftar_vendor, daftar_pesanan):
    """Data setiap vendor (kode, nama, menu, ...) ditambah ringkasan pendapatannya."""
    hasil = []
    for vendor in daftar_vendor:
        data = dict(vendor)  # salinan data vendor
        data.update(ringkas_pesanan(saring_per_vendor(daftar_pesanan, vendor["kode"])))
        hasil.append(data)
    return hasil
