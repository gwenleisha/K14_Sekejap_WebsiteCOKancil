/* Pembungkus fetch untuk API backend bagian Pengguna (FastAPI). */

const API = (() => {
  // Jika halaman dibuka langsung dari file://, arahkan ke server lokal default.
  const BASE = window.SEKEJAP_API_BASE ?? (location.protocol === 'file:' ? 'http://127.0.0.1:8000' : '');
  const enc = encodeURIComponent;

  async function req(path, opt = {}) {
    let r;
    try {
      const headers = opt.body instanceof FormData
        ? (opt.headers || {})
        : opt.body
          ? { 'Content-Type': 'application/json', ...(opt.headers || {}) }
          : (opt.headers || {});
      r = await fetch(BASE + path, { ...opt, headers });
    } catch (e) {
      const err = new Error('Tidak bisa terhubung ke server. Pastikan backend sudah berjalan.');
      err.status = 0;
      throw err;
    }

    let data = null;
    try { data = await r.json(); } catch (e) { /* respons bukan JSON */ }

    if (!r.ok) {
      const msg = data && typeof data.detail === 'string' ? data.detail : `Terjadi kesalahan (${r.status}).`;
      const err = new Error(msg);
      err.status = r.status;
      throw err;
    }
    return data;
  }

  return {
    getVendors: () => req('/api/pengguna/vendors'),
    getFavorites: (limit = 3) => req('/api/pengguna/favorites?limit=' + limit),
    createOrder: body => req('/api/pengguna/orders', { method: 'POST', body: JSON.stringify(body) }),
    getOrder: token => req('/api/pengguna/orders/' + enc(token)),
    uploadReceipt: (token, file) => {
      const fd = new FormData();
      fd.append('file', file);
      return req(`/api/pengguna/orders/${enc(token)}/receipt`, { method: 'POST', body: fd });
    },
    receiptUrl: token => BASE + '/api/pengguna/orders/' + enc(token) + '/receipt',
    submitCustomer: (token, name) =>
      req(`/api/pengguna/orders/${enc(token)}/customer`, {
        method: 'POST',
        body: JSON.stringify({ name }),
      }),
    revealOrder: token => req(`/api/pengguna/orders/${enc(token)}/reveal`, { method: 'POST' }),
    completeOrder: token => req(`/api/pengguna/orders/${enc(token)}/complete`, { method: 'POST' }),
  };
})();
