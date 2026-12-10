# Panel pengelola Sekejap

Bagian **backend pengelola** dari Sekejap (folder `backend/pengelola`). Isinya satu website untuk
**pengelola kantin** yang mengatur semua hal yang dilihat pembeli: vendor, menu, harga, gambar, stok,
buka/tutup warung, dan **nomor WhatsApp vendor**. Dari panel yang sama pengelola juga memantau pesanan
semua vendor, melihat **semua aktivitas** pembeli yang tercatat otomatis, mengecek **WhatsApp yang
dikirim ke vendor**, dan membaca **laporan pendapatan** setiap vendor.

**Vendor tidak membuka website.** Setiap pesanan yang sudah dibayar dikirim ke **WhatsApp vendor**
oleh server pembeli, lengkap dengan **kode verifikasi**, nama pembeli, isi pesanan, dan jam ambil.
Saat pembeli datang, vendor mencocokkan kode di HP pembeli dengan kode di WhatsApp.
Lihat bagian [WhatsApp ke vendor](#whatsapp-ke-vendor).

Dibuat dengan **Python + Flask** dan template **Jinja2**, dengan gaya tenang tanpa animasi.
Panel ini khusus **laptop** (lebar layar minimal 1180px).

## Fitur

| Halaman | Yang bisa dilakukan |
| --- | --- |
| Login | Satu akun pengelola (username + password), disimpan di `session` Flask |
| Ringkasan | Vendor buka, menu tersedia, pesanan aktif, pendapatan hari ini, tabel pesanan aktif (dengan status WhatsApp), **aktivitas terbaru**, dan pendapatan hari ini **setiap vendor** |
| Pesanan | Pesanan aktif semua vendor (bisa disaring per vendor) beserta status WhatsApp-nya, dan daftar **Selesai hari ini** (jam ambil, jam kode dibuka, jam selesai). Halaman memuat ulang dirinya tiap 30 detik |
| Detail pesanan | Isi pesanan, catatan, tanggal pesan, jam ambil, jam dibayar/kode dibuat/kode dibuka/selesai, nomor transaksi QRIS, kartu **WhatsApp ke vendor** (terkirim/gagal + alasannya, **isi pesan yang dikirim**, tautan kirim manual), dan **riwayat aktivitas** pesanan itu dari awal sampai selesai |
| Aktivitas | Semua kejadian dari **pembeli** (pesan, bayar, isi nama, buka kode), **pengelola** (ubah vendor/menu), dan **sistem** (WhatsApp ke vendor, batal, selesai otomatis). Bisa disaring per vendor dan per pihak, setiap baris tertaut ke vendor dan pesanannya |
| Laporan pendapatan | Pendapatan, jumlah pesanan, rata-rata, dan batal untuk **hari ini, 7 hari, 30 hari, atau semua**; tabel per vendor, per tanggal, dan menu terlaris |
| Vendor & menu | Daftar semua vendor (dengan nomor WhatsApp), tombol buka/tutup, **tambah vendor baru** |
| Vendor, tab **Menu** | **Tambah menu**, ubah nama/harga/gambar, tandai habis/tersedia, hapus menu |
| Vendor, tab **Pendapatan & pesanan** | Ringkasan pendapatan vendor itu, pendapatan per tanggal, menu terlaris, dan **riwayat pesanan** (tanggal pesan, pemesan, isi + catatan, jam ambil, jam selesai, status) |
| Vendor, tab **Informasi vendor** | Ubah nama, deskripsi, **nomor WhatsApp asli vendor**, dan gambar vendor |

Setiap perubahan **langsung tampil di website pembeli** tanpa menyalakan ulang server,
dan **tetap ada** setelah server pembeli dinyalakan ulang.

## WhatsApp ke vendor

Pesan WhatsApp dikirim oleh **server pembeli** (`backend/app/pengguna/whatsapp.py`, dibuat di branch
`user-backend-wa` dengan persetujuan Bimo), tepat setelah pembeli selesai membayar dan mengisi nama.
Contoh pesan yang diterima vendor (teks di antara tanda `*` tampil **tebal** di WhatsApp):

```text
*Pesanan baru Sekejap*
Kode verifikasi: *K7P3*
Atas nama: Budi

1x 10 sate ayam
2x 10 sate kambing

Diambil jam: *12:30*
Catatan: tanpa sambal
Total: Rp46.000 (sudah dibayar lewat QRIS)

Serahkan pesanan jika kode di HP pembeli sama dengan kode di atas.
```

Alur satu pesanan:

1. Pembeli memesan, membayar lewat QRIS, lalu mengisi nama. Server pembeli membuat **kode verifikasi**
   (disembunyikan dari pembeli) dan mengirim pesan di atas ke nomor WhatsApp vendor.
   Di panel, pesanan berstatus **Menunggu diambil**.
2. Pada jam ambil, pembeli datang ke vendor dan menekan tombol buka kode di HP-nya
   (status **Sedang diambil**). Vendor menyerahkan pesanan jika kodenya sama dengan kode di WhatsApp.
3. 30 detik setelah kode dibuka, server pembeli menghapus pesanannya. Panel mencatatnya **Selesai**.

Tugas panel pengelola dalam alur ini:

- **Menyimpan nomor WhatsApp asli vendor** (tab **Informasi vendor**). Nomornya disimpan di kolom
  `vendors.whatsapp` di `database/sekejap.db`. File database itu tidak ikut ke git, jadi nomor asli
  tidak pernah masuk repository. `database/vendors.json` (ikut ke git) tetap berisi `"whatsapp": ""`.
- **Menampilkan hasilnya.** Server pembeli menulis hasil pengiriman di kolom `wa_status`, `wa_info`,
  `wa_message`, dan `wa_sent_at` tabel `orders`. Trigger `catat_whatsapp` (lihat `logika/arsip.py`)
  menyalinnya ke arsip, jadi status WhatsApp tampil di daftar pesanan, detail pesanan, dan Aktivitas.
- **Cadangan kirim manual.** Jika pengiriman gagal (nomor belum diisi, token salah, kuota habis,
  internet mati), detail pesanan menampilkan alasannya dan tombol **Kirim manual lewat WhatsApp**
  (tautan `wa.me` yang membuka WhatsApp dengan isi pesan yang sama).

| Status WhatsApp | Artinya |
| --- | --- |
| WA terkirim | Fonnte menerima pesan untuk nomor vendor |
| WA gagal | Fonnte menolak atau tidak bisa dihubungi; alasannya tampil di detail pesanan |
| WA: nomor vendor kosong | Nomor WhatsApp vendor belum diisi di tab Informasi vendor |
| WA otomatis belum aktif | Token Fonnte belum diisi di `backend/.env` |

Jika server pembeli belum memakai branch `user-backend-wa`, panel tetap berjalan seperti biasa,
hanya saja kartu WhatsApp di detail pesanan menulis "Belum ada kabar".

### Menyiapkan Fonnte (sekali saja)

1. Daftar di <https://fonnte.com>, lalu masuk ke dashboard.
2. Buka menu **Device**, tekan **Add device**, isi nama (misalnya "Sekejap") dan nomor WhatsApp
   **pengirim**. Pakai nomor yang berbeda dari nomor vendor, misalnya nomor milik pengelola.
3. Tekan **Connect**. Di HP pengirim buka WhatsApp, pilih **Perangkat tertaut**, **Tautkan perangkat**,
   lalu pindai kode QR yang muncul. Tunggu sampai device berstatus *connected*.
4. Tekan **Token** pada device itu dan salin tokennya.
5. Buka file `backend/.env` milik server pembeli (dibuat otomatis dari `backend/.env.example` oleh
   `run.sh` / `run.bat`), tambahkan baris `FONNTE_TOKEN=token-yang-disalin`, simpan, lalu nyalakan
   ulang server pembeli. Token dibaca dengan `os.getenv()`, tidak pernah ditulis di kode.
6. Di panel, buka **Vendor & menu**, pilih vendor, buka tab **Informasi vendor**, isi
   **Nomor WhatsApp vendor** (misalnya `081234567890`), lalu tekan **Simpan informasi**.
7. Coba kirim pesan uji dari folder `backend` (Windows: `.venv\Scripts\python`):

   ```bash
   cd backend
   .venv/bin/python -m app.pengguna.whatsapp E3
   ```

   Hasilnya `OK - Terkirim ke 6281234567890` dan pesan uji masuk ke WhatsApp vendor.

Saat README ini ditulis, paket gratis Fonnte cukup untuk demo: sekitar 1.000 pesan per bulan,
hanya teks, dan ada tanda kecil dari Fonnte di akhir pesan. Cek batas terbarunya di situs Fonnte.

## Akun pengelola dan file .env

Untuk demo, akun pengelola bawaannya **`admin`** dengan password **`sekejap123`**.
Untuk dipakai sungguhan, isi nilainya di file `backend/pengelola/.env` (salinan `.env.example`,
tidak ikut ke git). `config.py` membacanya dengan `load_dotenv()` lalu `os.environ.get()`,
jadi password tidak pernah ditulis di kode.

| Variabel | Isi | Bawaan |
| --- | --- | --- |
| `SEKEJAP_USERNAME` | username pengelola | `admin` |
| `SEKEJAP_PASSWORD` | password pengelola | `sekejap123` |
| `SEKEJAP_SECRET_KEY` | kunci rahasia untuk mengamankan session login | teks demo |

Token Fonnte **bukan** di sini, tetapi di `backend/.env` milik server pembeli (lihat bagian di atas).

## Hubungan dengan backend pengguna

```text
Pembeli (browser)                  Pengelola (laptop)                 Vendor (HP)
      │                                   │                               ▲
      ▼                                   ▼  /pengelola/...               │ WhatsApp (Fonnte)
backend/app  ◄──────────────────  backend/pengelola                       │
FastAPI, port 8000                 Flask, port 5000                       │
  • menampilkan vendor & menu        • MEMBACA pesanan dari database yang sama
  • membuat pesanan                  • mengubah vendor & menu di database
  • memeriksa bukti bayar QRIS         DAN di database/vendors.json
  • membuat kode verifikasi          • menyimpan nomor WhatsApp asli vendor
  • mengirim pesanan ke WhatsApp ────────────────────────────────────────┘
    vendor (pengguna/whatsapp.py)    • memasang TRIGGER di database itu, supaya
  • menyimpan ke database/sekejap.db   setiap langkah pesanan (dan hasil WhatsApp)
                                       tercatat di tabel arsip_pesanan dan aktivitas
```

Panel ini memakai database SQLite milik server pembeli (`database/sekejap.db`, dibuat saat server
pembeli pertama kali dijalankan):

- **Pesanan dan aktivitas** dicatat oleh **trigger database** (lihat `logika/arsip.py`). Trigger adalah
  perintah SQL yang dijalankan SQLite sendiri setiap kali tabel `orders` berubah, jadi kejadian di
  website pembeli tercatat **langsung**, walaupun panel ini sedang tidak dibuka, dan kode server pembeli
  tidak perlu diubah untuk mencatatnya. Panel memasang tiga tabel tambahan di `sekejap.db`:
  - `arsip_pesanan` dan `arsip_item`: salinan setiap pesanan. Server pembeli menghapus pesanan
    30 detik setelah kodenya dibuka, tetapi salinannya tetap ada untuk riwayat dan laporan.
    Status dan isi pesan WhatsApp ke vendor juga disimpan di sini.
  - `aktivitas`: satu baris untuk setiap kejadian (waktu, jenis, vendor, nomor pesanan).
  Pesanan yang sudah ada sebelum trigger dipasang ikut disalin satu kali.
- Setiap pesanan dikenali dari **token**-nya (kolom `token` di tabel `orders`). Token itu kunci pembeli
  untuk membuka pesanannya, jadi tidak pernah ditampilkan. Panel memakai **nomor arsip**
  (P001, P002, ...), misalnya `/pengelola/pesanan/detail/1`.
- **Vendor dan menu** diubah di dua tempat: database (supaya langsung terlihat pembeli) dan
  `database/vendors.json` (karena server pembeli menyalin isi file itu ke database setiap kali dinyalakan).
  Pengecualian: **nomor WhatsApp** hanya disimpan di database. Server pembeli versi `user-backend-wa`
  tidak menimpa nomor itu saat `"whatsapp"` di `vendors.json` kosong.

Aturan supaya website pembeli tetap rapi:

- Vendor baru dibuat dalam keadaan **tutup**. Vendor tanpa menu tidak bisa dibuka, dan menu
  terakhir dari vendor yang sedang buka tidak bisa dihapus.
- Menu yang dihapus hanya **disembunyikan** (`is_active = 0`), supaya riwayat pesanan lama tetap
  aman. Nama yang sama boleh ditambahkan lagi nanti.
- Kode vendor (misalnya `E3`) tidak bisa diubah karena dipakai sebagai kunci data.
- Gambar dipilih dari foto `.webp` di `frontend/assets/img` dan ilustrasi bawaan tampilan pembeli.
  Untuk menambah foto baru, simpan file `.webp` di folder itu **dan** daftarkan namanya di
  `frontend/js/art.js` supaya tampil juga di website pembeli.
- Pesanan dianggap **dibayar** setelah screenshot bukti bayar QRIS lolos pemeriksaan otomatis
  di server pembeli. **Pendapatan** dihitung dari pesanan yang sudah dibayar, menurut tanggal pesannya.
  Pesanan yang tidak dibayar sampai batas waktu dihitung **Batal**.

## Isi folder

```text
backend/pengelola/
├── app.py                    # membuat app Flask dan mendaftarkan semua route
├── config.py                 # lokasi file, akun pengelola, port, zona waktu, batas isian
├── requirements.txt          # Flask, python-dotenv (membaca .env), tzdata (zona waktu di Windows)
├── .env.example              # contoh isi file .env (password pengelola); salin menjadi .env
├── .gitignore                # supaya file .env tidak ikut ke git
├── run_pengelola.sh          # menjalankan server pengelola (macOS / Linux)
├── run_pengelola.bat         # menjalankan server pengelola (Windows)
├── desain/
│   └── desain_pengelola.md   # design tokens + wireframe panel pengelola
├── logika/
│   ├── data_helper.py        # baca/tulis JSON, ambil_data(), ubah_data(), jalankan_skrip()
│   ├── bantuan.py            # format rupiah, waktu WIB, format tanggal, daftar gambar
│   ├── akun.py               # login pengelola
│   ├── arsip.py              # tabel arsip + TRIGGER pencatat aktivitas dan WhatsApp, catat_aktivitas()
│   ├── pesanan.py            # pesanan aktif, detail, status pesanan, riwayat
│   ├── whatsapp.py           # merapikan nomor WA vendor, tautan kirim manual wa.me
│   ├── aktivitas.py          # membaca aktivitas dan mengubahnya menjadi kalimat
│   ├── laporan.py            # pendapatan per periode, per vendor, per tanggal, menu terlaris
│   ├── vendor.py             # daftar vendor, tambah/ubah vendor (termasuk nomor WA), buka/tutup
│   └── menu.py               # tambah/ubah/hapus menu, habis/tersedia
├── templates/
│   ├── base.html             # kerangka: sidebar kiri + judul halaman
│   ├── login.html
│   ├── ringkasan.html
│   ├── pesanan.html
│   ├── pesanan_detail.html   # detail satu pesanan, kartu WhatsApp ke vendor, riwayat aktivitasnya
│   ├── aktivitas.html        # semua aktivitas, bisa disaring
│   ├── laporan.html          # laporan pendapatan semua vendor
│   ├── vendor.html           # daftar vendor
│   ├── vendor_baru.html      # form tambah vendor
│   ├── vendor_kerangka.html  # judul vendor + tab Menu | Pendapatan & pesanan | Informasi vendor
│   ├── vendor_menu.html      # tab Menu
│   ├── vendor_laporan.html   # tab Pendapatan & pesanan
│   ├── vendor_informasi.html # tab Informasi vendor (termasuk nomor WhatsApp)
│   ├── _aktivitas.html       # potongan: kalimat satu aktivitas
│   ├── _pilih_periode.html   # potongan: tombol Hari ini | 7 hari | 30 hari | Semua
│   ├── _per_tanggal.html     # potongan: tabel pendapatan per tanggal
│   ├── _gambar.html          # potongan: gambar kecil menu/vendor
│   ├── _pilih_gambar.html    # potongan: pilihan gambar berbentuk kotak
│   └── pesan.html            # halaman pesan khusus (404, database belum ada)
└── static/css/
    └── style.css             # CSS dengan CSS variables dari desain
```

## Halaman dan route

| Method | Alamat | Fungsi di `app.py` |
| --- | --- | --- |
| GET/POST | `/pengelola/login` | `login()` |
| GET | `/pengelola/logout` | `logout()` |
| GET | `/pengelola` | `ringkasan()` |
| GET | `/pengelola/pesanan?vendor=E3` | `halaman_pesanan()` |
| GET | `/pengelola/pesanan/detail/<nomor>` | `detail_pesanan()` (misalnya `/detail/7` untuk P007) |
| GET | `/pengelola/aktivitas?vendor=E3&pihak=Pembeli` | `halaman_aktivitas()` |
| GET | `/pengelola/laporan?periode=7-hari` | `halaman_laporan()` |
| GET | `/pengelola/vendor` | `halaman_vendor()` |
| GET/POST | `/pengelola/vendor/baru` | `vendor_baru()` |
| GET | `/pengelola/vendor/<kode>` | `detail_vendor()` (tab Menu) |
| GET | `/pengelola/vendor/<kode>/laporan?periode=hari-ini` | `laporan_vendor()` (tab Pendapatan & pesanan) |
| GET/POST | `/pengelola/vendor/<kode>/informasi` | `informasi_vendor()` |
| POST | `/pengelola/vendor/<kode>/buka-tutup` | `buka_tutup_vendor()` |
| POST | `/pengelola/vendor/<kode>/menu` | `aksi_menu()` (tambah, ubah, ketersediaan, hapus) |
| GET | `/gambar/<nama_file>` | `gambar()` (foto menu dari `frontend/assets/img`) |

Semua halaman kecuali halaman login hanya bisa dibuka setelah masuk (`@app.before_request`).
Sebelum itu, `@app.before_request` yang lain memastikan trigger pencatat sudah terpasang.

## Menjalankan

Butuh Python 3.10 atau lebih baru. Jalankan **dua server** di dua jendela terminal:

| Terminal | Perintah (dari folder utama proyek) | Hasil |
| --- | --- | --- |
| 1. Server pembeli (backend pengguna) | Windows: `run.bat` · macOS/Linux: `./run.sh` | <http://127.0.0.1:8000> |
| 2. Server pengelola (bagian ini) | Windows: `backend\pengelola\run_pengelola.bat` · macOS/Linux: `sh backend/pengelola/run_pengelola.sh` | <http://127.0.0.1:5000/pengelola/login> |

`run_pengelola` membuat virtual environment sendiri (`backend/pengelola/.venv`), memasang
`requirements.txt`, menyalin `.env.example` menjadi `.env` jika belum ada, lalu menjalankan `python app.py`.
Server pembeli sebaiknya dinyalakan dulu supaya `database/sekejap.db` sudah ada; jika belum,
panel menampilkan halaman "Database pembeli belum ada" dan pencatat terpasang otomatis begitu
database dibuat.

Manual, tanpa skrip:

```bash
cd backend/pengelola
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Masuk di <http://127.0.0.1:5000/pengelola/login> dengan `admin` / `sekejap123`.

## Skenario tes manual

1. Buka panel tanpa login → diarahkan ke halaman login. Coba password salah → "Username atau password salah."
2. Masuk dengan `admin` / `sekejap123` → halaman **Ringkasan**.
3. **Tambah vendor**: Vendor & menu → **+ Tambah vendor**. Coba kode `12` → error. Isi kode `C2`,
   nama "Bakso Pak Kumis", pilih gambar → tersimpan dalam keadaan **Tutup**.
4. Tekan **Buka vendor** sebelum ada menu → "Tambahkan minimal satu menu sebelum membuka vendor."
5. Di tab **Menu**, tambah "Bakso urat" dengan harga `abc` → error, isian tidak hilang. Ubah harga
   menjadi `15.000` → tersimpan.
6. Tekan **Buka vendor**, lalu buka <http://127.0.0.1:8000>: **Bakso Pak Kumis** muncul di website pembeli.
7. Di tab **Informasi vendor**, ganti nama atau gambar → muat ulang website pembeli, ikut berubah.
8. Buka **Sate Pacil**: ubah harga satu menu, tandai satu menu **Habis**, ganti nama satu menu,
   lalu hapus satu menu. Semua langsung terlihat di website pembeli.
9. **Nomor WhatsApp**: di tab **Informasi vendor** Sate Pacil isi nomor WhatsApp vendor, lalu simpan.
   Periksa `database/vendors.json`: nomor itu **tidak** ada di sana. Nyalakan ulang server pembeli:
   nomornya tetap ada di panel.
10. Di website pembeli pesan 2× "10 sate ayam" di Sate Pacil, unggah bukti bayar QRIS, isi nama "Budi".
    Beberapa detik kemudian WhatsApp vendor menerima pesan berisi kode verifikasi, nama Budi, isi pesanan,
    jam ambil, dan total (butuh token Fonnte di `backend/.env`).
11. Di panel buka **Pesanan**: pesanan Budi berstatus **Menunggu diambil** dengan label **WA terkirim**.
    Klik nomornya → kartu **WhatsApp ke vendor** menampilkan jam kirim dan isi pesan yang sama persis.
12. Di website pembeli tekan tombol buka kode → status pesanan di panel menjadi **Sedang diambil**.
    30 detik kemudian pesanan pindah ke **Selesai hari ini**.
13. Buka **Aktivitas**: "Budi membuat pesanan", "membayar lewat QRIS", "mengisi nama pemesan",
    "Sistem mengirim pesanan ke WhatsApp vendor", "Budi membuka kode verifikasi", dan
    "Sistem menyelesaikan pesanan" tercatat lengkap.
14. Kosongkan nomor WhatsApp vendor, lalu buat pesanan baru sampai mengisi nama → label **WA: nomor
    vendor kosong**, dan detail pesanan menampilkan alasannya. Isi nomornya lagi, lalu tekan
    **Kirim manual lewat WhatsApp** → WhatsApp terbuka dengan isi pesan yang sudah terisi.
15. Buat satu pesanan lagi tetapi **jangan dibayar**. Pesanan itu tidak masuk Pesanan aktif, tetapi
    tercatat di Aktivitas, dan setelah 15 menit dihitung **Batal** di laporan.
16. Buka **Laporan pendapatan** dan tab **Pendapatan & pesanan** di Sate Pacil: pendapatan sama dengan
    total pesanan yang sudah dibayar. Coba tombol **7 hari terakhir** dan **Semua**.
17. Nyalakan ulang server pembeli → semua perubahan vendor dan menu tetap ada, riwayat dan aktivitas juga.
18. Tekan **Keluar** → kembali ke halaman login.

## Yang perlu dipahami untuk presentasi

- **Fungsi yang mengembalikan dua nilai (tuple).** Hampir semua aksi, misalnya `cek_login()`,
  `tambah_vendor()`, dan `tambah_menu()`, mengembalikan `(berhasil, pesan)`. `app.py` cukup
  menampilkan pesan itu dengan `flash()`.
- **List dan dict.** Vendor, menu, dan pesanan diubah menjadi dict (`{"kode": "E3", "nama": "Sate Pacil", ...}`),
  lalu dikumpulkan di list. Template Jinja2 membacanya dengan `{% for data in daftar_vendor %}`.
- **Membaca/menulis file JSON.** `baca_json()` dan `tulis_json()` di `data_helper.py` memakai modul
  `json`. Jika file belum ada, `baca_json()` mengembalikan nilai awal sehingga program tidak error.
- **Validasi input dengan method string.** `strip()`, `isdigit()`, `isalpha()`, `upper()`,
  `replace()`, `lower()`, dan `len()` dipakai untuk memeriksa kode vendor, harga, nama menu, dan
  nomor WhatsApp sebelum data disimpan. `rapikan_nomor()` mengubah `0812-3456-7890` menjadi
  `6281234567890` dengan perulangan `for` dan `isdigit()`.
- **Route Flask.** `@app.route` menghubungkan alamat dengan fungsi, `request.form` mengambil isian
  form, `session` mengingat pengelola yang login, `redirect()` + `flash()` memindahkan halaman
  sambil membawa pesan, `@app.before_request` mewajibkan login di semua halaman.
- **Status pesanan ditentukan dengan if.** `tentukan_status()` di `pesanan.py` membaca status dari
  server pembeli: `submitted` menjadi "Menunggu diambil", `revealed` menjadi "Sedang diambil", dan
  pesanan yang sudah dihapus server pembeli (`waktu_selesai` terisi) menjadi "Selesai".
- **Template Jinja2.** `base.html` adalah kerangka; halaman lain memakai `{% extends %}` dan
  mengisi `{% block %}`. Potongan yang dipakai berulang (`_gambar.html`) dimasukkan dengan `{% include %}`.
- **Mengelompokkan data dengan dict.** Laporan memakai dict sebagai "penghitung": `hitung_per_vendor()`
  menghitung pesanan tiap vendor, `kelompokkan_per_tanggal()` mengumpulkan pesanan per tanggal, dan
  `hitung_menu_terjual()` menjumlahkan porsi tiap menu (kuncinya tuple `(vendor, menu)`), lalu
  `list.sort(reverse=True)` mengurutkan menu terlaris.
- **Satu-satunya hal baru: SQL sederhana.** Data pembeli tersimpan di database SQLite, jadi
  `data_helper.py` memakai modul bawaan `sqlite3` dengan perintah `SELECT`, `INSERT`, dan `UPDATE`.
  Semua perintah SQL ditulis sebagai teks di bagian atas file `logika/`.
- **Trigger.** Di `arsip.py` ada perintah `CREATE TRIGGER ... AFTER INSERT ON orders BEGIN ... END`.
  Artinya: "setiap kali server pembeli menambah pesanan, salin pesanan itu ke arsip dan tulis satu
  aktivitas". Trigger `catat_whatsapp` bekerja dengan cara yang sama untuk hasil WhatsApp. Trigger itu
  hanya dipasang jika tabel `orders` sudah punya kolom `wa_status`; `kolom_ada()` memeriksanya dengan
  `PRAGMA table_info(orders)` dan perulangan `for`.
- **Rahasia tidak masuk git.** Password dibaca dari environment variable dengan `os.environ.get()`
  (isinya di file `.env`), token Fonnte ada di `backend/.env` milik server pembeli, dan nomor WhatsApp
  asli hanya ada di database lokal. File `.env` dan database tercantum di `.gitignore`.
