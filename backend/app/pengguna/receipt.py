"""Verifikasi otomatis screenshot bukti pembayaran QRIS memakai OCR lokal (RapidOCR + Pillow)."""
from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .. import config

_OCR_LOCK = Lock()
_OCR_ENGINE = None

_ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}

_FAIL_KEYWORDS = (
    "pembayaran gagal",
    "transaksi gagal",
    "transfer gagal",
    "dibatalkan",
    "ditolak",
    "kadaluarsa",
    "kedaluwarsa",
    "payment failed",
)

_SUCCESS_KEYWORDS = (
    "berhasil",
    "sukses",
    "lunas",
    "telah menerima",
    "pembayaran diterima",
    "payment successful",
    "success",
    "paid",
    "dibayar",
    "selesai",
)

_MONTHS = {
    "jan": 1, "januari": 1, "january": 1,
    "feb": 2, "februari": 2, "february": 2,
    "mar": 3, "maret": 3, "march": 3,
    "apr": 4, "april": 4,
    "mei": 5, "may": 5,
    "jun": 6, "juni": 6, "june": 6,
    "jul": 7, "juli": 7, "july": 7,
    "agu": 8, "agt": 8, "agustus": 8, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "okt": 10, "oktober": 10, "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "des": 12, "desember": 12, "dec": 12, "december": 12,
}

_CURRENCY_RE = re.compile(
    r"(?:rp\.?|idr)\s*([0-9]{1,3}(?:[.,][0-9]{3})+|[0-9]{3,7})(?:[.,]00\b)?",
    re.IGNORECASE,
)
_THOUSANDS_RE = re.compile(r"\b([0-9]{1,3}(?:\.[0-9]{3})+)\b")
_AMOUNT_LINE_RE = re.compile(r"(total|nominal|jumlah|bayar|menerima|transaksi)", re.IGNORECASE)
_TEXT_DATE_RE = re.compile(r"\b([0-3]?\d)\s+([a-zA-Z]{3,9})\s+(20\d{2})\b")
_DMY_DATE_RE = re.compile(r"\b([0-3]?\d)[/-]([01]?\d)[/-](20\d{2})\b")
_YMD_DATE_RE = re.compile(r"\b(20\d{2})[/-]([01]?\d)[/-]([0-3]?\d)\b")
_UUID_LIKE_RE = re.compile(
    r"\b([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}(?:-[0-9a-fA-F]{4,12})?)\b"
)
_REF_LABEL_RE = re.compile(
    r"(?:kode\s+transaksi|no\.?\s*referensi|id\s+transaksi|referensi)\s*[:\-]?\s*([A-Za-z0-9\-_]{8,})",
    re.IGNORECASE,
)


class ReceiptError(Exception):
    """Kesalahan validasi bukti pembayaran."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class ReceiptVerification:
    image_hash: str
    ext: str
    detected_amount: int
    detected_date: date | None
    tx_ref: str | None
    raw_text: str


def _rp(amount: int) -> str:
    return "Rp" + f"{amount:,}".replace(",", ".")


def _get_ocr():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        with _OCR_LOCK:
            if _OCR_ENGINE is None:
                try:
                    from rapidocr_onnxruntime import RapidOCR

                    _OCR_ENGINE = RapidOCR()
                except ImportError:
                    from rapidocr import RapidOCR

                    _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _run_ocr(rgb_array: np.ndarray) -> str:
    engine = _get_ocr()
    res = engine(rgb_array)
    if isinstance(res, tuple):
        items = res[0] or []
        lines = [str(item[1]).strip() for item in items if len(item) >= 2 and str(item[1]).strip()]
        return "\n".join(lines)
    txts = getattr(res, "txts", None) or []
    return "\n".join(str(t).strip() for t in txts if str(t).strip())


def extract_text(image_bytes: bytes) -> tuple[str, str]:
    """Validasi file gambar dan ekstrak teks dengan RapidOCR. Mengembalikan (text, ext)."""
    if not image_bytes:
        raise ReceiptError("File bukti pembayaran kosong.", 422)

    max_bytes = config.settings.receipt_max_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise ReceiptError(
            f"Ukuran gambar terlalu besar (maksimal {config.settings.receipt_max_mb} MB).",
            413,
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
            if fmt not in _ALLOWED_FORMATS:
                raise ReceiptError(
                    "Format gambar tidak didukung. Unggah screenshot JPG, PNG, atau WEBP.",
                    422,
                )
            ext = _ALLOWED_FORMATS[fmt]
            img.load()
            oriented = ImageOps.exif_transpose(img)
            w, h = oriented.size
            if w < 100 or h < 100:
                raise ReceiptError("Resolusi gambar terlalu kecil untuk dibaca.", 422)
            rgb = oriented.convert("RGB")
            if max(w, h) > 1600:
                rgb.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            arr = np.asarray(rgb)
    except ReceiptError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ReceiptError(
            "File harus berupa gambar screenshot bukti bayar (JPG, PNG, atau WEBP) yang valid.",
            422,
        ) from exc

    return _run_ocr(arr), ext


def _has_success_status(text: str) -> bool:
    low = text.lower()
    if any(k in low for k in _FAIL_KEYWORDS):
        return False
    return any(k in low for k in _SUCCESS_KEYWORDS)


def extract_amounts(text: str) -> list[int]:
    """Ekstrak daftar nominal rupiah dari teks OCR (mengembalikan list unik berurutan)."""
    found: list[int] = []

    def _add(raw: str) -> None:
        digits = re.sub(r"[.,]", "", raw)
        if digits.isdigit():
            val = int(digits)
            if val > 0 and val not in found:
                found.append(val)

    for m in _CURRENCY_RE.finditer(text):
        _add(m.group(1))

    for line in text.splitlines():
        if _AMOUNT_LINE_RE.search(line):
            for m in _THOUSANDS_RE.finditer(line):
                _add(m.group(1))

    return found


def extract_dates(text: str) -> list[date]:
    """Ekstrak tanggal transaksi yang dikenali (Indonesia & Inggris)."""
    found: list[date] = []

    def _add(y: int, m: int, d: int) -> None:
        try:
            dt = date(y, m, d)
        except ValueError:
            return
        if dt not in found:
            found.append(dt)

    for m in _TEXT_DATE_RE.finditer(text):
        day_s, mon_s, year_s = m.groups()
        mon = _MONTHS.get(mon_s.lower())
        if mon:
            _add(int(year_s), mon, int(day_s))

    for m in _DMY_DATE_RE.finditer(text):
        day_s, mon_s, year_s = m.groups()
        _add(int(year_s), int(mon_s), int(day_s))

    for m in _YMD_DATE_RE.finditer(text):
        year_s, mon_s, day_s = m.groups()
        _add(int(year_s), int(mon_s), int(day_s))

    return found


def extract_tx_ref(text: str) -> str | None:
    """Ambil kode transaksi/referensi dari struk bila terbaca."""
    m = _UUID_LIKE_RE.search(text)
    if m:
        return m.group(1).lower()

    compact_lines = [line.strip() for line in text.splitlines() if line.strip()]
    joined = "\n".join(compact_lines)
    m_lbl = _REF_LABEL_RE.search(joined)
    if m_lbl and any(ch.isdigit() for ch in m_lbl.group(1)):
        return m_lbl.group(1)

    for idx, line in enumerate(compact_lines[:-1]):
        if re.search(r"(kode\s+transaksi|no\.?\s*referensi|id\s+transaksi)", line, re.IGNORECASE):
            nxt = compact_lines[idx + 1].split()[0].rstrip(".")
            if len(nxt) >= 8 and any(ch.isdigit() for ch in nxt):
                return nxt
    return None


def verify_receipt(
    image_bytes: bytes,
    expected_amount: int,
    today: date,
) -> ReceiptVerification:
    """Verifikasi gambar bukti pembayaran terhadap status berhasil, nominal, dan tanggal."""
    text, ext = extract_text(image_bytes)
    if not text.strip():
        raise ReceiptError(
            "Teks pada bukti pembayaran tidak terbaca. Unggah screenshot yang jelas.",
            422,
        )

    if not _has_success_status(text):
        raise ReceiptError(
            "Status pembayaran berhasil tidak ditemukan pada gambar. "
            "Pastikan mengunggah bukti transaksi QRIS yang berhasil.",
            422,
        )

    amounts = extract_amounts(text)
    if expected_amount not in amounts:
        if amounts:
            detected_str = ", ".join(_rp(a) for a in amounts[:3])
            raise ReceiptError(
                f"Nominal di bukti pembayaran ({detected_str}) tidak sesuai dengan "
                f"total pesanan ({_rp(expected_amount)}).",
                422,
            )
        raise ReceiptError(
            f"Nominal {_rp(expected_amount)} tidak terbaca pada bukti pembayaran. "
            "Unggah screenshot bukti bayar yang menampilkan total transaksi.",
            422,
        )

    dates = extract_dates(text)
    if config.settings.receipt_check_date and dates and today not in dates:
        detected_dt = dates[0].strftime("%d-%m-%Y")
        today_dt = today.strftime("%d-%m-%Y")
        raise ReceiptError(
            f"Tanggal di bukti pembayaran ({detected_dt}) bukan hari ini ({today_dt}).",
            422,
        )

    keywords = config.settings.receipt_merchant_keywords
    if keywords:
        low = text.lower()
        if not any(kw in low for kw in keywords):
            raise ReceiptError(
                "Nama merchant pada bukti pembayaran tidak sesuai dengan kantin.",
                422,
            )

    return ReceiptVerification(
        image_hash=hashlib.sha256(image_bytes).hexdigest(),
        ext=ext,
        detected_amount=expected_amount,
        detected_date=today if today in dates else (dates[0] if dates else None),
        tx_ref=extract_tx_ref(text),
        raw_text=text,
    )


def save_receipt_file(token: str, image_bytes: bytes, ext: str) -> Path:
    config.settings.receipt_dir.mkdir(parents=True, exist_ok=True)
    path = config.settings.receipt_dir / f"{token}.{ext}"
    path.write_bytes(image_bytes)
    return path


def delete_receipt_file(path_str: str | None) -> None:
    if not path_str:
        return
    try:
        Path(path_str).unlink(missing_ok=True)
    except OSError:
        pass
