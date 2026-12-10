"""Konfigurasi aplikasi, dibaca dari environment variable / file .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent

load_dotenv(BACKEND_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _path(name: str, default: Path) -> Path:
    val = os.getenv(name)
    if not val:
        return default
    p = Path(val)
    return p if p.is_absolute() else (BACKEND_DIR / p).resolve()


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Sekejap - Pre-order Kantin Fasilkom UI")
    timezone: str = os.getenv("TIMEZONE", "Asia/Jakarta")

    database_url: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(PROJECT_DIR / 'database' / 'sekejap.db').as_posix()}"
    )
    seed_file: Path = _path("SEED_FILE", PROJECT_DIR / "database" / "vendors.json")
    seed_on_startup: bool = _bool("SEED_ON_STARTUP", True)
    frontend_dir: Path = _path("FRONTEND_DIR", PROJECT_DIR / "frontend")

    min_lead_minutes: int = int(os.getenv("MIN_LEAD_MINUTES", "5"))
    payment_expiry_minutes: int = int(os.getenv("PAYMENT_EXPIRY_MINUTES", "15"))
    reveal_duration_seconds: int = int(os.getenv("REVEAL_DURATION_SECONDS", "30"))
    max_qty_per_item: int = int(os.getenv("MAX_QTY_PER_ITEM", "20"))

    receipt_dir: Path = _path("RECEIPT_DIR", PROJECT_DIR / "database" / "receipts")
    receipt_max_mb: int = int(os.getenv("RECEIPT_MAX_MB", "5"))
    receipt_check_date: bool = _bool("RECEIPT_CHECK_DATE", True)
    receipt_block_duplicate: bool = _bool("RECEIPT_BLOCK_DUPLICATE", True)
    receipt_merchant_keywords: tuple[str, ...] = tuple(
        k.strip().lower() for k in os.getenv("RECEIPT_MERCHANT_KEYWORDS", "").split(",") if k.strip()
    )

    cors_origins: tuple[str, ...] = tuple(
        o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()
    )

    # WhatsApp otomatis ke vendor lewat Fonnte. Token kosong = pesanan tidak dikirim otomatis.
    fonnte_token: str = os.getenv("FONNTE_TOKEN", "").strip()
    fonnte_url: str = os.getenv("FONNTE_URL", "https://api.fonnte.com/send")


settings = Settings()
