===============================================================
  SEKEJAP — Frontend
  Pre-order Kantin Fasilkom UI · Kelompok 14 (co-kancil)
===============================================================

Bagian frontend dari website pre-order kantin Sekejap: landing
page beranimasi lalu aplikasi pemesanan yang terhubung ke API
backend. Dibuat dengan HTML, CSS, dan JavaScript murni (tanpa
framework).


---------------------------------------------------------------
 STRUKTUR
---------------------------------------------------------------
index.html        Landing page (halaman pertama yang terbuka)
app.html          Aplikasi pemesanan
css/
  style.css       Gaya utama aplikasi
  decoration.css  Dekorasi hero (motif makanan) + pembatas
  motif.svg       Gambar motif untuk decoration.css
js/
  app.js          Logika utama & tampilan tiap halaman
  api.js          Pemanggilan API ke backend
  art.js          Foto menu + ilustrasi SVG (fallback)
  panda.js        Ilustrasi panda & mata yang mengikuti kursor
assets/
  img/            Foto menu (.webp) & aset gambar


---------------------------------------------------------------
 ALUR HALAMAN
---------------------------------------------------------------
1. index.html  -> landing, tombol "Mulai pesan" membuka app.html
2. app.html    -> pilih vendor & menu, atur jumlah dan jam ambil
3. Bayar QRIS  -> unggah bukti bayar (diverifikasi backend)
4. Isi nama    -> dapat kode pesanan
5. Kode tampil 30 detik, lalu pesanan dianggap lunas & dihapus


---------------------------------------------------------------
 CARA MELIHAT
---------------------------------------------------------------
Frontend mengambil data (vendor, menu, pesanan) dari backend,
jadi backend harus berjalan lebih dulu.

1. Jalankan server dari root proyek:
     Windows      : run.bat
     macOS/Linux  : sh run.sh
2. Buka di browser:
     http://127.0.0.1:8000

Server menyajikan folder frontend ini secara statis, jadi
index.html (landing) otomatis tampil di alamat di atas.

Catatan:
- Font dimuat dari Google Fonts (Fredoka & Nunito), jadi perlu
  koneksi internet agar tampil persis.
- Tampilan mengikuti tema perangkat (mode terang / gelap) dan
  responsif untuk layar HP.


---------------------------------------------------------------
 CATATAN PENGEMBANGAN
---------------------------------------------------------------
- Alamat API backend diatur di js/api.js.
- Foto tiap menu dipetakan di js/art.js; jika sebuah foto belum
  ada, otomatis memakai gambar cadangan.
- Animasi landing memakai CSS murni dan otomatis nonaktif bila
  perangkat menyetel "reduce motion".