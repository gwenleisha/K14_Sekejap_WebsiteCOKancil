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
        with engine.begin() as conn:
            menu_cols = {
                row[1] for row in conn.exec_driver_sql("PRAGMA table_info(menu_items)").fetchall()
            }
            if menu_cols and "order_count" not in menu_cols:
                conn.exec_driver_sql(
                    "ALTER TABLE menu_items ADD COLUMN order_count INTEGER NOT NULL DEFAULT 0"
                )
            order_cols = {
                row[1] for row in conn.exec_driver_sql("PRAGMA table_info(orders)").fetchall()
            }
            if order_cols:
                for col, col_type in {
                    "revealed_at": "DATETIME",
                    "reveal_expires_at": "DATETIME",
                }.items():
                    if col not in order_cols:
                        conn.exec_driver_sql(f"ALTER TABLE orders ADD COLUMN {col} {col_type}")
