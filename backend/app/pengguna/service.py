"""Logika layanan katalog bagian Pengguna (daftar vendor & menu favorit)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import MenuItem, Vendor
from .schemas import FavoriteOut, MenuItemOut, VendorOut

DEFAULT_FAVORITES = [
    ("E3", "10 sate ayam"),
    ("F2", "Chicken katsu (+ nasi)"),
    ("E3", "10 tusuk sate ayam + nasi"),
]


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
    picked: list[FavoriteOut] = []
    for code, name in DEFAULT_FAVORITES[:limit]:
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
        if m:
            picked.append(
                FavoriteOut(
                    vendor_code=m.vendor.code,
                    vendor_name=m.vendor.name,
                    item_id=m.id,
                    item_name=m.name,
                    price=m.price,
                    image_key=m.image_key,
                    is_available=m.is_available,
                )
            )
    return picked
