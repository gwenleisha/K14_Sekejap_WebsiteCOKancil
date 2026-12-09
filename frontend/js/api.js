/* Pembungkus fetch untuk API katalog bagian Pengguna (FastAPI). */

const API = (() => {
  // Jika halaman dibuka langsung dari file://, arahkan ke server lokal default.
  const BASE = window.SEKEJAP_API_BASE ?? (location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '');

  async function req(path) {
    let r;
    try {
      r = await fetch(BASE + path);
    } catch (e) {
      throw new Error('Tidak bisa terhubung ke server. Pastikan backend sudah berjalan.');
    }

    let data = null;
    try { data = await r.json(); } catch (e) { /* respons bukan JSON */ }

    if (!r.ok) {
      const msg = data && typeof data.detail === 'string' ? data.detail : `Terjadi kesalahan (${r.status}).`;
      throw new Error(msg);
    }
    return data;
  }

  return {
    getVendors: () => req('/api/pengguna/vendors'),
    getFavorites: (limit = 3) => req('/api/pengguna/favorites?limit=' + limit),
  };
})();
