"""Logika layanan bagian Pengguna: katalog vendor, favorit, buat/lihat pesanan, dan reveal kode."""
from __future__ import annotations

import logging
import math
import secrets
import threading
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import settings
from ..database import SessionLocal
from ..models import MenuItem, Order, OrderItem, OrderStatus, Vendor
from .schemas import (
    FavoriteOut,
    MenuItemOut,
    OrderCompletedOut,
    OrderCreate,
    OrderItemOut,
    OrderOut,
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


def _expire_reveal_if_needed(db: Session, order: Order) -> None:
    if (
        order.status == OrderStatus.REVEALED
        and order.reveal_expires_at is not None
        and now_local() >= order.reveal_expires_at
    ):
        db.delete(order)
        db.commit()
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
    for order in expired:
        db.delete(order)
    db.commit()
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
                db.delete(order)
                db.commit()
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
    if is_revealed and o.reveal_expires_at is not None:
        rem = max(0, math.ceil((o.reveal_expires_at - now_local()).total_seconds()))
        out.reveal_expires_at = o.reveal_expires_at.isoformat(timespec="seconds")
        out.reveal_remaining_seconds = rem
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
    """Buat pesanan baru, validasi waktu & stok, lalu hitung total di server."""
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
        menu.order_count += qty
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
        pickup_code=_generate_pickup_code(db, vendor.id),
        vendor_id=vendor.id,
        customer_name=data.customer_name,
        pickup_time=data.pickup_time,
        note=data.note,
        total=total,
        status=OrderStatus.CREATED,
        created_at=now,
        items=order_items,
    )
    db.add(order)
    db.commit()
    return _order_out(_load_order(db, order.token))


def get_order(db: Session, token: str) -> OrderOut:
    order = _load_order(db, token)
    _expire_reveal_if_needed(db, order)
    return _order_out(order)


def reveal_order(db: Session, token: str) -> OrderOut:
    """Buka kode verifikasi selama 30 detik sebelum pesanan otomatis lunas & dihapus."""
    order = _load_order(db, token)
    _expire_reveal_if_needed(db, order)
    if order.status == OrderStatus.CREATED:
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
    db.delete(order)
    db.commit()
    return OrderCompletedOut(detail="Pesanan telah otomatis lunas dan dihapus dari database.")
