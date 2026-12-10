"""Koneksi database SQLite (SQLAlchemy 2.0)."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings

if settings.database_url.startswith("sqlite:///"):
    Path(settings.database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)


@event.listens_for(engine, "connect")
def _sqlite_pragmas(dbapi_conn, _record):  # pragma: no cover - dipanggil oleh driver
    if settings.database_url.startswith("sqlite"):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """Dependency FastAPI: satu session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from . import models  # noqa: F401  (registrasi tabel)

    Base.metadata.create_all(bind=engine)
    if settings.database_url.startswith("sqlite"):
        recreate_orders = False
        with engine.begin() as conn:
            menu_cols = {
                row[1] for row in conn.exec_driver_sql("PRAGMA table_info(menu_items)").fetchall()
            }
            if menu_cols and "order_count" not in menu_cols:
                conn.exec_driver_sql(
                    "ALTER TABLE menu_items ADD COLUMN order_count INTEGER NOT NULL DEFAULT 0"
                )

            order_rows = conn.exec_driver_sql("PRAGMA table_info(orders)").fetchall()
            if order_rows:
                has_legacy_not_null = any(
                    row[1] in {"customer_name", "pickup_code"} and row[3] == 1
                    for row in order_rows
                )
                if has_legacy_not_null:
                    conn.exec_driver_sql("DROP TABLE IF EXISTS order_items")
                    conn.exec_driver_sql("DROP TABLE IF EXISTS orders")
                    recreate_orders = True
                else:
                    order_cols = {row[1] for row in order_rows}
                    required_cols = {
                        "expires_at": "DATETIME",
                        "paid_at": "DATETIME",
                        "submitted_at": "DATETIME",
                        "revealed_at": "DATETIME",
                        "reveal_expires_at": "DATETIME",
                        "receipt_path": "VARCHAR(255)",
                        "receipt_hash": "VARCHAR(64)",
                        "receipt_tx_ref": "VARCHAR(80)",
                        "receipt_amount": "INTEGER",
                        "receipt_date": "VARCHAR(20)",
                        "wa_status": "VARCHAR(20)",
                        "wa_info": "VARCHAR(255)",
                        "wa_message": "TEXT",
                        "wa_sent_at": "DATETIME",
                    }
                    for col, col_type in required_cols.items():
                        if col not in order_cols:
                            conn.exec_driver_sql(f"ALTER TABLE orders ADD COLUMN {col} {col_type}")

        if recreate_orders:
            Base.metadata.create_all(bind=engine)
