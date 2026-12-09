@echo off
REM Jalankan server Sekejap (Windows). Buka http://127.0.0.1:8000 setelah server jalan.
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo [Sekejap] Membuat virtual environment...
  python -m venv .venv || goto :error
)
echo [Sekejap] Memasang dependensi...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :error
if not exist ".env" copy ".env.example" ".env" >nul
echo [Sekejap] Server berjalan di http://127.0.0.1:8000  (Ctrl+C untuk berhenti)
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
goto :eof
:error
echo [Sekejap] Gagal. Pastikan Python 3.10+ terpasang dan ada di PATH.
pause
