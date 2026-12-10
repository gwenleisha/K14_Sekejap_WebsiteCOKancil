"""Tabel-tabel database SQLite (SQLAlchemy)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class OrderStatus:
    PENDING_PAYMENT = "pending_payment"  # menunggu unggah & verifikasi bukti bayar QRIS
    PAID = "paid"                        # bukti bayar terverifikasi, menunggu nama pembeli
    SUBMITTED = "submitted"              # nama + kode sudah dibuat, kode disembunyikan
    REVEALED = "revealed"                # kode verifikasi sedang ditampilkan (30 detik)
    EXPIRED = "expired"                  # batas waktu bayar habis


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(String(255), default="")
    image_key: Mapped[str] = mapped_column(String(40), default="nasi")
    whatsapp: Mapped[str] = mapped_column(String(20), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    menu_items: Mapped[list[MenuItem]] = relationship(
        back_populates="vendor", order_by="MenuItem.sort_order"
    )


class MenuItem(Base):
    __tablename__ = "menu_items"
    __table_args__ = (UniqueConstraint("vendor_id", "name", name="uq_menu_vendor_name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[int] = mapped_column(Integer)
    image_key: Mapped[str] = mapped_column(String(40), default="nasi")
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    order_count: Mapped[int] = mapped_column(Integer, default=0)

    vendor: Mapped[Vendor] = relationship(back_populates="menu_items")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    pickup_code: Mapped[str | None] = mapped_column(String(8), nullable=True, index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    customer_name: Mapped[str | None] = mapped_column(String(40), nullable=True)
    pickup_time: Mapped[str] = mapped_column(String(5))
    note: Mapped[str] = mapped_column(String(80), default="")
    total: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.PENDING_PAYMENT, index=True)

    receipt_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    receipt_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    receipt_tx_ref: Mapped[str | None] = mapped_column(String(80), nullable=True)
    receipt_amount: Mapped[int | None] = mapped_column(Integer, nullable=True)
    receipt_date: Mapped[str | None] = mapped_column(String(20), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reveal_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # WhatsApp ke vendor (diisi pengguna/whatsapp.py setelah nama pembeli diisi)
    wa_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    wa_info: Mapped[str | None] = mapped_column(String(255), nullable=True)
    wa_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    wa_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    vendor: Mapped[Vendor] = relationship()
    items: Mapped[list[OrderItem]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    menu_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("menu_items.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[int] = mapped_column(Integer)
    quantity: Mapped[int] = mapped_column(Integer)
    subtotal: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")


class UsedReceipt(Base):
    __tablename__ = "used_receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    image_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    tx_ref: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)
    used_at: Mapped[datetime] = mapped_column(DateTime)
