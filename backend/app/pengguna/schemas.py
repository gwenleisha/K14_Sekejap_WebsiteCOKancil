"""Skema request/response API untuk bagian Pengguna (Pydantic v2)."""
from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class MenuItemOut(BaseModel):
    id: int
    name: str
    price: int
    image_key: str
    is_available: bool


class VendorOut(BaseModel):
    id: int
    code: str
    name: str
    description: str
    image_key: str
    menu: list[MenuItemOut]


class FavoriteOut(BaseModel):
    vendor_code: str
    vendor_name: str
    item_id: int
    item_name: str
    price: int
    image_key: str
    is_available: bool
    total_ordered: int = 0


class OrderItemIn(BaseModel):
    menu_item_id: int
    quantity: int = Field(ge=1, le=50)


class OrderCreate(BaseModel):
    vendor_code: str = Field(min_length=1, max_length=8)
    items: list[OrderItemIn] = Field(min_length=1, max_length=50)
    pickup_time: str = Field(description="Jam ambil hari ini, format HH:MM")
    note: str = Field(default="", max_length=80)

    @field_validator("pickup_time")
    @classmethod
    def _validate_time(cls, v: str) -> str:
        v = v.strip()
        if not _TIME_RE.match(v):
            raise ValueError("Format jam ambil harus HH:MM")
        return v

    @field_validator("note")
    @classmethod
    def _clean_note(cls, v: str) -> str:
        return " ".join(v.split())


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("Nama pembeli tidak boleh kosong")
        return v


class ReceiptOut(BaseModel):
    verified: bool = True
    amount: int | None = None
    date: str | None = None
    tx_ref: str | None = None
    image_url: str | None = None


class OrderItemOut(BaseModel):
    menu_item_id: int | None
    name: str
    price: int
    quantity: int
    subtotal: int


class OrderOut(BaseModel):
    token: str
    pickup_code: str | None = None
    vendor_code: str
    vendor_name: str
    customer_name: str | None = None
    pickup_time: str
    note: str
    total: int
    status: str
    expires_at: str | None = None
    expires_at_label: str | None = None
    reveal_expires_at: str | None = None
    reveal_remaining_seconds: int | None = None
    reveal_duration_seconds: int = 30
    created_at: str
    items: list[OrderItemOut]
    receipt: ReceiptOut | None = None


class OrderCompletedOut(BaseModel):
    status: str = "completed"
    deleted: bool = True
    detail: str
