"""Router API untuk bagian Pengguna (pembeli)."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from . import service
from .schemas import FavoriteOut, OrderCompletedOut, OrderCreate, OrderOut, VendorOut

router = APIRouter(prefix="/api/pengguna", tags=["Pengguna"])


@router.get("/vendors", response_model=list[VendorOut], summary="Daftar vendor beserta menunya")
def list_vendors(db: Session = Depends(get_db)):
    return service.list_vendors(db)


@router.get("/vendors/{code}", response_model=VendorOut, summary="Detail satu vendor")
def get_vendor(code: str, db: Session = Depends(get_db)):
    vendor = service.get_vendor(db, code)
    if vendor is None:
        raise HTTPException(status_code=404, detail="Vendor tidak ditemukan")
    return vendor


@router.get("/favorites", response_model=list[FavoriteOut], summary="Daftar menu favorit")
def list_favorites(limit: int = Query(3, ge=1, le=12), db: Session = Depends(get_db)):
    return service.list_favorites(db, limit)


@router.post(
    "/orders",
    response_model=OrderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Buat pesanan baru",
)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    return service.create_order(db, data)


@router.get("/orders/{token}", response_model=OrderOut, summary="Lihat detail pesanan")
def get_order(token: str, db: Session = Depends(get_db)):
    return service.get_order(db, token)


@router.post(
    "/orders/{token}/reveal",
    response_model=OrderOut,
    summary="Tampilkan kode verifikasi (berlaku 30 detik)",
)
def reveal_order(token: str, db: Session = Depends(get_db)):
    return service.reveal_order(db, token)


@router.post(
    "/orders/{token}/complete",
    response_model=OrderCompletedOut,
    summary="Tandai pesanan lunas dan hapus dari database",
)
def complete_order(token: str, db: Session = Depends(get_db)):
    return service.complete_order(db, token)
