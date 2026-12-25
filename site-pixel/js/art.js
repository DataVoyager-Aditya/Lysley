/* Lysley film, drawn in cells. Six beats share one 112x112 local grid; the engine morphs one into the next.
   Each beat: base(L, t, f) draws the part that morphs (its occupied cells only change with f),
   over(L, t, f, pr) draws tools and sparkles that fade in and out by dither (pr = presence 0..1). */
(() => {
'use strict';
const { PAL: P, at, bayer, hash, rng, clamp, lerp, ease, rect, rot, ell, seg } = LY;
const CX = 56, CY = 56, SIZE = 112, TAU = Math.PI * 2;
const ACC = [P.pink, P.blue, P.lilac, P.sage, P.blue, P.pink];
const fr = v => v - Math.floor(v);
const on = (x, y, pr) => pr >= 1 || bayer(x, y) < pr;
const ps = (L, x, y, c, pr) => { if (c && on(Math.floor(x), Math.floor(y), pr)) L.set(x, y, c); };
const norm = (x, y, z) => { const l = Math.hypot(x, y, z); return [x / l, y / l, z / l]; };

function groundShadow(L, cx, cy, rx, ry, k = 1) {
  ell(L, cx, cy, rx, ry, (nx, ny, x, y, d) => bayer(x, y) < (1 - d) * 1.7 * k ? at(P.shadow, 0.5 + (1 - d) * 2.3, x, y) : 0);
}
function sparkle(L, x, y, s, pr = 1) {
  if (s < 0.5) return;
  x = Math.round(x); y = Math.round(y);
  ps(L, x, y, s >= 1.5 ? P.gold[1] : P.gold[2], pr);
  if (s >= 1.5) for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) ps(L, x + dx, y + dy, P.gold[2], pr);
  if (s >= 2.5) for (const [dx, dy] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) ps(L, x + dx, y + dy, P.gold[3], pr);
}
const play = (dx, dy, s) => dx >= 0 && dx <= s && Math.abs(dy) <= s - dx; // pixel play triangle, s = 1..3

/* ---------- shared page drawing ---------- */
function pageCell(pg, lx, ly, w, h) {
  const nz = hash(lx, ly, pg.seed) - 0.5;
  const edge = lx === 0 || ly === 0 || lx === w - 1 || ly === h - 1;
  if (pg.gold) {
    if (edge) return [P.gold, 3.3];
    if (play(lx - ((w >> 1) - 1), ly - (h >> 1), 2)) return [P.deep, 4];
    if (ly === 2 && lx >= 2 && lx <= w - 3) return [P.gold, 2.5];
    if (ly === h - 3 && lx >= 2 && lx <= w - 4) return [P.gold, 2.8];
    return [P.gold, 0.7 + nz * 0.5];
  }
  if (edge) return [P.paper, 3.0];
  const A = pg.acc;
  if (pg.type === 'video') {
    const th = Math.round(h * 0.58);
    if (ly < th) {
      if (play(lx - ((w >> 1) - 1), ly - (th >> 1), 1)) return [P.paper, 0];
      return [A, 2.2 + (ly / th) * 1.1 + nz * 0.5];
    }
    if (ly === th + 1) return lx <= 1 + (pg.seed % (w - 3)) ? [P.gold, 2.2] : [P.paper, 2.4];
    if (ly === th + 3 && lx < w - 3) return [P.paper, 3.6];
    return [P.paper, 0.4 + nz * 0.4];
  }
  if (pg.type === 'image') {
    const hz = h * 0.55 + Math.sin(lx * 0.9 + pg.seed) * 1.2;
    if (ly < hz) { if (lx === w - 3 && ly === 2) return [P.gold, 1.5]; return [P.blue, 0.8 + ly * 0.18 + nz * 0.3]; }
    return [P.leaf, 2.4 + (ly - hz) * 0.25 + nz * 0.6];
  }
  if (ly === 1 || ly === 2) return (lx >= 1 && lx <= w - 3) ? [A, 1.5 + (ly - 1) * 0.4] : [P.paper, 0.4];
  if (ly >= 4 && ly % 2 === 0 && ly < h - 1 && lx < w - 1 - ((hash(ly, 0, pg.seed) * 3.5) | 0)) return [P.paper, 3.5];
  return [P.paper, 0.3 + nz * 0.35];
}

/* ================= 0 · hero: a globe tiled with pages ================= */
const G = { cx: CX, cy: 50, R: 32, tilt: 0.42 };
const LD = norm(-0.42, -0.5, 0.76), HV = norm(LD[0], LD[1], LD[2] + 1);
const NR = 9, GOLD_TILE = [4, 2];
const TILES = Array.from({ length: NR }, (_, r) => {
  const lat = (0.5 - (r + 0.5) / NR) * Math.PI;
  return { n: Math.max(4, Math.round(17 * Math.cos(lat))), off: hash(r, 3, 9) };
});
const tileCenter = (row, col) => {
  const T = TILES[row];
  return { lon: ((col + 0.55) / T.n - T.off) * TAU, lat: (0.5 - (row + 0.56) / NR) * Math.PI };
};
function texel(lon, lat, pulse) {
  const rv = clamp(0.5 - lat / Math.PI, 0, 0.99999) * NR, row = Math.floor(rv), tv = rv - row;
  const T = TILES[row], uu = fr(lon / TAU + T.off) * T.n, col = Math.floor(uu), tu = uu - col;
  if (tu < 0.1 || tv < 0.12) return [P.deep, 4.4, 0];
  const iu = (tu - 0.1) / 0.9, iv = (tv - 0.12) / 0.88, h = hash(row, col, 77);
  const A = ACC[(hash(col, row, 5) * 6) | 0];
  const tri = (iu - 0.4) >= -0.12 && (iu - 0.4) <= 0.22 && Math.abs(iv - 0.5) <= (0.22 - (iu - 0.4)) * 1.15;
  if (row === GOLD_TILE[0] && col === GOLD_TILE[1]) return tri ? [P.deep, 4, 2] : [P.gold, 1.1 - pulse, 2];
  if (h < 0.5) {
    if (iv < 0.26) return [A, 1.6, 0];
    if (iv > 0.36 && fr(iv * 4.2) < 0.38 && iu > 0.12 && iu < 0.88 - hash(col, row, 3) * 0.3) return [P.paper, 3.6, 0];
    return [P.paper, 0.4, 0];
  }
  if (h < 0.78) return tri ? [P.paper, 0, 0] : [A, 2.6, 0];
  if (iv < 0.55) return [P.blue, 0.9 + iv * 1.4, 0];
  return [P.leaf, 2.4 + (iv - 0.55) * 2, 0];
}
const globeRot = t => t * 0.2;
function drawGlobe(L, t) {
  const { cx, cy, R, tilt } = G, ct = Math.cos(tilt), st = Math.sin(tilt), ra = globeRot(t);
  const pulse = Math.max(0, Math.sin(t * 2.4)) ** 3 * 0.9;
  groundShadow(L, cx + 2, cy + R + 9, R * 0.74, 3.1, 0.9);
  for (let y = Math.floor(cy - R - 1); y <= cy + R + 1; y++) for (let x = Math.floor(cx - R - 1); x <= cx + R + 1; x++) {
    const dx = (x + 0.5 - cx) / R, dy = (y + 0.5 - cy) / R, r2 = dx * dx + dy * dy;
    if (r2 > 1) continue;
    const nz = Math.sqrt(1 - r2), y1 = dy * ct - nz * st, z1 = dy * st + nz * ct;
    const [Rm, idx, tag] = texel(Math.atan2(dx, z1) + ra, Math.asin(clamp(-y1, -1, 1)), pulse);
    const lam = Math.max(0, dx * LD[0] + dy * LD[1] + nz * LD[2]);
    let c = at(Rm, Rm === P.deep ? 2.6 + (1 - lam) * 1.6 : idx + (1 - lam) * 1.25 - 0.3, x, y);
    const dk = clamp((0.3 - lam) / 0.3);
    if (dk > 0 && bayer(x, y) < dk * 0.9) c = at(P.blue, 3.2 + dk * 2.4, x, y);
    const spec = Math.max(0, dx * HV[0] + dy * HV[1] + nz * HV[2]) ** 30;
    if (spec > 0.3 && bayer(x, y) < spec) c = P.paper[0];
    const rim = (1 - nz) ** 3;
    if (dx + dy > 0.5 && bayer(x + 2, y + 5) < rim * 0.85) c = at(P.blue, 2.4, x, y);
    L.set(x, y, c, tag);
  }
}
function globeOver(L, t, f, pr) {
  const { cx, cy, R, tilt } = G, rx = 47, ry = 10, tl = -0.2, ct = Math.cos(tl), st = Math.sin(tl);
  const pos = a => { const ex = Math.cos(a) * rx, ey = Math.sin(a) * ry; return [cx + ex * ct - ey * st, cy + 3 + ex * st + ey * ct]; };
  const hidden = (x, y, a) => Math.sin(a) < 0.05 && Math.hypot(x + 0.5 - cx, y + 0.5 - cy) < R + 0.8;
  for (let i = 0; i < 180; i += 3) {
    const a = i / 180 * TAU, [x, y] = pos(a);
    if (!hidden(x, y, a)) ps(L, x, y, at(P.shadow, Math.sin(a) < 0 ? 1.6 : 2.6, x, y), pr);
  }
  const tabs = [];
  for (let i = 0; i < 11; i++) tabs.push({ i, a: i / 11 * TAU + t * 0.16 });
  tabs.sort((p, q) => Math.sin(p.a) - Math.sin(q.a));
  for (const { i, a } of tabs) {
    const [x, y] = pos(a), depth = Math.sin(a), front = depth > -0.2;
    const w = front ? 7 : 5, h = front ? 5 : 4, x0 = Math.round(x - w / 2), y0 = Math.round(y - h / 2);
    const A = i === 4 ? P.gold : ACC[i % 6], dim = front ? 0 : 0.8;
    for (let ly = 0; ly < h; ly++) for (let lx = 0; lx < w; lx++) {
      if (ly === 0 && (lx === 0 || lx === w - 1)) continue;
      const X = x0 + lx, Y = y0 + ly;
      if (hidden(X, Y, a)) continue;
      let c;
      if (ly === 0) c = at(A, 1.8 + dim, X, Y);
      else if (lx === w - 1 || ly === h - 1) c = at(P.paper, 3 + dim, X, Y);
      else if (ly === 2 && lx >= 1 && lx <= w - 3) c = at(P.paper, 3.5 + dim * 0.5, X, Y);
      else c = at(P.paper, 0.3 + dim, X, Y);
      ps(L, X, Y, c, pr);
    }
  }
  /* the gold tile twinkles when it faces you */
  const tc = tileCenter(GOLD_TILE[0], GOLD_TILE[1]), l = tc.lon - globeRot(t);
  const x1 = Math.cos(tc.lat) * Math.sin(l), z1 = Math.cos(tc.lat) * Math.cos(l), y1 = -Math.sin(tc.lat);
  const dy = y1 * Math.cos(tilt) + z1 * Math.sin(tilt), nz = -y1 * Math.sin(tilt) + z1 * Math.cos(tilt);
  if (nz > 0.3) sparkle(L, cx + x1 * R + 4, cy + dy * R - 5, 3.2 * Math.max(0, Math.sin(t * 2.4)) ** 2 * clamp((nz - 0.3) * 4), pr);
}

/* ================= 1 · buried: a heap of pages, one gold page inside ================= */
const PILE = (() => {
  const r = rng(21), out = [];
  for (let i = 0; i < 58; i++) {
    const u = r() * 2 - 1, x = CX + u * 37, hm = 30 * (1 - u * u) + 2;
    const y = CY + 23 - (r() ** 0.85) * hm, tp = r();
    const type = tp < 0.55 ? 'text' : tp < 0.82 ? 'video' : 'image', land = type !== 'text' && r() < 0.7;
    out.push({ x, y, a: (r() - 0.5) * 1.1, w: land ? 12 : 10, h: land ? 10 : 13, type, acc: ACC[(r() * 6) | 0], seed: (r() * 1e5) | 0, s: r() * 0.5 });
  }
  out.sort((a, b) => a.y - b.y);
  const gold = { x: CX - 8, y: CY + 8, a: -0.3, w: 10, h: 13, gold: true, seed: 3, s: 0 };
  let k = out.findIndex(p => p.y > gold.y - 2); if (k < 0) k = out.length;
  out.splice(k, 0, gold);
  for (let j = k + 1; j < out.length; j++) {
    const p = out[j];
    if (Math.abs(p.x - gold.x) < 8 && Math.abs(p.y - gold.y) < 7) p.x += p.x < gold.x ? -6 : 7;
  }
  return out;
})();
const GOLDP = PILE.find(p => p.gold);
function drawPile(L) {
  groundShadow(L, CX + 2, CY + 26.5, 46, 4.5);
  for (const pg of PILE) {
    L.tag = 0;
    rot(L, pg.x + 0.9, pg.y + 1.3, pg.w, pg.h, pg.a, (lx, ly, x, y) => at(P.shadow, 3.2, x, y));
    L.tag = pg.gold ? 2 : 0;
    rot(L, pg.x, pg.y, pg.w, pg.h, pg.a, (lx, ly, x, y) => {
      const [R, i] = pageCell(pg, lx, ly, pg.w, pg.h);
      return at(R, i + pg.s * (R === P.paper ? 0.6 : 0.4), x, y);
    });
  }
  L.tag = 0;
}
function goldGlow(L, gx, gy, k) {
  const R = 13;
  for (let y = Math.floor(gy - R); y <= gy + R; y++) for (let x = Math.floor(gx - R); x <= gx + R; x++) {
    if (x < 0 || y < 0 || x >= L.w || y >= L.h) continue;
    const i = y * L.w + x; if (!L.c[i] || L.t[i] === 2) continue;
    const d = Math.hypot(x + 0.5 - gx, y + 0.5 - gy) / R; if (d >= 1) continue;
    const s = ((1 - d) ** 1.6) * k;
    if (bayer(x, y) < s) L.c[i] = (s > 0.45 && bayer(x + 3, y + 1) < s - 0.35) ? P.gold[1] : P.gold[0];
  }
}
function pileBase(L, t, f) {
  drawPile(L);
  goldGlow(L, GOLDP.x, GOLDP.y, (0.34 + 0.14 * Math.sin(t * 2.3)) * (0.7 + 0.8 * f));
}
function pileOver(L, t, f, pr) {
  [[-8, -10, 0], [7, -12, 2.1], [10, -3, 4.2]].forEach(([dx, dy, ph]) =>
    sparkle(L, GOLDP.x + dx, GOLDP.y + dy, 3.2 * Math.max(0, Math.sin(t * 1.9 + ph)) * (0.5 + 0.5 * f), pr));
}

/* ================= 2 · reads: pages laid out, a lens grades each one ================= */
const KEEP = [1, 8, 10, 15, 19, 22];
const GRID = (() => {
  const r = rng(5), out = [];
  for (let i = 0; i < 24; i++) {
    const col = i % 6, row = (i / 6) | 0, tp = r();
    out.push({ i, col, row, x: CX - 38 + col * 13, y: CY - 32 + row * 16, w: 10, h: 13,
      type: tp < 0.55 ? 'text' : tp < 0.82 ? 'video' : 'image', acc: ACC[(r() * 6) | 0], seed: (r() * 1e5) | 0,
      gold: i === 10, kept: KEEP.includes(i), ord: row * 6 + (row % 2 ? 5 - col : col) });
  }
  return out;
})();
const BY_ORD = GRID.slice().sort((a, b) => a.ord - b.ord);
const readQ = f => clamp((f - 0.05) / 0.85) * 24;
function gridBase(L, t, f) {
  const q = readQ(f);
  groundShadow(L, CX, CY + 36, 42, 3, 0.7);
  for (const pg of GRID) {
    const read = q >= pg.ord + 0.5;
    const mode = pg.gold ? 3 : read ? (pg.kept ? 2 : 1) : 0;
    L.tag = 0;
    rect(L, pg.x + 1, pg.y + 1, pg.w, pg.h, (lx, ly, x, y) => at(P.shadow, mode === 1 ? 1.6 : 2.6, x, y));
    L.tag = mode === 1 ? 1 : mode >= 2 ? 2 : 0;
    rect(L, pg.x, pg.y, pg.w, pg.h, (lx, ly, x, y) => {
      const edge = lx === 0 || ly === 0 || lx === pg.w - 1 || ly === pg.h - 1;
      if (mode === 2 && edge) return at(P.gold, 2.7, x, y);
      const [R, i] = pageCell(pg, lx, ly, pg.w, pg.h);
      if (mode === 1) return at(P.shadow, Math.min(3, i * (R === P.paper ? 0.55 : 0.7)), x, y);
      return at(R, i, x, y);
    });
    if (mode >= 2) sparkle(L, pg.x + pg.w - 1, pg.y, 2);
  }
  L.tag = 0;
}
const LENS_R = 11;
function lensAuto(f) {
  const k = clamp(readQ(f) - 0.5, 0, 23), i0 = Math.floor(k), i1 = Math.min(23, i0 + 1), u = ease.sine(k - i0);
  const a = BY_ORD[i0], b = BY_ORD[i1];
  return [lerp(a.x + 5, b.x + 5, u), lerp(a.y + 6.5, b.y + 6.5, u)];
}
function drawLens(L, cx, cy, pr, R = LENS_R) {
  const snap = L.c.slice();
  const hx0 = cx + (R + 0.4) * 0.71, hy0 = cy + (R + 0.4) * 0.71, hx1 = cx + (R + 12) * 0.71, hy1 = cy + (R + 12) * 0.71;
  seg(L, hx0, hy0, hx1, hy1, 1.9, (t, d, x, y) => on(x, y, pr) ? at(P.deep, 2.4 + d * 0.9 + (t > 0.9 ? 1 : 0), x, y) : 0);
  seg(L, hx0 - 0.4, hy0 - 0.4, hx0 + 1.6, hy0 + 1.6, 2.4, (t, d, x, y) => on(x, y, pr) ? at(P.gold, 1.8 + d * 0.7, x, y) : 0);
  const E = R + 1.7;
  for (let y = Math.floor(cy - E); y <= cy + E; y++) for (let x = Math.floor(cx - E); x <= cx + E; x++) {
    if (x < 0 || y < 0 || x >= L.w || y >= L.h) continue;
    const dx = x + 0.5 - cx, dy = y + 0.5 - cy, d = Math.hypot(dx, dy);
    if (d > E || !on(x, y, pr)) continue;
    if (d > R - 0.6) {
      const lit = (-dx - dy) / (d * 1.414);
      L.set(x, y, at(P.deep, 2.2 - lit * 1.7 + (d > R + 0.8 ? 1.1 : 0), x, y), 0);
      continue;
    }
    const sx = Math.floor(cx + dx * 0.5), sy = Math.floor(cy + dy * 0.5);
    let c = (sx >= 0 && sy >= 0 && sx < L.w && sy < L.h) ? snap[sy * L.w + sx] : 0;
    const g = (dx + dy) / R;
    if (g < -0.5 && g > -0.9 && d < R - 1.8 && bayer(x, y) < 0.75) c = P.blue[0];
    else if (!c && bayer(x, y) < 0.16) c = P.blue[1];
    const i = y * L.w + x; L.c[i] = c; L.t[i] = 0;
  }
}
function gridOver(L, t, f, pr, ctx) {
  const p = ctx && ctx.lens ? ctx.lens : lensAuto(f);
  drawLens(L, p[0], p[1], pr);
}

/* ================= 3 · cut: six kept pages, trimmed to their best part ================= */
const KEPT = [0, 1, 2, 3, 4, 5].map(j => ({
  j, col: j % 3, row: (j / 3) | 0, x: CX - 35 + (j % 3) * 25, y: CY - 31 + ((j / 3) | 0) * 33, w: 20, h: 26,
  type: ['video', 'text', 'video', 'paper', 'text', 'video'][j], acc: [P.pink, P.blue, P.deep, P.lilac, P.sage, P.blue][j],
  bo: [8, 12, 6, 10, 13, 7][j], seed: 100 + j * 17
}));
function bigCell(pg, lx, ly) {
  const { w, h } = pg, nz = hash(lx, ly, pg.seed) - 0.5;
  if (lx === 0 || ly === 0 || lx === w - 1 || ly === h - 1) return [P.paper, 3];
  const inBand = ly >= pg.bo && ly < pg.bo + 8;
  if (inBand && lx === 1) return [P.gold, 3.2];
  const bg = inBand ? [P.gold, 0.45 + nz * 0.5] : [P.paper, 0.3 + nz * 0.35];
  if (pg.type === 'video') {
    if (ly >= 2 && ly <= 13 && lx >= 2 && lx <= 17) {
      if (play(lx - 8, ly - 7, 3)) return [P.paper, 0];
      return [pg.acc, 2 + (ly - 2) / 12 * 1.4 + nz * 0.6];
    }
    if (ly === 16 && lx >= 2 && lx <= 15) return [P.paper, 3.8];
    if (ly === 18 && lx >= 2 && lx <= 10) return [P.paper, 3.2];
    if (ly === 21 && lx >= 2 && lx <= 17) return (lx >= 6 && lx <= 11) ? [P.gold, 2.6] : [P.paper, 2.4];
    return bg;
  }
  if (pg.type === 'paper') {
    if (ly === 3 && lx >= 5 && lx <= 14) return [P.paper, 4.4];
    if (ly === 5 && lx >= 7 && lx <= 12) return [P.paper, 3];
    if (ly === 14 && lx >= 11 && lx <= 17) return [P.blue, 3.2];
    if (ly >= 8 && ly % 2 === 0 && ly <= 23 && ((lx >= 2 && lx <= 8) || (lx >= 11 && lx <= 17))) return [P.paper, 3.5];
    return bg;
  }
  if ((ly === 2 || ly === 3) && lx >= 2 && lx <= 12) return [pg.acc, 1.4 + (ly - 2) * 0.5];
  if (ly >= 6 && ly % 2 === 0 && ly <= 23 && lx >= 2 && lx <= 17 - ((hash(ly, 1, pg.seed) * 5) | 0)) return [P.paper, 3.6];
  return bg;
}
const CUTS = [[0.08, 0.44], [0.54, 0.9]], SX0 = CX - 46, SX1 = CX + 46;
const cutTime = pg => { const [a, b] = CUTS[pg.row]; return a + ((pg.x + 10) - SX0) / (SX1 - SX0) * (b - a); };
function keptBase(L, t, f) {
  groundShadow(L, CX, CY + 33, 42, 3, 0.7);
  for (let pass = 0; pass < 2; pass++) for (const pg of KEPT) {
    const e = clamp((f - cutTime(pg)) / 0.2);
    for (let ly = 0; ly < pg.h; ly++) {
      const piece = ly < pg.bo ? -1 : ly >= pg.bo + 8 ? 1 : 0;
      let dx = 0, dy = 0, pr = 1;
      if (piece && e > 0) {
        if (piece < 0) { dy = -e * e * 12; dx = -e * 5; pr = 1 - e * 1.3; }
        else { dy = e * e * 38; dx = e * 4; pr = 1 - e * 1.1; }
      }
      if (pr <= 0) continue;
      for (let lx = 0; lx < pg.w; lx++) {
        const x = pg.x + lx + Math.round(dx), y = pg.y + ly + Math.round(dy);
        if (!on(x, y, pr)) continue;
        if (pass === 0) { L.set(x + 1, y + 1, at(P.shadow, 2.6, x, y), 0); continue; }
        let c;
        if (e === 0 && (ly === pg.bo - 1 || ly === pg.bo + 8) && lx > 0 && lx < pg.w - 1 && lx % 2 === 0) c = at(P.paper, 4.8, x, y);
        else { const [R, i] = bigCell(pg, lx, ly); c = at(R, i, x, y); }
        L.set(x, y, c, piece ? 4 : 3);
      }
    }
  }
}
function drawScissors(L, x, y, open, pr) {
  const a = 0.06 + open * 0.34, len = 12;
  for (const s of [-1, 1]) {
    const hx = x - 7, hy = y + s * (3.2 + open * 1.6);
    seg(L, hx + 2.4, hy - s * 0.4, x, y, 1, (t, d, X, Y) => on(X, Y, pr) ? at(P.pink, 3.2, X, Y) : 0);
    ell(L, hx, hy, 3.3, 2.7, (nx, ny, X, Y, d) => d > 0.32 && on(X, Y, pr) ? at(P.pink, 2.3 + (ny > 0 ? 1 : 0) + (d > 0.78 ? 0.7 : 0), X, Y) : 0);
  }
  for (const s of [1, -1]) {
    const tx = x + Math.cos(a * s) * len, ty = y + Math.sin(a * s) * len;
    seg(L, x, y, tx, ty, 1.15, (t, d, X, Y) => (d < 1.15 - t * 0.55) && on(X, Y, pr) ? at(P.steel, 1.2 + t * 0.9 + (s > 0 ? 1.1 : 0) + (d > 0.6 ? 0.6 : 0), X, Y) : 0);
  }
  ps(L, x, y, P.steel[5], pr);
}
function keptOver(L, t, f, pr) {
  const row = f < 0.49 ? 0 : 1, [a, b] = CUTS[row], u = clamp((f - a) / (b - a));
  const x = lerp(SX0, SX1, u);
  const pages = KEPT.filter(p => p.row === row);
  const cy = pg => pg.y + pg.bo + 3.5;
  let y;
  const cxs = pages.map(p => p.x + 10);
  if (x <= cxs[0]) y = cy(pages[0]);
  else if (x >= cxs[2]) y = cy(pages[2]);
  else { const k = x < cxs[1] ? 0 : 1; y = lerp(cy(pages[k]), cy(pages[k + 1]), ease.sine((x - cxs[k]) / (cxs[k + 1] - cxs[k]))); }
  const vis = Math.min(clamp(u * 7), clamp((1 - u) * 7));
  drawScissors(L, x, y, 0.5 + 0.5 * Math.cos(u * TAU * 6), pr * vis);
}

/* ================= 4 · stitched: the clips become a sewn booklet ================= */
const BK = { x: CX - 22, y: CY - 30, w: 44, h: 56 }, HOLES = 8;
const holeY = k => BK.y + 5 + Math.round(k * (BK.h - 11) / (HOLES - 1));
const stitchQ = f => f * 1.12 * HOLES;
function bookBase(L, t, f) {
  const { x: bx, y: by, w, h } = BK;
  groundShadow(L, CX + 5, by + h + 4, 31, 3.2);
  rect(L, bx + 3, by + 3, w, h, (lx, ly, x, y) => {
    const right = lx >= w - 3, bottom = ly >= h - 3;
    if (!right && !bottom) return 0;
    if (lx === w - 1 && ly === h - 1) return 0;
    const line = right && !bottom ? ly % 2 === 0 : lx % 2 === 0;
    return at(P.paper, line ? 2.8 : 1.1 + (right ? (lx - (w - 3)) : (ly - (h - 3))) * 0.5, x, y);
  });
  const ex = Math.floor((w + 6) / 2);
  rect(L, bx, by, w, h, (lx, ly, x, y) => {
    const nz = hash(x, y, 41) - 0.5;
    if (lx < 6) {
      const sp = lx === 1 ? 1.5 : lx === 0 ? 4.4 : lx === 5 ? 4.6 : 3.1;
      if (lx === 4 && Array.from({ length: HOLES }, (_, k) => holeY(k)).includes(y)) return P.deep[6];
      return at(P.deep, sp + nz * 0.3 + ly / h * 0.5, x, y);
    }
    if (ly === 0 || lx === 6) return at(P.deep, 1.5, x, y);
    if (ly === h - 1 || lx === w - 1) return at(P.deep, 4.7, x, y);
    if (lx >= 9 && lx <= w - 4 && ly >= 3 && ly <= h - 4 && (lx === 9 || lx === w - 4 || ly === 3 || ly === h - 4)) return at(P.gold, 3.3, x, y);
    const px0 = 14, px1 = w - 8, py0 = 11, py1 = 22;
    if (lx >= px0 && lx <= px1 && ly >= py0 && ly <= py1) {
      if (lx === px0 || lx === px1 || ly === py0 || ly === py1) return at(P.gold, 3.4, x, y);
      if (ly === 15 && lx >= px0 + 3 && lx <= px1 - 3) return at(P.deep, 4.2, x, y);
      if (ly === 18 && lx >= px0 + 6 && lx <= px1 - 6) return at(P.gold, 3.6, x, y);
      return at(P.gold, 0.8 + nz * 0.6, x, y);
    }
    const qx = lx - ex, qy = ly - 36, qd = Math.hypot(qx + 0.5, qy + 0.5);
    if (qd > 2.4 && qd < 4.2) return at(P.gold, 1.9 + (qx + qy > 0 ? 1.1 : 0), x, y);
    if (qx >= 3 && qy >= 3 && qx <= 6 && Math.abs(qx - qy) <= 0) return at(P.gold, 2.8, x, y);
    if (qx >= 4 && qy >= 3 && qx <= 6 && qx - qy === 1) return at(P.gold, 3.6, x, y);
    return at(P.deep, 2.1 + ((lx - 6) / (w - 6)) * 0.9 + (ly / h) * 1.1 + nz * 0.45, x, y);
  });
  const q = stitchQ(f);
  for (let k = 0; k < HOLES; k++) {
    if (q <= k + 0.5) continue;
    const y = holeY(k);
    for (let x = bx - 1; x <= bx + 4; x++) L.set(x, y, at(P.pink, x === bx - 1 ? 3.4 : x === bx + 1 ? 1.2 : 2.2, x, y), 0);
    if (k < HOLES - 1 && q > k + 1.5) L.set(bx - 1, y + 1, at(P.pink, 4, bx - 1, y + 1), 0);
  }
  if (q > HOLES + 0.2) {
    const y0 = holeY(HOLES - 1);
    seg(L, bx - 1, y0 + 1, bx - 3, y0 + 7, 0.6, (t, d, x, y) => at(P.pink, 3, x, y));
    for (const [dx, dy] of [[-4, 7], [-2, 7], [-5, 8], [-1, 8], [-3, 8]]) L.set(bx + dx, y0 + dy, at(P.pink, 2.4, bx + dx, y0 + dy), 0);
  }
}
function bookOver(L, t, f, pr) {
  const q = stitchQ(f); if (q <= 0.02 || q >= HOLES + 0.2) return;
  const k = clamp(Math.floor(q), 0, HOLES - 1), u = clamp(q - Math.floor(q));
  const y0 = holeY(k), y1 = holeY(Math.min(HOLES - 1, k + 1));
  const tipX = BK.x + 4 + Math.sin(u * Math.PI) * 6, tipY = lerp(y0, y1, ease.sine(u));
  const eyeX = tipX + 6, eyeY = tipY - 7;
  const ax = BK.x + 4, ay = y0, cxp = (ax + eyeX) / 2 + 9, cyp = (ay + eyeY) / 2 + 4;
  for (let i = 0; i <= 30; i++) {
    const s = i / 30, x = (1 - s) * (1 - s) * ax + 2 * (1 - s) * s * cxp + s * s * eyeX, y = (1 - s) * (1 - s) * ay + 2 * (1 - s) * s * cyp + s * s * eyeY;
    ps(L, x, y, at(P.pink, 2.6, Math.floor(x), Math.floor(y)), pr);
  }
  seg(L, tipX, tipY, eyeX, eyeY, 0.75, (s, d, x, y) => on(x, y, pr) ? at(P.steel, 1.2 + s * 1.6, x, y) : 0);
  ps(L, eyeX, eyeY, P.steel[5], pr);
}

/* ================= 5 · learn: the booklet opens and something grows ================= */
const OB = { top: CY + 8, half: 38, ph: 26 };
const yTop = x => { const d = Math.abs(x + 0.5 - CX) / OB.half; return OB.top + Math.round(3.2 * ((1 - d) ** 2.4)) - (d > 0.93 ? 1 : 0); };
function openBase(L, t, f) {
  const { half, ph } = OB;
  groundShadow(L, CX + 3, OB.top + ph + 8, 46, 3.4);
  for (let x = CX - half; x < CX + half; x++) {
    const yt = yTop(x), left = x < CX, px = left ? x - (CX - half) : x - CX;
    const g = Math.max(0, 1 - Math.abs(x + 0.5 - CX) / 8), outer = left ? px < 2 : px > half - 3;
    for (let py = 0; py < ph + 4; py++) {
      const y = yt + py;
      if (py >= ph + 2) { L.set(x, y, at(P.deep, py === ph + 2 ? 3.2 : 4.6, x, y)); continue; }
      if (py >= ph) { L.set(x, y, at(P.paper, py === ph ? 2.2 : 3.4, x, y)); continue; }
      const nz = hash(x, y, 61) - 0.5;
      let R = P.paper, i = 0.35 + nz * 0.35;
      if (py === 0) i = 1.6;
      if (left) {
        if (px >= 5 && px <= 28 && py >= 3 && py <= 15) {
          if (play(px - 15, py - 9, 3)) { R = P.paper; i = 0; } else { R = P.deep; i = 2.2 + (py - 3) / 13 * 1.5 + nz * 0.5; }
        } else if (py === 17 && px >= 5 && px <= 28) { R = px <= 18 ? P.gold : P.paper; i = px <= 18 ? 2.2 : 2.6; if (px === 18) i = 3.4; }
        else if (py === 20 && px >= 5 && px <= 26) i = 3.8;
        else if (py === 22 && px >= 5 && px <= 18) i = 3.2;
      } else {
        const hl = py >= 9 && py <= 13 && px >= 3 && px <= 34;
        if (hl) { R = P.gold; i = 0.7 + nz * 0.4; }
        if ((px === 4 || px === 6) && (py === 3 || py === 4)) { R = P.deep; i = 3.6; }
        else if ((px === 4 || px === 6) && py === 5) { R = P.deep; i = 3.6; }
        else if ((py === 4 || py === 6) && px >= 9 && px <= 32 - (py === 6 ? 6 : 0)) { R = P.paper; i = 3.5; }
        else if (py >= 8 && py <= 14 && py % 2 === 0 && px >= 4 && px <= 33 - ((hash(py, 2, 9) * 6) | 0)) { R = hl ? P.gold : P.paper; i = hl ? 3.6 : 3.5; }
        else if ((py === 18 || py === 21) && px >= 4 && px <= 6) { R = P.leaf; i = (px === 5 && py === (py === 18 ? 18 : 21)) ? 1 : 3.2; }
        else if ((py === 19 || py === 22) && px >= 4 && px <= 6) { R = P.leaf; i = 3.2; }
        else if ((py === 18 || py === 21) && px >= 9 && px <= (py === 18 ? 27 : 22)) { R = P.paper; i = 3.4; }
      }
      if (R === P.paper) i += g * g * 2.4 + (outer ? 0.7 : 0);
      else i += g * g * 1.2;
      L.set(x, y, at(R, i, x, y));
    }
  }
  for (let py = 2; py < ph + 4; py++) { L.set(CX - half - 1, yTop(CX - half) + py, at(P.deep, 3.4, 0, py)); L.set(CX + half, yTop(CX + half - 1) + py, at(P.deep, 4.4, 1, py)); }
  for (let py = 1; py < ph; py++) L.set(CX - 1, yTop(CX - 1) + py, at(P.paper, 3.4, 0, py));
}
const STEM_H = 44, BASE_Y = OB.top + 3;
const stemPt = s => [CX - 0.5 + 3.2 * Math.sin(s * 3.0) * s, BASE_Y - s * STEM_H];
function leaf(L, ox, oy, ang, len, pr) {
  if (len < 1) return;
  const dx = Math.cos(ang), dy = Math.sin(ang), E = len + 4;
  for (let y = Math.floor(oy - E); y <= oy + E; y++) for (let x = Math.floor(ox - E); x <= ox + E; x++) {
    const vx = x + 0.5 - ox, vy = y + 0.5 - oy, al = vx * dx + vy * dy, ac = -vx * dy + vy * dx, u = al / len;
    if (u < 0 || u > 1) continue;
    const hw = 3.6 * (len / 13) * (Math.sin(Math.PI * u) ** 0.75) * (1 - 0.25 * u) + 0.3;
    if (Math.abs(ac) > hw || !on(x, y, pr)) continue;
    const nz = hash(x, y, 13) - 0.5;
    let i = 1.5 + (ac > 0 ? 1.5 : 0) + u * 0.5 + nz * 0.9;
    if (Math.abs(ac) < 0.55 && u > 0.08 && u < 0.85) i = 3.9;
    else if (Math.abs(ac) > hw - 0.8) i += 0.9;
    L.set(x, y, at(P.leaf, i, x, y), 0);
  }
}
function bloom(L, cx, cy, sc, pr, t) {
  const E = 11 * sc + 2;
  const rings = [{ n: 8, off: Math.PI / 8, d: 6.2, rx: 4.9, ry: 3.1, dk: 1.1 }, { n: 7, off: 0.25, d: 5.4, rx: 4.5, ry: 2.8, dk: 0 }];
  for (const rg of rings) for (let k = 0; k < rg.n; k++) {
    const a = rg.off + k / rg.n * TAU + Math.sin(t * 0.8 + k) * 0.03, pcx = cx + Math.cos(a) * rg.d * sc, pcy = cy + Math.sin(a) * rg.d * sc * 0.92;
    const ca = Math.cos(a), sa = Math.sin(a), rx = rg.rx * sc, ry = rg.ry * sc;
    for (let y = Math.floor(pcy - rx - 1); y <= pcy + rx + 1; y++) for (let x = Math.floor(pcx - rx - 1); x <= pcx + rx + 1; x++) {
      const vx = x + 0.5 - pcx, vy = y + 0.5 - pcy, u = (vx * ca + vy * sa) / rx, v = (-vx * sa + vy * ca) / ry;
      if (u * u + v * v > 1 || !on(x, y, pr)) continue;
      const rr = Math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (E - 1), nz = hash(x, y, 29) - 0.5;
      let i = 0.4 + (1 - rr) * 2.3 + rg.dk + (ca + sa > 0.6 ? 0.5 : 0) + nz * 0.8 + (Math.abs(v) > 0.8 ? 0.5 : 0);
      if (hash(x, y, 31) < 0.06) i += 1.6;
      L.set(x, y, at(P.gold, i, x, y), 0);
    }
  }
  ell(L, cx, cy, 2.7 * sc + 0.3, 2.5 * sc + 0.3, (nx, ny, x, y, d) => on(x, y, pr) ? (hash(x, y, 7) < 0.28 ? at(P.gold, 2.4, x, y) : at(P.pink, 4.2 + d + (nx + ny > 0 ? 0.6 : 0), x, y)) : 0);
}
function openOver(L, t, f, pr) {
  const g = ease.out(clamp(f / 0.5));
  if (g <= 0.01) return;
  const steps = Math.ceil(g / 0.02);
  for (let i = 0; i < steps; i++) {
    const s0 = i * 0.02, s1 = Math.min(g, s0 + 0.02), [x0, y0] = stemPt(s0), [x1, y1] = stemPt(s1);
    seg(L, x0, y0, x1, y1, 1.15, (s, d, x, y) => on(x, y, pr) ? at(P.leaf, (x + 0.5 < lerp(x0, x1, s)) ? 2.2 : 3.9, x, y) : 0);
  }
  const leaves = [[0.22, -2.55, 13], [0.42, -0.6, 12], [0.63, -2.25, 8]];
  for (const [s, a, len] of leaves) {
    const lg = clamp((g - s) / 0.22); if (lg <= 0) continue;
    const [x, y] = stemPt(s); leaf(L, x, y, a + Math.sin(t * 0.9 + s * 9) * 0.04, len * ease.back(lg), pr);
  }
  const bg = clamp((g - 0.7) / 0.3);
  if (bg > 0) {
    const [x, y] = stemPt(0.66), ex = x + 7, ey = y - 5;
    seg(L, x, y, lerp(x, ex, bg), lerp(y, ey, bg), 0.8, (s, d, X, Y) => on(X, Y, pr) ? at(P.leaf, 3.3, X, Y) : 0);
    if (bg > 0.6) ell(L, ex, ey - 1.5, 1.9, 2.7, (nx, ny, X, Y) => on(X, Y, pr) ? (ny < -0.3 ? at(P.gold, 2.2, X, Y) : at(P.leaf, 2.3 + (nx > 0 ? 1.2 : 0), X, Y)) : 0);
  }
  const b = clamp((f - 0.48) / 0.4);
  if (b > 0) {
    const [x, y] = stemPt(g);
    bloom(L, x, y - 1, Math.max(0.15, ease.back(b)), pr, t);
    if (b > 0.7) [[-13, -6, 0], [12, -11, 1.7], [14, 4, 3.3], [-9, 9, 4.6]].forEach(([dx, dy, ph]) =>
      sparkle(L, x + dx, y + dy, 3.2 * Math.max(0, Math.sin(t * 1.7 + ph)) * clamp((b - 0.7) / 0.3), pr));
  }
}

LY.ART = {
  SIZE, CX, CY,
  beats: [
    { name: 'hero', base: (L, t) => drawGlobe(L, t), over: globeOver },
    { name: 'buried', base: pileBase, over: pileOver },
    { name: 'reads', base: gridBase, over: gridOver },
    { name: 'cut', base: keptBase, over: keptOver },
    { name: 'stitched', base: bookBase, over: bookOver },
    { name: 'learn', base: openBase, over: openOver }
  ],
  /* how particles travel between beats */
  morphs: [
    { key: (x, y) => y + x * 0.02, rev: true, spread: 0.55, arc: 0.12 },
    { key: (x, y) => x * 0.6 + y * 0.4, spread: 0.5, arc: 0.2 },
    { key: (x, y) => y * 0.5 + x * 0.5, spread: 0.45, arc: 0.12, drop: tag => tag === 1 },
    { key: (x, y) => y + x * 0.1, spread: 0.5, arc: 0.22 },
    { key: (x, y) => x, spread: 0.45, arc: 0.12 }
  ],
  readQ, lensAuto, LENS_R, drawLens, sparkle, groundShadow, pageCell, play, ACC
};
})();
