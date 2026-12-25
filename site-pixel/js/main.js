/* Lysley pixel site: scroll film engine, pixel type, cards, and the small interactions. */
(() => {
'use strict';
const { Layer, bayer, hash, clamp, lerp, ease, PixelType, PAL: P, at, rng } = LY;
const ART = LY.ART, S = ART.SIZE;
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const now = () => performance.now();
const FIXED = new URLSearchParams(location.search).get('p'); /* test switch: ?p=0.4 pins the film */

/* ---------------- pixel type ---------------- */
const types = new Map();
const tweens = new Map();
function tween(pt, to, dur, delay = 0) {
  if (!pt) return;
  if (reduce) { tweens.delete(pt); pt.draw(to > 0.5 ? 2 : 0); return; }
  tweens.set(pt, { from: pt.r > 1.07 ? 1.07 : pt.r, to, start: now() + delay, dur });
}
function runTweens(tm) {
  for (const [pt, tw] of tweens) {
    if (tm < tw.start) continue;
    const u = clamp((tm - tw.start) / tw.dur);
    pt.draw(lerp(tw.from, tw.to, u));
    if (u >= 1) { tweens.delete(pt); if (tw.to >= 1.07) pt.draw(2); }
  }
}

/* ---------------- stage ---------------- */
const film = $('#film'), pin = $('#pin'), stage = $('#stage'), sctx = stage.getContext('2d');
const cardsBox = $('#cards'), cards = $$('#cards .card'), prog = $('#prog'), progBtns = $$('#prog button'), progLabel = $('#progLabel'), hint = $('#hint'), cnt = $('#cnt');
let k = 6, GW = 1, GH = 1, img, buf, ax = 0, ay = 0, VW = 0, VH = 0, mobile = false, maxCards = 3;

function layoutStage() {
  VW = pin.clientWidth; VH = pin.clientHeight; mobile = VW < 860;
  const dpr = window.devicePixelRatio || 1;
  const box = mobile ? Math.min(VW * 0.98, VH * 0.5) : Math.min(VW * 0.45, VH * 0.86);
  k = Math.max(2, Math.round(box / 96 * dpr)) / dpr;
  GW = Math.ceil(VW / k) + 1; GH = Math.ceil(VH / k) + 1;
  stage.width = GW; stage.height = GH;
  stage.style.width = GW * k + 'px'; stage.style.height = GH * k + 'px';
  img = sctx.createImageData(GW, GH); buf = new Uint32Array(img.data.buffer);
  const cxp = mobile ? VW / 2 : VW * 0.285, cyp = mobile ? VH * 0.33 : VH * 0.5;
  ax = Math.round(cxp / k - ART.CX); ay = Math.round(cyp / k - ART.CY);
  cardsBox.style.setProperty('--cx', Math.round((ax + ART.CX + 10) * k) + 'px');
  cardsBox.style.setProperty('--cy', Math.round((ay + ART.CY + 29) * k) + 'px');
  maxCards = VH > 820 ? 3 : 2;
  drawn = -1;
}

/* timeline: holds (a beat plays its own action) and morphs (pixels travel to the next beat) */
const SEG = [['h', 0, 0.7], ['m', 0, 1.1], ['h', 1, 0.9], ['m', 1, 0.9], ['h', 2, 1.7], ['m', 2, 1.0], ['h', 3, 1.6], ['m', 3, 1.0], ['h', 4, 1.3], ['m', 4, 1.0], ['h', 5, 1.9]];
const TOT = SEG.reduce((s, a) => s + a[2], 0);
const SEGS = []; { let acc = 0; for (const [ty, b, w] of SEG) { SEGS.push({ ty, b, from: acc / TOT, to: (acc + w) / TOT }); acc += w; } }
const locate = p => { for (const s of SEGS) if (p <= s.to) return [s, clamp((p - s.from) / (s.to - s.from))]; const s = SEGS[SEGS.length - 1]; return [s, 1]; };
const chapterAt = p => { const [s, u] = locate(p); return s.ty === 'h' ? s.b : (u < 0.5 ? s.b : s.b + 1); };
const holdMid = c => { const s = SEGS.find(q => q.ty === 'h' && q.b === c); return (s.from + s.to) / 2; };

const LA = new Layer(S, S), LB = new Layer(S, S), LO = new Layer(S, S);
const morphs = [];
function buildMorph(m) {
  const spec = ART.morphs[m], A = ART.beats[m], B = ART.beats[m + 1];
  LA.clear(); A.base(LA, 0, 1); LB.clear(); B.base(LB, 0, 0);
  const a = [], b = [], drop = [], key = new Float32Array(S * S);
  for (let i = 0; i < S * S; i++) {
    if (LA.c[i]) (spec.drop && spec.drop(LA.t[i]) ? drop : a).push(i);
    if (LB.c[i]) b.push(i);
    key[i] = 0;
  }
  const ka = new Float32Array(S * S), kb = new Float32Array(S * S);
  a.forEach(i => { ka[i] = spec.key(i % S, (i / S) | 0) + hash(i, 1, m) * 0.8; });
  b.forEach(i => { kb[i] = spec.key(i % S, (i / S) | 0) + hash(i, 2, m) * 0.8; });
  a.sort((p, q) => ka[p] - ka[q]); b.sort((p, q) => kb[p] - kb[q]);
  const N = Math.max(a.length, b.length, 1);
  const pa = new Int32Array(N), pb = new Int32Array(N), dl = new Float32Array(N), ar = new Float32Array(N), hh = new Float32Array(N);
  for (let n = 0; n < N; n++) {
    pa[n] = a[Math.floor(n * a.length / N)] || 0; pb[n] = b[Math.floor(n * b.length / N)] || 0;
    const r = n / N;
    dl[n] = (spec.rev ? 1 - r : r) * spec.spread + hash(n, 3, m) * 0.08;
    ar[n] = (0.6 + hash(n, 4, m) * 0.8) * spec.arc * (hash(n, 5, m) < 0.85 ? 1 : -1);
    hh[n] = 0.3 + hash(n, 6, m) * 0.4;
  }
  return { pa, pb, dl, ar, hh, N, drop, span: 1 - spec.spread - 0.08, sa: LA.c.slice(), sb: LB.c.slice() };
}
const put = (x, y, c) => { if (c && x >= 0 && y >= 0 && x < GW && y < GH) buf[y * GW + x] = c; };

let lensPos = null;
function ctxFor(b, f, t) {
  if (b !== 2) return null;
  const auto = ART.lensAuto(f);
  const target = (ptrLocal && ptrInArt) ? ptrLocal : auto;
  if (!lensPos) lensPos = auto.slice();
  lensPos[0] += (target[0] - lensPos[0]) * 0.22; lensPos[1] += (target[1] - lensPos[1]) * 0.22;
  return { lens: lensPos };
}

function renderHold(b, f, t) {
  const B = ART.beats[b];
  LO.clear(); B.base(LO, t, f); if (B.over) B.over(LO, t, f, 1, ctxFor(b, f, t));
  LO.blit(buf, GW, GH, ax, ay);
}
function renderMorph(m, u, t) {
  const M = morphs[m] || (morphs[m] = buildMorph(m));
  const A = ART.beats[m], B = ART.beats[m + 1];
  LA.clear(); A.base(LA, t, 1); LB.clear(); B.base(LB, t, 0);
  if (M.drop.length) {
    const e = ease.in(clamp(u * 1.5)), pr = 1 - clamp(u * 1.7);
    for (const i of M.drop) {
      const x = i % S, y = (i / S) | 0, hx = hash(i, 9, m) - 0.5;
      const X = ax + Math.round(x + hx * e * 18), Y = ay + Math.round(y + e * (50 + hx * 20));
      if (bayer(X, Y) < pr) put(X, Y, LA.c[i] || M.sa[i]);
    }
  }
  const { pa, pb, dl, ar, hh, N, span, sa, sb } = M;
  for (let n = 0; n < N; n++) {
    const s = clamp((u - dl[n]) / span), e = ease.io(s);
    const ia = pa[n], ib = pb[n], xa = ia % S, ya = (ia / S) | 0, xb = ib % S, yb = (ib / S) | 0;
    const dx = xb - xa, dy = yb - ya, sw = Math.sin(Math.PI * e) * ar[n];
    const c = s < hh[n] ? (LA.c[ia] || sa[ia]) : (LB.c[ib] || sb[ib]);
    put(ax + Math.round(xa + dx * e - dy * sw), ay + Math.round(ya + dy * e + dx * sw), c);
  }
  LO.clear();
  if (A.over) A.over(LO, t, 1, clamp(1 - u * 2.2), ctxFor(m, 1, t));
  if (B.over) B.over(LO, t, 0, clamp(u * 2.2 - 1.2), ctxFor(m + 1, 0, t));
  LO.blit(buf, GW, GH, ax, ay);
}

/* intro: the globe gathers itself out of scattered pixels */
let intro = null;
function buildIntro() {
  LA.clear(); ART.beats[0].base(LA, 0, 0);
  const cells = []; for (let i = 0; i < S * S; i++) if (LA.c[i]) cells.push(i);
  const N = cells.length, sx = new Float32Array(N), sy = new Float32Array(N), dl = new Float32Array(N);
  cells.forEach((i, n) => {
    const x = i % S, y = (i / S) | 0, a = hash(n, 1, 77) * Math.PI * 2, r = 46 + hash(n, 2, 77) * 70;
    sx[n] = ART.CX + Math.cos(a) * r * 1.3; sy[n] = 50 + Math.sin(a) * r;
    dl[n] = clamp(Math.hypot(x - ART.CX, y - 50) / 40) * 0.45 + hash(n, 3, 77) * 0.2;
  });
  return { cells, sx, sy, dl, N, start: now() };
}
function renderIntro(u, t) {
  LA.clear(); ART.beats[0].base(LA, t, 0);
  const { cells, sx, sy, dl, N } = intro;
  for (let n = 0; n < N; n++) {
    const s = clamp((u - dl[n]) / 0.35), e = ease.out(s);
    if (s <= 0 && bayer(n & 7, (n >> 3) & 7) > u * 3) continue;
    const i = cells[n], x = i % S, y = (i / S) | 0;
    put(ax + Math.round(lerp(sx[n], x, e)), ay + Math.round(lerp(sy[n], y, e)), LA.c[i]);
  }
  LO.clear(); ART.beats[0].over(LO, t, 0, clamp((u - 0.7) / 0.3)); LO.blit(buf, GW, GH, ax, ay);
}

/* cursor lens: over the art, the pointer becomes Lysley's lens and magnifies what's under it */
let ptrClient = null, ptrLocal = null, ptrInArt = false, lensPres = 0;
function cursorLens(lx, ly, pr) {
  const R = 7.5, E = R + 1.6, cx = lx + ax, cy = ly + ay;
  const x0 = Math.floor(cx - E - 7), x1 = Math.ceil(cx + E + 7), y0 = Math.floor(cy - E - 7), y1 = Math.ceil(cy + E + 7);
  const w = x1 - x0 + 1, snap = new Uint32Array(w * (y1 - y0 + 1));
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (x >= 0 && y >= 0 && x < GW && y < GH) snap[(y - y0) * w + (x - x0)] = buf[y * GW + x];
  const hx0 = cx + R * 0.72, hy0 = cy + R * 0.72;
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    if (x < 0 || y < 0 || x >= GW || y >= GH || bayer(x, y) >= pr) continue;
    const dx = x + 0.5 - cx, dy = y + 0.5 - cy, d = Math.hypot(dx, dy);
    if (d > E) {
      const t = clamp(((x + 0.5 - hx0) + (y + 0.5 - hy0)) / 2 / 6.5), qx = hx0 + t * 6.5 - (x + 0.5), qy = hy0 + t * 6.5 - (y + 0.5);
      if (t > 0 && t < 1 && Math.hypot(qx, qy) < 1.5) buf[y * GW + x] = at(P.deep, 3.2 + Math.hypot(qx, qy) * 0.6 + (t > 0.85 ? 1 : 0), x, y);
      continue;
    }
    if (d > R - 0.5) { buf[y * GW + x] = at(P.deep, 2.2 - (-dx - dy) / (d * 1.414) * 1.7 + (d > R + 0.8 ? 1.1 : 0), x, y); continue; }
    const sx = Math.floor(cx + dx * 0.5) - x0, sy = Math.floor(cy + dy * 0.5) - y0;
    let c = snap[sy * w + sx] || 0;
    const g = (dx + dy) / R;
    if (g < -0.5 && g > -0.9 && d < R - 1.6 && bayer(x, y) < 0.7) c = P.blue[0];
    else if (!c && bayer(x, y) < 0.14) c = P.blue[1];
    buf[y * GW + x] = c;
  }
}
pin.addEventListener('pointermove', e => { if (e.pointerType === 'touch') { ptrClient = null; return; } ptrClient = [e.clientX, e.clientY, e.target]; }, { passive: true });
pin.addEventListener('pointerleave', () => { ptrClient = null; });

/* ---------------- chapters: text, cards, progress ---------------- */
const chs = $$('#film .ch');
let active = -1;
function setChapter(c, first) {
  if (c === active) return;
  const prev = active; active = c;
  chs.forEach((el, i) => el.classList.toggle('on', i === c));
  if (prev >= 0) tween(types.get($('.px', chs[prev])), 0, 380);
  tween(types.get($('.px', chs[c])), 1.07, first ? 1200 : 1000, first ? 350 : 260);
  const vis = cards.filter(el => +el.dataset.c <= c).sort((a, b) => b.dataset.c - a.dataset.c);
  cards.forEach(el => { const i = vis.indexOf(el); el.classList.toggle('on', i >= 0 && i < maxCards); el.style.setProperty('--i', Math.max(0, Math.min(i, maxCards))); });
  progBtns.forEach(b => { const n = +b.dataset.c; b.classList.toggle('done', n < c); b.classList.toggle('cur', n === c); });
  prog.classList.toggle('on', c >= 1);
  if (c >= 1) progLabel.textContent = progBtns[c - 1].getAttribute('aria-label');
}
progBtns.forEach(b => b.addEventListener('click', () => {
  const p = holdMid(+b.dataset.c), top = film.offsetTop + p * (film.offsetHeight - VH);
  window.scrollTo({ top, behavior: reduce ? 'auto' : 'smooth' });
}));
let shownCount = -1;
function setCount(n) { if (n !== shownCount) { shownCount = n; cnt.textContent = n.toLocaleString('en-US'); } }

/* ---------------- main loop ---------------- */
let pT = 0, pD = 0, last = now(), t0 = last, drawn = -1, started = false;
function frame(tm) {
  const dt = Math.min(0.05, (tm - last) / 1000); last = tm;
  const t = reduce ? 0 : (tm - t0) / 1000;
  runTweens(tm);
  const r = film.getBoundingClientRect(), range = Math.max(1, r.height - VH);
  pT = FIXED !== null ? clamp(+FIXED) : clamp(-r.top / range);
  pD = reduce ? pT : pD + (pT - pD) * (1 - Math.exp(-dt * 7.5));
  if (Math.abs(pT - pD) < 0.00004) pD = pT;
  const visible = FIXED !== null || (r.bottom > 0 && r.top < innerHeight);
  if (visible && img) {
    buf.fill(0);
    let u = intro ? clamp((tm - intro.start) / 1900) : 1;
    if (intro && (u >= 1 || pD > 0.01)) { intro = null; u = 1; }
    const [sg, f] = locate(pD);
    if (intro) renderIntro(u, t);
    else if (sg.ty === 'h') renderHold(sg.b, f, t);
    else renderMorph(sg.b, f, t);
    /* the pointer lens (not in the reading beat, where the big lens follows the pointer instead) */
    if (ptrClient && !mobile) {
      const sr = stage.getBoundingClientRect();
      ptrLocal = [(ptrClient[0] - sr.left) / k - ax, (ptrClient[1] - sr.top) / k - ay];
      const overUI = ptrClient[2] && ptrClient[2].closest && ptrClient[2].closest('.copy .on, .cards, .prog, .nav');
      ptrInArt = !overUI && ptrLocal[0] > 6 && ptrLocal[0] < S - 6 && ptrLocal[1] > 2 && ptrLocal[1] < S - 2;
    } else { ptrInArt = false; }
    const reading = sg.ty === 'h' && sg.b === 2;
    lensPres = clamp(lensPres + ((ptrInArt && !reading && !intro) ? dt * 5 : -dt * 6));
    if (lensPres > 0 && ptrLocal) cursorLens(ptrLocal[0], ptrLocal[1], lensPres);
    pin.classList.toggle('lensing', ptrInArt);
    sctx.putImageData(img, 0, 0);
    /* chapter text + counters */
    if (started) setChapter(chapterAt(pD));
    if (sg.ty === 'h' && sg.b === 2) setCount(Math.round(1284 * ease.out(clamp(ART.readQ(f) / 24))));
    else setCount(pD > SEGS[4].to ? 1284 : 0);
    hint.classList.toggle('off', pD > 0.006 || !started);
  }
  tickTabs(tm); tickMark(tm, dt); tickIcons(tm);
  requestAnimationFrame(frame);
}

/* ---------------- icons ---------------- */
const icons = $$('canvas.ic').map(cv => LY.mountIcon(cv)).filter(Boolean);
const hot = new Set();
$$('.steps li').forEach(li => {
  const ic = icons.find(o => o.cv === $('canvas', li)); if (!ic) return;
  const onn = () => { hot.add(ic); ic.t0 = now(); }, off = () => { hot.delete(ic); ic.draw(0, false); };
  li.addEventListener('pointerenter', onn); li.addEventListener('pointerleave', off);
  li.addEventListener('focusin', onn); li.addEventListener('focusout', off);
});
function tickIcons(tm) { if (reduce) return; for (const ic of hot) ic.draw((tm - ic.t0) / 1000, true); }

/* ---------------- letter: forty tabs close one by one ---------------- */
const tabsCv = $('#tabsRow'), tabsLabel = $('#tabsLabel'), letter = $('#letter');
const NT = 40, KEEP_TAB = 26, tabOrder = (() => { const r = rng(4), a = [...Array(NT).keys()].filter(i => i !== KEEP_TAB); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; })();
const closedAt = new Float64Array(NT).fill(-1);
let tabs = null, tabsShown = -1, tabsDirty = true;
function layoutTabs() {
  const W = tabsCv.parentNode.clientWidth, per = W >= 560 ? 40 : 20, rows = NT / per, cols = per * 6 - 1, Hc = rows * 7 - 2;
  const dpr = window.devicePixelRatio || 1, kk = Math.max(1, Math.floor(W / cols * dpr)) / dpr;
  tabsCv.width = cols; tabsCv.height = Hc; tabsCv.style.width = cols * kk + 'px'; tabsCv.style.height = Hc * kk + 'px';
  const ctx = tabsCv.getContext('2d'), im = ctx.createImageData(cols, Hc);
  tabs = { per, cols, Hc, ctx, im, b: new Uint32Array(im.data.buffer) }; tabsDirty = true;
}
function tickTabs(tm) {
  if (!tabs) return;
  const r = letter.getBoundingClientRect();
  if (r.bottom < -200 || r.top > innerHeight + 200) return;
  const q = clamp((innerHeight * 0.7 - r.top) / (r.height * 0.72)), closed = Math.round(q * (NT - 1));
  let anim = false;
  tabOrder.forEach((i, n) => {
    if (n < closed) { if (closedAt[i] < 0) { closedAt[i] = reduce ? tm - 1e4 : tm; tabsDirty = true; } }
    else if (closedAt[i] >= 0) { closedAt[i] = -1; tabsDirty = true; }
    if (closedAt[i] >= 0 && tm - closedAt[i] < 300) anim = true;
  });
  if (closed !== tabsShown) { tabsShown = closed; const open = NT - closed; tabsLabel.textContent = open === 1 ? '1 tab open. The right one.' : open + ' tabs open'; tabsDirty = true; }
  if (!tabsDirty && !anim) return;
  tabsDirty = false;
  const { per, cols, ctx, im, b } = tabs; b.fill(0);
  const last = closed >= NT - 1;
  for (let i = 0; i < NT; i++) {
    const pr = closedAt[i] < 0 ? 1 : 1 - (tm - closedAt[i]) / 300; if (pr <= 0) continue;
    const x0 = (i % per) * 6, y0 = Math.floor(i / per) * 7, gold = last && i === KEEP_TAB;
    const acc = gold ? P.gold : LY.ART.ACC[i % 6];
    for (let y = 0; y < 5; y++) for (let x = 0; x < 5; x++) {
      if (y === 0 && (x === 0 || x === 4)) continue;
      const X = x0 + x, Y = y0 + y; if (bayer(X, Y) >= pr) continue;
      let c = (x === 0 || x === 4 || y === 0) ? P.shadow[3] : gold ? P.gold[1] : P.paper[0];
      if (y === 2 && x === 1) c = acc[gold ? 4 : 2];
      if (y === 2 && (x === 2 || x === 3)) c = gold ? P.gold[3] : P.shadow[3];
      b[Y * cols + X] = c;
    }
  }
  ctx.putImageData(im, 0, 0);
}

/* ---------------- footer wordmark: pixels that dodge the cursor ---------------- */
const markWrap = $('#markWrap'), markCv = $('#mark');
let mk = null, mkPtr = null, mkSeen = false;
function buildMark() {
  const W = markWrap.clientWidth, fs = 36, SS = 3;
  const m = document.createElement('canvas').getContext('2d'); m.font = `500 ${fs * SS}px Fraunces, Georgia, serif`;
  const tw = Math.ceil(m.measureText('lysley').width / SS) + 4, rows = Math.round(fs * 1.12);
  const dpr = window.devicePixelRatio || 1, kk = Math.max(1, Math.floor(W / tw * dpr)) / dpr;
  const off = document.createElement('canvas'); off.width = tw * SS; off.height = rows * SS;
  const o = off.getContext('2d', { willReadFrequently: true }); o.font = m.font; o.fillText('lysley', 2 * SS, Math.round(fs * 0.84) * SS);
  const d = o.getImageData(0, 0, off.width, off.height).data;
  const hx = [], hy = [], col = [];
  for (let y = 0; y < rows; y++) for (let x = 0; x < tw; x++) {
    let s = 0; for (let j = 0; j < SS; j++) for (let i = 0; i < SS; i++) s += d[((y * SS + j) * off.width + x * SS + i) * 4 + 3];
    if (s / (SS * SS * 255) > 0.45) { hx.push(x); hy.push(y); col.push(at(P.deep, 3.3 + (y / rows) * 2.4 + (hash(x, y, 3) - 0.5) * 0.7, x, y)); }
  }
  const N = hx.length, pad = 6;
  markCv.width = tw; markCv.height = rows + pad;
  markCv.style.width = tw * kk + 'px'; markCv.style.height = (rows + pad) * kk + 'px';
  const ctx = markCv.getContext('2d'), im = ctx.createImageData(tw, rows + pad);
  const x = Float32Array.from(hx), y = Float32Array.from(hy);
  if (!mkSeen && !reduce) for (let n = 0; n < N; n++) { y[n] -= 12 + hash(n, 1, 5) * 26; x[n] += (hash(n, 2, 5) - 0.5) * 10; }
  mk = { N, hx, hy, col, x, y, vx: new Float32Array(N), vy: new Float32Array(N), ctx, im, b: new Uint32Array(im.data.buffer), W: tw, H: rows + pad, kk, still: false, ready: mkSeen || reduce };
}
markWrap.addEventListener('pointermove', e => { if (!mk) return; const r = markCv.getBoundingClientRect(); mkPtr = [(e.clientX - r.left) / mk.kk, (e.clientY - r.top) / mk.kk]; mk.still = false; }, { passive: true });
markWrap.addEventListener('pointerleave', () => { mkPtr = null; });
markWrap.addEventListener('pointerdown', e => {
  if (!mk || !mkPtr) return;
  for (let n = 0; n < mk.N; n++) { const dx = mk.x[n] - mkPtr[0], dy = mk.y[n] - mkPtr[1], d = Math.hypot(dx, dy) || 1; if (d < 16) { const f = (1 - d / 16) * 4; mk.vx[n] += dx / d * f; mk.vy[n] += dy / d * f; } }
  mk.still = false;
});
function tickMark(tm, dt) {
  if (!mk) return;
  const r = markCv.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
  if (!mk.ready) { if (r.top < innerHeight * 0.85) { mk.ready = true; mkSeen = true; } else { drawMark(); return; } }
  if (mk.still && !mkPtr) return;
  const { N, hx, hy, x, y, vx, vy } = mk; let energy = 0;
  for (let n = 0; n < N; n++) {
    let fx = (hx[n] - x[n]) * 0.075, fy = (hy[n] - y[n]) * 0.075;
    if (mkPtr) { const dx = x[n] - mkPtr[0], dy = y[n] - mkPtr[1], d = Math.hypot(dx, dy); if (d < 8 && d > 0.01) { const f = ((1 - d / 8) ** 2) * 1.5; fx += dx / d * f; fy += dy / d * f; } }
    vx[n] = (vx[n] + fx) * 0.8; vy[n] = (vy[n] + fy) * 0.8; x[n] += vx[n]; y[n] += vy[n];
    energy += Math.abs(vx[n]) + Math.abs(vy[n]) + Math.abs(hx[n] - x[n]) * 0.1;
  }
  drawMark();
  if (energy / N < 0.004) { for (let n = 0; n < N; n++) { x[n] = hx[n]; y[n] = hy[n]; } drawMark(); mk.still = true; }
}
function drawMark() {
  const { N, hx, hy, col, x, y, b, W, H, ctx, im, ready } = mk; b.fill(0);
  for (let n = 0; n < N; n++) {
    const X = Math.round(x[n]), Y = Math.round(y[n]); if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
    if (!ready && bayer(X, Y) > 0.0) continue;
    const m = Math.hypot(x[n] - hx[n], y[n] - hy[n]);
    b[Y * W + X] = m > 2.2 ? P.gold[2] : m > 0.9 ? P.gold[3] : col[n];
  }
  ctx.putImageData(im, 0, 0);
}

/* ---------------- letter highlights, FAQ, forms ---------------- */
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('lit'); io.unobserve(e.target); } }), { threshold: 1, rootMargin: '0px 0px -12% 0px' });
$$('.letter mark').forEach(m => io.observe(m));

$$('.qa button').forEach(bt => bt.addEventListener('click', () => {
  const qa = bt.parentNode, open = !qa.classList.contains('open');
  qa.classList.toggle('open', open); bt.setAttribute('aria-expanded', open);
}));

$$('form.join').forEach(fm => fm.addEventListener('submit', e => {
  e.preventDefault();
  const inp = $('input', fm), host = fm.nextElementSibling, msg = host && $('.msg', host), note = host && $('.note', host);
  const ok = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(inp.value.trim());
  fm.classList.toggle('err', !ok);
  if (!ok) { if (msg) msg.textContent = 'That email looks off. Mind checking it?'; if (note) note.hidden = true; inp.focus(); return; }
  if (msg) msg.textContent = "You're in. (Draft site: nothing was sent yet.)"; if (note) note.hidden = true;
  fm.reset();
}));

/* ---------------- boot ---------------- */
function layoutAll() {
  layoutStage();
  for (const pt of types.values()) pt.layout();
  icons.forEach(ic => ic.fit());
  layoutTabs(); buildMark();
}
let rt = 0;
addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(layoutAll, 120); });

Promise.race([document.fonts.load('500 40px Fraunces'), new Promise(r => setTimeout(r, 2500))]).then(() => {
  $$('.px').forEach(el => types.set(el, new PixelType(el)));
  layoutAll();
  const vio = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { tween(types.get(e.target), 1.07, 1300); vio.unobserve(e.target); } }), { threshold: 0.4 });
  $$('.px[data-reveal=view]').forEach(el => vio.observe(el));
  const r = film.getBoundingClientRect();
  pT = pD = clamp(-r.top / Math.max(1, r.height - VH));
  if (FIXED !== null) pT = pD = clamp(+FIXED);
  if (pD < 0.01 && !reduce && FIXED === null) intro = buildIntro();
  started = true;
  setChapter(chapterAt(pD), true);
  requestAnimationFrame(frame);
});
window.__ly = { setP: p => window.scrollTo(0, film.offsetTop + p * (film.offsetHeight - VH)), get p() { return pD; }, SEGS };
})();
