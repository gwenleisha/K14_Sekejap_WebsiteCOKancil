#!/usr/bin/env sh
# Jalankan server Sekejap (macOS / Linux). Buka http://127.0.0.1:8000 setelah server jalan.
set -e
cd "$(dirname "$0")/backend"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
echo "[Sekejap] Server berjalan di http://127.0.0.1:8000  (Ctrl+C untuk berhenti)"
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
