"""Skema response katalog untuk bagian Pengguna."""
from __future__ import annotations

from pydantic import BaseModel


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
