"""Router API untuk bagian Pengguna (pembeli)."""
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from . import service
from .schemas import CustomerIn, FavoriteOut, OrderCompletedOut, OrderCreate, OrderOut, VendorOut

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
    summary="1. Buat pesanan baru (menunggu bukti bayar QRIS)",
)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    return service.create_order(db, data)


@router.get("/orders/{token}", response_model=OrderOut, summary="Lihat status pesanan")
def get_order(token: str, db: Session = Depends(get_db)):
    return service.get_order(db, token)


@router.post(
    "/orders/{token}/receipt",
    response_model=OrderOut,
    summary="2. Unggah & verifikasi screenshot bukti bayar QRIS",
)
def upload_receipt(token: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    max_read = (config.settings.receipt_max_mb + 1) * 1024 * 1024
    data = file.file.read(max_read)
    return service.verify_payment_receipt(db, token, data)


@router.get("/orders/{token}/receipt", summary="Ambil gambar bukti pembayaran pesanan")
def get_receipt(token: str, db: Session = Depends(get_db)):
    return FileResponse(service.get_receipt_path(db, token))


@router.post(
    "/orders/{token}/customer",
    response_model=OrderOut,
    summary="3. Isi nama pembeli -> siapkan kode verifikasi (tersembunyi)",
)
def submit_customer(token: str, data: CustomerIn, db: Session = Depends(get_db)):
    return service.submit_customer(db, token, data.name)


@router.post(
    "/orders/{token}/reveal",
    response_model=OrderOut,
    summary="4. Tampilkan kode verifikasi (berlaku 30 detik)",
)
def reveal_order(token: str, db: Session = Depends(get_db)):
    return service.reveal_order(db, token)


@router.post(
    "/orders/{token}/complete",
    response_model=OrderCompletedOut,
    summary="5. Tandai pesanan lunas dan hapus dari database",
)
def complete_order(token: str, db: Session = Depends(get_db)):
    return service.complete_order(db, token)
