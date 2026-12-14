"""Review of lane expose-long: the reviewer's own measures on the rendered linear masters (not the lane's code).

  python measure.py geom   <tag> ...   affine placement of each render on the reference (B6-d) and exposure scale
  python measure.py select             tile classes, chosen once on the restoration-off 1 s pair (B5-nr, B6-nr)
  python measure.py extract <tag> ...  the selected tiles of each render, placed and tone-matched (1 s units)
  python measure.py report             every measure below, written to results/measure.json and printed

Masters: out/<tag>/master16.npy (float16 RGB of the linear master; B6-d also kept as master.tiff for the control on
the float16 copy). Tiles 256 px on the reference grid. Bands in cycles/px: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41,
and HI 0.30-0.45 for selection.

Noise, the reviewer's estimators (no registration and no repeat difference involved):
- OWN: on noise-dominated tiles, the render's own power in a band, per channel, after tone matching. A tile is
  noise-dominated when the 1 s pair's cross power in B2 and B3 is under 5 % of half its difference power (the signal
  that both share is negligible there). Ratio of a render's own power over the mean of the two 1 s renders' own power.
- MAD: per tile and channel, the residual of each pixel against the mean of its four neighbours, sigma = 1.4826 MAD;
  ratio of sigma squared. A per-pixel robust estimator that a few bright points cannot move.
How they can be fooled: OWN counts any signal left on the tile as noise (it overstates the noise of a render that
carries more low-contrast structure there) and reads a softer transfer as less noise; MAD reads any transfer change
the same way. The failing inputs below exercise both.

Detail, per channel: capture level, against the 1 s pair (B5, B6) of the same render kind, on textured tiles (the 1
s pair's cross power over 10 times its noise in B2): amplitude sqrt( (C(X, B5) + C(X, B6)) / (2 C(B5, B6)) ), with each
tile of X registered to the reference tile by sub-pixel phase correlation of the green before the cross power.
"""
import json
import pathlib
import sys

import numpy as np
from skimage.registration import phase_cross_correlation

SCR = pathlib.Path('C:/strehl-scratch/impl/review-expose')
OUT = SCR / 'out'
TIL = SCR / 'tiles'
RES = pathlib.Path(__file__).resolve().parent.parent / 'results'
REF = 'B6-d'
T = 256
BANDS = dict(B1=(0.06, 0.15), B2=(0.15, 0.30), B3=(0.30, 0.41), HI=(0.30, 0.45))
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
FY, FX = f1[:, None] * np.ones((1, T)), f1[None, :] * np.ones((T, 1))
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :])
MASK = {k: (FR >= lo) & (FR < hi) for k, (lo, hi) in BANDS.items()}


def load(tag):
    p = OUT / tag / 'master16.npy'
    if p.exists():
        return np.load(p, mmap_mode='r')
    import tifffile
    return tifffile.imread(str(OUT / tag / 'master.tiff'))[..., :3]


def grid(h, w):
    return [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]


def green(a, y, x):
    return np.asarray(a[y:y + T, x:x + T, 1], np.float64)


def geom(tag):
    p = TIL / ('%s.geom.json' % tag)
    if p.exists():
        return json.loads(p.read_text())
    ref = load(REF)
    img = load(tag)
    h, w = ref.shape[:2]
    pts = grid(h, w)
    # placement tiles: the 120 reference tiles with the most green high-pass energy over level squared
    sc = []
    for y, x in pts:
        t = green(ref, y, x)
        lv = t.mean()
        if lv <= 0:
            continue
        hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        sc.append(((hp ** 2).mean() / lv ** 2, y, x))
    sc.sort()
    rows = []
    for _, y, x in sc[-120:]:
        a = green(ref, y, x)
        best = None
        for dy, dx in ((0, 0),) if tag.split('-')[0] in ('B5', 'B6', 'B7') else ((0, 0), (-16, 0), (16, 0), (0, -16), (0, 16)):
            yy, xx = y + dy, x + dx
            if yy < 0 or xx < 0 or yy + T > h or xx + T > w:
                continue
            b = green(img, yy, xx)
            s, err, _ = phase_cross_correlation((a - a.mean()) * HANN, (b - b.mean()) * HANN, upsample_factor=20,
                                                normalization=None)
            if best is None or err < best[0]:
                best = (err, dy - s[0], dx - s[1])
        rows.append((y + T / 2, x + T / 2, best[1], best[2]))
    R = np.array(rows)
    X = np.c_[np.ones(len(R)), R[:, 0], R[:, 1]]
    keep = np.hypot(R[:, 2] - np.median(R[:, 2]), R[:, 3] - np.median(R[:, 3])) < 8
    for lim in (3.0, 1.5, 0.8, 0.8):
        cy, *_ = np.linalg.lstsq(X[keep], R[keep, 2], rcond=None)
        cx, *_ = np.linalg.lstsq(X[keep], R[keep, 3], rcond=None)
        res = np.hypot(X @ cy - R[:, 2], X @ cx - R[:, 3])
        keep = res < lim
    g = dict(cy=cy.tolist(), cx=cx.tolist(), n=int(keep.sum()), of=len(R), rms=float(np.sqrt(np.mean(res[keep] ** 2))))
    # exposure scale per channel: median over lit tiles (top 40 % of the reference's level) of tile-mean ratios
    rat, lv = [], []
    for y, x in pts:
        sy, sx = shift(g, y, x)
        iy, ix = y + int(round(sy)), x + int(round(sx))
        if iy < 0 or ix < 0 or iy + T > h or ix + T > w:
            continue
        a = np.asarray(ref[y:y + T, x:x + T], np.float64).reshape(-1, 3).mean(0)
        b = np.asarray(img[iy:iy + T, ix:ix + T], np.float64).reshape(-1, 3).mean(0)
        rat.append(b / np.maximum(a, 1e-12))
        lv.append(a.mean())
    rat, lv = np.array(rat), np.array(lv)
    g['scale'] = np.median(rat[lv > np.percentile(lv, 60)], 0).tolist()
    TIL.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(g, indent=1))
    print('geom', tag, 'n %d of %d rms %.3f px scale %s' % (g['n'], g['of'], g['rms'], np.round(g['scale'], 4)),
          flush=True)
    return g


def shift(g, y, x):
    p = np.array([1.0, y + T / 2, x + T / 2])
    return float(p @ g['cy']), float(p @ g['cx'])


def cut(img, g, y, x, sub=True):
    """The tile of img that sits on the reference tile (y, x): integer cut, then the sub-pixel rest by a Fourier
    shift when sub; divided per channel by the exposure scale (1 s units of the reference)."""
    sy, sx = shift(g, y, x)
    iy, ix = int(round(sy)), int(round(sx))
    h, w = img.shape[:2]
    if y + iy < 0 or x + ix < 0 or y + iy + T > h or x + ix + T > w:
        return None
    t = np.asarray(img[y + iy:y + iy + T, x + ix:x + ix + T], np.float64) / np.array(g['scale'])
    if sub:
        ph = np.exp(2j * np.pi * (FY * (sy - iy) + FX * (sx - ix)))
        t = np.stack([np.fft.ifft2(np.fft.fft2(t[..., c]) * ph).real for c in range(3)], -1)
    return t


def spec(t):
    """(T, T, 3) -> (3, T, T) windowed spectra, mean removed per channel."""
    return np.stack([np.fft.fft2((t[..., c] - t[..., c].mean()) * HANN) for c in range(3)])


def bandsum(P):
    return {k: np.array([P[c][m].sum() for c in range(P.shape[0])]) for k, m in MASK.items()}


def select():
    a5, a6 = load('B5-nr'), load('B6-nr')
    g5, g6 = geom('B5-nr'), geom('B6-nr')
    h, w = load(REF).shape[:2]
    rows = []
    for y, x in grid(h, w):
        t5, t6 = cut(a5, g5, y, x), cut(a6, g6, y, x)
        if t5 is None or t6 is None:
            continue
        F5, F6 = spec(t5), spec(t6)
        # residual sub-pixel registration of 6 onto 5 (green), at most 1 px
        s, _, _ = phase_cross_correlation(F5[1], F6[1], space='fourier', upsample_factor=20, normalization=None)
        if np.hypot(*s) <= 1:
            F6 = F6 * np.exp(-2j * np.pi * (FY * s[0] + FX * s[1]))[None]
        N = bandsum(0.5 * np.abs(F5 - F6) ** 2)
        C = bandsum((F5 * np.conj(F6)).real)
        lv = 0.5 * (t5.mean((0, 1)) + t6.mean((0, 1)))
        rows.append(dict(y=y, x=x, level=lv.tolist(), N={k: v.tolist() for k, v in N.items()},
                         C={k: v.tolist() for k, v in C.items()}))
    lvl = np.array([r['level'][1] for r in rows])
    top = np.percentile(lvl, 99)
    out = []
    for r in rows:
        g_cn = {k: r['C'][k][1] / max(r['N'][k][1], 1e-30) for k in ('B2', 'B3')}
        r['subject'] = bool(r['level'][1] > 0.05 * top)
        r['flat'] = bool(r['subject'] and g_cn['B2'] < 0.05 and g_cn['B3'] < 0.05)
        r['textured'] = bool(r['subject'] and g_cn['B2'] > 10)
        r['cn'] = g_cn
        if r['flat'] or r['textured']:
            out.append(r)
    fl = np.array([r['level'][1] for r in out if r['flat']])
    med = float(np.median(fl)) if len(fl) else 0.0
    for r in out:
        r['dark'] = bool(r['flat'] and r['level'][1] <= med)
    meta = dict(chosen_on=['B5-nr', 'B6-nr'], ref=REF, tiles_total=len(rows), top_green=float(top),
                subject=int(sum(r['subject'] for r in rows)), flat=int(sum(r['flat'] for r in out)),
                dark=int(sum(r['dark'] for r in out)), textured=int(sum(r['textured'] for r in out)),
                flat_median_green=med)
    (TIL / 'select.json').write_text(json.dumps(dict(meta=meta, tiles=out)))
    print(json.dumps(meta, indent=1))


def extract(tags):
    sel = json.loads((TIL / 'select.json').read_text())['tiles']
    for t in tags:
        p = TIL / ('%s.npy' % t)
        if p.exists():
            continue
        g = geom(t)
        img = load(t)
        a = np.stack([cut(img, g, r["y"], r["x"]) for r in sel]).astype(np.float16)
        np.save(p, a)
        print('extract', t, a.shape, flush=True)


# ------------------------------------------------------------------------------------------------------------ report
def tiles(tag):
    return np.load(TIL / ('%s.npy' % tag), mmap_mode='r')


# Renders whose tiles were cut from the float32 master (one float16 rounding, the tile's); every other render's
# master was first kept as float16 (two roundings: the master's in its own units, then the tile's in 1 s units).
FROM_F32 = {'B6-d'}
NBINS = {k: int(m.sum()) for k, m in MASK.items()}
W2 = HANN ** 2


def f16_step(x):
    """float16 spacing at |x| (normal range)."""
    ax = np.maximum(np.abs(x), 2.0 ** -14)
    return 2.0 ** (np.floor(np.log2(ax)) - 10)


def quant_power(t, scale, two):
    """Expected band power of the float16 roundings in one tile (T, T, 3), 1 s units: white, variance step^2 / 12
    per rounding, so E|F|^2 = sum_x w(x)^2 var(x) at every frequency bin."""
    var = f16_step(t) ** 2 / 12.0
    if two:
        var = var + (f16_step(t * scale) / scale) ** 2 / 12.0
    e = np.array([(W2 * var[..., c]).sum() for c in range(3)])
    return {k: e * NBINS[k] for k in MASK}


def own_power(a, tag=None, scale=None):
    """(n, T, T, 3) -> {band: (n, 3)}; with tag, the float16 roundings' expected power is taken off."""
    out = {k: np.empty((a.shape[0], 3)) for k in MASK}
    for i in range(a.shape[0]):
        t = np.asarray(a[i], np.float64)
        b = bandsum(np.abs(spec(t)) ** 2)
        # a render of the reference capture itself (scale within 0.1 % of 1, no placement shift) is cut at whole
        # pixels with no sub-pixel move, so its tile rounding repeats the master's and adds nothing
        two = tag not in FROM_F32 and not all(abs(v - 1.0) < 1e-3 for v in scale) if tag is not None else False
        q = quant_power(t, np.array(scale), two) if tag is not None else None
        for k in MASK:
            out[k][i] = b[k] - (q[k] if q is not None else 0.0)
    return out


def mad_sigma2(a):
    out = np.empty((a.shape[0], 3))
    for i in range(a.shape[0]):
        t = np.asarray(a[i], np.float64)
        r = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        med = np.median(r.reshape(-1, 3), 0)
        out[i] = (1.4826 * np.median(np.abs(r.reshape(-1, 3) - med), 0)) ** 2
    return out


def stat(v, seed=3):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if len(v) < 5:
        return [float('nan')] * 3
    rng = np.random.default_rng(seed)
    b = np.median(v[rng.integers(0, len(v), (1000, len(v)))], 1)
    return [float(np.median(v)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def fmt(s):
    return '%.3f [%.3f, %.3f]' % tuple(s)


def cross(a, b):
    """Cross power of each tile of b registered onto a (green, sub-pixel, at most 1 px): {band: (n, 3)}"""
    out = {k: np.empty((a.shape[0], 3)) for k in MASK}
    for i in range(a.shape[0]):
        Fa, Fb = spec(np.asarray(a[i], np.float64)), spec(np.asarray(b[i], np.float64))
        s, _, _ = phase_cross_correlation(Fa[1], Fb[1], space='fourier', upsample_factor=20, normalization=None)
        if np.hypot(*s) <= 1:
            Fb = Fb * np.exp(-2j * np.pi * (FY * s[0] + FX * s[1]))[None]
        c = bandsum((Fa * np.conj(Fb)).real)
        for k in MASK:
            out[k][i] = c[k]
    return out


def report(tags):
    sel = json.loads((TIL / 'select.json').read_text())
    tl = sel['tiles']
    cls = dict(flat=np.array([r['flat'] for r in tl]), dark=np.array([r['dark'] for r in tl]),
               textured=np.array([r['textured'] for r in tl]))
    res = dict(meta=sel['meta'], bands=BANDS, geom={t: geom(t) for t in tags})
    O, M = {}, {}
    for t in tags:
        a = tiles(t)
        O[t] = own_power(a, t, res['geom'][t]['scale'])
        M[t] = mad_sigma2(a)
    chans = ('R', 'G', 'B')

    def ratio_line(name, num, den, cl, bands=('B1', 'B2', 'B3')):
        d = {}
        m = cls[cl]
        for k in bands:
            d[k] = {c: stat(num[k][m, i] / den[k][m, i]) for i, c in enumerate(chans)}
            d[k]['sum'] = stat(num[k][m].sum(1) / den[k][m].sum(1))
        if 'MAD' in name or True:
            pass
        res.setdefault('lines', {})[name] = d
        print('  %-44s %s' % (name, '  '.join('%s %s' % (k, fmt(d[k]['sum'])) for k in bands)))
        print('  %-44s %s' % ('', '  '.join('%s R %.3f G %.3f B %.3f' % (k, d[k]['R'][0], d[k]['G'][0], d[k]['B'][0])
                                           for k in bands)))
        return d

    def mad_line(name, num, den, cl):
        m = cls[cl]
        d = {c: stat(num[m, i] / den[m, i]) for i, c in enumerate(chans)}
        d['sum'] = stat(num[m].sum(1) / den[m].sum(1))
        res.setdefault('mad', {})[name] = d
        print('  %-44s MAD sum %s  R %.3f G %.3f B %.3f' % (name, fmt(d['sum']), d['R'][0], d['G'][0], d['B'][0]))

    def mean2(a, b):
        return {k: 0.5 * (a[k] + b[k]) for k in a}

    print('classes', {k: int(v.sum()) for k, v in cls.items()})
    # --- controls on the noise estimators
    if {'B5-nr', 'B6-nr'} <= set(tags):
        print('CONTROL 1, flat-ROI null: own power B6-nr over B5-nr (must read 1)')
        for cl in ('flat', 'dark'):
            ratio_line('null own B6-nr/B5-nr ' + cl, O['B6-nr'], O['B5-nr'], cl)
            mad_line('null MAD B6-nr/B5-nr ' + cl, M['B6-nr'], M['B5-nr'], cl)
        # own power against half the repeat difference: on noise-dominated tiles they must agree; on textured tiles
        # own power must overstate (the failing input)
        a5, a6 = tiles('B5-nr'), tiles('B6-nr')
        C56 = cross(a5, a6)
        Nh = {k: 0.5 * (O['B5-nr'][k] + O['B6-nr'][k]) - C56[k] for k in MASK}  # = half the difference power
        print('CONTROL 2, own power over half the repeat difference power (1 on flat; far over 1 on texture = fails)')
        for cl in ('flat', 'textured'):
            ratio_line('own/noise B6-nr ' + cl, O['B6-nr'], Nh, cl)
        res['C56'] = {k: v.tolist() for k, v in C56.items()}
        # plants on B6-nr: white noise of known sigma; [1 2 1] blur (the estimator reads a transfer as noise)
        rng = np.random.default_rng(11)
        sig = np.sqrt(np.median(M['B6-nr'][cls['flat'], 1]))
        pn, pb = [], []
        Hy = 0.5 + 0.5 * np.cos(2 * np.pi * FY)
        H = Hy * Hy.T
        for i in np.where(cls['flat'])[0]:
            t = np.asarray(a6[i], np.float64)
            n = rng.normal(0, sig, t.shape)
            Pt = bandsum(np.abs(spec(t)) ** 2)
            Ptn = bandsum(np.abs(spec(t + n)) ** 2)
            Fb = spec(t) * H[None]
            Pbl = bandsum(np.abs(Fb) ** 2)
            Pn = bandsum(np.abs(spec(n)) ** 2)
            pn.append([(Ptn[k].sum() / Pt[k].sum(), (Pt[k].sum() + Pn[k].sum()) / Pt[k].sum()) for k in ('B1', 'B2', 'B3')])
            pb.append([Pbl[k].sum() / Pt[k].sum() for k in ('B1', 'B2', 'B3')])
        pn, pb = np.array(pn), np.array(pb)
        res['plants'] = dict(noise_sigma=float(sig), noise_read=np.median(pn[..., 0], 0).tolist(),
                             noise_expected=np.median(pn[..., 1], 0).tolist(), blur_read=np.median(pb, 0).tolist(),
                             blur_H2=[float(np.mean(H[MASK[k]] ** 2)) for k in ('B1', 'B2', 'B3')])
        print('CONTROL 3, plants on B6-nr flat tiles:', json.dumps(res['plants']))
    # --- the float16 copy against the float32 master (B6-d kept as tiff)
    # --- noise, the pair
    print('NOISE (own power, flat tiles; ratio over the mean of the two 1 s renders of the same kind)')
    for kind in ('-nr', '-d', '-wnr'):
        a, b = 'B5' + kind, 'B6' + kind
        if not {a, b} <= set(tags):
            # the witness arms have no B5 in some runs: compare against B6 alone
            if 'B6' + kind in tags:
                ref = O['B6' + kind]
                refm = M['B6' + kind]
                lab = 'B6' + kind
            else:
                continue
        else:
            ref = mean2(O[a], O[b])
            refm = 0.5 * (M[a] + M[b])
            lab = '(B5,B6)' + kind
        for X in ('B7', 'B2', 'B1'):
            if X + kind in tags:
                for cl in ('flat', 'dark'):
                    ratio_line('%s over %s %s' % (X + kind, lab, cl), O[X + kind], ref, cl)
                    mad_line('%s over %s %s' % (X + kind, lab, cl), M[X + kind], refm, cl)
    # cross-kind: the old gate's 1 s noise over today's, and the long arm under both
    for X in ('B6', 'B7', 'B5'):
        if {X + '-wnr', X + '-nr'} <= set(tags):
            for cl in ('flat', 'dark'):
                ratio_line('%s-wnr over %s-nr %s' % (X, X, cl), O[X + '-wnr'], O[X + '-nr'], cl)
                mad_line('%s-wnr over %s-nr %s' % (X, X, cl), M[X + '-wnr'], M[X + '-nr'], cl)
    if {'B7-nr', 'B6-wnr'} <= set(tags):
        for cl in ('flat', 'dark'):
            ratio_line('OLD PAIR B7-nr over B6-wnr ' + cl, O['B7-nr'], O['B6-wnr'], cl)
            mad_line('OLD PAIR B7-nr over B6-wnr ' + cl, M['B7-nr'], M['B6-wnr'], cl)
    if {'B7-wnr', 'B6-wnr'} <= set(tags):
        for cl in ('flat', 'dark'):
            ratio_line('OLD PAIR B7-wnr over B6-wnr ' + cl, O['B7-wnr'], O['B6-wnr'], cl)
    # restoration's own effect on flat noise, same capture
    for X in ('B5', 'B6', 'B7'):
        if {X + '-d', X + '-nr'} <= set(tags):
            ratio_line('%s-d over %s-nr flat (restoration on flat)' % (X, X), O[X + '-d'], O[X + '-nr'], 'flat')
    # --- detail, capture level, per channel
    print('DETAIL (amplitude against the 1 s pair, textured tiles)')
    for kind in ('-nr', '-d'):
        a, b = 'B5' + kind, 'B6' + kind
        if not {a, b} <= set(tags):
            continue
        A, B = tiles(a), tiles(b)
        m = cls['textured']
        idx = np.where(m)[0]
        sub = lambda arr: arr[idx]
        C0 = cross(sub(A), sub(B))
        for X in ('B7', 'B2', 'B1'):
            if X + kind not in tags:
                continue
            Xt = sub(tiles(X + kind))
            Ca, Cb = cross(sub(A), Xt), cross(sub(B), Xt)
            d = {}
            for k in ('B1', 'B2', 'B3'):
                g = 0.5 * (Ca[k] + Cb[k]) / C0[k]
                d[k] = {c: stat(np.sqrt(np.clip(g[:, i], 0, None))) for i, c in enumerate(chans)}
                d[k]['sum'] = stat(np.sqrt(np.clip(0.5 * (Ca[k].sum(1) + Cb[k].sum(1)) / C0[k].sum(1), 0, None)))
            res.setdefault('detail', {})[X + kind] = d
            print('  %-10s %s' % (X + kind, '  '.join('%s %s' % (k, fmt(d[k]['sum'])) for k in ('B1', 'B2', 'B3'))))
            print('  %-10s %s' % ('', '  '.join('%s R %.3f G %.3f B %.3f' % (k, d[k]['R'][0], d[k]['G'][0], d[k]['B'][0])
                                             for k in ('B1', 'B2', 'B3'))))
    RES.mkdir(parents=True, exist_ok=True)
    (RES / 'measure.json').write_text(json.dumps(res, indent=1, default=float) + '\n')


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'geom':
        for t in sys.argv[2:]:
            geom(t)
    elif cmd == 'select':
        select()
    elif cmd == 'extract':
        extract(sys.argv[2:])
    elif cmd == 'report':
        report(sys.argv[2:])
    else:
        raise SystemExit(__doc__)
