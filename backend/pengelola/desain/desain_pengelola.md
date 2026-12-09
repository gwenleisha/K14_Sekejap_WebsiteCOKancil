# Desain panel pengelola

Desain asli Sekejap hanya mencakup sisi pembeli (folder `frontend/`).
Dokumen ini menjelaskan tampilan **panel pengelola**: satu website untuk mengatur vendor, menu,
dan pesanan kantin, melihat aktivitas pembeli, serta membaca laporan pendapatan.
Vendor tidak punya halaman web: pesanan dikirim ke WhatsApp vendor oleh server pembeli, lengkap
dengan kode verifikasi. Panel hanya menyimpan nomor WhatsApp vendor dan menampilkan hasil pengirimannya.

Arah desainnya:

- **Khusus laptop.** Lebar minimal 1180 px, diuji di 1366 × 768 dan 1440 × 900. Tidak ada tampilan HP.
- **Profesional dan tenang.** Tata letak aplikasi kerja: menu samping (sidebar) di kiri, tabel dan
  form di kanan. Tidak ada animasi, transisi, atau efek bergerak; hanya perubahan warna saat
  kursor di atas tombol.
- **Tetap terasa Sekejap.** Warna cokelat dan oranye serta huruf Fraunces diambil dari desain
  pembeli, tetapi dipakai secukupnya (logo, tombol utama, label penting).

---

## 1. Design tokens

Semua token di bawah ini menjadi CSS variables di `static/css/style.css`.

### Warna

| Variabel CSS | Nilai | Dipakai untuk |
| --- | --- | --- |
| `--latar` | `#F6F3EE` | latar halaman |
| `--permukaan` | `#FFFFFF` | latar kartu, tabel, input |
| `--permukaan-2` | `#FBF8F3` | kepala tabel, kotak info |
| `--garis` | `#E6DED1` | garis antarbaris, border kartu |
| `--garis-input` | `#D6CBB9` | border input dan tombol putih |
| `--teks` | `#2B2118` | teks utama |
| `--redup` | `#7A6A58` | teks keterangan |
| `--utama` | `#6B4423` | cokelat Sekejap: tombol utama, tautan, tab aktif |
| `--aksen` | `#E0783A` | oranye Sekejap: titik di logo menu samping |
| `--sidebar` | `#2E2117` | latar menu samping |
| `--hijau`, `--hijau-latar` | `#36611F`, `#E6F0DA` | label Buka / Tersedia, pesan berhasil |
| `--oranye` | `#9A4A16` | tulisan catatan pembeli |
| `--abu`, `--abu-latar` | `#6B5F51`, `#EFEAE2` | label Tutup / Habis |
| `--merah`, `--merah-latar` | `#A1281D`, `#FBE6E3` | tombol Hapus, pesan gagal, label Batal |
| `--biru`, `--biru-latar` | `#2F5C85`, `#E4EDF6` | label Dibayar dan pihak Pembeli |

### Huruf

| Variabel | Nilai | Dipakai untuk |
| --- | --- | --- |
| `--font-merek` | `Fraunces` 700 | logo "Sekejap" saja |
| `--font` | `Figtree` 400/500/600/700 | semua teks, tabel, tombol, form |

Ukuran: teks biasa 14,5 px, judul halaman 24 px, judul kartu 15 px, kepala tabel 12 px huruf kapital.

### Ukuran dan bentuk

| Variabel | Nilai | Keterangan |
| --- | --- | --- |
| `--lebar-sidebar` | `232px` | lebar menu samping |
| `--radius` | `10px` | kartu |
| `--radius-kecil` | `7px` | tombol, input, gambar kecil |
| `--bayangan` | `0 1px 2px rgba(43,33,24,.06)` | bayangan kartu (sangat tipis) |

### Komponen

- **Sidebar** `.sidebar`: logo, lima menu (Ringkasan, Pesanan, Aktivitas, Laporan pendapatan,
  Vendor & menu), lalu di bawah:
  tautan website pembeli, nama pengelola, tombol Keluar. Menu aktif diberi latar oranye transparan.
- **Kepala halaman** `.kepala-halaman`: jejak halaman (remah), judul, dan tombol aksi di kanan.
- **Kartu** `.kartu`: kotak putih dengan garis tipis. `.kartu-kepala` untuk judul kartu.
- **Angka ringkasan** `.statistik`: empat kartu sejajar berisi angka besar.
- **Tabel** `.tabel`: kepala tabel abu muda, baris dipisah garis tipis, angka rata kanan.
- **Label status** `.lencana`: bentuk pil kecil. Buka/Selesai = hijau, Tutup = abu,
  Dibayar = biru muda, **Menunggu diambil = biru tua dengan teks putih** (paling mencolok, karena
  pesanan sudah dikirim ke WhatsApp vendor dan menunggu pembeli datang), Sedang diambil = cokelat,
  Batal = merah, Menunggu bayar = putih bergaris.
- **Label pihak** (halaman Aktivitas): Pembeli = biru, Pengelola = cokelat muda, Sistem = abu.
- **Status WhatsApp** `.label-wa`: tulisan kecil di bawah label status pesanan ("WA terkirim"),
  merah untuk "WA gagal", "WA: nomor vendor kosong", dan "WA otomatis belum aktif".
- **Pratinjau WhatsApp** `.pratinjau-wa`: kotak hijau muda seperti gelembung chat, berisi isi pesan
  yang dikirim ke vendor apa adanya (baris baru tetap tampil).
- **Tombol** `.tombol` (cokelat), `.tombol-garis` (putih), `.tombol-bahaya` (merah, untuk Hapus),
  `.tombol-kecil` (di dalam tabel).
- **Saklar stok** `.saklar`: pil "Tersedia" (hijau) atau "Habis" (abu); diklik untuk mengganti.
- **Tab** `.tab` (pil, untuk saring vendor di halaman pesanan dan memilih periode laporan) dan
  `.tab-halaman` (garis bawah, untuk "Menu | Pendapatan & pesanan | Informasi vendor").
- **Linimasa** `.linimasa`: daftar aktivitas satu pesanan dari atas ke bawah (jam, pihak, kalimat).
- **Daftar info** `.daftar-info`: pasangan "judul: isi" di kartu Informasi pesanan.
- **Baris total** `.tabel tfoot`: baris jumlah di bawah tabel laporan, latar abu muda, huruf tebal.
- **Pilihan gambar** `.pilih-gambar`: kotak-kotak foto menu berbentuk radio button, tanpa JavaScript.
- **Pesan flash** `.flash`: kotak hijau (berhasil) atau merah muda (gagal) di atas isi halaman.

---

## 2. Daftar halaman

| Halaman | Alamat | Isi |
| --- | --- | --- |
| Login | `GET/POST /pengelola/login` | username + password |
| Ringkasan | `GET /pengelola` | 4 angka ringkasan, pesanan aktif, aktivitas terbaru, vendor hari ini |
| Pesanan | `GET /pengelola/pesanan` | penjelasan alur, saring vendor, pesanan aktif (dengan status WA), selesai hari ini |
| Detail pesanan | `GET /pengelola/pesanan/detail/<nomor>` | isi pesanan, informasi pesanan, kartu WhatsApp ke vendor (status + isi pesan), riwayat aktivitas |
| Aktivitas | `GET /pengelola/aktivitas` | saringan vendor + pihak, tabel semua aktivitas |
| Laporan pendapatan | `GET /pengelola/laporan` | pilihan periode, 4 angka, per vendor, per tanggal, menu terlaris |
| Vendor & menu | `GET /pengelola/vendor` | tabel semua vendor, buka/tutup, tambah vendor |
| Tambah vendor | `GET/POST /pengelola/vendor/baru` | form kode, nama, deskripsi, WA, gambar |
| Vendor: tab Menu | `GET /pengelola/vendor/<kode>` | form tambah menu, daftar menu yang bisa diubah langsung |
| Vendor: tab Pendapatan & pesanan | `GET /pengelola/vendor/<kode>/laporan` | pilihan periode, 4 angka, per tanggal, menu terlaris, riwayat pesanan |
| Vendor: tab Informasi | `GET/POST /pengelola/vendor/<kode>/informasi` | form nama, deskripsi, nomor WhatsApp, gambar vendor, kartu "Pesanan lewat WhatsApp" |
| Pesan khusus | (dipakai banyak route) | halaman tidak ditemukan, database belum ada |

---

## 3. Wireframe

### Kerangka semua halaman (setelah login)

```text
┌──────────────┬─────────────────────────────────────────────────────────────┐
│ ● Sekejap    │ Remah / halaman                                              │
│   Pengelola  │ Judul halaman                              [ Tombol aksi ]   │
│              │                                                              │
│ ▌Ringkasan   │ ┌ pesan flash (hijau / merah) ─────────────────────────────┐ │
│  Pesanan     │ └──────────────────────────────────────────────────────────┘ │
│  Aktivitas   │                                                              │
│  Laporan     │                                                              │
│  Vendor&menu │                                                              │
│              │   isi halaman (kartu, tabel, form)                           │
│              │                                                              │
│ ──────────── │                                                              │
│ Website      │                                                              │
│ pembeli ↗    │                                                              │
│ Masuk sbg    │                                                              │
│ admin        │                                                              │
│ Keluar       │                                                              │
└──────────────┴─────────────────────────────────────────────────────────────┘
```

### Ringkasan

```text
Ringkasan                                                       [ Muat ulang ]
┌ Vendor buka ┐ ┌ Menu tersedia ┐ ┌ Pesanan aktif ┐ ┌ Pendapatan hari ini ┐
│   4 / 4     │ │    57 / 57    │ │       5       │ │  Rp117.000          │
└─────────────┘ └───────────────┘ └───────────────┘ │  5 dibayar·2 selesai│
                                                    └─────────────────────┘
┌ Pesanan aktif ─────────── Lihat semua ┐ ┌ Aktivitas terbaru ─ Lihat semua ┐
│ NO.  VENDOR      PEMESAN AMBIL TOTAL   │ │ 15:17  Budi membayar pesanan    │
│ P002 Aneka Mnm   Sari    15:42 Rp8rb   │ │        Pembeli · Sate Pacil·P001│
│ ...                                    │ │ ...                             │
└────────────────────────────────────────┘ └─────────────────────────────────┘
┌ Vendor hari ini ──────────────────────────────────────── Laporan pendapatan ┐
│ VENDOR  STATUS  MENU  DIBAYAR  SELESAI  BLM DIAMBIL  PENDAPATAN  Lihat rinci │
│ ...                                                                          │
│ Semua vendor             5        2        3       Rp117.000                 │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Pesanan

```text
Pesanan                                        Diperbarui otomatis tiap 30 detik
ⓘ Pesanan yang sudah dibayar langsung dikirim ke WhatsApp vendor beserta kode verifikasinya...
(Semua vendor 5) (Aneka Minuman 1) (Sate Pacil 2) (Dapur Magenta 1) (...)
┌ Pesanan aktif ─────────────────────────────────────────────────── 5 pesanan ┐
│ NO.   VENDOR      PEMESAN  PESANAN          AMBIL  TOTAL   STATUS             │
│ P001  Sate Pacil  Budi     1× 10 sate ayam  14:59  Rp46rb  (Menunggu diambil) │
│ dipesan 14:39              Catatan: ...                    WA terkirim        │
│ P002  ...                                          (Sedang diambil)           │
└──────────────────────────────────────────────────────────────────────────────┘
┌ Selesai hari ini ──────────────────────────────────────────────── 1 pesanan ┐
│ NO.  VENDOR  PEMESAN  PESANAN (+catatan)  JAM AMBIL  KODE DIBUKA  SELESAI  TOTAL│
└──────────────────────────────────────────────────────────────────────────────┘
```
Nomor pesanan di kedua tabel menuju halaman detail pesanan. Di bawah label status ada tulisan kecil
status WhatsApp ke vendor ("WA terkirim", atau merah untuk "WA gagal"). Tidak ada tombol aksi,
karena vendor melayani pesanan dari WhatsApp dan pesanan selesai otomatis.

### Detail pesanan

```text
Pesanan / P001
Pesanan P001 (Menunggu diambil)                     [ Pesanan lain di Sate Pacil ]
┌ Isi pesanan ──────────────────────── 2 menu ┐ ┌ Informasi pesanan ────────────┐
│ MENU            HARGA   JUMLAH   SUBTOTAL   │ │ Pemesan        Budi           │
│ 10 sate ayam    14.000  1×       14.000     │ │ Vendor         Sate Pacil E3  │
│ Total                            46.000     │ │ Catatan        tanpa pedas    │
└─────────────────────────────────────────────┘ │ Tanggal pesan  9 Des 2026     │
┌ Riwayat aktivitas ────── tercatat otomatis ┐ │ Jam ambil      15:37          │
│ 15:17 (Pembeli) Budi membuat pesanan        │ │ Dibayar / Kode dibuat         │
│ 15:17 (Pembeli) Budi membayar lewat QRIS    │ │ Kode dibuka / Selesai         │
│ 15:18 (Sistem)  Sistem mengirim pesanan ke  │ │ Total, No. transaksi QRIS     │
│                 WhatsApp vendor             │ └───────────────────────────────┘
└─────────────────────────────────────────────┘ ┌ WhatsApp ke vendor ─ lewat Fonnte┐
                                                │ (Terkirim) pukul 15:18          │
                                                │ Terkirim ke 6281234567890       │
                                                │ Isi pesan                       │
                                                │ ┌ *Pesanan baru Sekejap*      ┐ │
                                                │ │ Kode verifikasi: *K7P3*     │ │
                                                │ │ Atas nama: Budi ...         │ │
                                                │ └─────────────────────────────┘ │
                                                │ [Kirim manual lewat WhatsApp ↗] │
                                                └─────────────────────────────────┘
```
Jika belum terkirim, lencananya merah "Belum terkirim" dengan alasannya (misalnya nomor vendor
belum diisi). Token pembeli tidak pernah ditampilkan.

### Aktivitas

```text
Aktivitas                                      Diperbarui otomatis tiap 30 detik
┌──────────────────────────────────────────────────────────────────────────────┐
│ Vendor [ Semua vendor ▾ ]  Pihak [ Semua pihak ▾ ]  [Terapkan] [Hapus saringan]│
└──────────────────────────────────────────────────────────────────────────────┘
┌ Catatan aktivitas ──────────── 24 aktivitas · tercatat otomatis ─────────────┐
│ WAKTU   PIHAK       AKTIVITAS                                VENDOR    PESANAN │
│ 15:17   (Sistem)    Sistem menyelesaikan pesanan ... 30 detik Sate Pacil  P001 │
│ 15:17   (Pengelola) Pengelola menandai menu habis: Nasi      Sate Pacil  -     │
│ 15:17   (Sistem)    Sistem mengirim pesanan ke WhatsApp vendor Sate Pacil P005 │
│ 15:17   (Pembeli)   Budi membayar pesanan lewat QRIS         Sate Pacil  P001  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Laporan pendapatan (dan tab Pendapatan & pesanan di halaman satu vendor)

```text
Laporan pendapatan
(Hari ini) (7 hari terakhir) (30 hari terakhir) (Semua)
┌ Pendapatan ┐ ┌ Pesanan dibayar ┐ ┌ Rata-rata ┐ ┌ Batal (tidak dibayar) ┐
│ Rp117.000  │ │ 5               │ │ Rp23.400  │ │ 0                      │
└────────────┘ └─────────────────┘ └───────────┘ └────────────────────────┘
┌ Pendapatan per vendor ───────────────────────┐ ┌ Menu terlaris ───────────┐
│ VENDOR  DIBAYAR SELESAI BLM.AMBIL BATAL RATA2│ │ MENU      TERJUAL  PEND. │
│ ...                                          │ │ 10 sate kambing 2× 32rb  │
│ Semua vendor                                 │ │ Sate Pacil               │
└──────────────────────────────────────────────┘ └──────────────────────────┘
┌ Pendapatan per tanggal ──────────────────────┐
│ TANGGAL     DIBAYAR  SELESAI  BATAL  PEND.   │
└──────────────────────────────────────────────┘
```

Tab **Pendapatan & pesanan** di halaman satu vendor memakai susunan yang sama untuk vendor itu saja,
ditambah tabel **Riwayat pesanan**: no., tanggal pesan, pemesan, isi pesanan + catatan, jam ambil,
jam selesai, status, total.

### Vendor & menu

```text
Vendor & menu                                              [ + Tambah vendor ]
┌ Semua vendor ─────────────────── Vendor yang tutup tidak tampil di pembeli ┐
│ [img] KODE  VENDOR (deskripsi)  WHATSAPP  MENU   STATUS  [Kelola menu][Tutup]│
│ [img] E3    Sate Pacil          -         12/12  (Buka)                      │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Satu vendor: tab Menu

```text
Vendor & menu / E3
Sate Pacil (Buka)                                            [ Tutup vendor ]
 Menu 12 │ Pendapatan & pesanan │ Informasi vendor
━━━━━━━━━┷━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
┌ Tambah menu ──────────────────────────────────────────────────────────────┐
│ Nama menu [              ]  Harga [ 15000 ]  Gambar [ sate ▾ ] [Tambah]   │
└────────────────────────────────────────────────────────────────────────────┘
┌ Daftar menu ─────────────── Ubah nama, harga, atau gambar lalu tekan Simpan ┐
│ [img] [ 10 sate ayam        ] [ 14000 ] [ sate ▾ ] [Simpan] (Tersedia) [Hapus]│
│ [img] [ Nasi                ] [  5000 ] [ nasi ▾ ] [Simpan] (Habis)    [Hapus]│
└────────────────────────────────────────────────────────────────────────────┘
```

### Satu vendor: tab Informasi vendor

```text
┌ Informasi vendor ───────── Tampil di kartu vendor pada website pembeli ┐
│ Kode vendor [ E3 ] (tidak bisa diubah)   Gambar vendor                 │
│ Nama vendor [ Sate Pacil       ]         [■][■][■][■][■][■][■][■][■][■]│
│ Deskripsi   [ Sate ayam & ...  ]         [■][■][■][■][■][■][■][■][■][▣]│
│ Nomor WA    [ 0812...          ]         [NA][TE][TA][KO][TA][GA]       │
│ [ Simpan informasi ] [ Batalkan perubahan ]                            │
└────────────────────────────────────────────────────────────────────────┘
┌ Pesanan lewat WhatsApp ─────────────────────────────── (Nomor terisi) ┐
│ Vendor tidak membuka website. Setiap pesanan yang sudah dibayar dikirim │
│ server pembeli ke WhatsApp vendor ini, lengkap dengan kode verifikasi...│
│ ⓘ Pesanan baru dikirim ke 6281234567890.                               │
│ Pesan dikirim lewat Fonnte memakai token FONNTE_TOKEN di backend/.env.  │
└────────────────────────────────────────────────────────────────────────┘
```

### Tambah vendor

```text
Vendor & menu / Tambah vendor
┌──────────────────────────────────────────────────────────┐
│ Kode vendor [ C2 ]   Nama vendor [ Bakso Pak Kumis     ] │
│ Deskripsi singkat [                                    ] │
│ Nomor WhatsApp (opsional) [                            ] │
│ Gambar vendor  [■][■][■][■][■][■][■][■][■][■]          │
│ ⓘ Vendor baru dibuat dalam keadaan tutup...              │
│ [ Simpan vendor ] [ Batal ]                              │
└──────────────────────────────────────────────────────────┘
```

---

## 4. Alur kerja pengelola

1. **Menambah vendor baru**: Tambah vendor → isi data → tersimpan (tutup) → tab Menu → tambah
   beberapa menu → Buka vendor → vendor tampil di website pembeli.
2. **Mengubah menu**: Vendor & menu → Kelola menu → ubah nama/harga/gambar di baris itu → Simpan.
   Menu habis → tekan "Tersedia" sehingga berubah menjadi "Habis".
3. **Melayani pesanan (dilakukan vendor lewat WhatsApp)**: pembeli membayar dan mengisi nama →
   server pembeli mengirim pesanan beserta kode verifikasi ke WhatsApp vendor ("Menunggu diambil")
   → vendor menyiapkan pesanan sebelum jam ambil → pembeli datang dan membuka kode ("Sedang diambil")
   → vendor menyerahkan pesanan jika kodenya sama dengan di WhatsApp → 30 detik kemudian "Selesai".
   Pengelola cukup memantau di halaman Pesanan.
4. **Mendaftarkan WhatsApp vendor**: Vendor & menu → pilih vendor → tab Informasi vendor → isi nomor
   WhatsApp asli vendor → Simpan informasi. Jika pengiriman gagal, buka detail pesanan → baca
   alasannya → Kirim manual lewat WhatsApp.
5. **Menelusuri satu pesanan**: Aktivitas (atau Pesanan) → klik nomor pesanan → detail pesanan berisi
   semua langkahnya, dari dipesan sampai selesai, termasuk isi WhatsApp ke vendor.
6. **Melihat pendapatan**: Laporan pendapatan → pilih periode → klik nama vendor → tab Pendapatan &
   pesanan berisi riwayat pesanan vendor itu.
