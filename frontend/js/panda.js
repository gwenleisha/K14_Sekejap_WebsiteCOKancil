/* Elemen panda untuk Sekejap: wajah, panda ngintip, bambu. Semua SVG inline. */
const pdInner = (sad) => `<g class="ear"><circle cx="22" cy="26" r="15" fill="var(--pb)"/><circle cx="22" cy="27" r="7" fill="#5b4d47"/></g><g class="ear r"><circle cx="78" cy="26" r="15" fill="var(--pb)"/><circle cx="78" cy="27" r="7" fill="#5b4d47"/></g>
<ellipse cx="50" cy="57" rx="41" ry="36" fill="#fffdf6" stroke="#e6d9b8" stroke-width="2"/>
<ellipse cx="32" cy="53" rx="9.5" ry="12.5" transform="rotate(25 32 53)" fill="var(--pb)"/><ellipse cx="68" cy="53" rx="9.5" ry="12.5" transform="rotate(-25 68 53)" fill="var(--pb)"/>
<g class="eye"><circle cx="33" cy="52" r="4.2" fill="#fff"/><g class="pup"><circle cx="34" cy="52.5" r="2.4" fill="var(--pb)"/><circle cx="34.8" cy="51.5" r=".9" fill="#fff"/></g></g>
<g class="eye"><circle cx="67" cy="52" r="4.2" fill="#fff"/><g class="pup"><circle cx="66" cy="52.5" r="2.4" fill="var(--pb)"/><circle cx="66.8" cy="51.5" r=".9" fill="#fff"/></g></g>
<ellipse cx="50" cy="64" rx="5.5" ry="3.8" fill="var(--pb)"/>
<path d="${sad ? 'M50 67.5v2M50 69.5q-4 -3 -8.5 1M50 69.5q4 -3 8.5 1' : 'M50 67.5v2.5M50 70q-4 5 -8.5 1.5M50 70q4 5 8.5 1.5'}" stroke="var(--pb)" stroke-width="2" fill="none" stroke-linecap="round"/>
<ellipse cx="22" cy="67" rx="6.5" ry="4.2" fill="#F7A8A8" opacity=".75"/><ellipse cx="78" cy="67" rx="6.5" ry="4.2" fill="#F7A8A8" opacity=".75"/>${sad ? '<path d="M30 62q-2 4 0 6q2 -2 0 -6z" fill="#8ecbf0"/>' : ''}`;

const pandaFace = (cls = '', sad = false) =>
  `<svg class="pd ${cls}" viewBox="0 0 100 100" aria-hidden="true">${pdInner(sad)}</svg>`;

const pandaPeek = (cls = '') => {
  const paw = (x, c) => `<g class="paw ${c}"><ellipse cx="${x}" cy="100" rx="15" ry="11" fill="var(--pb)"/><g fill="#5b4d47"><circle cx="${x - 6}" cy="95" r="1.8"/><circle cx="${x}" cy="93" r="1.8"/><circle cx="${x + 6}" cy="95" r="1.8"/></g></g>`;
  return `<svg class="peek ${cls}" viewBox="0 0 140 112" aria-hidden="true"><g transform="translate(20 6)"><g class="hd">${pdInner(false)}</g></g>${paw(38, 'l')}${paw(102, 'r')}</svg>`;
};

const bamboo = () => {
  const stalk = (x, w, top, c) => {
    let o = `<rect x="${x}" y="${top}" width="${w}" height="${300 - top}" rx="${w / 2}" fill="${c}"/>`;
    for (let y = top + 38; y < 296; y += 46) o += `<rect x="${x - 1}" y="${y}" width="${w + 2}" height="5" rx="2.5" fill="#6C8A45"/>`;
    return o;
  };
  const leaf = (x, y, r, c) => `<path d="M0 0q24 -4 38 -24q-26 -3 -38 24z" transform="translate(${x} ${y}) rotate(${r})" fill="${c}"/>`;
  return `<svg class="bam" viewBox="0 0 80 300" aria-hidden="true">${stalk(14, 13, 18, '#A3BC72')}${stalk(44, 11, 88, '#8FAA5F')}${leaf(27, 64, -20, '#7FA656')}${leaf(14, 110, 200, '#6F9A4A')}${leaf(55, 140, -10, '#7FA656')}${leaf(44, 190, 195, '#6F9A4A')}</svg>`;
};

/* Logo: titik diganti wajah panda mini. Footer: panda ngintip dari atas. */
(() => {
  const d = document.querySelector('.logo .dot');
  if (d) d.outerHTML = pandaFace('lg');
  const f = document.querySelector('footer');
  if (f) f.insertAdjacentHTML('afterbegin', `<div class="fpeek">${pandaPeek()}</div>`);
})();