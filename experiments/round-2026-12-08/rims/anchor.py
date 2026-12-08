"""Frame-anchored fine band: how much of each arm's fine band is the in-focus detail of the single
frame at the tile's own focus, and how much is not.

  python anchor.py <config.json> <out.json>

config: {"white_log": <off render log>, "dump": <glint dump prefix (the on arm's mask)>,
         "arms": {"off": master, "on": master, ...}, "frames": {"<k>": frame master, ...},
         "tiles": [[x, y, k], ...] (master px, k the own-focus frame), "T": 192,
         "probe": [d, ...] (optional: also score off and on against frame k + d, where rendered)}

Domain: display green, as gs3b/fine-display.py (clip(green / white, 0, 1), sRGB curve, white the off
render's tone white), band DoG 0.7 - 1.6 px, squared. Classes from the mask (plane grid, 2 x 2):
core m >= 0.99, ring 0 < m < 0.99, outside m <= 0.

Per tile and class, for each arm a:
  E_tot  = mean(band(a)^2)                          (the gate's quantity)
  E_exp  = mean(pred^2), pred = h * band(frame)     (the frame's detail as the arm carries it)
  E_res  = mean((band(a) - pred)^2)                 (everything else: rims, noise, misplacement)
with h a 5 x 5 kernel fitted by least squares (absorbs the arm's gain, MTF and sub-pixel shift
against the frame; too small to make a 16 px defocus disc out of a glint), two-fold cross-validated
over a 16 px checkerboard of blocks, so the fitted energy carries no overfit bias.
The own-focus frame is chosen per tile without the arms: of the frames within +-3 of the depth
map's focus, the one with the most fine-band energy of its own over the tile's non-core pixels
(config focus 'sharp', the default); or (focus 'joint') of the frames within +-6, the one whose
explained share E_exp / E_tot summed over off and on is largest (symmetric in the two arms).
The frame is registered to the off arm per tile by integer phase correlation of the bands (global
offset per frame first, then +-6 px per tile).

Ring subclasses (where the layer took a disc away): D = gauss_1.5(off) - gauss_1.5(on) on display
green; the disc S = D > 0.02. edge = ring pixels within 2 px of S's boundary, disc = inside S
farther than 2 px, clear = outside S farther than 2 px.

Plants (display domain, before the band), each scored as an extra arm; the same two on the off
arm too (off+blur0.1, off+blur0.15, off+rims), so that a gate comparing an arm with off can be
shown to fail a planted detail loss and to ignore a planted artefact:
  on+blur<a>: on + a * m * (gauss_1.0(on) - on), m the soft mask: a known texture blur inside the
              mask, a real detail loss.
  on+rims:    on + synthetic rims: an annulus (radius 8 px, Gaussian profile sigma 0.8 px, peak
              0.08 display units) around each core component's centroid. NOT uncorrelated with the
              frame where glints are large blobs whose edges lie near 8 px (the wing's glare).
  on+rims-rand: the same annuli at random points of the mask: uncorrelated by construction.
  on+rims-glint: the arm's own glints (core weight x display) convolved with an annulus of radius
              8 px (unit sum x 0.5): a rimmed defocus disc of each glint, the election's artefact.
"""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

cfg = json.load(open(sys.argv[1]))
T = cfg.get('T', 192)
M = 32
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)', open(cfg['white_log']).read(), re.M).group(1))
meta = json.loads(open(cfg['dump'] + '.json').read())
mask = np.fromfile(cfg['dump'] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
core_pl = np.fromfile(cfg['dump'] + '-core.f32', np.float32).reshape(meta['h'], meta['w'])
arms = {k: tifffile.memmap(p) for k, p in cfg['arms'].items()}
frames = {k: tifffile.memmap(p) for k, p in cfg['frames'].items()}
H, W = arms['off'].shape[:2]
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def green(mm, x, y, w, h):
    ya, yb, xa, xb = max(0, y), min(H, y + h), max(0, x), min(W, x + w)
    out = np.zeros((h, w))
    out[ya - y:yb - y, xa - x:xb - x] = np.asarray(mm[ya:yb, xa:xb, 1], np.float64)
    return disp(out)


def mask_at(src, x, y, w, h):
    m = np.repeat(np.repeat(src[y // 2:(y + h) // 2 + 1, x // 2:(x + w) // 2 + 1], 2, 0), 2, 1)
    return m[y % 2:y % 2 + h, x % 2:x % 2 + w]


def phase(a, b):
    """Integer shift s such that a(p) ~ b(p + s)."""
    A = np.fft.fft2(a - a.mean())
    B = np.fft.fft2(b - b.mean())
    r = np.fft.ifft2(np.conj(A) * B / (np.abs(A * np.conj(B)) + 1e-12)).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    n, m = r.shape
    return (y if y < n // 2 else y - n, x if x < m // 2 else x - m), float(r.max())


# global offset of each frame against off, on the band, over a 1024 px window around its tiles
glob = {}
for k in frames:
    ts = [t for t in cfg['tiles'] if str(t[2]) == k] or cfg['tiles']
    cx = int(np.median([t[0] for t in ts])) + T // 2
    cy = int(np.median([t[1] for t in ts])) + T // 2
    x0, y0 = min(max(0, cx - 512), W - 1024), min(max(0, cy - 512), H - 1024)
    a = band(green(arms['off'], x0, y0, 1024, 1024))
    f = band(green(frames[k], x0, y0, 1024, 1024))
    (dy, dx), pk = phase(a, f)
    glob[k] = (int(dy), int(dx), pk)
# a frame whose window held no focused detail can lock on a wrong peak: take the median of all frames
# for any offset more than 64 px from it (the per-tile 256 px search then finds the drift)
_my = int(np.median([v[0] for v in glob.values()]))
_mx = int(np.median([v[1] for v in glob.values()]))
for k, v in list(glob.items()):
    if max(abs(v[0] - _my), abs(v[1] - _mx)) > 64:
        glob[k] = (_my, _mx, v[2])

K = 2  # kernel half-size: 5 x 5
offs = [(i, j) for i in range(-K, K + 1) for j in range(-K, K + 1)]
yy, xx = np.mgrid[0:T, 0:T]
fold = (((yy // 16) + (xx // 16)) % 2).astype(bool)
inner = np.zeros((T, T), bool)
inner[4:-4, 4:-4] = True


def design(fb):
    """N x 25 columns: fb shifted, on the tile interior."""
    return np.stack([fb[M + i:M + i + T, M + j:M + j + T] for i, j in offs], -1)


def scores(ab, X, sel):
    """E_tot, E_exp (cross-validated), E_res over sel."""
    t = ab[M:M + T, M:M + T]
    pred = np.zeros((T, T))
    for p in (False, True):
        fit = sel & (fold == p)
        ev = sel & (fold != p)
        if fit.sum() < 200 or ev.sum() < 1:
            return None
        Xf = X[fit]
        G = Xf.T @ Xf
        # a small ridge (1e-4 of the mean diagonal): a frame window that is nearly flat must not
        # give a kernel that blows up on the other fold
        h = np.linalg.solve(G + 1e-4 * np.trace(G) / len(G) * np.eye(len(G)) + 1e-30 * np.eye(len(G)), Xf.T @ t[fit])
        pred[ev] = X[ev] @ h
    s = t[sel]
    pr = pred[sel]
    return [float((s ** 2).sum()), float((pr ** 2).sum()), float(((s - pr) ** 2).sum()), int(sel.sum())]


def rims_plant(x, y, w, h):
    """Synthetic annuli around the core components' centroids in the window (master px)."""
    c = mask_at(core_pl, x, y, w, h) > 0.5
    lab, n = ndimage.label(c)
    out = np.zeros((h, w))
    if n == 0:
        return out
    cents = ndimage.center_of_mass(c, lab, range(1, n + 1))
    gy, gx = np.mgrid[0:h, 0:w]
    for cy, cx in cents:
        r = np.hypot(gy - cy, gx - cx)
        out = np.maximum(out, 0.08 * np.exp(-0.5 * ((r - 8.0) / 0.8) ** 2))
    return out


def rand_rims(x, y, w, h, soft):
    """As rims_plant, but centred at random points of the mask (seeded by the window): the same
    count and profile, uncorrelated with the frame by construction."""
    c = mask_at(core_pl, x, y, w, h) > 0.5
    n = max(2, ndimage.label(c)[1])
    rng = np.random.default_rng(x * 100003 + y)
    cand = np.argwhere(soft > 0)
    out = np.zeros((h, w))
    if len(cand) == 0:
        return out
    gy, gx = np.mgrid[0:h, 0:w]
    for cy, cx in cand[rng.integers(0, len(cand), n)]:
        r = np.hypot(gy - cy, gx - cx)
        out = np.maximum(out, 0.08 * np.exp(-0.5 * ((r - 8.0) / 0.8) ** 2))
    return out


# a defocus rim: an annulus of radius 8 px (sigma 0.8), unit sum x 0.5, applied to the on arm's glints
_ky, _kx = np.mgrid[-11:12, -11:12]
RING_K = np.exp(-0.5 * ((np.hypot(_ky, _kx) - 8.0) / 0.8) ** 2)
RING_K *= 0.5 / RING_K.sum()

result = {'white': white, 'global_offsets': {k: list(v) for k, v in glob.items()}, 'tiles': []}
probe = cfg.get('probe', [])
for x, y, k in cfg['tiles']:
    k = str(k)
    R = T + 2 * M
    gs = {a: green(mm, x - M, y - M, R, R) for a, mm in arms.items()}
    soft = np.clip(mask_at(mask, x - M, y - M, R, R), 0, 1)
    on = gs['on']
    if cfg.get('plants', True):
        for alpha in (0.15, 0.3):
            gs[f'on+blur{alpha}'] = on + alpha * soft * (ndimage.gaussian_filter(on, 1.0) - on)
        rp = rims_plant(x - M, y - M, R, R)
        gs['on+rims'] = on + rp
        of = gs['off']
        for alpha in (0.1, 0.15):
            gs[f'off+blur{alpha}'] = of + alpha * soft * (ndimage.gaussian_filter(of, 1.0) - of)
        gs['off+rims'] = of + rp
        rr = rand_rims(x - M, y - M, R, R, soft)
        gs['on+rims-rand'] = on + rr
        gs['off+rims-rand'] = of + rr
        glint = np.clip(mask_at(core_pl, x - M, y - M, R, R), 0, 1) * on
        rg = ndimage.convolve(glint, RING_K, mode='constant')
        gs['on+rims-glint'] = on + rg
        gs['off+rims-glint'] = of + rg
    bands = {a: band(g) for a, g in gs.items()}
    m = mask_at(mask, x, y, T, T)
    cls = {'core': m >= 0.99, 'ring': (m > 0) & (m < 0.99), 'outside': m <= 0}
    D = ndimage.gaussian_filter(gs['off'], 1.5) - ndimage.gaussian_filter(on, 1.5)
    S = (D > 0.02)[M:M + T, M:M + T]
    din = ndimage.distance_transform_edt(S)
    dout = ndimage.distance_transform_edt(~S)
    edge = (S & (din <= 2)) | (~S & (dout <= 2))
    cls['ring_edge'] = cls['ring'] & edge
    cls['ring_disc'] = cls['ring'] & S & ~edge
    cls['ring_clear'] = cls['ring'] & ~S & ~edge
    cls['core_edge'] = cls['core'] & edge
    cls['core_other'] = cls['core'] & ~edge
    row = {'x': x, 'y': y, 'k': k, 'share': {c: float(s.mean()) for c, s in cls.items()}}
    def reg(fk):
        """The frame fk read registered to the off arm over this tile's window: the frame's global
        offset, then a 256 px window around the tile (the placement drifts across the frame with
        scale), then +-6 px on the tile itself."""
        gdy, gdx, _ = glob[fk]
        cy0, cx0 = y + T // 2 - 128, x + T // 2 - 128
        (wy, wx), _ = phase(band(green(arms['off'], cx0, cy0, 256, 256)), band(green(frames[fk], cx0 + gdx, cy0 + gdy, 256, 256)))
        if max(abs(wy), abs(wx)) > 64:
            wy = wx = 0
        gdy, gdx = gdy + wy, gdx + wx
        if not (0 <= y - M + gdy - 6 and y - M + gdy + R + 6 <= H and 0 <= x - M + gdx - 6 and x - M + gdx + R + 6 <= W):
            return None
        fr = green(frames[fk], x - M + gdx, y - M + gdy, R, R)
        (dy, dx), pk = phase(bands['off'][M:M + T, M:M + T], band(fr)[M:M + T, M:M + T])
        if max(abs(dy), abs(dx)) > 6:
            dy, dx = 0, 0
        return green(frames[fk], x - M + gdx + dx, y - M + gdy + dy, R, R), [int(gdy + dy), int(gdx + dx)], pk

    # own focus, chosen without the arms: of the frames within +-3 of the depth map's, the one whose
    # own fine band over the tile's non-core pixels is largest (focus = 'depth' keeps the map's)
    kb = int(k)
    if cfg.get('focus', 'sharp') == 'sharp':
        nc = (m < 0.99) & inner
        best = -1.0
        for d in range(-3, 4):
            fk = str(int(k) + d)
            if fk not in frames:
                continue
            rg_ = reg(fk)
            if rg_ is None:
                continue
            e = float((band(rg_[0])[M:M + T, M:M + T][nc] ** 2).sum())
            if e > best:
                best, kb = e, int(fk)
    elif cfg.get('focus') == 'joint':
        # symmetric in the arms: the frame within +-6 that best explains off and on together
        sel = (m > 0) & inner
        best = -1.0
        for d in range(-6, 7):
            fk = str(int(k) + d)
            if fk not in frames or sel.sum() < 400:
                continue
            rg_ = reg(fk)
            if rg_ is None:
                continue
            X = design(band(rg_[0]))
            sc = [scores(bands[a], X, sel) for a in ('off', 'on')]
            if any(v is None for v in sc):
                continue
            e = sum(v[1] / v[0] for v in sc)
            if e > best:
                best, kb = e, int(fk)
    row['k_sharp'] = kb
    for d in [0] + [d for d in probe if d != 0]:
        fk = str(kb + d)
        tag = 'own' if d == 0 else f'd{d:+d}'
        if fk not in frames:
            continue
        rg_ = reg(fk)
        if rg_ is None:
            continue
        fr, off_xy, pk = rg_
        fb = band(fr)
        X = design(fb)
        r = {'frame': fk, 'offset': off_xy, 'peak': pk,
             'level_off_over_frame': float(gs['off'][M:M + T, M:M + T].mean() / max(fr[M:M + T, M:M + T].mean(), 1e-9))}
        use = bands if d == 0 else {a: bands[a] for a in ('off', 'on')}
        for c, s in cls.items():
            s = s & inner
            if s.sum() < 400:
                continue
            r[c] = {a: scores(b, X, s) for a, b in use.items()}
        row[tag] = r
    result['tiles'].append(row)
    print(x, y, k, 'done', flush=True)
json.dump(result, open(sys.argv[2], 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o))
