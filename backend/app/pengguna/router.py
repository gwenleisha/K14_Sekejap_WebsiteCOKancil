"""Router API katalog untuk bagian Pengguna (pembeli)."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from . import service
from .schemas import FavoriteOut, VendorOut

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
