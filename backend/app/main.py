"""Aplikasi FastAPI Sekejap: API pengguna + menyajikan frontend statis."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import SessionLocal, init_db
from .pengguna.router import router as pengguna_router
from .pengguna.service import OrderError, cleanup_expired_reveals
from .seed import sync_from_file

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("sekejap")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        if settings.seed_on_startup and settings.seed_file.exists():
            sync_from_file(db, settings.seed_file)
        cleanup_expired_reveals(db)
    log.info("Backend Sekejap siap")
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API pre-order kantin Sekejap untuk bagian pengguna.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(OrderError)
async def _order_error(_req: Request, exc: OrderError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(RequestValidationError)
async def _validation_error(_req: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    msg = str(first.get("msg", "Data tidak valid")).removeprefix("Value error, ")
    field = ".".join(str(p) for p in first.get("loc", [])[1:])
    return JSONResponse(
        status_code=422,
        content={"detail": f"{msg}" + (f" ({field})" if field else "")},
    )


@app.get("/api/health", tags=["Sistem"])
def health():
    return {"status": "ok"}


app.include_router(pengguna_router)

# Frontend disajikan dari root "/" (harus didaftarkan paling akhir).
if settings.frontend_dir.exists():
    app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
else:  # pragma: no cover
    log.warning("Folder frontend tidak ditemukan: %s", settings.frontend_dir)
