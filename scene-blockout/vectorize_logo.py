# blender -b --factory-startup --python vectorize.py -- <src_dir> <out_dir>
# Traces the two Lysley logo PNGs (white on transparent) into SVG: circles for the bubbles, outlines for the letters.
import bpy, sys, os, json, math, numpy as np
src, out = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(out, exist_ok=True)
SC = 4.0      # source px per SVG unit

def load(p):
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()       # top-down rows

def components(mask):
    H, W = mask.shape
    parent = []
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    runs, prev = [], []
    for y in range(H):
        d = np.diff(np.concatenate(([0], mask[y].astype(np.int8), [0])))
        st, en = np.where(d == 1)[0], np.where(d == -1)[0]
        cur, j = [], 0
        for s, e in zip(st.tolist(), en.tolist()):
            lab = len(parent); parent.append(lab)
            while j < len(prev) and prev[j][1] <= s: j += 1
            k = j
            while k < len(prev) and prev[k][0] < e:
                a, b = find(prev[k][2]), find(lab)
                if a != b: parent[max(a, b)] = min(a, b)
                k += 1
            cur.append((s, e, lab)); runs.append((y, s, e, lab))
        prev = cur
    comps = {}
    for y, s, e, lab in runs:
        r = find(lab); c = comps.setdefault(r, {'runs': [], 'n': 0, 'sx': 0.0, 'sy': 0.0, 'x0': 1e9, 'x1': -1, 'y0': 1e9, 'y1': -1})
        n = e - s; c['runs'].append((y, s, e)); c['n'] += n
        c['sx'] += (s + e - 1) * n / 2; c['sy'] += y * n
        c['x0'] = min(c['x0'], s); c['x1'] = max(c['x1'], e); c['y0'] = min(c['y0'], y); c['y1'] = max(c['y1'], y + 1)
    return list(comps.values())

# marching squares at alpha 0.5, then loops, then Ramer-Douglas-Peucker
SEG = {1: [('L', 'B')], 2: [('B', 'R')], 3: [('L', 'R')], 4: [('T', 'R')], 6: [('T', 'B')], 7: [('T', 'L')], 8: [('L', 'T')],
       9: [('T', 'B')], 11: [('T', 'R')], 12: [('L', 'R')], 13: [('R', 'B')], 14: [('L', 'B')]}
def contours(f):
    iso = .5
    tl, tr, br, bl = f[:-1, :-1], f[:-1, 1:], f[1:, 1:], f[1:, :-1]
    case = (tl > iso) * 8 + (tr > iso) * 4 + (br > iso) * 2 + (bl > iso) * 1
    ii, jj = np.nonzero((case > 0) & (case < 15))
    def pt(e, i, j):
        if e == 'T': a, b = f[i, j], f[i, j + 1]; return ('h', i, j), (j + (iso - a) / (b - a), i)
        if e == 'B': a, b = f[i + 1, j], f[i + 1, j + 1]; return ('h', i + 1, j), (j + (iso - a) / (b - a), i + 1)
        if e == 'L': a, b = f[i, j], f[i + 1, j]; return ('v', i, j), (j, i + (iso - a) / (b - a))
        a, b = f[i, j + 1], f[i + 1, j + 1]; return ('v', i, j + 1), (j + 1, i + (iso - a) / (b - a))
    segs, pos, adj = [], {}, {}
    for i, j in zip(ii.tolist(), jj.tolist()):
        c = int(case[i, j])
        if c in (5, 10):
            mid = (f[i, j] + f[i, j + 1] + f[i + 1, j] + f[i + 1, j + 1]) / 4 > iso
            pairs = ([('L', 'T'), ('R', 'B')] if mid else [('T', 'R'), ('L', 'B')]) if c == 5 else \
                    ([('T', 'R'), ('B', 'L')] if mid else [('L', 'T'), ('R', 'B')])
        else:
            pairs = SEG[c]
        for a, b in pairs:
            ka, pa = pt(a, i, j); kb, pb = pt(b, i, j)
            pos[ka] = pa; pos[kb] = pb
            n = len(segs); segs.append((ka, kb))
            adj.setdefault(ka, []).append(n); adj.setdefault(kb, []).append(n)
    used = [False] * len(segs); loops = []
    for s0 in range(len(segs)):
        if used[s0]: continue
        used[s0] = True; start, cur = segs[s0]; loop = [pos[start], pos[cur]]
        while cur != start:
            nxt = [n for n in adj[cur] if not used[n]]
            if not nxt: break
            n = nxt[0]; used[n] = True
            a, b = segs[n]; cur = b if a == cur else a
            loop.append(pos[cur])
        loops.append(np.array(loop[:-1], np.float64))
    return loops

def rdp(P, eps):
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b <= a + 1: continue
        A, B = P[a], P[b]; d = B - A; L = math.hypot(*d) or 1e-9
        seg = P[a + 1:b] - A
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L
        k = int(np.argmax(dist))
        if dist[k] > eps: m = a + 1 + k; keep[m] = True; st += [(a, m), (m, b)]
    return P[keep]

def simplify_loop(P, eps):
    i0 = 0; i1 = int(np.argmax(((P - P[0]) ** 2).sum(1)))
    A = rdp(np.vstack([P[i0:i1 + 1]]), eps); B = rdp(np.vstack([P[i1:], P[:1]]), eps)
    return np.vstack([A[:-1], B[:-1]])

def path_d(loops, ox, oy):
    out = []
    for P in loops:
        P = (P + [ox, oy]) / SC
        q = np.round(P * 10).astype(int)
        s = f'M{q[0][0] / 10:g} {q[0][1] / 10:g}'
        prev = q[0]
        rel = []
        for p in q[1:]:
            dx, dy = (p - prev) / 10; prev = p
            rel.append(f'{dx:g} {dy:g}'.replace(' -', '-'))
        out.append(s + 'l' + ' '.join(rel).replace(' -', '-') + 'z')
    return ''.join(out)

def trace(name):
    A = load(os.path.join(src, f'lysley-{name}.png'))[..., 3]
    mask = A > .5
    ys, xs = np.nonzero(mask); X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    comps = components(mask)
    lab = np.full(A.shape, -1, np.int32)
    circles, letters = [], []
    for ci, c in enumerate(comps):
        bw, bh = c['x1'] - c['x0'], c['y1'] - c['y0']
        if c['n'] < 30: continue
        fill = c['n'] / (bw * bh)
        if abs(bw - bh) <= max(3, .05 * bw) and .74 < fill < .82:
            r = math.sqrt(c['n'] / math.pi)
            circles.append(((c['sx'] / c['n'] + .5 - X0) / SC, (c['sy'] / c['n'] + .5 - Y0) / SC, r / SC))
        else:
            for y, s, e in c['runs']: lab[y, s:e] = ci
            letters.append((ci, c))
    letters.sort(key=lambda t: t[1]['x0'])
    paths = []
    for ci, c in letters:
        x0, y0 = c['x0'] - 2, c['y0'] - 2
        f = np.zeros((c['y1'] - c['y0'] + 4, c['x1'] - c['x0'] + 4), np.float64)
        sub = A[c['y0']:c['y1'], c['x0']:c['x1']] * (lab[c['y0']:c['y1'], c['x0']:c['x1']] == ci)
        # keep the soft edge: neighbours of this component's pixels count too
        f[2:-2, 2:-2] = sub
        loops = [simplify_loop(P, .9) for P in contours(f) if len(P) > 8]
        paths.append(path_d(loops, x0 - X0, y0 - Y0))
        print(f'  letter at x {c["x0"]}: {len(loops)} loops, {sum(len(l) for l in loops)} pts')
    W, H = (X1 - X0) / SC, (Y1 - Y0) / SC
    print(name, 'circles', len(circles), 'letters', len(paths), 'viewBox', round(W, 1), round(H, 1))
    return {'w': round(W, 1), 'h': round(H, 1), 'circles': [[round(x, 1), round(y, 1), round(r, 1)] for x, y, r in circles], 'paths': paths}

word = trace('wordmark')
mark = trace('brandmark')
json.dump({'word': word, 'mark': mark}, open(os.path.join(out, 'logo.json'), 'w'))

def svg(d, fill='#0E0E0C', extra=''):
    c = ''.join(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}"/>' for x, y, r in d['circles'])
    p = ''.join(f'<path d="{s}"/>' for s in d['paths'])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {d["w"]:g} {d["h"]:g}" fill="{fill}">{extra}{c}{p}</svg>'
open(os.path.join(out, 'lysley-wordmark.svg'), 'w').write(svg(word))
open(os.path.join(out, 'lysley-mark.svg'), 'w').write(svg(mark))
# tab icon: white bubbles on a pink tile
s = 100 / (max(mark['w'], mark['h']) * 1.38)
ox, oy = (100 - mark['w'] * s) / 2, (100 - mark['h'] * s) / 2
c = ''.join(f'<circle cx="{ox + x * s:.2f}" cy="{oy + y * s:.2f}" r="{r * s:.2f}"/>' for x, y, r in mark['circles'])
open(os.path.join(out, 'favicon.svg'), 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="24" fill="#FF4DA4"/><g fill="#fff">{c}</g></svg>')

# ---------- raster files: apple icon, png favicon, link preview, email logo ----------
def save(a, p):
    h, w = a.shape[:2]
    im = bpy.data.images.new('o', w, h, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    im.filepath_raw = p; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
def scaled_alpha(name, W):
    A = load(os.path.join(src, f'lysley-{name}.png'))
    ys, xs = np.nonzero(A[..., 3] > .02); A = A[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = A.shape[:2]; H = round(h * W / w)
    im = bpy.data.images.new('t', w, h, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(A[::-1]).ravel())
    im.scale(W, H); a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(H, W, 4)[::-1][..., 3]
def hexc(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def over(bg, al, col, x, y):
    h, w = al.shape; reg = bg[y:y + h, x:x + w, :3]; a = al[..., None]
    bg[y:y + h, x:x + w, :3] = reg * (1 - a) + col * a
def tile(n, col):
    a = np.zeros((n, n, 4), np.float32); a[..., :3] = hexc(col); a[..., 3] = 1; return a
def rounded(a, rad):
    n = a.shape[0]; yy, xx = np.mgrid[0:n, 0:n] + .5
    cx = np.clip(xx, rad, n - rad); cy = np.clip(yy, rad, n - rad)
    a[..., 3] = np.clip(rad - np.hypot(xx - cx, yy - cy) + .5, 0, 1); return a

for n, name, rr in [(180, 'apple-touch-icon.png', 0), (96, 'favicon.png', 23)]:
    bg = tile(n, '#FF4DA4'); m = scaled_alpha('brandmark', round(n * .66))
    over(bg, m, hexc('#FFFFFF'), (n - m.shape[1]) // 2, (n - m.shape[0]) // 2)
    save(rounded(bg, rr) if rr else bg, os.path.join(out, name))

og = tile(1200, '#F1EFE2')[:630].copy()
for g in range(0, 1200, 28): og[:, g, :3] = og[:, g, :3] * .955
for g in range(0, 630, 28): og[g, :, :3] = og[g, :, :3] * .955
wm = scaled_alpha('wordmark', 640)
over(og, wm, hexc('#0E0E0C'), (1200 - wm.shape[1]) // 2, (630 - wm.shape[0]) // 2 - 6)
save(og, os.path.join(out, 'og.png'))

em = np.zeros((1, 1, 4), np.float32)
wm = scaled_alpha('wordmark', 360); em = np.zeros(wm.shape + (4,), np.float32); em[..., :3] = hexc('#0E0E0C'); em[..., 3] = wm
save(em, os.path.join(out, 'email-logo.png'))
print('done')
