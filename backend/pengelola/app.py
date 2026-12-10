# app.py
# Server Flask PANEL PENGELOLA Sekejap (/pengelola/...): mengatur semua yang dilihat pembeli
# (vendor, menu, harga, stok, nomor WhatsApp vendor), memantau pesanan dan aktivitas semua vendor,
# dan melihat laporan pendapatan.
# Vendor tidak membuka website. Pesanan baru dikirim ke WhatsApp vendor oleh server pembeli
# (backend/app), lengkap dengan kode verifikasi yang nanti ditunjukkan pembeli.
# File ini hanya menerima permintaan browser, memanggil fungsi di folder logika/,
# lalu menampilkan halaman HTML dari folder templates/.
#
# Data pesanan, vendor, dan menu dibaca dari database milik backend pengguna (backend/app),
# jadi server pembeli (run.sh / run.bat di folder utama) dijalankan juga.
# Cara menjalankan (dari folder backend/pengelola):
#     python app.py
# lalu buka http://127.0.0.1:5000/pengelola/login

from flask import Flask, flash, redirect, render_template, request, send_from_directory, session, url_for

import config
from logika import aktivitas, akun, arsip, data_helper, laporan, menu, pesanan, vendor, whatsapp
from logika.bantuan import ambil_jam, daftar_gambar, daftar_kunci_foto, format_rupiah, format_tanggal

# Flask(__name__) membuat aplikasi web. __name__ memberi tahu Flask
# bahwa folder templates/ dan static/ ada di sebelah file ini.
app = Flask(__name__)

# Kunci rahasia dipakai Flask untuk mengamankan "session",
# yaitu data login yang disimpan di cookie browser.
app.secret_key = config.KUNCI_RAHASIA

# Supaya bisa dipakai di semua template HTML:
# {{ 15000 | rupiah }} menjadi "Rp15.000", {{ waktu | tanggal }} menjadi "9 Des 2026",
# {{ waktu | jam }} menjadi "14:45", dan {{ alamat_pembeli }} berisi alamat website pembeli.
app.jinja_env.filters["rupiah"] = format_rupiah
app.jinja_env.filters["tanggal"] = format_tanggal
app.jinja_env.filters["jam"] = ambil_jam
app.jinja_env.globals["alamat_pembeli"] = config.ALAMAT_PEMBELI
# Nama gambar yang punya file foto, supaya template tahu kapan menampilkan foto kecil.
app.jinja_env.globals["kunci_foto"] = daftar_kunci_foto()

# Halaman yang boleh dibuka tanpa login
HALAMAN_BEBAS = ["login", "static"]


# ---------- sebelum setiap halaman ----------

# before_request: fungsi ini dijalankan Flask SEBELUM setiap halaman dibuka.
# Jika ada beberapa, Flask menjalankannya berurutan dari atas.
@app.before_request
def siapkan_pencatat():
    """Memastikan pencatat aktivitas sudah terpasang di database pembeli."""
    if request.endpoint not in ["static", "gambar"]:
        arsip.pasang_pencatat()


@app.before_request
def wajib_login():
    """Semua halaman (kecuali login) hanya boleh dibuka setelah pengelola login."""
    # session bekerja seperti dict yang isinya tetap ada antar halaman.
    if request.endpoint in HALAMAN_BEBAS:
        return None  # boleh lanjut ke halaman yang diminta
    if session.get("pengelola") is not None:
        return None
    flash("Silakan masuk dulu.", "error")
    # redirect() menyuruh browser pindah ke alamat lain.
    # url_for("login") menghasilkan alamat milik fungsi login(), yaitu /pengelola/login.
    return redirect(url_for("login"))


def jenis_pesan(berhasil):
    """Mengubah True/False menjadi jenis pesan flash: 'sukses' atau 'error'."""
    if berhasil:
        return "sukses"
    return "error"


def tampilkan_pesan(judul, isi_pesan, teks_tombol, alamat_tombol, kode_http):
    """Menampilkan halaman pesan sederhana (untuk error atau kondisi khusus)."""
    # render_template() mengisi file HTML di folder templates/ dengan data dari Python.
    halaman = render_template("pesan.html", judul=judul, isi_pesan=isi_pesan,
                              teks_tombol=teks_tombol, alamat_tombol=alamat_tombol)
    return halaman, kode_http


def tampilkan_database_belum_ada():
    """Halaman yang tampil jika server pembeli belum pernah dijalankan."""
    return tampilkan_pesan(
        "Database pembeli belum ada",
        "Jalankan server pembeli (run.sh atau run.bat di folder utama proyek) satu kali "
        "agar database/sekejap.db dibuat, lalu muat ulang halaman ini.",
        "Muat ulang", request.path, 503,
    )


# ---------- login ----------

# @app.route menghubungkan alamat URL dengan fungsi di bawahnya.
@app.route("/")
def beranda():
    """Alamat utama langsung diarahkan ke halaman ringkasan."""
    return redirect(url_for("ringkasan"))


# methods=["GET", "POST"]: GET untuk membuka halaman, POST untuk mengirim form.
@app.route("/pengelola/login", methods=["GET", "POST"])
def login():
    """Menampilkan form login dan memeriksa username + password."""
    if session.get("pengelola") is not None:
        return redirect(url_for("ringkasan"))
    # request berisi data dari browser; request.form berisi isian <form>.
    if request.method == "POST":
        username = request.form.get("username", "")
        berhasil, pesan = akun.cek_login(username, request.form.get("password", ""))
        if berhasil:
            session["pengelola"] = username.strip()
            return redirect(url_for("ringkasan"))
        # flash() menyimpan pesan yang tampil satu kali di halaman.
        flash(pesan, "error")
    return render_template("login.html")


@app.route("/pengelola/logout")
def logout():
    """Menghapus data login pengelola lalu kembali ke halaman login."""
    session.pop("pengelola", None)
    flash("Kamu sudah keluar.", "sukses")
    return redirect(url_for("login"))


# ---------- ringkasan ----------

@app.route("/pengelola")
def ringkasan():
    """Halaman awal: angka penting hari ini, pesanan aktif, aktivitas terbaru, dan vendor."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    pesanan_hari_ini = laporan.ambil_pesanan_periode("hari-ini", "")
    daftar_vendor = vendor.daftar_vendor()
    return render_template(
        "ringkasan.html",
        statistik=vendor.hitung_statistik(daftar_vendor),
        hari_ini=laporan.ringkas_pesanan(pesanan_hari_ini),
        pesanan_aktif=pesanan.ambil_pesanan_aktif(),
        aktivitas_terbaru=aktivitas.ambil_aktivitas("", "")[:8],
        laporan_vendor=laporan.laporan_per_vendor(daftar_vendor, pesanan_hari_ini),
    )


# ---------- pesanan ----------

@app.route("/pengelola/pesanan")
def halaman_pesanan():
    """Pesanan aktif dan riwayat hari ini, bisa disaring per vendor."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    # request.args berisi data dari alamat URL, misalnya /pengelola/pesanan?vendor=E3
    kode_terpilih = request.args.get("vendor", "")
    semua_aktif = pesanan.ambil_pesanan_aktif()
    riwayat = pesanan.ambil_selesai_hari_ini()
    return render_template(
        "pesanan.html",
        daftar_vendor=vendor.daftar_vendor(),
        kode_terpilih=kode_terpilih,
        jumlah_per_vendor=pesanan.hitung_per_vendor(semua_aktif),
        jumlah_semua=len(semua_aktif),
        pesanan_aktif=pesanan.saring_per_vendor(semua_aktif, kode_terpilih),
        riwayat=pesanan.saring_per_vendor(riwayat, kode_terpilih),
        detik_refresh=config.DETIK_REFRESH_PESANAN,
    )


# <int:nomor> berarti bagian alamat ini harus angka, misalnya /pengelola/pesanan/detail/7 untuk P007.
@app.route("/pengelola/pesanan/detail/<int:nomor>")
def detail_pesanan(nomor):
    """Detail satu pesanan: isi pesanan, waktu-waktu penting, status WhatsApp, dan aktivitasnya."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    data_pesanan = pesanan.cari_pesanan(nomor)
    if data_pesanan is None:
        return tampilkan_pesan("Pesanan tidak ditemukan", "Pesanan ini tidak ada di arsip.",
                               "Kembali ke pesanan", url_for("halaman_pesanan"), 404)
    return render_template("pesanan_detail.html", pesanan=data_pesanan,
                           tautan_wa=whatsapp.tautan_manual(data_pesanan),
                           daftar_aktivitas=aktivitas.ambil_aktivitas_pesanan(data_pesanan["ref"]))


# ---------- aktivitas & laporan ----------

@app.route("/pengelola/aktivitas")
def halaman_aktivitas():
    """Semua aktivitas pembeli, pengelola, dan sistem; bisa disaring."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    kode_terpilih = request.args.get("vendor", "")
    pihak_terpilih = request.args.get("pihak", "")
    return render_template(
        "aktivitas.html",
        daftar_aktivitas=aktivitas.ambil_aktivitas(kode_terpilih, pihak_terpilih),
        daftar_vendor=vendor.daftar_vendor(),
        daftar_pihak=aktivitas.DAFTAR_PIHAK,
        kode_terpilih=kode_terpilih,
        pihak_terpilih=pihak_terpilih,
        detik_refresh=config.DETIK_REFRESH_PESANAN,
    )


@app.route("/pengelola/laporan")
def halaman_laporan():
    """Laporan pendapatan semua vendor dalam satu periode."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    periode = laporan.rapikan_periode(request.args.get("periode", ""))
    daftar_pesanan = laporan.ambil_pesanan_periode(periode, "")
    return render_template(
        "laporan.html",
        periode=periode,
        daftar_periode=laporan.PERIODE,
        total=laporan.ringkas_pesanan(daftar_pesanan),
        laporan_vendor=laporan.laporan_per_vendor(vendor.daftar_vendor(), daftar_pesanan),
        terlaris=laporan.menu_terlaris(daftar_pesanan),
        per_tanggal=laporan.laporan_per_tanggal(daftar_pesanan),
    )


# ---------- vendor ----------

@app.route("/pengelola/vendor")
def halaman_vendor():
    """Daftar semua vendor beserta status dan jumlah menunya."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    return render_template("vendor.html", daftar_vendor=vendor.daftar_vendor())


@app.route("/pengelola/vendor/baru", methods=["GET", "POST"])
def vendor_baru():
    """Form untuk menambah vendor baru."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    isian = {}
    if request.method == "POST":
        berhasil, pesan = vendor.tambah_vendor(request.form)
        flash(pesan, jenis_pesan(berhasil))
        if berhasil:
            kode_baru = request.form.get("kode", "").strip().upper()
            return redirect(url_for("detail_vendor", kode_vendor=kode_baru))
        isian = request.form  # isian dikembalikan ke form supaya tidak perlu mengetik ulang
    return render_template("vendor_baru.html", isian=isian, daftar_gambar=daftar_gambar())


def tampilkan_vendor_tidak_ada(kode_vendor):
    """Halaman yang tampil jika kode vendor di alamat tidak ada."""
    return tampilkan_pesan("Vendor tidak ditemukan", f"Tidak ada vendor dengan kode {kode_vendor}.",
                           "Kembali ke daftar vendor", url_for("halaman_vendor"), 404)


def tampilkan_menu_vendor(kode_vendor, isian_menu):
    """Menampilkan tab Menu satu vendor: form tambah menu dan daftar menunya."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    data_vendor = vendor.cari_vendor(kode_vendor)
    if data_vendor is None:
        return tampilkan_vendor_tidak_ada(kode_vendor)
    return render_template(
        "vendor_menu.html",
        vendor=data_vendor,
        halaman_aktif="menu",
        daftar_menu=menu.ambil_menu(kode_vendor),
        daftar_gambar=daftar_gambar(),
        isian_menu=isian_menu,
    )


# <kode_vendor> di alamat menjadi parameter fungsi, misalnya /pengelola/vendor/E3
@app.route("/pengelola/vendor/<kode_vendor>")
def detail_vendor(kode_vendor):
    """Halaman satu vendor, dibuka di tab Menu."""
    return tampilkan_menu_vendor(kode_vendor, {})


@app.route("/pengelola/vendor/<kode_vendor>/informasi", methods=["GET", "POST"])
def informasi_vendor(kode_vendor):
    """Tab Informasi vendor: mengubah nama, deskripsi, nomor WhatsApp, dan gambar vendor."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    data_vendor = vendor.cari_vendor(kode_vendor)
    if data_vendor is None:
        return tampilkan_vendor_tidak_ada(kode_vendor)
    isian = {}
    if request.method == "POST":
        berhasil, pesan = vendor.ubah_vendor(kode_vendor, request.form)
        flash(pesan, jenis_pesan(berhasil))
        if berhasil:
            return redirect(url_for("informasi_vendor", kode_vendor=kode_vendor))
        isian = request.form
    return render_template("vendor_informasi.html", vendor=data_vendor, halaman_aktif="informasi",
                           isian=isian, daftar_gambar=daftar_gambar())


@app.route("/pengelola/vendor/<kode_vendor>/laporan")
def laporan_vendor(kode_vendor):
    """Tab "Pendapatan & pesanan" satu vendor: ringkasan, menu terlaris, dan riwayat pesanan."""
    if not data_helper.database_tersedia():
        return tampilkan_database_belum_ada()
    data_vendor = vendor.cari_vendor(kode_vendor)
    if data_vendor is None:
        return tampilkan_vendor_tidak_ada(kode_vendor)
    periode = laporan.rapikan_periode(request.args.get("periode", ""))
    daftar_pesanan = laporan.ambil_pesanan_periode(periode, kode_vendor)
    return render_template(
        "vendor_laporan.html",
        vendor=data_vendor,
        halaman_aktif="laporan",
        periode=periode,
        daftar_periode=laporan.PERIODE,
        ringkasan=laporan.ringkas_pesanan(daftar_pesanan),
        terlaris=laporan.menu_terlaris(daftar_pesanan),
        per_tanggal=laporan.laporan_per_tanggal(daftar_pesanan),
        daftar_pesanan=daftar_pesanan,
    )


@app.route("/pengelola/vendor/<kode_vendor>/buka-tutup", methods=["POST"])
def buka_tutup_vendor(kode_vendor):
    """Membuka atau menutup vendor, lalu kembali ke halaman asal tombolnya."""
    berhasil, pesan = vendor.ganti_status_buka(kode_vendor)
    flash(pesan, jenis_pesan(berhasil))
    kembali = request.form.get("kembali", "")
    if kembali == "daftar":
        return redirect(url_for("halaman_vendor"))
    if kembali == "informasi":
        return redirect(url_for("informasi_vendor", kode_vendor=kode_vendor))
    if kembali == "laporan":
        return redirect(url_for("laporan_vendor", kode_vendor=kode_vendor))
    return redirect(url_for("detail_vendor", kode_vendor=kode_vendor))


def proses_aksi_menu(kode_vendor, isian):
    """Menjalankan aksi menu sesuai tombol yang ditekan."""
    aksi = isian.get("aksi", "")
    if aksi == "tambah":
        return menu.tambah_menu(kode_vendor, isian)
    if aksi == "ubah":
        return menu.ubah_menu(kode_vendor, isian)
    if aksi == "ketersediaan":
        return menu.ganti_ketersediaan(kode_vendor, isian)
    if aksi == "hapus":
        return menu.hapus_menu(kode_vendor, isian)
    return False, "Aksi tidak dikenal."


@app.route("/pengelola/vendor/<kode_vendor>/menu", methods=["POST"])
def aksi_menu(kode_vendor):
    """Menambah, mengubah, menandai habis, atau menghapus menu milik satu vendor."""
    if vendor.cari_vendor(kode_vendor) is None:
        return tampilkan_vendor_tidak_ada(kode_vendor)
    berhasil, pesan = proses_aksi_menu(kode_vendor, request.form)
    flash(pesan, jenis_pesan(berhasil))
    if not berhasil and request.form.get("aksi") == "tambah":
        return tampilkan_menu_vendor(kode_vendor, request.form)  # isian form tambah tidak hilang
    return redirect(url_for("detail_vendor", kode_vendor=kode_vendor))


# ---------- gambar ----------

@app.route("/gambar/<nama_file>")
def gambar(nama_file):
    """Mengirim foto menu dari folder frontend/assets/img milik tampilan pembeli."""
    # send_from_directory() mengirim file dari satu folder saja, jadi aman dari alamat aneh.
    return send_from_directory(config.FOLDER_GAMBAR, nama_file)


# ---------- halaman error ----------

# errorhandler(404) dipanggil Flask jika alamat yang dibuka tidak ada.
@app.errorhandler(404)
def halaman_tidak_ada(galat):
    """Halaman ramah untuk alamat yang tidak ada."""
    return tampilkan_pesan("Halaman tidak ditemukan", "Alamat yang kamu buka tidak ada.",
                           "Kembali ke ringkasan", url_for("ringkasan"), 404)


# errorhandler(405) dipanggil jika alamat khusus form (POST) dibuka langsung lewat URL.
@app.errorhandler(405)
def metode_tidak_diizinkan(galat):
    """Arahkan kembali ke halaman utama jika alamat form dibuka langsung."""
    return redirect(url_for("ringkasan"))


# Bagian ini hanya berjalan jika file dijalankan langsung dengan "python app.py".
if __name__ == "__main__":
    arsip.pasang_pencatat()  # pasang pencatat aktivitas sejak awal jika database sudah ada
    print(f"[Sekejap] Panel pengelola: http://127.0.0.1:{config.PORT}/pengelola/login")
    app.run(host="127.0.0.1", port=config.PORT, debug=config.MODE_DEBUG)
