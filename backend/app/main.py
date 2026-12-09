"""Aplikasi FastAPI Sekejap: inisialisasi database + API katalog + frontend statis."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import SessionLocal, init_db
from .pengguna.router import router as pengguna_router
from .seed import sync_from_file

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("sekejap")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.seed_on_startup and settings.seed_file.exists():
        with SessionLocal() as db:
            sync_from_file(db, settings.seed_file)
    log.info("Backend Sekejap siap")
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Inisialisasi FastAPI Sekejap dan endpoint katalog untuk bagian pengguna.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET"],
    allow_headers=["Content-Type"],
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
