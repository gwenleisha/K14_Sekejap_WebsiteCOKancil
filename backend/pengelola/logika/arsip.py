# arsip.py
# Pencatat otomatis untuk panel pengelola.
#
# Bagian ini menambahkan tiga tabel milik pengelola ke database backend pengguna
# (database/sekejap.db, dibuat oleh server FastAPI di backend/app):
#   arsip_pesanan : salinan setiap pesanan. Tetap ada walaupun server pembeli menghapus pesanannya.
#   arsip_item    : salinan isi setiap pesanan (nama menu, harga, jumlah).
#   aktivitas     : catatan setiap kejadian, misalnya "pesanan dibuat", "dibayar", "WhatsApp terkirim".
#
# Supaya kejadian di website pembeli tercatat LANGSUNG (walaupun panel pengelola sedang tidak
# dibuka), dipakai TRIGGER database: perintah SQL yang dijalankan otomatis oleh SQLite setiap kali
# tabel orders milik server pembeli berubah. Jadi server pembeli tidak perlu diubah untuk mencatatnya.
# Setiap pesanan dikenali dari kolom token milik server pembeli (disimpan di kolom ref).
# Waktu dicatat dalam WIB: datetime('now', '+7 hours') = waktu UTC ditambah 7 jam.
#
# WhatsApp ke vendor dikirim oleh server pembeli (backend/app/pengguna/whatsapp.py). Hasilnya
# ditulis di kolom wa_* tabel orders, lalu trigger catat_whatsapp menyalinnya ke arsip.

from logika import data_helper
from logika.bantuan import waktu_sekarang

SQL_BUAT_ARSIP = """
CREATE TABLE IF NOT EXISTS arsip_pesanan (
    nomor INTEGER PRIMARY KEY AUTOINCREMENT,  -- nomor pesanan di panel: 1 menjadi P001
    ref TEXT UNIQUE,                          -- token pesanan dari server pembeli (tidak ditampilkan)
    id_vendor INTEGER,
    nama TEXT,                                -- nama pembeli (diisi setelah membayar)
    total INTEGER,
    jam_ambil TEXT,
    catatan TEXT,
    status TEXT,                              -- status terakhir di server pembeli
    waktu_pesan TEXT,
    batas_bayar TEXT,
    waktu_bayar TEXT,                         -- bukti bayar QRIS lolos pemeriksaan
    ref_bayar TEXT,                           -- nomor transaksi yang terbaca dari bukti bayar
    waktu_kirim TEXT,                         -- nama diisi dan kode verifikasi dibuat
    waktu_buka_kode TEXT,                     -- pembeli membuka kode di depan vendor
    waktu_selesai TEXT,                       -- server pembeli menghapus pesanan (30 detik kemudian)
    wa_status TEXT,                           -- WhatsApp ke vendor: terkirim, gagal, ...
    wa_waktu TEXT,
    wa_keterangan TEXT,
    wa_pesan TEXT                             -- isi pesan WhatsApp yang dikirim ke vendor
);

CREATE TABLE IF NOT EXISTS arsip_item (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT,
    nama TEXT,
    harga INTEGER,
    jumlah INTEGER,
    subtotal INTEGER
);

CREATE TABLE IF NOT EXISTS aktivitas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    waktu TEXT,
    jenis TEXT,
    kode_vendor TEXT,
    ref TEXT,
    keterangan TEXT
);

-- 1. Pembeli membuat pesanan (status pending_payment: menunggu bukti bayar QRIS)
CREATE TRIGGER IF NOT EXISTS catat_pesanan_baru AFTER INSERT ON orders
BEGIN
    INSERT OR IGNORE INTO arsip_pesanan
        (ref, id_vendor, total, jam_ambil, catatan, status, waktu_pesan, batas_bayar)
    VALUES (NEW.token, NEW.vendor_id, NEW.total, NEW.pickup_time, NEW.note, NEW.status,
            datetime(NEW.created_at), datetime(NEW.expires_at));
    INSERT INTO aktivitas (waktu, jenis, kode_vendor, ref)
    VALUES (datetime('now', '+7 hours'), 'dipesan',
            (SELECT code FROM vendors WHERE id = NEW.vendor_id), NEW.token);
END;

-- 2. Isi pesanan (menu, harga, jumlah) ikut disalin
CREATE TRIGGER IF NOT EXISTS catat_item_pesanan AFTER INSERT ON order_items
BEGIN
    INSERT INTO arsip_item (ref, nama, harga, jumlah, subtotal)
    SELECT token, NEW.name, NEW.price, NEW.quantity, NEW.subtotal
    FROM orders WHERE id = NEW.order_id;
END;

-- 3. Status pesanan berubah: bukti bayar lolos (paid), nama diisi (submitted),
--    kode dibuka (revealed), atau tidak dibayar sampai batas waktu (expired)
CREATE TRIGGER IF NOT EXISTS catat_status_pesanan AFTER UPDATE OF status ON orders
WHEN NEW.status <> OLD.status
BEGIN
    UPDATE arsip_pesanan
    SET status = NEW.status, nama = NEW.customer_name, waktu_bayar = datetime(NEW.paid_at),
        ref_bayar = NEW.receipt_tx_ref, waktu_kirim = datetime(NEW.submitted_at),
        waktu_buka_kode = datetime(NEW.revealed_at)
    WHERE ref = NEW.token;
    INSERT INTO aktivitas (waktu, jenis, kode_vendor, ref)
    VALUES (datetime('now', '+7 hours'), NEW.status,
            (SELECT code FROM vendors WHERE id = NEW.vendor_id), NEW.token);
END;

-- 4. Server pembeli menghapus pesanan 30 detik setelah kode dibuka: pesanan selesai.
CREATE TRIGGER IF NOT EXISTS catat_pesanan_dihapus AFTER DELETE ON orders
BEGIN
    UPDATE arsip_pesanan
    SET status = 'dihapus', waktu_selesai = COALESCE(waktu_selesai, datetime('now', '+7 hours'))
    WHERE ref = OLD.token;
    INSERT INTO aktivitas (waktu, jenis, kode_vendor, ref)
    VALUES (datetime('now', '+7 hours'), 'dihapus',
            (SELECT code FROM vendors WHERE id = OLD.vendor_id), OLD.token);
END;
"""

# Pesanan yang sudah ada sebelum pencatat dipasang ikut disalin ke arsip.
# INSERT OR IGNORE dan NOT IN membuat perintah ini aman dijalankan lebih dari sekali.
SQL_SALIN_PESANAN_LAMA = """
INSERT OR IGNORE INTO arsip_pesanan
    (ref, id_vendor, nama, total, jam_ambil, catatan, status, waktu_pesan, batas_bayar,
     waktu_bayar, ref_bayar, waktu_kirim, waktu_buka_kode)
SELECT token, vendor_id, customer_name, total, pickup_time, note, status,
       datetime(created_at), datetime(expires_at), datetime(paid_at), receipt_tx_ref,
       datetime(submitted_at), datetime(revealed_at)
FROM orders ORDER BY id;

INSERT INTO arsip_item (ref, nama, harga, jumlah, subtotal)
SELECT orders.token, order_items.name, order_items.price, order_items.quantity, order_items.subtotal
FROM order_items JOIN orders ON orders.id = order_items.order_id
WHERE orders.token NOT IN (SELECT ref FROM arsip_item);
"""

# 5. Server pembeli selesai mengirim (atau gagal mengirim) WhatsApp ke vendor.
#    Trigger ini dipasang terpisah, hanya jika tabel orders sudah punya kolom wa_status
#    (kolom itu dibuat oleh server pembeli versi yang sudah bisa mengirim WhatsApp).
SQL_PENCATAT_WA = """
CREATE TRIGGER IF NOT EXISTS catat_whatsapp AFTER UPDATE OF wa_status ON orders
WHEN NEW.wa_status IS NOT NULL
BEGIN
    UPDATE arsip_pesanan
    SET wa_status = NEW.wa_status, wa_waktu = datetime(NEW.wa_sent_at),
        wa_keterangan = NEW.wa_info, wa_pesan = NEW.wa_message
    WHERE ref = NEW.token;
    INSERT INTO aktivitas (waktu, jenis, kode_vendor, ref, keterangan)
    SELECT datetime('now', '+7 hours'),
           CASE NEW.wa_status WHEN 'terkirim' THEN 'wa_terkirim' ELSE 'wa_gagal' END,
           (SELECT code FROM vendors WHERE id = NEW.vendor_id), NEW.token, NEW.wa_info
    WHERE NEW.wa_status <> 'nonaktif';
END;

-- Hasil WhatsApp yang sudah ada sebelum trigger di atas dipasang ikut disalin.
UPDATE arsip_pesanan
SET wa_status = (SELECT wa_status FROM orders WHERE token = arsip_pesanan.ref),
    wa_waktu = (SELECT datetime(wa_sent_at) FROM orders WHERE token = arsip_pesanan.ref),
    wa_keterangan = (SELECT wa_info FROM orders WHERE token = arsip_pesanan.ref),
    wa_pesan = (SELECT wa_message FROM orders WHERE token = arsip_pesanan.ref)
WHERE wa_status IS NULL AND ref IN (SELECT token FROM orders WHERE wa_status IS NOT NULL);
"""

# Nama trigger di SQL_BUAT_ARSIP. Jika semuanya sudah ada, berarti pencatat sudah terpasang.
# (Trigger ikut terhapus jika server pembeli membuat ulang tabel orders, lalu dipasang lagi.)
NAMA_TRIGGER = ["catat_pesanan_baru", "catat_item_pesanan", "catat_status_pesanan", "catat_pesanan_dihapus"]
SQL_CEK_TRIGGER = "SELECT name FROM sqlite_master WHERE type = 'trigger'"

SQL_CATAT_AKTIVITAS = """
    INSERT INTO aktivitas (waktu, jenis, kode_vendor, ref, keterangan) VALUES (?, ?, ?, ?, ?)
"""


def daftar_trigger():
    """Nama semua trigger yang sudah ada di database pembeli."""
    hasil = []
    for baris in data_helper.ambil_data(SQL_CEK_TRIGGER):
        hasil.append(baris["name"])
    return hasil


def pencatat_terpasang():
    """True jika semua trigger pencatat (dan tabel arsipnya) sudah ada di database pembeli."""
    sudah_ada = daftar_trigger()
    for nama in NAMA_TRIGGER:
        if nama not in sudah_ada:
            return False
    return True


def kolom_ada(nama_tabel, nama_kolom):
    """True jika tabel punya kolom tersebut. PRAGMA table_info berisi daftar kolom sebuah tabel."""
    for baris in data_helper.ambil_data("PRAGMA table_info(" + nama_tabel + ")"):
        if baris["name"] == nama_kolom:
            return True
    return False


def pasang_pencatat_wa():
    """Memasang trigger catat_whatsapp jika server pembeli sudah mencatat hasil WhatsApp."""
    if "catat_whatsapp" in daftar_trigger() or not kolom_ada("orders", "wa_status"):
        return
    if data_helper.jalankan_skrip(SQL_PENCATAT_WA):
        print("[arsip] Status WhatsApp ke vendor ikut dicatat.")


def pasang_pencatat():
    """Memasang tabel arsip + trigger jika belum ada, lalu menyalin pesanan yang sudah ada."""
    if not data_helper.database_tersedia():
        return
    if not pencatat_terpasang():
        # Jika server pembeli baru saja membuat database dan tabelnya belum lengkap,
        # pemasangan gagal dan dicoba lagi saat halaman berikutnya dibuka.
        if not data_helper.jalankan_skrip(SQL_BUAT_ARSIP):
            return
        data_helper.jalankan_skrip(SQL_SALIN_PESANAN_LAMA)
        print("[arsip] Pencatat aktivitas terpasang di database pembeli.")
    # Arsip buatan versi lama panel ini belum punya kolom wa_pesan.
    if not kolom_ada("arsip_pesanan", "wa_pesan"):
        data_helper.ubah_data("ALTER TABLE arsip_pesanan ADD COLUMN wa_pesan TEXT")
    pasang_pencatat_wa()


def catat_aktivitas(jenis, kode_vendor, ref, keterangan):
    """Mencatat aktivitas yang dilakukan lewat panel pengelola, misalnya 'menu_baru'."""
    nilai = (waktu_sekarang(), jenis, kode_vendor, ref, keterangan)
    data_helper.ubah_data(SQL_CATAT_AKTIVITAS, nilai)
