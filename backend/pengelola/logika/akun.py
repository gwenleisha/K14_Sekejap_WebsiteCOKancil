# akun.py
# Pemeriksaan login pengelola: satu akun (username + password) yang diatur di config.py
# (atau lewat environment variable SEKEJAP_USERNAME dan SEKEJAP_PASSWORD).
# Vendor tidak punya akun dan tidak membuka website. Vendor menerima pesanan lewat WhatsApp
# yang dikirim server pembeli (backend/app).

import config


def cek_login(username, password):
    """Memeriksa username dan password. Mengembalikan pasangan (berhasil, pesan)."""
    username = username.strip()
    if username == "" or password == "":
        return False, "Username dan password wajib diisi."
    if username != config.USERNAME_PENGELOLA or password != config.PASSWORD_PENGELOLA:
        return False, "Username atau password salah."
    return True, f"Selamat datang, {username}."
