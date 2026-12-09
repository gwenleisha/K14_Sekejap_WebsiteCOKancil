"""Sinkronkan katalog vendor & menu dari database/vendors.json ke SQLite.

Pemakaian (dari folder backend):
    python -m app.seed
    python -m app.seed ../database/vendors.json
"""
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal, init_db
from .models import MenuItem, Vendor

log = logging.getLogger("sekejap.seed")


def sync_from_file(db: Session, path: Path) -> tuple[int, int]:
    """Sinkronkan tabel vendors & menu_items dari file JSON (upsert)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    n_vendor = 0
    n_item = 0
    seen_vendor_codes: set[str] = set()

    for v_idx, v in enumerate(data["vendors"]):
        code = v["code"].strip()
        seen_vendor_codes.add(code)
        vendor = db.scalar(select(Vendor).where(Vendor.code == code))
        if vendor is None:
            vendor = Vendor(code=code)
            db.add(vendor)
        vendor.name = v["name"]
        vendor.description = v.get("description", "")
        vendor.image_key = v.get("image", "nasi")
        # Nomor WhatsApp asli diisi lewat panel pengelola dan hanya disimpan di database.
        # Nilai kosong di vendors.json (file ini ikut ke git) tidak menimpa nomor tersebut.
        whatsapp = str(v.get("whatsapp", "") or "").strip()
        if whatsapp or vendor.whatsapp is None:
            vendor.whatsapp = whatsapp
        vendor.is_active = bool(v.get("active", True))
        vendor.sort_order = v_idx
        db.flush()
        n_vendor += 1

        existing = {m.name: m for m in db.scalars(select(MenuItem).where(MenuItem.vendor_id == vendor.id))}
        seen_names: set[str] = set()
        for m_idx, m in enumerate(v.get("menu", [])):
            name = m["name"].strip()
            seen_names.add(name)
            item = existing.get(name)
            if item is None:
                item = MenuItem(
                    vendor_id=vendor.id,
                    name=name,
                    is_available=bool(m.get("available", True)),
                )
                db.add(item)
            item.price = int(m["price"])
            item.image_key = m.get("image", vendor.image_key)
            item.is_active = True
            item.sort_order = m_idx
            n_item += 1

        for name, item in existing.items():
            if name not in seen_names:
                item.is_active = False

    for vendor in db.scalars(select(Vendor)):
        if vendor.code not in seen_vendor_codes:
            vendor.is_active = False

    db.commit()
    log.info("Katalog tersinkron: %d vendor, %d menu", n_vendor, n_item)
    return n_vendor, n_item


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else settings.seed_file
    if not path.exists():
        sys.exit(f"File tidak ditemukan: {path}")
    init_db()
    with SessionLocal() as db:
        n_vendor, n_item = sync_from_file(db, path)
    print(f"OK - {n_vendor} vendor, {n_item} menu tersinkron dari {path}")


if __name__ == "__main__":
    main()
