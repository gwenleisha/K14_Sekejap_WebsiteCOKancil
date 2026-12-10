@echo off
REM Jalankan panel pengelola Sekejap (Windows) di http://127.0.0.1:5000
REM Server pembeli (backend pengguna) dijalankan terpisah dengan run.bat di folder utama proyek.
REM Tekan Ctrl+C atau tutup jendela ini untuk mematikan server pengelola.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo [Sekejap] Membuat virtual environment...
  python -m venv .venv || goto :error
)
echo [Sekejap] Memasang dependensi...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :error
if not exist ".env" copy ".env.example" ".env" >nul
echo [Sekejap] Panel pengelola: http://127.0.0.1:5000/pengelola/login
".venv\Scripts\python.exe" app.py
goto :eof
:error
echo [Sekejap] Gagal. Pastikan Python 3.10+ terpasang dan ada di PATH.
pause
