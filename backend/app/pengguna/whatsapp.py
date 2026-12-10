"""Kirim pesanan baru ke WhatsApp vendor lewat Fonnte (https://fonnte.com).

Dipanggil oleh ``service.submit_customer`` setelah pembeli mengisi nama dan kode verifikasi
dibuat. Pengiriman berjalan di thread latar belakang, jadi respons ke pembeli tidak menunggu Fonnte.

- Nomor tujuan: kolom ``vendors.whatsapp``. Nomor asli diisi lewat panel pengelola dan hanya
  tersimpan di database lokal (``database/sekejap.db`` tidak ikut ke git). ``vendors.json`` tetap
  dikosongkan karena repo bisa publik.
- Token: environment variable ``FONNTE_TOKEN`` (file ``backend/.env``). Kosong = tidak dikirim.
- Hasil (terkirim / gagal / tanpa_nomor / nonaktif) dan isi pesan disimpan di kolom ``wa_*``
  tabel orders, supaya panel pengelola bisa menampilkan status dan isi pesannya.

Kirim pesan uji ke satu vendor (dari folder backend):
    python -m app.pengguna.whatsapp E3
"""
from __future__ import annotations

import json
import logging
import sys
import threading
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..config import settings
from ..database import SessionLocal
from ..models import Order, Vendor

log = logging.getLogger("sekejap.whatsapp")

STATUS_SENT = "terkirim"
STATUS_FAILED = "gagal"
STATUS_NO_NUMBER = "tanpa_nomor"
STATUS_DISABLED = "nonaktif"


def normalize_number(raw: str | None) -> str:
    """Ubah nomor ke format Fonnte, misalnya '0812-3456-7890' -> '6281234567890'."""
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if digits.startswith("0"):
        return "62" + digits[1:]
    if digits.startswith("8"):
        return "62" + digits
    return digits


def rupiah(amount: int) -> str:
    return "Rp" + f"{amount:,}".replace(",", ".")


def build_message(order: Order) -> str:
    """Isi pesan untuk vendor. Teks di antara tanda * tampil tebal di WhatsApp."""
    lines = [
        "*Pesanan baru Sekejap*",
        f"Kode verifikasi: *{order.pickup_code}*",
        f"Atas nama: {order.customer_name}",
        "",
    ]
    lines += [f"{item.quantity}x {item.name}" for item in order.items]
    lines += ["", f"Diambil jam: *{order.pickup_time}*"]
    if order.note:
        lines.append(f"Catatan: {order.note}")
    lines += [
        f"Total: {rupiah(order.total)} (sudah dibayar lewat QRIS)",
        "",
        "Serahkan pesanan jika kode di HP pembeli sama dengan kode di atas.",
    ]
    return "\n".join(lines)


def send_text(target: str, message: str) -> tuple[bool, str]:
    """Kirim satu pesan lewat API Fonnte. Hasil: (berhasil, keterangan)."""
    body = urllib.parse.urlencode({"target": target, "message": message, "countryCode": "62"})
    request = urllib.request.Request(
        settings.fonnte_url,
        data=body.encode("utf-8"),
        headers={"Authorization": settings.fonnte_token},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError) as exc:  # tidak ada internet, alamat salah, atau jawaban rusak
        return False, f"Tidak bisa menghubungi Fonnte ({exc})"
    if data.get("status") is True:
        return True, f"Terkirim ke {target}"
    return False, f"Ditolak Fonnte: {data.get('reason', 'tanpa alasan')}"


def _deliver(target: str, message: str) -> tuple[str, str]:
    if not settings.fonnte_token:
        return STATUS_DISABLED, "Token Fonnte belum diisi (FONNTE_TOKEN di backend/.env)"
    if not target:
        return STATUS_NO_NUMBER, "Nomor WhatsApp vendor belum diisi di panel pengelola"
    ok, info = send_text(target, message)
    return (STATUS_SENT if ok else STATUS_FAILED), info


def notify_vendor(token: str) -> None:
    """Kirim satu pesanan ke WhatsApp vendornya, lalu simpan hasilnya di kolom wa_* pesanan."""
    with SessionLocal() as db:
        order = db.scalar(
            select(Order)
            .where(Order.token == token)
            .options(selectinload(Order.items), selectinload(Order.vendor))
        )
        if order is None or not order.pickup_code:
            return
        vendor_code = order.vendor.code
        message = build_message(order)
        target = normalize_number(order.vendor.whatsapp)

    # Sesi database sudah ditutup: menunggu jawaban Fonnte tidak menahan database.
    status, info = _deliver(target, message)

    with SessionLocal() as db:
        order = db.scalar(select(Order).where(Order.token == token))
        if order is None:
            return
        order.wa_status = status
        order.wa_info = info[:255]
        order.wa_message = message
        order.wa_sent_at = datetime.now(ZoneInfo(settings.timezone)).replace(tzinfo=None)
        db.commit()
    if status == STATUS_SENT:
        log.info("WhatsApp pesanan baru ke vendor %s: %s", vendor_code, info)
    else:
        log.warning("WhatsApp pesanan baru ke vendor %s tidak terkirim: %s", vendor_code, info)


def _notify_safely(token: str) -> None:
    try:
        notify_vendor(token)
    except Exception as exc:  # pragma: no cover - pengaman thread background
        log.warning("Gagal memproses WhatsApp pesanan: %s", exc)


def notify_vendor_async(token: str) -> None:
    """Jalankan notify_vendor di thread latar belakang."""
    threading.Thread(target=_notify_safely, args=(token,), daemon=True).start()


def send_test(vendor_code: str) -> tuple[bool, str]:
    """Kirim pesan uji ke nomor WhatsApp satu vendor."""
    with SessionLocal() as db:
        vendor = db.scalar(select(Vendor).where(Vendor.code == vendor_code.strip().upper()))
    if vendor is None:
        return False, f"Vendor {vendor_code} tidak ditemukan"
    if not settings.fonnte_token:
        return False, "Token Fonnte belum diisi (FONNTE_TOKEN di backend/.env)"
    target = normalize_number(vendor.whatsapp)
    if not target:
        return False, f"Nomor WhatsApp {vendor.name} belum diisi di panel pengelola"
    message = f"Tes WhatsApp Sekejap: nomor ini akan menerima pesanan baru untuk {vendor.name}."
    return send_text(target, message)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: python -m app.pengguna.whatsapp KODE_VENDOR   (misalnya E3)")
    ok, info = send_test(sys.argv[1])
    print(("OK - " if ok else "GAGAL - ") + info)
    sys.exit(0 if ok else 1)
