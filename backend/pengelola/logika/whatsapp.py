# whatsapp.py
# Bagian WhatsApp di panel pengelola.
#
# Pesanan baru dikirim ke WhatsApp vendor oleh SERVER PEMBELI (backend/app/pengguna/whatsapp.py)
# lewat Fonnte, tepat setelah pembeli mengisi nama dan kode verifikasi dibuat. Vendor tidak punya
# halaman web: pesan WhatsApp itulah yang dipakai vendor untuk menyiapkan pesanan dan mencocokkan
# kode yang ditunjukkan pembeli.
#
# Panel pengelola mengurus dua hal:
# 1. Nomor WhatsApp asli vendor (tab Informasi vendor). Nomor disimpan di kolom vendors.whatsapp
#    di database lokal, BUKAN di vendors.json yang ikut ke git (repo bisa publik).
# 2. Menampilkan hasil pengiriman (disalin oleh trigger catat_whatsapp di arsip.py) beserta tautan
#    wa.me untuk mengirim pesan yang sama secara manual jika pengiriman otomatis gagal.

import urllib.parse


def rapikan_nomor(nomor):
    """Mengubah nomor WA ke format 62..., misalnya '0812-3456-7890' menjadi '6281234567890'."""
    angka = ""
    for huruf in nomor:
        if huruf.isdigit():
            angka = angka + huruf
    if angka.startswith("0"):
        angka = "62" + angka[1:]
    elif angka.startswith("8"):
        angka = "62" + angka
    return angka


def tautan_manual(pesanan):
    """Tautan wa.me berisi pesan yang sama untuk dikirim manual; '' jika nomor atau pesannya belum ada."""
    if not pesanan["wa_vendor"] or not pesanan["wa_pesan"]:
        return ""
    # quote() mengubah spasi dan baris baru menjadi kode yang aman dipakai di alamat web
    teks = urllib.parse.quote(pesanan["wa_pesan"])
    return "https://wa.me/" + rapikan_nomor(pesanan["wa_vendor"]) + "?text=" + teks
