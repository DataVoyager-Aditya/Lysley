/* Small pixel icons. Each paints into an n x n layer; step icons animate while hovered. */
(() => {
'use strict';
const { PAL: P, at, hash, clamp, lerp, Layer, ell, seg } = LY;
const fr = v => v - Math.floor(v);

/* a box with fill, 1-cell edge and a soft shadow to the lower right */
function box(L, x0, y0, w, h, fill, edge, shadow = true, round = true) {
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const X = x0 + x, Y = y0 + y, corner = round && (x === 0 || x === w - 1) && (y === 0 || y === h - 1);
    if (corner) continue;
    if (shadow) { if (x === w - 1) L.set(X + 1, Y + 1, P.shadow[3]); if (y === h - 1) L.set(X + 1, Y + 1, P.shadow[3]); }
    const e = x === 0 || y === 0 || x === w - 1 || y === h - 1;
    L.set(X, Y, e ? edge : (typeof fill === 'function' ? fill(x, y, X, Y) : fill));
  }
}
const hl = (L, x0, x1, y, c) => { for (let x = x0; x <= x1; x++) L.set(x, y, c); };
const vl = (L, x, y0, y1, c) => { for (let y = y0; y <= y1; y++) L.set(x, y, c); };

const ICONS = {
  mark: { n: 13, paint(L) {
    seg(L, 8.6, 8.6, 11.6, 11.6, 1.25, (t, d, x, y) => at(P.deep, 3.6 + d * 0.6, x, y));
    ell(L, 5.5, 5.5, 4.9, 4.9, (nx, ny, x, y, d) => d > 0.42 ? at(P.deep, 2.4 + (nx + ny) * 1.1, x, y) : (nx + ny < -0.5 ? P.gold[1] : P.gold[0]));
    L.set(4, 4, P.paper[0]); L.set(3, 5, P.gold[2]);
    L.set(11, 1, P.gold[2]); L.set(10, 1, P.gold[3]); L.set(12, 1, P.gold[3]); L.set(11, 0, P.gold[3]); L.set(11, 2, P.gold[3]);
  } },
  tabs: { n: 16, paint(L) {
    box(L, 6, 1, 9, 7, P.paper[1], P.shadow[3], false);
    box(L, 4, 4, 9, 7, P.paper[0], P.shadow[4], false); hl(L, 5, 11, 5, P.blue[2]);
    box(L, 1, 7, 10, 8, P.paper[0], P.ink[1]); hl(L, 2, 9, 8, P.pink[2]); hl(L, 3, 8, 10, P.paper[4]); hl(L, 3, 7, 12, P.paper[4]);
  } },
  lens: { n: 16, paint(L) {
    for (const y of [3, 6, 9, 12]) hl(L, 1, y === 9 ? 9 : 13, y, P.paper[4]);
    seg(L, 9.8, 9.8, 13.6, 13.6, 1.3, (t, d, x, y) => at(P.deep, 3.5 + d * 0.6, x, y));
    ell(L, 6.5, 6.5, 5.2, 5.2, (nx, ny, x, y, d) => d > 0.5 ? at(P.deep, 2.4 + (nx + ny) * 1.1, x, y) : null);
    L.set(5, 4, P.blue[1]); L.set(4, 5, P.blue[1]);
  } },
  cut: { n: 16, paint(L) {
    seg(L, 7.5, 8, 15, 3.2, 0.9, (t, d, x, y) => at(P.steel, 1.5 + t, x, y));
    seg(L, 7.5, 8, 15, 12.8, 0.9, (t, d, x, y) => at(P.steel, 2.6 + t, x, y));
    for (const [cx, cy] of [[3.5, 4.5], [3.5, 11.5]]) {
      seg(L, cx + 2, cy + (cy < 8 ? 1 : -1), 7.5, 8, 0.8, (t, d, x, y) => P.pink[3]);
      ell(L, cx, cy, 2.9, 2.6, (nx, ny, x, y, d) => d > 0.3 ? at(P.pink, 2.4 + (ny > 0 ? 1 : 0), x, y) : null);
    }
    L.set(7, 8, P.steel[5]);
  } },
  book: { n: 16, paint(L) {
    vl(L, 13, 3, 14, P.paper[2]); hl(L, 4, 13, 14, P.paper[3]);
    for (let y = 1; y <= 13; y++) for (let x = 2; x <= 12; x++) L.set(x, y, x <= 3 ? at(P.deep, 4, x, y) : (y === 1 || x === 4) ? P.deep[1] : at(P.deep, 2.4 + (x + y) * 0.06, x, y));
    for (let y = 4; y <= 6; y++) hl(L, 6, 10, y, y === 5 ? P.gold[1] : P.gold[3]);
    for (const y of [3, 6, 9, 12]) { L.set(1, y, P.pink[3]); L.set(2, y, P.pink[2]); L.set(3, y, P.pink[2]); }
  } },
  flower: { n: 16, paint(L) {
    vl(L, 8, 8, 15, P.leaf[3]); vl(L, 7, 9, 15, P.leaf[4]);
    for (const [x, y] of [[4, 12], [5, 12], [6, 12], [5, 11], [3, 11], [10, 11], [11, 11], [12, 10], [11, 10], [13, 10]]) L.set(x, y, x < 7 ? P.leaf[2] : P.leaf[3]);
    for (let k = 0; k < 7; k++) {
      const a = k / 7 * Math.PI * 2 + 0.3;
      ell(L, 7.6 + Math.cos(a) * 3, 5.6 + Math.sin(a) * 3, 2.3, 2.3, (nx, ny, x, y, d) => at(P.gold, 0.6 + d * 1.6 + (Math.cos(a) + Math.sin(a) > 0.5 ? 0.8 : 0), x, y));
    }
    ell(L, 7.6, 5.6, 1.6, 1.6, (nx, ny, x, y) => at(P.pink, 4.3 + (nx + ny > 0 ? 0.8 : 0), x, y));
  } },
  heart: { n: 9, h: 8, paint(L) {
    const rows = ['.##...##.', '####.####', '#########', '#########', '.#######.', '..#####..', '...###...', '....#....'];
    rows.forEach((r, y) => [...r].forEach((ch, x) => { if (ch === '#') L.set(x, y, at(P.pink, 2.4 + y * 0.18 + (x > 5 ? 0.5 : 0), x, y)); }));
    L.set(1, 1, P.pink[0]); L.set(2, 1, P.pink[1]); L.set(1, 2, P.pink[1]);
  } },

  /* ---------- how-it-works, 24 x 24 ---------- */
  ask: { n: 24, paint(L, t, hot) {
    box(L, 2, 3, 20, 13, P.paper[0], P.ink[2]);
    for (const [x, y, e] of [[5, 15, 0], [6, 15, 0], [7, 15, 0], [5, 16, 1], [6, 16, 0], [7, 16, 1], [5, 17, 1], [6, 17, 1], [5, 18, 1]]) L.set(x, y, e ? P.ink[2] : P.paper[0]);
    const len = hot ? 2 + (Math.floor(t * 7) % 10) : 8;
    hl(L, 5, 5 + len - 1, 7, P.deep[3]); hl(L, 5, 5 + len - 1, 8, P.deep[3]);
    if (!hot || Math.floor(t * 2.4) % 2 === 0) vl(L, 6 + len, 6, 9, P.gold[3]);
    hl(L, 5, 12, 11, P.paper[3]); hl(L, 5, 9, 12, P.paper[3]);
  } },
  check: { n: 24, paint(L, t, hot) {
    box(L, 3, 2, 17, 20, P.paper[0], P.paper[4]);
    const n = hot ? Math.floor(t * 2.2) % 4 : 2;
    [6, 11, 16].forEach((y, k) => {
      const done = k < n;
      for (let yy = y - 1; yy <= y + 1; yy++) for (let xx = 6; xx <= 8; xx++) L.set(xx, yy, done ? (xx === 7 && yy === y ? P.leaf[0] : P.leaf[3]) : (xx === 7 && yy === y ? P.paper[0] : P.ink[1]));
      hl(L, 11, 17 - k * 2, y, done ? P.paper[3] : P.paper[4]);
    });
    ell(L, 19.5, 4.5, 3, 3, (nx, ny, x, y, d) => d > 0.45 ? P.gold[3] : P.gold[0]);
    L.set(19, 4, P.deep[4]); L.set(19, 3, P.deep[4]); L.set(19, 0, P.gold[4]);
  } },
  sources: { n: 24, paint(L, t, hot) {
    box(L, 1, 3, 10, 8, (x, y, X, Y) => (x >= 4 && x <= 5 && Math.abs(y - 3.5) <= (x === 4 ? 1.5 : 0.5)) ? P.paper[0] : at(P.pink, 2.4 + y * 0.12, X, Y), P.pink[4]);
    box(L, 7, 6, 10, 9, (x, y) => y === 1 ? P.blue[2] : (y >= 3 && y % 2 === 1 && x < 7) ? P.paper[3] : P.paper[0], P.paper[4]);
    box(L, 13, 9, 9, 9, (x, y) => (y === 2 && x >= 2 && x <= 6) ? P.blue[4] : (y >= 4 && y % 2 === 0 && x < 7) ? P.blue[2] : P.blue[0], P.blue[3]);
    const onv = hot ? Math.floor(t * 1.4) % 2 === 0 : true;
    for (let y = 19; y <= 22; y++) for (let x = 3; x <= 10; x++) {
      if ((x === 3 || x === 10) && (y === 19 || y === 22)) continue;
      L.set(x, y, onv ? P.leaf[3] : P.shadow[3]);
    }
    const kx = onv ? 7 : 4;
    for (let y = 20; y <= 21; y++) for (let x = kx; x <= kx + 1; x++) L.set(x, y, P.paper[0]);
    hl(L, 13, 20, 20, P.paper[4]);
  } },
  joined: { n: 24, paint(L, t, hot) {
    for (let y = 6; y <= 17; y++) for (let x = 1; x <= 22; x++) L.set(x, y, P.ink[3]);
    for (let x = 2; x <= 21; x += 3) { L.set(x, 7, P.paper[2]); L.set(x, 16, P.paper[2]); }
    const fills = [P.pink, P.blue, P.leaf];
    [[2, 7], [9, 14], [16, 21]].forEach(([a, b], k) => { for (let y = 9; y <= 14; y++) for (let x = a; x <= b; x++) L.set(x, y, at(fills[k], 1.8 + (y - 9) * 0.25, x, y)); });
    for (const x of [8, 15]) vl(L, x, 9, 14, P.gold[2]);
    for (const [x, y] of [[11, 10], [11, 11], [11, 12], [11, 13], [12, 11], [12, 12]]) L.set(x, y, P.paper[0]);
    const px = hot ? 2 + Math.floor(t * 9) % 20 : 13;
    vl(L, px, 5, 18, P.gold[1]); L.set(px - 1, 4, P.gold[3]); L.set(px, 4, P.gold[3]); L.set(px + 1, 4, P.gold[3]);
  } },
  notes: { n: 24, paint(L, t, hot) {
    box(L, 4, 2, 16, 20, P.paper[0], P.paper[4]);
    L.set(18, 3, P.paper[2]); L.set(17, 3, P.paper[3]); L.set(18, 4, P.paper[3]);
    for (const [x, y] of [[7, 5], [9, 5], [7, 6], [9, 6], [8, 7], [10, 7]]) L.set(x, y, P.deep[3]);
    const w = hot ? Math.floor(fr(t * 0.6) * 14) : 11;
    for (let y = 12; y <= 16; y++) for (let x = 6; x < 6 + w && x <= 17; x++) L.set(x, y, P.gold[1]);
    [[9, 15], [11, 13], [13, 16], [15, 14], [17, 11]].forEach(([y, e]) => hl(L, 7, e, y, (y >= 12 && y <= 16) ? P.gold[4] : P.paper[3]));
    for (const [x, y] of [[15, 19], [16, 19], [17, 19], [17, 18], [17, 20]]) L.set(x, y, P.deep[3]);
  } },
  adapt: { n: 24, paint(L, t, hot) {
    const pt = s => {
      const a = [3, 20], b = [2, 6], c = [21, 19], d = [20, 5], u = 1 - s;
      return [u * u * u * a[0] + 3 * u * u * s * b[0] + 3 * u * s * s * c[0] + s * s * s * d[0], u * u * u * a[1] + 3 * u * u * s * b[1] + 3 * u * s * s * c[1] + s * s * s * d[1]];
    };
    for (let i = 0; i <= 40; i++) { if (i % 3 === 2) continue; const [x, y] = pt(i / 40); L.set(x, y, P.shadow[4]); }
    for (const [x, y, c] of [[3, 21, 3], [3, 20, 3], [2, 19, 2], [1, 18, 1], [4, 19, 2], [5, 18, 1]]) L.set(x, y, P.leaf[c]);
    vl(L, 20, 1, 7, P.ink[2]);
    for (let y = 1; y <= 3; y++) for (let x = 16; x <= 19; x++) L.set(x, y, (x + y) % 2 ? P.gold[2] : P.gold[3]);
    const [x, y] = pt(hot ? fr(t * 0.32) : 0.58);
    for (const [dx, dy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) L.set(Math.round(x) + dx - 1, Math.round(y) + dy - 1, P.deep[4]);
  } }
};

/* render an icon into its canvas; size cells to whole device pixels */
function mount(cv) {
  const def = ICONS[cv.dataset.ic]; if (!def) return null;
  const n = def.n, h = def.h || n, L = new Layer(n, h);
  cv.width = n; cv.height = h;
  const ctx = cv.getContext('2d'), img = ctx.createImageData(n, h), buf = new Uint32Array(img.data.buffer);
  const fit = () => {
    const cssW = parseFloat(getComputedStyle(cv).width) || n * 2, dpr = window.devicePixelRatio || 1;
    const k = Math.max(1, Math.round(cssW / n * dpr)) / dpr;
    cv.style.width = n * k + 'px'; cv.style.height = h * k + 'px';
  };
  const draw = (t = 0, hot = false) => { L.clear(); def.paint(L, t, hot); buf.set(L.c); ctx.putImageData(img, 0, 0); };
  fit(); draw();
  return { cv, draw, fit };
}

LY.ICONS = ICONS;
LY.mountIcon = mount;
})();
