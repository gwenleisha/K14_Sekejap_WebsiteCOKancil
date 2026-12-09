/* Sekejap – logika halaman frontend terhubung ke backend bagian Pengguna (FastAPI). */

/* ---------- data dari backend ---------- */
let V = [];   // [{ id, n, d, k, m: [[nama, harga, 'Tenant '+code, imageKey, isAvailable, menuId], ...] }]
let FAV = []; // 3 menu favorit mahasiswa dari /api/pengguna/favorites
let loading = true;
let loadErr = '';

const toV = v => ({
  id: v.code,
  n: v.name,
  d: v.description,
  c: '--c2',
  k: v.image_key,
  m: v.menu.map(m => [m.name, m.price, 'Tenant ' + v.code, m.image_key, m.is_available, m.id]),
});

/* ---------- utilitas ---------- */
const rp = n => 'Rp' + Number(n).toLocaleString('id-ID');
const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const $ = id => document.getElementById(id);
const errBox = () => s.err ? `<div class="note err" role="alert">${esc(s.err)}</div>` : '';

/* ---------- state & timer ---------- */
const mk = () => ({ step: 'home', v: null, cart: {}, carts: {}, name: '', note: '', slot: '', q: '', order: null, busy: false, err: '', modal: false, completedInfo: null, receiptFile: null, receiptPreview: '' });
let s = mk();
let cdTimer = null, cdDeadline = 0, cdTotal = 30, completing = false;
function clearTimer() { if (cdTimer) { clearInterval(cdTimer); cdTimer = null; } }
function clearReceipt() { if (s.receiptPreview) { URL.revokeObjectURL(s.receiptPreview); } s.receiptFile = null; s.receiptPreview = ''; }

const items = () => s.v ? s.v.m.map((m, i) => ({ i, id: m[5], name: m[0], p: m[1], q: s.cart[i] || 0 })).filter(x => x.q) : [];
const sum = () => items().reduce((a, x) => a + x.p * x.q, 0);
const cnt = () => items().reduce((a, x) => a + x.q, 0);
const prog = n => `<div class="steps" aria-hidden="true">${[1, 2, 3, 4].map(i => `<i class="${i <= n ? 'on' : ''}"></i>`).join('')}</div>`;
const lines = () => items().map(x => `<div class="row"><span>${x.q}× ${esc(x.name)}</span><span>${rp(x.p * x.q)}</span></div>`).join('');
const oLines = o => o.items.map(x => `<div class="row"><span>${x.quantity}× ${esc(x.name)}</span><span>${rp(x.subtotal)}</span></div>`).join('');
const oMeta = o => `<div class="row mt"><span>Jam ambil</span><span>${esc(o.pickup_time)}</span></div>${o.note ? `<div class="row mt"><span>Catatan</span><span>${esc(o.note)}</span></div>` : ''}`;

/* ---------- link pesanan (#pesanan=TOKEN) agar tiket bisa dibuka lagi ---------- */
const setHash = t => history.replaceState(null, '', '#pesanan=' + encodeURIComponent(t));
const clearHash = () => { if (location.hash) history.replaceState(null, '', location.pathname + location.search); };
const hashToken = () => { const m = location.hash.match(/^#pesanan=([\w-]+)$/); return m ? decodeURIComponent(m[1]) : ''; };

/* ---------- navigasi ---------- */
function go(st, reset) {
  clearTimer();
  if (reset) { clearReceipt(); s = mk(); clearHash(); }
  else { s.step = st; s.err = ''; s.modal = false; }
  render();
  scrollTo(0, 0);
}

function jump(id) {
  clearTimer();
  if (s.step !== 'home') { clearReceipt(); s = mk(); clearHash(); render(); }
  const el = $(id);
  if (el) el.scrollIntoView();
}

function pick(id) {
  clearTimer();
  const found = V.find(v => v.id === id);
  if (!found) return;
  s.v = found;
  s.cart = (s.carts[id] = s.carts[id] || {});
  s.err = '';
  s.step = 'menu';
  render();
  scrollTo(0, 0);
}

function chg(i, d) {
  if (d > 0 && s.v.m[i][4] === false) return;
  const y = scrollY;
  s.cart[i] = Math.max(0, (s.cart[i] || 0) + d);
  s.err = '';
  render();
  scrollTo(0, y);
}

function rerender() { const y = scrollY; render(); scrollTo(0, y); }

function render() {
  clearTimer();
  render0();
  if (s.step === 'home') drawV();
  if (s.step === 'menu') chkT();
  if (s.step === 'done' && s.order && s.order.status === 'revealed') {
    startCountdown(s.order.reveal_remaining_seconds ?? 0, s.order.reveal_duration_seconds || 30);
  }
}

/* ---------- render per halaman ---------- */
function render0() {
  const a = $('app'), mb = $('mbar');
  mb.className = 'mbar';

  if (s.step === 'panel') {
    a.innerHTML = `<div class="w pg"><button class="back" onclick="go('home')">‹ Kembali</button><h1>Panel vendor</h1><p style="color:var(--muted);margin:6px 0 22px;max-width:60ch">Contoh tampilan. Vendor menggeser tombol ke "Habis" saat stok selesai, dan menu itu langsung tidak bisa dipesan pembeli. Coba geser, lalu buka menu vendornya.</p><div class="grid">${V.map((v, vi) => `<div class="card"><h3 style="margin-bottom:10px">${esc(v.n)}</h3>${v.m.slice(0, 5).map((m, i) => { const ok = m[4] !== false; return `<div class="row" style="align-items:center;padding:8px 0"><span>${esc(m[0])}</span><button class="sw${ok ? ' on' : ''}" role="switch" aria-checked="${ok}" aria-label="${esc(m[0])} tersedia" onclick="tog(${vi},${i})"><i></i><span>${ok ? 'Tersedia' : 'Habis'}</span></button></div>`; }).join('')}</div>`).join('')}</div></div>`;
    return;
  }

  if (s.step === 'home') {
    const favHtml = FAV.length
      ? FAV.map((f, r) => `<button class="fav${f.is_available ? '' : ' off'}" onclick="pick('${esc(f.vendor_code)}')"><span class="rk">${r + 1}</span><div class="ph">${art(f.image_key, f.item_name)}</div><b>${esc(f.item_name)}</b><small>${esc(f.vendor_name)} · ${rp(f.price)}</small></button>`).join('')
      : `<p class="empty">${loading ? 'Memuat menu favorit…' : esc(loadErr || 'Belum ada menu favorit.')}</p>`;

    a.innerHTML = `<div class="w hero2"><div class="hl"><p class="kick">Pre-order Kantin Fasilkom UI</p><h1>Kantin Fasilkom,<br>tanpa antre.</h1><p class="lead">Pesan dari kelas atau lab, bayar lewat QRIS, lalu ambil bungkusanmu begitu sampai di kantin. Tidak perlu ikut antre saat jam istirahat.</p><button class="btn" onclick="jump('vendor')">Pesan sekarang</button></div>
  <div class="stage2" aria-hidden="true"><div class="tan"></div><div class="circ">${art('sate')}</div><div class="stk big">Dibungkus</div></div></div>
  <section class="sec"><div class="w"><h2>Favorit mahasiswa</h2><p>Tiga menu yang paling sering dibungkus.</p><div class="favs t3">${favHtml}</div></div></section>
  <section class="sec" id="vendor"><div class="w"><div class="srch"><input id="vq" type="search" aria-label="Cari vendor atau menu" placeholder="Cari vendor atau menu, mis. sate, katsu, ayam geprek" value="${esc(s.q)}" oninput="s.q=this.value;drawV()"></div><h2>Mau beli di mana?</h2><p>Pilih vendor kantin. Semua pesanan dibungkus, jadi bisa langsung dibawa ke kelas atau lab.</p>${errBox()}<div class="cats" id="vcats"></div></div></section>
  <section class="sec" id="menu"><div class="w"><h2>Menu</h2><p>Satu menu pilihan dari tiap vendor. Ketik di kolom pencarian untuk melihat menu lainnya.</p><div class="favs" id="mfav"></div></div></section>
  <section class="sec" id="cara"><div class="w"><h2>Cara kerja</h2><p>Empat langkah dari layar ponsel ke bungkusan di tanganmu.</p><div class="how">
  <div><b>1</b><h3>Pilih menu</h3><p>Buka website, pilih vendor kantin dan makanan yang kamu mau.</p></div>
  <div><b>2</b><h3>Bayar QRIS &amp; unggah bukti</h3><p>Scan QRIS, lalu unggah screenshot bukti bayar untuk verifikasi otomatis.</p></div>
  <div><b>3</b><h3>Isi nama</h3><p>Masukkan namamu, lalu kamu mendapat kode pesanan.</p></div>
  <div><b>4</b><h3>Ambil</h3><p>Datang ke kantin Fasilkom, sebut nama atau tunjukkan kode ke vendor.</p></div></div></div></section>
  <section class="sec" id="untuk-vendor"><div class="w"><div class="band"><div><h2>Vendor cukup pakai WhatsApp</h2><p>Tidak perlu aplikasi tambahan. Setiap pesanan yang sudah dibayar langsung masuk ke WA vendor, lengkap dengan nama pembeli, jam ambil, dan catatan.</p><button class="btn" style="margin-top:18px;background:var(--org)" onclick="go('panel')">Coba panel ketersediaan</button></div><div class="wa"><b>Pesanan K7R3</b><br>Nama: Budi<br>2x 10 sate ayam, 1x Lontong<br>Ambil jam 12:15<br>Catatan: tanpa pedas<br>Dibungkus · Sudah dibayar Rp31.000</div></div></div></section>`;
  }

  if (s.step === 'menu') {
    const btnTxt = s.busy ? 'Membuat pesanan…' : 'Lanjut bayar';
    a.innerHTML = `<div class="w pg"><button class="back" onclick="go('home')">‹ Semua vendor</button>${prog(1)}<h1>${esc(s.v.n)}</h1><p style="color:var(--muted);margin:0">${esc(s.v.d)}. Semua pesanan dibungkus.</p>
  <div class="two"><div class="mgrid">` + s.v.m.map((m, i) => {
      const q = s.cart[i] || 0;
      const ok = m[4] !== false;
      return `<div class="item${ok ? '' : ' off'}"><div class="ph">${art(m[3], m[0])}</div><div><b>${esc(m[0])}</b><small>${esc(m[2])}</small><div class="pr">${rp(m[1])}</div></div><div class="qty">${!ok ? '<span class="hbs">Habis</span>' : q ? `<button onclick="chg(${i},-1)" aria-label="Kurangi ${esc(m[0])}">−</button><b>${q}</b><button onclick="chg(${i},1)" aria-label="Tambah ${esc(m[0])}">+</button>` : `<button class="add" onclick="chg(${i},1)">Tambah</button>`}</div></div>`;
    }).join('') + `</div>
  <aside class="side card"><h3 style="margin-bottom:14px">Pesananmu</h3>${cnt() ? lines() + `<div class="row total"><span>Total</span><span>${rp(sum())}</span></div>` + form() : `<p style="color:var(--muted);margin:0">Belum ada pesanan. Tambah menu di sebelah kiri.</p>`}
  ${errBox()}<button class="btn full" id="pb" style="margin-top:18px" ${cnt() && !s.busy ? '' : 'disabled'} onclick="checkout()">${btnTxt}</button></aside></div></div>`;
    if (cnt()) {
      mb.className = 'mbar on';
      mb.innerHTML = `<button class="btn full" ${s.busy ? 'disabled' : ''} onclick="checkout()">${s.busy ? btnTxt : `${cnt()} item · Bayar ${rp(sum())}`}</button>`;
    }
  }

  if (s.step === 'pay') {
    const o = s.order;
    const upInner = s.receiptPreview
      ? `<img class="up-prev" src="${s.receiptPreview}" alt="Pratinjau bukti pembayaran"><span class="up-meta"><b>${esc(s.receiptFile.name)}</b><small>Klik untuk ganti screenshot</small></span>`
      : `<span class="up-meta"><b>Unggah screenshot bukti bayar</b><small>Pilih gambar JPG, PNG, atau WEBP yang menampilkan status berhasil &amp; nominal ${rp(o.total)}.</small></span>`;
    a.innerHTML = `<div class="w pg"><button class="back" onclick="editOrder()">‹ Ubah pesanan</button>${prog(2)}<h1>Bayar dengan QRIS</h1>
  <div class="two"><div class="card"><h3 style="margin-bottom:14px">Ringkasan</h3><p class="mt" style="margin:0 0 10px">${esc(o.vendor_name)}</p>${oLines(o)}${oMeta(o)}<div class="row total"><span>Total</span><span>${rp(o.total)}</span></div></div>
  <div class="card center"><svg class="qr" viewBox="0 0 21 21" shape-rendering="crispEdges" role="img" aria-label="Contoh kode QRIS">${qr()}</svg><b class="amt">${rp(o.total)}</b><small style="color:var(--muted)">Contoh tampilan QRIS. Scan lalu unggah screenshot bukti bayar.${o.expires_at_label ? `<br>Berlaku sampai pukul ${esc(o.expires_at_label)}` : ''}</small><label class="upbox${s.receiptPreview ? ' has' : ''}" for="rcpt">${upInner}</label><input id="rcpt" class="sr-only" type="file" accept="image/jpeg,image/png,image/webp" onchange="pickReceipt(this.files[0])"><button class="btn full" ${s.receiptFile && !s.busy ? '' : 'disabled'} onclick="submitReceipt()">${s.busy ? 'Memverifikasi bukti…' : 'Verifikasi bukti & lanjut'}</button>${errBox()}</div></div></div>`;
  }

  if (s.step === 'name') {
    const rcpt = s.order && s.order.receipt;
    a.innerHTML = `<div class="w pg" style="max-width:560px"><div style="margin-bottom:6px">${prog(3)}</div><h1>Pembayaran diterima</h1><p style="color:var(--muted);margin:0 0 16px">Satu langkah lagi, supaya vendor tahu pesanan ini milikmu.</p>
  ${rcpt ? `<div class="rcpt-ok">✓ Bukti pembayaran terverifikasi (${rp(rcpt.amount ?? s.order.total)}${rcpt.date ? ` · ${esc(rcpt.date)}` : ''})</div>` : ''}
  <label for="nm">Nama untuk pesanan</label><input id="nm" autocomplete="given-name" maxlength="40" placeholder="Contoh: Budi" value="${esc(s.name)}" oninput="s.name=this.value;$('ok').disabled=!this.value.trim()||s.busy" onkeydown="if(event.key==='Enter')done()">
  <div class="note">Saat mengambil, sebut nama ini lalu buka kode verifikasi di halaman berikutnya.</div>
  ${errBox()}
  <button class="btn full" id="ok" style="margin-top:20px" ${s.name.trim() && !s.busy ? '' : 'disabled'} onclick="done()">${s.busy ? 'Mengirim…' : 'Kirim pesanan ke vendor'}</button></div>`;
  }

  if (s.step === 'done') {
    const o = s.order;
    const rev = o.status === 'revealed' && o.pickup_code;
    const dur = o.reveal_duration_seconds || 30;
    const rem = Math.max(0, o.reveal_remaining_seconds ?? dur);
    const pct = Math.max(0, Math.min(100, (rem / dur) * 100));
    const vendorObj = s.v || V.find(v => v.id === o.vendor_code);
    const vendorImg = vendorObj ? vendorObj.k : 'nasi';
    const list = o.items.map(x => `${x.quantity}x ${x.name}`).join(', ');
    const shownCode = rev ? o.pickup_code : '••••';
    const msg = `Pesanan ${shownCode}\nNama: ${o.customer_name}\n${list}\nAmbil jam ${o.pickup_time}${o.note ? '\nCatatan: ' + o.note : ''}\nDibungkus · Sudah dibayar ${rp(o.total)}`;

    a.innerHTML = `<div class="w pg">${prog(4)}<h1>${rev ? 'Tunjukkan kode ini ke vendor' : 'Pesanan terkirim'}</h1><div class="two"><div class="ticket"><div class="ph">${art(vendorImg, o.vendor_name)}</div><p>Pesanan atas nama <b>${esc(o.customer_name)}</b></p>${rev ? `<div class="code">${esc(o.pickup_code)}</div><p>Ambil jam <b>${esc(o.pickup_time)}</b> di ${esc(o.vendor_name)}</p><div class="cd-wrap"><div class="cd-pill">Kode hilang dalam <span id="cd-sec">${rem}</span> detik</div><div class="cd-bar"><i id="cd-fill" style="width:${pct}%"></i></div></div>` : `<div class="code masked" aria-label="Kode verifikasi tersembunyi">• • • •</div><p>Ambil jam <b>${esc(o.pickup_time)}</b> di ${esc(o.vendor_name)}</p><div class="reveal-box"><button class="btn full reveal-btn" onclick="openRevealModal()">Klik ini hanya ketika sudah mau ambil makanan</button><small style="opacity:.85">Kode verifikasi hanya muncul ${dur} detik. Setelah itu kode hilang dan pesanan otomatis lunas &amp; dihapus.</small></div>`}</div>
  <div><div class="card"><h3 style="margin-bottom:14px">Pesananmu</h3>${oLines(o)}${oMeta(o)}<div class="row total"><span>Dibayar</span><span>${rp(o.total)}</span></div></div>
  <h3 style="margin:22px 0 10px">Yang diterima vendor lewat WhatsApp</h3><div class="wa"><b>Pesanan ${esc(shownCode)}</b><br>Nama: ${esc(o.customer_name)}<br>${esc(list)}<br>Ambil jam ${esc(o.pickup_time)}${o.note ? '<br>Catatan: ' + esc(o.note) : ''}<br>Dibungkus · Sudah dibayar ${rp(o.total)}</div>
  ${errBox()}
  <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:22px"><a class="btn" style="text-decoration:none;background:#1FA855;color:#fff" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent(msg)}">Coba kirim ke WhatsApp (demo)</a><button class="btn ghost" onclick="go('home',1)">Pesan lagi</button></div><p style="color:var(--muted);font-size:13.5px;margin:10px 0 0">Demo saja: di versi asli pesan ini terkirim otomatis ke vendor setelah QRIS terbayar. Simpan tautan halaman ini sampai kamu mengambil pesanan.</p></div></div>
  ${s.modal ? `<div class="modal-bg" role="dialog" aria-modal="true" aria-labelledby="modal-title" onclick="if(event.target===this)closeRevealModal()"><div class="modal"><h3 id="modal-title">Tampilkan kode verifikasi?</h3><p>Pastikan kamu sudah berada di depan <b>${esc(o.vendor_name)}</b>. Kode hanya tampil selama <b>${dur} detik</b>. Setelah waktu habis, kode akan hilang dan pesanan otomatis dianggap lunas serta dihapus dari database.</p>${errBox()}<div class="modal-act"><button class="btn ghost" ${s.busy ? 'disabled' : ''} onclick="closeRevealModal()">Batal</button><button class="btn reveal-btn" ${s.busy ? 'disabled' : ''} onclick="confirmReveal()">${s.busy ? 'Membuka kode…' : 'Ya, tampilkan kode'}</button></div></div></div>` : ''}</div>`;
  }

  if (s.step === 'completed') {
    const info = s.completedInfo;
    a.innerHTML = `<div class="w pg">${prog(4)}<h1 style="text-align:center">Pesanan selesai &amp; lunas</h1><div class="card done-card"><div class="done-ico" aria-hidden="true">✓</div><h3 style="font-size:24px;margin-bottom:10px">Waktu verifikasi habis</h3><p style="color:var(--muted);margin:0 0 24px">${info ? `Pesanan atas nama <b>${esc(info.name)}</b> di <b>${esc(info.vendor)}</b> (${rp(info.total)}) ` : 'Pesanan ini '}sudah otomatis lunas dan dihapus dari database. Kode verifikasi tidak lagi berlaku.</p><button class="btn" onclick="go('home',1)">Pesan lagi</button></div></div>`;
  }
}

/* ---------- jam ambil & catatan ---------- */
function def() {
  const d = new Date(Date.now() + 15 * 60000);
  d.setMinutes(Math.ceil(d.getMinutes() / 5) * 5, 0, 0);
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}

function tOk() {
  if (!s.slot) return false;
  const [h, m] = s.slot.split(':').map(Number), n = new Date();
  return h * 60 + m >= n.getHours() * 60 + n.getMinutes() + 5;
}

function chkT() {
  const b = $('pb'), h = $('th');
  if (!b) return;
  const ok = tOk();
  b.disabled = !cnt() || !ok || s.busy;
  if (h) h.textContent = ok ? '' : 'Pilih jam minimal 5 menit dari sekarang.';
}

function form() {
  if (!s.slot) s.slot = def();
  return `<div class="fld"><label for="tm">Jam ambil</label><input type="time" id="tm" value="${esc(s.slot)}" oninput="s.slot=this.value;chkT()"><small id="th" class="warn"></small></div><div class="fld"><label for="nt">Catatan untuk vendor</label><input id="nt" maxlength="80" placeholder="Contoh: tanpa pedas" value="${esc(s.note)}" oninput="s.note=this.value"></div>`;
}

const meta = () => `<div class="row mt"><span>Jam ambil</span><span>${esc(s.slot)}</span></div>${s.note.trim() ? `<div class="row mt"><span>Catatan</span><span>${esc(s.note)}</span></div>` : ''}`;

/* ---------- panel vendor (demo lokal sementara) ---------- */
function tog(vi, i) {
  const y = scrollY, m = V[vi].m[i];
  m[4] = m[4] === false;
  render();
  scrollTo(0, y);
}

/* ---------- daftar vendor & pencarian ---------- */
function drawV() {
  const vc = $('vcats'), mf = $('mfav');
  if (!V.length) {
    vc.innerHTML = loading
      ? '<p class="empty">Memuat vendor…</p>'
      : `<p class="empty">${esc(loadErr || 'Belum ada vendor.')} <button class="btn ghost" style="padding:8px 16px;margin-left:8px" onclick="boot()">Coba lagi</button></p>`;
    mf.innerHTML = '';
    return;
  }

  const q = s.q.trim().toLowerCase(), has = x => !q || x.toLowerCase().includes(q);
  const L = V.filter(v => has(v.n + ' ' + v.d + ' ' + v.m.map(m => m[0]).join(' ')));
  vc.innerHTML = L.length
    ? L.map(v => `<button class="cat" onclick="pick('${esc(v.id)}')"><div class="ph">${art(v.k, v.n)}</div>${esc(v.n)}</button>`).join('')
    : `<p class="empty">Tidak ada vendor yang cocok dengan "${esc(s.q)}".</p>`;

  let M = [];
  if (q) {
    V.forEach(v => v.m.forEach(m => { if (has(m[0] + ' ' + v.n)) M.push([v, m]); }));
    M = M.slice(0, 24);
  } else {
    M = V.map(v => [v, v.m.find(m => m[3] === v.k) || v.m[0]]).filter(pair => pair[1]);
  }
  mf.innerHTML = M.length
    ? M.map(([v, m]) => { const off = m[4] === false; return `<button class="fav${off ? ' off' : ''}" onclick="pick('${esc(v.id)}')"><div class="ph">${art(m[3], m[0])}</div><b>${esc(m[0])}</b><small>${esc(v.n)} · ${rp(m[1])}</small>${off ? '<small>Habis</small>' : ''}</button>`; }).join('')
    : `<p class="empty">Tidak ada menu yang cocok dengan "${esc(s.q)}".</p>`;
}

/* ---------- alur pesanan: checkout -> upload bukti OCR -> isi nama -> reveal ---------- */
async function checkout() {
  if (s.busy || !cnt()) return;
  if (!tOk()) { s.err = 'Pilih jam ambil minimal 5 menit dari sekarang.'; rerender(); return; }
  s.busy = true;
  s.err = '';
  rerender();
  try {
    const o = await API.createOrder({
      vendor_code: s.v.id,
      items: items().map(x => ({ menu_item_id: x.id, quantity: x.q })),
      pickup_time: s.slot,
      note: s.note.trim(),
    });
    s.order = o;
    s.busy = false;
    setHash(o.token);
    go('pay');
  } catch (e) {
    s.busy = false;
    s.err = e.message;
    rerender();
  }
}

function pickReceipt(file) {
  if (!file || s.busy) return;
  clearReceipt();
  s.receiptFile = file;
  s.receiptPreview = URL.createObjectURL(file);
  s.err = '';
  rerender();
}

async function submitReceipt() {
  if (s.busy || !s.receiptFile || !s.order) return;
  s.busy = true;
  s.err = '';
  rerender();
  try {
    const o = await API.uploadReceipt(s.order.token, s.receiptFile);
    clearReceipt();
    s.order = o;
    s.busy = false;
    go('name');
  } catch (e) {
    s.busy = false;
    if (e.status === 410) {
      clearReceipt();
      s.order = null;
      clearHash();
      s.err = e.message;
      go(s.v ? 'menu' : 'home');
      return;
    }
    s.err = e.message;
    rerender();
  }
}

async function done() {
  if (!s.name.trim() || s.busy || !s.order) return;
  s.busy = true;
  s.err = '';
  rerender();
  try {
    s.order = await API.submitCustomer(s.order.token, s.name.trim());
    s.name = s.order.customer_name;
    s.busy = false;
    go('done');
  } catch (e) {
    s.busy = false;
    s.err = e.message;
    rerender();
  }
}

function editOrder() {
  clearTimer();
  clearReceipt();
  s.order = null;
  clearHash();
  go(s.v ? 'menu' : 'home');
}

function openRevealModal() { if (s.busy) return; s.modal = true; s.err = ''; rerender(); }
function closeRevealModal() { if (s.busy) return; s.modal = false; s.err = ''; rerender(); }

async function confirmReveal() {
  if (s.busy || !s.order) return;
  s.busy = true;
  s.err = '';
  rerender();
  try {
    s.order = await API.revealOrder(s.order.token);
    s.busy = false;
    s.modal = false;
    render();
    scrollTo(0, 0);
  } catch (e) {
    s.busy = false;
    if (e.status === 410 || e.status === 404) {
      s.modal = false;
      s.completedInfo = { name: s.order.customer_name, vendor: s.order.vendor_name, total: s.order.total };
      s.order = null;
      clearHash();
      s.step = 'completed';
      render();
      scrollTo(0, 0);
      return;
    }
    s.err = e.message;
    rerender();
  }
}

function startCountdown(remainingSeconds, totalSeconds) {
  clearTimer();
  cdTotal = Math.max(1, totalSeconds || 30);
  cdDeadline = Date.now() + Math.max(0, remainingSeconds) * 1000;
  const tick = () => {
    const leftMs = cdDeadline - Date.now();
    if (leftMs <= 0) {
      finishOrder();
      return;
    }
    const secEl = $('cd-sec'), fillEl = $('cd-fill');
    if (secEl) secEl.textContent = String(Math.ceil(leftMs / 1000));
    if (fillEl) fillEl.style.width = `${Math.max(0, Math.min(100, (leftMs / (cdTotal * 1000)) * 100))}%`;
  };
  tick();
  cdTimer = setInterval(tick, 250);
}

async function finishOrder() {
  if (completing) return;
  completing = true;
  clearTimer();
  const o = s.order;
  if (o) {
    s.completedInfo = { name: o.customer_name, vendor: o.vendor_name, total: o.total };
    try { await API.completeOrder(o.token); } catch (e) { /* sudah otomatis terhapus oleh server */ }
  }
  s.order = null;
  s.modal = false;
  clearHash();
  s.step = 'completed';
  completing = false;
  render();
  scrollTo(0, 0);
}

/* ---------- buka kembali pesanan dari #pesanan=TOKEN ---------- */
async function restore(token) {
  try {
    const o = await API.getOrder(token);
    s.v = V.find(v => v.id === o.vendor_code) || null;
    if (s.v) {
      s.cart = s.carts[s.v.id] = {};
      o.items.forEach(it => {
        const i = s.v.m.findIndex(m => m[5] === it.menu_item_id);
        if (i > -1) s.cart[i] = it.quantity;
      });
    }
    s.slot = o.pickup_time;
    s.note = o.note || '';
    s.name = o.customer_name || '';
    s.order = o;
    s.step = { pending_payment: 'pay', paid: 'name', submitted: 'done', revealed: 'done' }[o.status];
    if (!s.step) {
      s.order = null;
      clearHash();
      s.step = s.v ? 'menu' : 'home';
      s.slot = '';
      s.err = 'Waktu pembayaran pesanan sebelumnya sudah habis. Silakan pesan ulang.';
    }
  } catch (e) {
    clearHash();
    if (e.status === 410) {
      s.completedInfo = null;
      s.step = 'completed';
    }
  }
  render();
  scrollTo(0, 0);
}

/* ---------- contoh QRIS statis (SVG) ---------- */
function qr() {
  let o = '', r = 7;
  const f = (x, y) => (x < 7 && y < 7) || (x > 13 && y < 7) || (x < 7 && y > 13);
  for (let y = 0; y < 21; y++) {
    for (let x = 0; x < 21; x++) {
      let on;
      if (f(x, y)) {
        const lx = x % 14 < 7 ? x % 14 : x - 14, ly = y > 13 ? y - 14 : y;
        const e = Math.max(Math.abs(lx - 3), Math.abs(ly - 3));
        on = e === 3 || e <= 1;
      } else {
        r = (r * 1103515245 + 12345) & 0x7fffffff;
        on = (r >> 8) % 2 === 0;
      }
      if (on) o += `<rect x="${x}" y="${y}" width="1" height="1" fill="#0E1A2B"/>`;
    }
  }
  return o;
}

window.addEventListener('keydown', e => {
  if (e.key === 'Escape' && s.modal) closeRevealModal();
});

/* ---------- muat katalog saat halaman dibuka ---------- */
async function boot() {
  clearTimer();
  loading = true;
  loadErr = '';
  render();
  try {
    const [vendors, favorites] = await Promise.all([API.getVendors(), API.getFavorites(3)]);
    V = vendors.map(toV);
    FAV = favorites;
  } catch (e) {
    loadErr = e.message;
  }
  loading = false;
  const t = hashToken();
  if (t && V.length) await restore(t);
  else render();
}

boot();
