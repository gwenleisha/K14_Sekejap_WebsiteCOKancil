/* Ilustrasi SVG fallback dan pemetaan foto menu WebP (diekstrak dari sekejap_design.html) */

const P = '<ellipse cx="60" cy="110" rx="44" ry="5" fill="#5a3a18" opacity=".2"/><circle cx="60" cy="60" r="50" fill="url(#pl)"/><circle cx="60" cy="60" r="39" fill="none" stroke="#d8c9a5" stroke-width="1.5" opacity=".8"/>';

const glass = (liq, top) => `<path d="M33 22 L87 22 L81 106 Q60 113 39 106 Z" fill="#fff" opacity=".35"/><path d="M36 34 L84 34 L79 104 Q60 110 41 104 Z" fill="${liq}"/>${top || ''}<g fill="#fff" opacity=".55"><rect x="42" y="40" width="17" height="17" rx="4" transform="rotate(-12 50 48)"/><rect x="62" y="50" width="16" height="16" rx="4" transform="rotate(14 70 58)"/><rect x="48" y="66" width="16" height="16" rx="4" transform="rotate(8 56 74)"/></g><line x1="72" y1="6" x2="63" y2="78" stroke="#e24a4a" stroke-width="5" stroke-linecap="round"/><path d="M40 30 L45 98" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".55"/><path d="M33 22 L87 22 L81 106 Q60 113 39 106 Z" fill="none" stroke="#fff" stroke-width="2" opacity=".8"/>`;

const A = {
  sate: P + '<ellipse cx="86" cy="88" rx="17" ry="9" fill="url(#sc)"/><g fill="#f5d9a0"><circle cx="80" cy="86" r="1.4"/><circle cx="90" cy="90" r="1.4"/><circle cx="86" cy="84" r="1.2"/></g><rect x="22" y="78" width="15" height="15" rx="5" fill="#eef4dc" stroke="#cfdcae"/><rect x="36" y="84" width="15" height="15" rx="5" fill="#eef4dc" stroke="#cfdcae"/><g transform="rotate(-18 60 54)">' + [0, 1, 2, 3].map(i => { const y = 30 + i * 14; return `<line x1="10" y1="${y}" x2="110" y2="${y}" stroke="#dcbd8c" stroke-width="2.6" stroke-linecap="round"/>` + [28, 47, 66].map(x => `<rect x="${x}" y="${y - 6}" width="18" height="12" rx="5" fill="url(#mt)"/><ellipse cx="${x + 7}" cy="${y - 3}" rx="5" ry="1.8" fill="#fff" opacity=".28"/><path d="M${x + 4} ${y + 2}l3 -3M${x + 11} ${y + 3}l3 -3" stroke="#2e1608" stroke-width="1.3" opacity=".6"/>`).join(''); }).join('') + '</g>',
  gado: P + '<ellipse cx="42" cy="48" rx="22" ry="13" fill="url(#lt)" transform="rotate(-25 42 48)"/><ellipse cx="62" cy="40" rx="20" ry="11" fill="#6fbf6b" transform="rotate(20 62 40)"/><g fill="#d3efb4" stroke="#6fae6a" stroke-width="1.5"><circle cx="34" cy="62" r="8"/><circle cx="48" cy="56" r="8"/></g><rect x="68" y="50" width="14" height="14" rx="3" fill="url(#tf)"/><rect x="80" y="60" width="14" height="14" rx="3" fill="url(#tf)"/><ellipse cx="44" cy="80" rx="12" ry="8" fill="#fff" stroke="#e5e5e5"/><circle cx="44" cy="80" r="4.5" fill="#f5b52d"/><ellipse cx="66" cy="86" rx="12" ry="8" fill="#fff" stroke="#e5e5e5"/><circle cx="66" cy="86" r="4.5" fill="#f5b52d"/><path d="M22 66 Q48 52 68 68 T100 60" stroke="url(#sc)" stroke-width="11" fill="none" stroke-linecap="round" opacity=".93"/><g fill="#f0cf94"><circle cx="40" cy="60" r="1.5"/><circle cx="62" cy="62" r="1.5"/><circle cx="84" cy="64" r="1.5"/></g><circle cx="92" cy="84" r="9" fill="#f7e7bf" stroke="#e1c88c"/>',
  tahu: P + '<g><rect x="30" y="42" width="26" height="26" rx="6" fill="url(#tf)"/><rect x="58" y="50" width="26" height="26" rx="6" fill="url(#tf)"/><rect x="40" y="70" width="26" height="22" rx="6" fill="url(#tf)"/><rect x="34" y="46" width="12" height="4" rx="2" fill="#fff" opacity=".45"/><rect x="62" y="54" width="12" height="4" rx="2" fill="#fff" opacity=".45"/></g><ellipse cx="88" cy="40" rx="6" ry="3" fill="#d6322b" transform="rotate(30 88 40)"/>',
  nasi: P + '<path d="M20 80 Q60 6 100 80 Q60 100 20 80Z" fill="#fff" stroke="#dfe7ee"/><path d="M34 74 Q60 30 86 74" fill="none" stroke="#e8eef4" stroke-width="5"/><g fill="#dfe7ee"><circle cx="50" cy="62" r="2"/><circle cx="68" cy="56" r="2"/><circle cx="60" cy="72" r="2"/></g>',
  teh: glass('url(#tea)', '<path d="M36 34 L84 34 L83 42 L37 42Z" fill="#f7c36a" opacity=".6"/><circle cx="82" cy="30" r="9" fill="#ffd54a" stroke="#f0a800"/>'),
  tarik: glass('url(#milk)', '<path d="M36 34 Q48 26 60 34 T84 34 L83 44 L37 44Z" fill="#fff" opacity=".85"/>'),
  kopi: glass('url(#cof)', '<path d="M36 34 L84 34 L82 62 L38 62Z" fill="url(#milk)"/>')
};

const IMG = Object.fromEntries(
  [
    'ayambakar', 'choco', 'cumi', 'drinkpink', 'gulai', 'indomie1', 'indomie2',
    'jus', 'katsu', 'kebab', 'kremes', 'macaroni', 'maryam', 'mieayam',
    'nasikuning', 'nasiuduk', 'pancong', 'pecellele', 'rendang', 'sate', 'sopbuah'
  ].map(k => [k, 'assets/img/' + k + '.webp'])
);

const art = (k, l) => IMG[k]
  ? `<img src="${IMG[k]}" alt="Foto ${l || k}" loading="lazy">`
  : `<svg viewBox="0 0 120 120" role="img" aria-label="Gambar ${l || k}">${A[k] || A.nasi}</svg>`;

/* ===== Cocokkan menu ke foto yang paling pas (dari assets/img yang sudah ada) =====
   Hanya menu yang fotonya kurang cocok; sisanya sudah benar dari backend. */
const MENU_IMG = {
  'Sop ayam + nasi': 'mieayam',
  'Chicken spicy (+ nasi)': 'kremes',
  'Tuna spicy (+ nasi)': 'pecellele',
  'Fried chicken (+ nasi)': 'kremes',
  'Ayam geprek (+ nasi)': 'ayambakar',
};
/* Foto satu menu: pakai foto yang dicocokkan kalau ada, kalau tidak pakai bawaan backend. */
const artItem = (name, key, label) => art(MENU_IMG[name] || key, label || name);
/* true kalau menu punya foto asli (webp), bukan ilustrasi SVG. */
const hasPhoto = (name, key) => !!IMG[MENU_IMG[name] || key];
