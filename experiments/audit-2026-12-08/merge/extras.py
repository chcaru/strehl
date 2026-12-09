"""The merge lane's smaller checks, as run (from C:/strehl-scratch/sw/audit-merge).

  python extras.py parity    wclose          2-px row/column parity, detrended, with a ramp control
  python extras.py nearfocus <subject>       placement residual against signed defocus (Q6 report)
  python extras.py purity    <subject>       fold-only T against how much of a tile's depth sits in the pair
  python extras.py means     <subject>       Hann-weighted tile mean, master / plane a
  python extras.py hair                      butterfly hair: fine-chroma correlation across planes, shift scan
  python extras.py tear                      butterfly wing tear: master explained by single planes 20 + 22
  python extras.py families                  butterfly: plane-to-plane fine correlation, own vs borrowed companion
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage
from scipy.ndimage import fourier_shift

S = 256
mode = sys.argv[1]
mm = lambda tag: tifffile.memmap(f'out/{tag}/master.tiff')
win = lambda tag, x, y, c=None: np.asarray(mm(tag)[y:y + S, x:x + S] if c is None else mm(tag)[y:y + S, x:x + S, c], float)


def depth(subj):
    p = tifffile.TiffFile(f'out/{subj}-def/result.depth.tif').pages
    j = json.load(open(f'out/{subj}-def/result.depth.json'))
    return p[0].asarray(), p[1].asarray(), j['analysis_origin_plane_px'], j['cell_plane_px']


if mode == 'parity':
    def stat(g):
        m = g.mean()
        r = (g - ndimage.gaussian_filter(g, 4))[24:-24, 24:-24]
        sy, sx = (-1.0) ** np.arange(r.shape[0]), (-1.0) ** np.arange(r.shape[1])
        return (r * sy[:, None]).mean() / m, (r * sx[None, :]).mean() / m, r.std() / np.sqrt(r.size) / m

    def raw_ratio(g):
        P = np.abs(np.fft.fft2(g - g.mean())) ** 2
        return P[S // 2, 0] / np.median(P), P[0, S // 2] / np.median(P)

    rng = np.random.default_rng(1)
    yy, xx = np.mgrid[0:S, 0:S]
    ramp = 1 + 0.004 * yy + 0.002 * xx + rng.normal(0, 0.005, (S, S))
    print('control: ramp + white noise, no lattice: unwindowed (pi,0) %.0f (0,pi) %.0f x median' % raw_ratio(ramp))
    print('control: ramp, detrended statistic   row %+.1e col %+.1e noise %.1e' % stat(ramp))
    pl = ramp.copy(); pl[0::2] += 2e-4; pl[1::2] -= 2e-4
    print('control: ramp + row parity 2e-4      row %+.1e col %+.1e noise %.1e' % stat(pl))
    for x, y in [(9216, 4096), (5632, 256), (7680, 5376)]:
        for a in ['def', 'p19', 'p20', 'p21']:
            g = win(f'wclose-{a}', x, y, 1)
            print(x, y, '%-4s unwindowed (pi,0) %.0f (0,pi) %.0f | detrended row %+.1e col %+.1e noise %.1e' % ((a,) + raw_ratio(g) + stat(g)))

elif mode == 'nearfocus':
    s = sys.argv[2]
    r = json.load(open(f'out/{s}-pc/result.placement.json'))
    rows = np.array([x[:6] for x in r['tile_records']['rows']], float)
    dm, cf, (dox, doy), cell = depth(s)
    nf = rows[rows[:, 1] == 0]
    cx, cy = ((nf[:, 2] - dox) // cell).astype(int), ((nf[:, 3] - doy) // cell).astype(int)
    ok = (cx >= 0) & (cy >= 0) & (cx < dm.shape[1]) & (cy < dm.shape[0])
    nf, cx, cy = nf[ok], cx[ok], cy[ok]
    has = cf[cy, cx] > 0
    nf, cx, cy = nf[has], cx[has], cy[has]
    dz = nf[:, 0] - dm[cy, cx]
    for lo, hi in [(-99, -6), (-6, -3), (-3, -1), (-1, 1), (1, 3), (3, 6), (6, 99)]:
        m = (dz >= lo) & (dz < hi)
        if m.sum() > 30:
            print('frame - focus in [%g, %g): %6d tiles, median dy %+.2f dx %+.2f plane px' % (lo, hi, m.sum(), np.median(nf[m, 5]), np.median(nf[m, 4])))
    top = nf[:, 3] < np.median(nf[:, 3])
    print('top half dy %+.2f, bottom half dy %+.2f' % (np.median(nf[top, 5]), np.median(nf[~top, 5])))

elif mode == 'purity':
    s = sys.argv[2]
    d = json.load(open(f'{s}-bt.json'))
    dm, cf, (ox, oy), cell = depth(s)
    rows = []
    for t in d['tiles']:
        if t['kind'] != 'subject':
            continue
        x, y, a = t['x'], t['y'], t['a']
        T = d['T']
        sl = (slice((y // 2 - oy) // cell, ((y + T) // 2 - oy) // cell), slice((x // 2 - ox) // cell, ((x + T) // 2 - ox) // cell))
        dd = dm[sl][cf[sl] > 0]
        rows.append((((dd >= a - 0.5) & (dd <= a + 1.5)).mean(), t))
    for lo, hi in [(0, 0.5), (0.5, 0.75), (0.75, 0.9), (0.9, 1.01)]:
        sel = [t for f, t in rows if lo <= f < hi]
        if sel:
            print('share %.2f-%.2f: %2d tiles | ' % (lo, hi, len(sel)) + ' | '.join(
                '%s noR %.3f def %.3f' % (b, sum(t['arms']['noR']['C'][b] for t in sel) / sum(t['S'][b] for t in sel),
                                          sum(t['arms']['def']['C'][b] for t in sel) / sum(t['S'][b] for t in sel)) for b in ['B1', 'B2', 'B3']))

elif mode == 'means':
    s = sys.argv[2]
    d = json.load(open(f'{s}-bt.json'))
    han = np.outer(np.hanning(S), np.hanning(S))
    r = []
    for t in d['tiles']:
        if t['kind'] != 'subject':
            continue
        x, y, a = t['x'], t['y'], t['a']
        m = lambda tag: float((win(tag, x, y, 1) * han).sum() / han.sum())
        pa = m(f'{s}-p{a}')
        r.append([m(f'{s}-noR') / pa, m(f'{s}-def') / pa])
    r = np.array(r)
    print('master / plane a: fold only median %.3f [p10 %.3f, p90 %.3f]; default %.3f' % (np.median(r[:, 0]), *np.percentile(r[:, 0], [10, 90]), np.median(r[:, 1])))

elif mode == 'hair':
    def ch(arm, x, y):
        w = win(f'bfly-{arm}', x, y)
        G = np.maximum(w[..., 1], 1e-9)
        sel = w[..., 1] > 0.2 * np.percentile(w[..., 1], 99)
        return [(lambda q: q - ndimage.gaussian_filter(q, 2))(np.clip(w[..., c] / G, 0, 10)) for c in (0, 2)], sel
    for x, y in [(1024, 4352), (1280, 4352)]:
        d = {a: ch(a, x, y) for a in ['p29', 'p30', 'p31', 'def', 'noR']}
        for a, b in [('p29', 'p30'), ('p30', 'p31'), ('p29', 'p31'), ('def', 'p29'), ('def', 'noR')]:
            sel = d[a][1] & d[b][1]
            print(x, y, a, b, 'fine chroma corr R/G %.3f B/G %.3f' % tuple(np.corrcoef(d[a][0][i][sel], d[b][0][i][sel])[0, 1] for i in (0, 1)))
        sel = d['p29'][1][:, :-3] & d['p30'][1][:, 3:]
        print('   control p29 vs p30 shifted 3 px: R/G %.3f' % np.corrcoef(d['p29'][0][0][:, :-3][sel], d['p30'][0][0][:, 3:][sel])[0, 1])
        for arm in ['def', 'p29']:
            w = np.asarray(mm(f'bfly-{arm}')[y - 16:y + S + 16, x - 16:x + S + 16], float)
            G = np.maximum(w[..., 1], 1e-9)
            sel = (w[..., 1] > 0.2 * np.percentile(w[..., 1], 99))[16:-16, 16:-16]
            for c, n in ((0, 'R'), (2, 'B')):
                F = np.fft.fft2(w[..., c])
                best, v0 = None, None
                for dy in np.arange(-0.6, 0.61, 0.1):
                    for dx in np.arange(-0.6, 0.61, 0.1):
                        q = np.clip(np.real(np.fft.ifft2(fourier_shift(F, (dy, dx)))) / G, 0, 10)
                        hp = (q - ndimage.gaussian_filter(q, 2))[16:-16, 16:-16]
                        v = np.sqrt((hp[sel] ** 2).mean())
                        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
                            v0 = v
                        if best is None or v < best[0]:
                            best = (v, dx, dy)
                print('  ', arm, n, 'rms at 0 %.4f; min %.4f at (%+.1f, %+.1f): %.0f %%' % (v0, best[0], best[1], best[2], 100 * best[0] / v0))

elif mode == 'tear':
    bp = lambda g, a, b: ndimage.gaussian_filter(g, a) - ndimage.gaussian_filter(g, b)
    for x, y in [(1536, 3072), (1792, 1280), (1792, 1536), (1792, 1792)]:
        W = {a: win(f'bfly-{a}', x, y, 1) for a in ['noR', 'p20', 'p22']}
        out = []
        for band, (s1, s2) in {'fine': (0.7, 1.6), 'mid': (1.6, 4)}.items():
            D = bp(W['noR'], s1, s2)
            P = np.stack([bp(W[k], s1, s2).ravel() for k in ['p20', 'p22']], 1)
            c, *_ = np.linalg.lstsq(P, D.ravel(), rcond=None)
            out.append('%s: unexplained by p20 + p22 %.2f' % (band, ((D.ravel() - P @ c) ** 2).sum() / (D * D).sum()))
        print(x, y, ' | '.join(out))

elif mode == 'families':
    bp = lambda g: ndimage.gaussian_filter(g, 0.7) - ndimage.gaussian_filter(g, 1.6)
    t = json.load(open('bfly-tiles.json'))
    for x, y in [(1536, 3072), (1024, 4352)] + [(a[0], a[1]) for a in t['tiles'] if a[2] in (20, 21, 22)][:8]:
        B = {a: bp(win(f'bfly-{a}', x, y, 1)) for a in ['def', 'noHF', 'p20', 'p21', 'p22']}
        n = lambda a, b: (B[a] * B[b]).sum() / np.sqrt((B[a] ** 2).sum() * (B[b] ** 2).sum())
        print(x, y, 'p20-p22 %.3f p20-p21 %.3f p21-p22 %.3f | noHF-def %.3f' % (n('p20', 'p22'), n('p20', 'p21'), n('p21', 'p22'), n('noHF', 'def')))
