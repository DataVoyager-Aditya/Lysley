/* Lysley pixel kit: palette, dithering, a cell layer, raster helpers and pixel type. */
(() => {
'use strict';
const LY = window.LY = window.LY || {};

const pack = (r, g, b) => ((255 << 24) | (b << 16) | (g << 8) | r) >>> 0;
const hex = h => { const n = parseInt(h.replace('#', ''), 16); return pack(n >> 16 & 255, n >> 8 & 255, n & 255); };

const B8 = [0,32,8,40,2,34,10,42,48,16,56,24,50,18,58,26,12,44,4,36,14,46,6,38,60,28,52,20,62,30,54,22,3,35,11,43,1,33,9,41,51,19,59,27,49,17,57,25,15,47,7,39,13,45,5,37,63,31,55,23,61,29,53,21];
const bayer = (x, y) => (B8[((y & 7) << 3) | (x & 7)] + 0.5) / 64;
const hash = (x, y, s = 0) => {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
const rng = seed => () => {
  seed = (seed + 0x6D2B79F5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
const lerp = (a, b, t) => a + (b - a) * t;
const ease = {
  io: t => t < 0.5 ? 4 * t * t * t : 1 - ((-2 * t + 2) ** 3) / 2,
  out: t => 1 - ((1 - t) ** 3),
  in: t => t * t * t,
  sine: t => 0.5 - Math.cos(Math.PI * t) / 2,
  back: t => { const c = 1.7; return 1 + (c + 1) * ((t - 1) ** 3) + c * ((t - 1) ** 2); }
};

const ramp = a => a.map(hex);
/* Every material is a ramp from light to dark. Shadows lean cool, light leans warm. */
const PAL = {
  paper:  ramp(['#FFFFFF', '#F8F6F1', '#EEEAE1', '#DFD9CC', '#C8C0AF', '#A99F8B', '#7F7666']),
  gold:   ramp(['#FFF9D2', '#FEEE92', '#F9DA55', '#F0B93D', '#DE912F', '#BF6629', '#8E4522']),
  leaf:   ramp(['#EAF4B0', '#C6E070', '#97C44A', '#69A23C', '#477F35', '#2E5E2B', '#1D4021']),
  deep:   ramp(['#6DB394', '#4A9474', '#33765B', '#245B46', '#1A4637', '#12352B', '#0B241D']),
  blue:   ramp(['#EDF5FF', '#C9E0FB', '#97C1F2', '#679DE3', '#4579C8', '#30579C', '#223D70']),
  pink:   ramp(['#FFECE4', '#FCC8B6', '#F69B7E', '#E9694A', '#C94A31', '#963523', '#64231A']),
  lilac:  ramp(['#F4EEFF', '#DCCEF8', '#BBA5EB', '#957CD2', '#7059AE', '#4E3D82']),
  sage:   ramp(['#EEF6EF', '#CFE7D4', '#A5D0B0', '#79B188', '#548F65', '#3A6B4A']),
  shadow: ramp(['#F4F4F0', '#EBEAE4', '#DEDDD5', '#CDCBC1', '#B6B3A7']),
  steel:  ramp(['#FFFFFF', '#E7EBEF', '#C5CCD4', '#97A1AD', '#677280', '#434B56', '#2B3139']),
  night:  ramp(['#3A4A66', '#2C3A55', '#212C44', '#182134']),
  ink:    ramp(['#8E8C87', '#6E6C68', '#4E4D4B', '#333335', '#1E1F21'])
};
/* Pick from a ramp at a fractional index; the fraction is ordered-dithered. */
const at = (R, idx, x, y) => {
  const n = R.length - 1;
  if (idx <= 0) return R[0];
  if (idx >= n) return R[n];
  const i = Math.floor(idx);
  return R[i + (bayer(x, y) < idx - i ? 1 : 0)];
};

class Layer {
  constructor(w, h) { this.w = w; this.h = h; this.c = new Uint32Array(w * h); this.t = new Uint8Array(w * h); this.tag = 0; }
  clear() { this.c.fill(0); this.t.fill(0); }
  set(x, y, c, t = this.tag) {
    if (!c) return; x = Math.floor(x); y = Math.floor(y);
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = y * this.w + x; this.c[i] = c; this.t[i] = t;
  }
  get(x, y) { x = Math.floor(x); y = Math.floor(y); return (x < 0 || y < 0 || x >= this.w || y >= this.h) ? 0 : this.c[y * this.w + x]; }
  /* Copy into a flat Uint32 buffer of width W, skipping empty cells. */
  blit(buf, W, H, ox, oy) {
    const { w, h, c } = this;
    for (let y = 0; y < h; y++) {
      const sy = y + oy; if (sy < 0 || sy >= H) continue;
      const row = y * w, drow = sy * W;
      for (let x = 0; x < w; x++) {
        const v = c[row + x]; if (!v) continue;
        const sx = x + ox; if (sx < 0 || sx >= W) continue;
        buf[drow + sx] = v;
      }
    }
  }
}

/* Raster helpers. Each calls fn for covered cells and writes what it returns. */
const rect = (L, x0, y0, w, h, fn) => {
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const c = fn(x, y, x0 + x, y0 + y); if (c) L.set(x0 + x, y0 + y, c); }
};
const rot = (L, cx, cy, w, h, a, fn) => {
  const c = Math.cos(a), s = Math.sin(a), hw = w / 2, hh = h / 2;
  const ex = Math.abs(c) * hw + Math.abs(s) * hh, ey = Math.abs(s) * hw + Math.abs(c) * hh;
  for (let y = Math.floor(cy - ey); y <= Math.ceil(cy + ey); y++) for (let x = Math.floor(cx - ex); x <= Math.ceil(cx + ex); x++) {
    const dx = x + 0.5 - cx, dy = y + 0.5 - cy;
    const lx = dx * c + dy * s + hw, ly = -dx * s + dy * c + hh;
    if (lx >= 0 && ly >= 0 && lx < w && ly < h) { const col = fn(Math.floor(lx), Math.floor(ly), x, y); if (col) L.set(x, y, col); }
  }
};
const ell = (L, cx, cy, rx, ry, fn) => {
  for (let y = Math.floor(cy - ry - 1); y <= Math.ceil(cy + ry + 1); y++) for (let x = Math.floor(cx - rx - 1); x <= Math.ceil(cx + rx + 1); x++) {
    const nx = (x + 0.5 - cx) / rx, ny = (y + 0.5 - cy) / ry, d = nx * nx + ny * ny;
    if (d <= 1) { const col = fn(nx, ny, x, y, d); if (col) L.set(x, y, col); }
  }
};
/* Thick segment: fn(t along 0..1, distance, x, y). */
const seg = (L, x0, y0, x1, y1, r, fn) => {
  const minx = Math.floor(Math.min(x0, x1) - r - 1), maxx = Math.ceil(Math.max(x0, x1) + r + 1);
  const miny = Math.floor(Math.min(y0, y1) - r - 1), maxy = Math.ceil(Math.max(y0, y1) + r + 1);
  const dx = x1 - x0, dy = y1 - y0, l2 = dx * dx + dy * dy || 1;
  for (let y = miny; y <= maxy; y++) for (let x = minx; x <= maxx; x++) {
    const px = x + 0.5 - x0, py = y + 0.5 - y0;
    const t = clamp((px * dx + py * dy) / l2);
    const qx = px - t * dx, qy = py - t * dy, d = Math.sqrt(qx * qx + qy * qy);
    if (d <= r) { const col = fn(t, d, x, y); if (col) L.set(x, y, col); }
  }
};

/* ---------- Pixel type: real text in the DOM, drawn as a grid of cells ---------- */
const INK = hex('#18191B'), DIM = hex('#ADADA8'), FRONT = hex('#F6D54E'), FRONT2 = hex('#E9694A');
const measureCtx = document.createElement('canvas').getContext('2d');

class PixelType {
  constructor(el) {
    this.el = el;
    this.fs = +(el.dataset.fs || 17);
    this.align = el.dataset.align || 'left';
    this.tone = el.dataset.tone === 'light' ? 'light' : 'dark';
    const runs = [];
    const walk = (n, dim) => n.childNodes.forEach(c => {
      if (c.nodeType === 3) runs.push({ t: c.textContent, dim });
      else if (c.nodeType === 1) walk(c, dim || c.classList.contains('dim'));
    });
    walk(el, false);
    this.text = runs.map(r => r.t).join('').replace(/\s+/g, ' ').trim();
    this.words = [];
    runs.forEach(r => r.t.split(/\s+/).forEach(w => { if (w) this.words.push({ s: w, dim: r.dim }); }));
    el.textContent = '';
    const sr = document.createElement('span'); sr.className = 'sr'; sr.textContent = this.text;
    this.cv = document.createElement('canvas'); this.cv.setAttribute('aria-hidden', 'true');
    el.append(sr, this.cv);
    this.ctx = this.cv.getContext('2d');
    this.r = el.dataset.start === '0' || el.dataset.reveal === 'view' ? 0 : 2;
    this.drawn = -1;
    el.classList.add('pxready');
  }
  layout() {
    const el = this.el, fs = this.fs;
    const fpx = parseFloat(getComputedStyle(el).fontSize) || 48;
    const dpr = window.devicePixelRatio || 1;
    const k = Math.max(1, Math.round(fpx / fs * dpr)) / dpr; this.k = k;
    const W = Math.max(8, Math.floor((el.clientWidth || el.parentNode.clientWidth) / k));
    const SS = 4, font = `500 ${fs * SS}px Fraunces, Georgia, serif`;
    measureCtx.font = font;
    const sp = measureCtx.measureText(' ').width / SS * 0.92;
    const lines = []; let cur = [], cw = 0;
    for (const wd of this.words) {
      const w = measureCtx.measureText(wd.s).width / SS;
      const x = cur.length ? cw + sp : 0;
      if (cur.length && x + w > W - 1) { lines.push({ words: cur, w: cw }); cur = []; cw = 0; }
      const xx = cur.length ? cw + sp : 0;
      cur.push({ ...wd, x: xx, w }); cw = xx + w;
    }
    if (cur.length) lines.push({ words: cur, w: cw });
    const lh = Math.round(fs * 1.1), base = Math.round(fs * 0.8), pad = Math.ceil(fs * 0.28);
    const H = lines.length * lh + pad;
    const off = document.createElement('canvas'); off.width = W * SS; off.height = lh * SS + pad * SS;
    const o = off.getContext('2d', { willReadFrequently: true });
    const cells = [];
    const light = this.tone === 'light';
    lines.forEach((ln, li) => {
      const ox = this.align === 'center' ? Math.floor((W - ln.w) / 2) : 0;
      o.clearRect(0, 0, off.width, off.height); o.font = font; o.fillStyle = '#000'; o.textBaseline = 'alphabetic';
      ln.words.forEach(wd => o.fillText(wd.s, (ox + wd.x) * SS, base * SS));
      const d = o.getImageData(0, 0, off.width, off.height).data;
      const rows = lh + pad;
      for (let y = 0; y < rows; y++) for (let x = 0; x < W; x++) {
        let s = 0;
        for (let j = 0; j < SS; j++) { const r0 = ((y * SS + j) * off.width + x * SS) * 4 + 3; for (let i = 0; i < SS; i++) s += d[r0 + i * 4]; }
        if (s / (SS * SS * 255) > 0.42) {
          const cx = x - ox + 0.5; const wd = ln.words.find(q => cx >= q.x - sp / 2 && cx <= q.x + q.w + sp / 2) || ln.words[0];
          const yy = li * lh + y; if (yy >= H) continue;
          const col = wd.dim ? (light ? hex('#7FA594') : DIM) : (light ? hex('#F4F1E8') : INK);
          cells.push(x, yy, col, 0);
        }
      }
    });
    /* Reveal order: dither plus a left-to-right sweep, so the type resolves like a scan. */
    for (let i = 0; i < cells.length; i += 4) {
      const x = cells[i], y = cells[i + 1];
      cells[i + 3] = 0.5 * bayer(x, y) + 0.38 * (x / W) + 0.12 * hash(x, y, 7);
    }
    this.cells = cells; this.W = W; this.H = H;
    this.cv.width = W; this.cv.height = H;
    this.cv.style.width = (W * k) + 'px'; this.cv.style.height = (H * k) + 'px';
    this.img = this.ctx.createImageData(W, H); this.buf = new Uint32Array(this.img.data.buffer);
    this.drawn = -1; this.draw(this.r);
  }
  draw(r) {
    this.r = r;
    if (!this.cells || Math.abs(this.drawn - r) < 0.002) return;
    this.drawn = r;
    const { cells, buf, W } = this; buf.fill(0);
    for (let i = 0; i < cells.length; i += 4) {
      const th = cells[i + 3];
      if (th < r) buf[cells[i + 1] * W + cells[i]] = (r < 1.07 && th > r - 0.07) ? (th > r - 0.035 ? FRONT2 : FRONT) : cells[i + 2];
    }
    this.ctx.putImageData(this.img, 0, 0);
  }
}

Object.assign(LY, { pack, hex, bayer, hash, rng, clamp, lerp, ease, PAL, at, Layer, rect, rot, ell, seg, PixelType });
})();
