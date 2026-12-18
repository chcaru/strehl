"""Review of qh-shadow: per-tile cross-spectra of several masters, registered by a SMOOTHED local shift field.

    python -I xs_tiles.py <out.npz> <label=master.tiff> ...   (the first label is the registration anchor)

Registration (two passes, green channel). Pass 1: for every 128 px tile, each master's translation onto the anchor
is fitted on a 256 px window centred on the tile (Hann window; integer peak of the low-passed phase correlation, then
the sub-pixel optimum of Re sum_{0.02<|f|<0.15} C(f) exp(2 pi i f.d) on an 0.05 px grid, then a parabola), ONLY where the
anchor's window carries texture; the field is then smoothed (median of the 5 x 5 neighbouring tiles' fits, then the
same for the remaining outliers): a per-tile fit alone is noisy enough (0.2 px rms on 128 px tiles, measured in a
first attempt) to cost the fine band by itself. Pass 2: each master's tile is cut at the integer part of its
smoothed shift and moved by the fraction as a phase ramp (no resampling). Per tile and band, the cross-spectrum mean
of every pair of masters is stored (xs_read.py and sub_read.py read ratios afterwards), with:
- mx: each master's maximum green in the tile and a 24 px margin round it (glint screening);
- mean: each master's tile mean (green);
- sh: the smoothed shift applied; raw: the pass-1 fit (NaN where not fitted).
Frequencies in cycles per master px. Memory: a tile of every master at a time (memmap).
"""
import sys

import numpy as np
import tifffile
from scipy.ndimage import generic_filter

T = 128
WS = 256
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
win = np.outer(np.hanning(T), np.hanning(T))
W2 = (win ** 2).sum()
BANDS = [(0.06, 0.15), (0.15, 0.25), (0.25, 0.30), (0.30, 0.35), (0.35, 0.40), (0.40, 0.43), (0.45, 0.50)]
masks = [(f >= lo) & (f < hi) for lo, hi in BANDS]

gy = np.fft.fftfreq(WS)[:, None]
gx = np.fft.fftfreq(WS)[None, :]
gf = np.hypot(gx, gy)
gwin = np.outer(np.hanning(WS), np.hanning(WS))
# the registration band: not the window-dominated lowest band, never a reported band; half plane (Hermitian)
glow = (gf > 0.02) & (gf < 0.15) & ((gy > 0) | ((gy == 0) & (gx > 0)))
GY = np.broadcast_to(gy, gf.shape)[glow]
GX = np.broadcast_to(gx, gf.shape)[glow]


def _grid(span, step):
    o = np.arange(-span, span + step / 2, step)
    dy, dx = np.meshgrid(o, o, indexing='ij')
    return o, np.exp(2j * np.pi * (np.outer(dy.ravel(), GY) + np.outer(dx.ravel(), GX)))


O1, E1 = _grid(1.0, 0.1)
O2, E2 = _grid(0.1, 0.02)


def _best(E, O, cl):
    n = len(O)
    vv = np.real(E @ cl).reshape(n, n)
    i, j = np.unravel_index(int(np.argmax(vv)), vv.shape)

    def para(m, l, r):
        den = l - 2 * m + r
        return 0.0 if den >= 0 else 0.5 * (l - r) / den

    st = O[1] - O[0]
    sy = para(vv[i, j], vv[i - 1, j], vv[i + 1, j]) if 0 < i < n - 1 else 0.0
    sx = para(vv[i, j], vv[i, j - 1], vv[i, j + 1]) if 0 < j < n - 1 else 0.0
    return O[i] + sy * st, O[j] + sx * st


def fit_shift(a, b):
    """(dy, dx) with a(x) ~ b(x - d)."""
    A = np.fft.fft2((a - a.mean()) * gwin)
    B = np.fft.fft2((b - b.mean()) * gwin)
    c = A * np.conj(B)
    cc = np.real(np.fft.ifft2(np.where((gf > 0.01) & (gf < 0.3), c / (np.abs(c) + 1e-30), 0)))
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    dy0 = float(iy if iy <= WS // 2 else iy - WS)
    dx0 = float(ix if ix <= WS // 2 else ix - WS)
    cl = c[glow] * np.exp(2j * np.pi * (GY * dy0 + GX * dx0))
    d1y, d1x = _best(E1, O1, cl)
    cl2 = cl * np.exp(2j * np.pi * (GY * d1y + GX * d1x))
    d2y, d2x = _best(E2, O2, cl2)
    return dy0 + d1y + d2y, dx0 + d1x + d2x


def main():
    out = sys.argv[1]
    labels, paths = zip(*(a.split('=', 1) for a in sys.argv[2:]))
    M = [tifffile.memmap(p) for p in paths]
    H, W = M[0].shape[:2]
    n = len(M)
    ys = list(range(256, H - 256 - T, T))
    xs = list(range(256, W - 256 - T, T))
    h = (WS - T) // 2
    sm = np.zeros((len(ys), len(xs), n, 2))
    # two rounds: the second cuts each window at the first round's smoothed shift, so the window moves with the
    # content and the windowed fit's pull towards zero shift (measured on planted shifts) is removed
    for rnd in range(2):
        raw = np.full((len(ys), len(xs), n, 2), np.nan)
        raw[:, :, 0, :] = 0
        for iy, y in enumerate(ys):
            for ix, x in enumerate(xs):
                a = np.asarray(M[0][y - h:y - h + WS, x - h:x - h + WS, 1], np.float64)
                if a.mean() < 0.01:
                    continue
                for k in range(1, n):
                    ry, rx = (int(round(v)) for v in sm[iy, ix, k])
                    b = np.asarray(M[k][y - h - ry:y - h - ry + WS, x - h - rx:x - h - rx + WS, 1], np.float64)
                    dy, dx = fit_shift(np.minimum(a, 0.5), np.minimum(b, 0.5))
                    raw[iy, ix, k] = (dy + ry, dx + rx)
            print('pass1 round', rnd, 'row', y, flush=True)
        # smooth: nan-median over 5 x 5 tiles; holes from 9 x 9, then the field's median
        sm = np.zeros_like(raw)
        for k in range(n):
            for c in range(2):
                fld = raw[:, :, k, c]
                med = generic_filter(fld, np.nanmedian, size=5, mode='nearest')
                med2 = generic_filter(med, np.nanmedian, size=9, mode='nearest')
                med = np.where(np.isnan(med), med2, med)
                med = np.where(np.isnan(med), np.nanmedian(fld), med)
                sm[:, :, k, c] = med
    # XS_AFFINE=<labels>: for the named masters, replace the smoothed local field by its least-squares affine fit
    # (one global placement per master, as an engine's one transform per frame would be): a control arm
    glob = [s for s in __import__('os').environ.get('XS_AFFINE', '').split(',') if s]
    if glob:
        gy_, gx_ = np.meshgrid(np.array(ys, float) / 1000, np.array(xs, float) / 1000, indexing='ij')
        A = np.c_[np.ones(gy_.size), gy_.ravel(), gx_.ravel()]
        for k, lab in enumerate(labels):
            if lab in glob:
                fitted = ~np.isnan(raw[:, :, k, 0]).ravel()
                for c in range(2):
                    v = sm[:, :, k, c].ravel()
                    coef = np.linalg.lstsq(A[fitted], v[fitted], rcond=None)[0]
                    sm[:, :, k, c] = (A @ coef).reshape(gy_.shape)
                print('affine placement for', lab, flush=True)
    pairs = [(i, j) for i in range(n) for j in range(i, n)]
    rows = []
    pad = 24
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            a0 = np.asarray(M[0][y:y + T, x:x + T, 1], np.float64)
            if a0.mean() < 0.01:
                continue
            spec, mx, mean = [], [], []
            for k in range(n):
                dy, dx = sm[iy, ix, k]
                # a(x) ~ b(x - d): b's content at x - d; cut b at y - round(d), then move by the fraction
                ry, rx = int(round(dy)), int(round(dx))
                fy_, fx_ = dy - ry, dx - rx
                big = np.asarray(M[k][y - ry - pad:y - ry + T + pad, x - rx - pad:x - rx + T + pad, 1], np.float64)
                mx.append(float(big.max()))
                t = big[pad:pad + T, pad:pad + T]
                mean.append(float(t.mean()))
                F = np.fft.fft2((t - t.mean()) * win)
                spec.append(F * np.exp(-2j * np.pi * (fy * fy_ + fx * fx_)))
            cr = np.zeros((len(pairs), len(BANDS)))
            for p, (i, j) in enumerate(pairs):
                c = np.real(spec[i] * np.conj(spec[j])) / W2
                for b, m in enumerate(masks):
                    cr[p, b] = c[m].mean()
            rows.append((y, x, mx, mean, sm[iy, ix], raw[iy, ix], cr))
        print('pass2 row', y, len(rows), flush=True)
    np.savez_compressed(out, labels=np.array(labels), pairs=np.array(pairs), bands=np.array(BANDS),
                        yx=np.array([r[0:2] for r in rows]), mx=np.array([r[2] for r in rows]),
                        mean=np.array([r[3] for r in rows]), sh=np.array([r[4] for r in rows]),
                        raw=np.array([r[5] for r in rows]), cr=np.array([r[6] for r in rows]))
    print('tiles', len(rows))


if __name__ == '__main__':
    main()
