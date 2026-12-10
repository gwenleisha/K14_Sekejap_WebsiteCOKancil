#!/usr/bin/env sh
# Jalankan panel pengelola Sekejap (macOS / Linux) di http://127.0.0.1:5000
# Server pembeli (backend pengguna) dijalankan terpisah dengan ./run.sh di folder utama proyek.
# Tekan Ctrl+C untuk mematikan server pengelola.
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
echo "[Sekejap] Panel pengelola: http://127.0.0.1:5000/pengelola/login"
exec .venv/bin/python app.py
