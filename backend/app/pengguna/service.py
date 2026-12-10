"""Logika layanan bagian Pengguna: katalog vendor, buat pesanan, verifikasi bukti bayar, isi nama, & reveal kode."""
from __future__ import annotations

import logging
import math
import secrets
import threading
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..database import SessionLocal
from ..models import MenuItem, Order, OrderItem, OrderStatus, UsedReceipt, Vendor
from . import receipt, whatsapp
from .schemas import (
    FavoriteOut,
    MenuItemOut,
    OrderCompletedOut,
    OrderCreate,
    OrderItemOut,
    OrderOut,
    ReceiptOut,
    VendorOut,
)

log = logging.getLogger("sekejap.pengguna")

DEFAULT_FAVORITES = [
    ("E3", "10 sate ayam"),
    ("F2", "Chicken katsu (+ nasi)"),
    ("E3", "10 tusuk sate ayam + nasi"),
]

_CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ"
_CODE_DIGITS = "23456789"


class OrderError(Exception):
    """Kesalahan bisnis yang diteruskan ke klien sebagai HTTP error."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def now_local() -> datetime:
    """Waktu lokal kantin (naive datetime)."""
    return datetime.now(ZoneInfo(settings.timezone)).replace(tzinfo=None)


def _load_order(db: Session, token: str) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.token == token)
        .options(selectinload(Order.items), selectinload(Order.vendor))
    )
    if order is None:
        raise OrderError(404, "Pesanan tidak ditemukan")
    return order


def _expire_if_needed(db: Session, order: Order) -> None:
    if (
        order.status == OrderStatus.PENDING_PAYMENT
        and order.expires_at is not None
        and now_local() > order.expires_at
    ):
        order.status = OrderStatus.EXPIRED
        db.commit()
    elif (
        order.status == OrderStatus.REVEALED
        and order.reveal_expires_at is not None
        and now_local() >= order.reveal_expires_at
    ):
        receipt_path = order.receipt_path
        db.delete(order)
        db.commit()
        receipt.delete_receipt_file(receipt_path)
        raise OrderError(
            410,
            "Kode verifikasi sudah kedaluwarsa. Pesanan otomatis lunas dan dihapus dari database.",
        )


def cleanup_expired_reveals(db: Session) -> int:
    """Hapus semua pesanan yang kode verifikasinya sudah melewati batas 30 detik."""
    now = now_local()
    expired = db.scalars(
        select(Order).where(
            Order.status == OrderStatus.REVEALED,
            Order.reveal_expires_at.is_not(None),
            Order.reveal_expires_at <= now,
        )
    ).all()
    if not expired:
        return 0
    receipt_paths = [order.receipt_path for order in expired]
    for order in expired:
        db.delete(order)
    db.commit()
    for path in receipt_paths:
        receipt.delete_receipt_file(path)
    return len(expired)


def _delete_if_expired(token: str) -> None:
    try:
        with SessionLocal() as db:
            order = db.scalar(select(Order).where(Order.token == token))
            if (
                order is not None
                and order.status == OrderStatus.REVEALED
                and order.reveal_expires_at is not None
                and now_local() >= order.reveal_expires_at
            ):
                receipt_path = order.receipt_path
                db.delete(order)
                db.commit()
                receipt.delete_receipt_file(receipt_path)
    except Exception as exc:  # pragma: no cover - pengaman thread background
        log.warning("Gagal menghapus pesanan kedaluwarsa %s: %s", token, exc)


def _schedule_auto_delete(token: str, delay_seconds: float) -> None:
    timer = threading.Timer(max(0.1, delay_seconds), _delete_if_expired, args=(token,))
    timer.daemon = True
    timer.start()


def _menu_out(m: MenuItem) -> MenuItemOut:
    return MenuItemOut(
        id=m.id,
        name=m.name,
        price=m.price,
        image_key=m.image_key,
        is_available=m.is_available,
    )


def _vendor_out(v: Vendor) -> VendorOut:
    return VendorOut(
        id=v.id,
        code=v.code,
        name=v.name,
        description=v.description,
        image_key=v.image_key,
        menu=[_menu_out(m) for m in v.menu_items if m.is_active],
    )


def _order_out(o: Order) -> OrderOut:
    is_revealed = o.status == OrderStatus.REVEALED
    out = OrderOut(
        token=o.token,
        pickup_code=o.pickup_code if is_revealed else None,
        vendor_code=o.vendor.code,
        vendor_name=o.vendor.name,
        customer_name=o.customer_name,
        pickup_time=o.pickup_time,
        note=o.note,
        total=o.total,
        status=o.status,
        reveal_duration_seconds=settings.reveal_duration_seconds,
        created_at=o.created_at.isoformat(timespec="seconds"),
        items=[
            OrderItemOut(
                menu_item_id=it.menu_item_id,
                name=it.name,
                price=it.price,
                quantity=it.quantity,
                subtotal=it.subtotal,
            )
            for it in o.items
        ],
    )
    if o.status == OrderStatus.PENDING_PAYMENT and o.expires_at is not None:
        out.expires_at = o.expires_at.isoformat(timespec="seconds")
        out.expires_at_label = f"{o.expires_at:%H:%M}"
    if is_revealed and o.reveal_expires_at is not None:
        rem = max(0, math.ceil((o.reveal_expires_at - now_local()).total_seconds()))
        out.reveal_expires_at = o.reveal_expires_at.isoformat(timespec="seconds")
        out.reveal_remaining_seconds = rem
    if o.receipt_path:
        out.receipt = ReceiptOut(
            verified=True,
            amount=o.receipt_amount,
            date=o.receipt_date,
            tx_ref=o.receipt_tx_ref,
            image_url=f"/api/pengguna/orders/{o.token}/receipt",
        )
    return out


def list_vendors(db: Session) -> list[VendorOut]:
    vendors = db.scalars(
        select(Vendor)
        .where(Vendor.is_active.is_(True))
        .options(selectinload(Vendor.menu_items))
        .order_by(Vendor.sort_order, Vendor.code)
    )
    return [_vendor_out(v) for v in vendors]


def get_vendor(db: Session, code: str) -> VendorOut | None:
    v = db.scalar(
        select(Vendor)
        .where(Vendor.code == code.strip().upper(), Vendor.is_active.is_(True))
        .options(selectinload(Vendor.menu_items))
    )
    return _vendor_out(v) if v else None


def list_favorites(db: Session, limit: int = 3) -> list[FavoriteOut]:
    """Ambil menu yang paling sering dipesan, dilengkapi default bila belum cukup."""
    rows = db.scalars(
        select(MenuItem)
        .join(Vendor, Vendor.id == MenuItem.vendor_id)
        .options(selectinload(MenuItem.vendor))
        .where(
            MenuItem.order_count > 0,
            MenuItem.is_active.is_(True),
            Vendor.is_active.is_(True),
        )
        .order_by(MenuItem.order_count.desc(), MenuItem.id)
        .limit(limit)
    ).all()

    picked: list[MenuItem] = list(rows)
    if len(picked) < limit:
        have = {m.id for m in picked}
        for code, name in DEFAULT_FAVORITES:
            if len(picked) >= limit:
                break
            m = db.scalar(
                select(MenuItem)
                .join(Vendor)
                .options(selectinload(MenuItem.vendor))
                .where(
                    Vendor.code == code,
                    Vendor.is_active.is_(True),
                    MenuItem.name == name,
                    MenuItem.is_active.is_(True),
                )
            )
            if m and m.id not in have:
                picked.append(m)
                have.add(m.id)

    return [
        FavoriteOut(
            vendor_code=m.vendor.code,
            vendor_name=m.vendor.name,
            item_id=m.id,
            item_name=m.name,
            price=m.price,
            image_key=m.image_key,
            is_available=m.is_available,
            total_ordered=m.order_count,
        )
        for m in picked
    ]


def _generate_pickup_code(db: Session, vendor_id: int) -> str:
    for _ in range(30):
        code = (
            secrets.choice(_CODE_LETTERS)
            + secrets.choice(_CODE_DIGITS)
            + secrets.choice(_CODE_LETTERS)
            + secrets.choice(_CODE_DIGITS)
        )
        exists = db.scalar(
            select(Order.id).where(Order.vendor_id == vendor_id, Order.pickup_code == code)
        )
        if exists is None:
            return code
    return secrets.token_hex(2).upper()


def create_order(db: Session, data: OrderCreate) -> OrderOut:
    """Buat pesanan berstatus pending_payment, validasi waktu & stok, lalu hitung total di server."""
    vendor = db.scalar(
        select(Vendor).where(
            Vendor.code == data.vendor_code.strip().upper(),
            Vendor.is_active.is_(True),
        )
    )
    if vendor is None:
        raise OrderError(404, "Vendor tidak ditemukan")

    now = now_local()
    hh, mm = (int(p) for p in data.pickup_time.split(":"))
    if hh * 60 + mm < now.hour * 60 + now.minute + settings.min_lead_minutes:
        raise OrderError(
            422,
            f"Pilih jam ambil minimal {settings.min_lead_minutes} menit dari sekarang.",
        )

    qty_by_id: dict[int, int] = {}
    for entry in data.items:
        qty_by_id[entry.menu_item_id] = qty_by_id.get(entry.menu_item_id, 0) + entry.quantity

    for qty in qty_by_id.values():
        if qty > settings.max_qty_per_item:
            raise OrderError(422, f"Maksimal {settings.max_qty_per_item} porsi per menu.")

    menu_rows = db.scalars(
        select(MenuItem).where(
            MenuItem.vendor_id == vendor.id,
            MenuItem.id.in_(list(qty_by_id.keys())),
            MenuItem.is_active.is_(True),
        )
    ).all()
    menu_map = {m.id: m for m in menu_rows}

    order_items: list[OrderItem] = []
    total = 0
    for item_id, qty in qty_by_id.items():
        menu = menu_map.get(item_id)
        if menu is None:
            raise OrderError(400, "Menu tidak valid untuk vendor ini")
        if not menu.is_available:
            raise OrderError(409, f"Menu '{menu.name}' sedang habis")
        subtotal = menu.price * qty
        total += subtotal
        order_items.append(
            OrderItem(
                menu_item_id=menu.id,
                name=menu.name,
                price=menu.price,
                quantity=qty,
                subtotal=subtotal,
            )
        )

    order = Order(
        token=secrets.token_urlsafe(16),
        vendor_id=vendor.id,
        pickup_time=data.pickup_time,
        note=data.note,
        total=total,
        status=OrderStatus.PENDING_PAYMENT,
        created_at=now,
        expires_at=now + timedelta(minutes=settings.payment_expiry_minutes),
        items=order_items,
    )
    db.add(order)
    db.commit()
    return _order_out(_load_order(db, order.token))


def get_order(db: Session, token: str) -> OrderOut:
    order = _load_order(db, token)
    _expire_if_needed(db, order)
    return _order_out(order)


def verify_payment_receipt(db: Session, token: str, image_bytes: bytes) -> OrderOut:
    """Verifikasi screenshot bukti bayar QRIS dengan OCR lokal sebelum langkah isi nama."""
    order = _load_order(db, token)
    _expire_if_needed(db, order)
    if order.status == OrderStatus.EXPIRED:
        raise OrderError(410, "Waktu pembayaran habis. Silakan buat pesanan lagi.")
    if order.status != OrderStatus.PENDING_PAYMENT:
        return _order_out(order)

    today = now_local().date()
    try:
        result = receipt.verify_receipt(image_bytes, order.total, today)
    except receipt.ReceiptError as exc:
        raise OrderError(exc.status_code, exc.message) from exc

    if settings.receipt_block_duplicate:
        cond = UsedReceipt.image_hash == result.image_hash
        if result.tx_ref:
            cond = or_(cond, UsedReceipt.tx_ref == result.tx_ref)
        existing = db.scalar(select(UsedReceipt).where(cond))
        if existing is not None:
            raise OrderError(409, "Bukti pembayaran ini sudah pernah digunakan untuk pesanan lain.")

    saved_path = receipt.save_receipt_file(order.token, image_bytes, result.ext)
    now = now_local()
    if db.scalar(select(UsedReceipt).where(UsedReceipt.image_hash == result.image_hash)) is None:
        db.add(
            UsedReceipt(
                image_hash=result.image_hash,
                tx_ref=result.tx_ref,
                amount=order.total,
                used_at=now,
            )
        )

    order.status = OrderStatus.PAID
    order.paid_at = now
    order.receipt_path = str(saved_path)
    order.receipt_hash = result.image_hash
    order.receipt_tx_ref = result.tx_ref
    order.receipt_amount = result.detected_amount
    order.receipt_date = result.detected_date.isoformat() if result.detected_date else None
    db.commit()
    return _order_out(order)


def get_receipt_path(db: Session, token: str) -> Path:
    order = _load_order(db, token)
    _expire_if_needed(db, order)
    if not order.receipt_path:
        raise OrderError(404, "Bukti pembayaran tidak ditemukan.")
    path = Path(order.receipt_path)
    if not path.is_file():
        raise OrderError(404, "File bukti pembayaran tidak ditemukan.")
    return path


def submit_customer(db: Session, token: str, name: str) -> OrderOut:
    """Simpan nama pembeli setelah bukti bayar terverifikasi, buat kode ambil 4 karakter,
    lalu kirim pesanannya ke WhatsApp vendor."""
    order = _load_order(db, token)
    _expire_if_needed(db, order)
    if order.status == OrderStatus.EXPIRED:
        raise OrderError(410, "Waktu pembayaran habis. Silakan buat pesanan lagi.")
    if order.status == OrderStatus.PENDING_PAYMENT:
        raise OrderError(409, "Unggah dan verifikasi bukti pembayaran terlebih dahulu.")
    if order.status in {OrderStatus.SUBMITTED, OrderStatus.REVEALED}:
        return _order_out(order)

    order.customer_name = name
    order.pickup_code = _generate_pickup_code(db, order.vendor_id)
    order.status = OrderStatus.SUBMITTED
    order.submitted_at = now_local()

    for it in order.items:
        if it.menu_item_id is not None:
            menu_item = db.get(MenuItem, it.menu_item_id)
            if menu_item is not None:
                menu_item.order_count += it.quantity

    db.commit()
    whatsapp.notify_vendor_async(order.token)
    return _order_out(order)


def reveal_order(db: Session, token: str) -> OrderOut:
    """Buka kode verifikasi selama 30 detik sebelum pesanan otomatis lunas & dihapus."""
    order = _load_order(db, token)
    _expire_if_needed(db, order)
    if order.status in {OrderStatus.PENDING_PAYMENT, OrderStatus.PAID}:
        raise OrderError(409, "Lengkapi verifikasi pembayaran dan nama pesanan terlebih dahulu.")
    if order.status == OrderStatus.EXPIRED:
        raise OrderError(410, "Pesanan sudah kedaluwarsa.")
    if order.status == OrderStatus.SUBMITTED:
        now = now_local()
        order.status = OrderStatus.REVEALED
        order.revealed_at = now
        order.reveal_expires_at = now + timedelta(seconds=settings.reveal_duration_seconds)
        db.commit()
        _schedule_auto_delete(order.token, settings.reveal_duration_seconds + 0.5)
    return _order_out(order)


def complete_order(db: Session, token: str) -> OrderCompletedOut:
    """Tandai pesanan lunas setelah waktu tampil habis dan hapus dari database."""
    order = db.scalar(select(Order).where(Order.token == token))
    if order is None:
        return OrderCompletedOut(detail="Pesanan telah otomatis lunas dan dihapus dari database.")
    if order.status != OrderStatus.REVEALED:
        raise OrderError(409, "Kode verifikasi belum ditampilkan.")
    if order.reveal_expires_at and now_local() + timedelta(seconds=1) < order.reveal_expires_at:
        raise OrderError(409, "Waktu tampil kode verifikasi belum habis.")
    receipt_path = order.receipt_path
    db.delete(order)
    db.commit()
    receipt.delete_receipt_file(receipt_path)
    return OrderCompletedOut(detail="Pesanan telah otomatis lunas dan dihapus dari database.")
