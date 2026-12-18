"""Review of qh-compute-N1 at mid focus: green's optical band from single RAWs of an owner stack, pairs of
members within a four-shot group (same plane, same exposure; sensor a photosite apart, so pixel-tied pattern
is not coherent at the scene's lag). Same estimator as rawspec2.py (green zero-filled mosaic, axis rows only,
translation fitted and removed, clipped tiles dropped first).

    python -I midfocus_band.py <crops.npz> <out.json> [tile]

Crops are 5 consecutive groups of 4 (base, base, highlight, highlight, base in the journal's order); every
pair of members within a group is used (6 per group).
"""
import itertools
import json
import sys

import numpy as np

d = np.load(sys.argv[1])
outp = sys.argv[2]
T = int(sys.argv[3]) if len(sys.argv) > 3 else 256
black = float(np.mean(d['black']))
crops = d['crops'].astype(np.float32) - black
pat, desc = d['pat'], str(d['desc'])
nf, S0, _ = crops.shape
G = 4
gmask = np.zeros((S0, S0), bool)
for yy in (0, 1):
    for xx in (0, 1):
        if desc[pat[yy, xx]] == 'G':
            gmask[yy::2, xx::2] = True
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
rep = np.min([np.hypot(fx - a, fy - b) for a in (-0.5, 0.5) for b in (-0.5, 0.5)], axis=0)
axial = ((np.abs(fy) <= 1.0 / T) | (np.abs(fx) <= 1.0 / T)) & (rep >= 0.499)
win = np.outer(np.hanning(T), np.hanning(T))
rings = np.arange(0.0, 0.51, 0.01)
ridx = np.digitize(f, rings) - 1
cent = 0.5 * (rings[1:] + rings[:-1])
low = (f > 0) & (f < 0.06)
hot = crops.max(0) >= 15000 - black
tiles = [(y, x) for y in range(0, S0 - T + 1, T) for x in range(0, S0 - T + 1, T) if not hot[y:y + T, x:x + T].any()]


def mf(img, k):
    y, x = k
    t = img[y:y + T, x:x + T].copy()
    m = gmask[y:y + T, x:x + T]
    t[m] -= t[m].mean()
    t[~m] = 0
    return np.fft.fft2(t * win)


def fit_shift(c):
    lp = np.where(f < 0.2, c, 0)
    cc = np.real(np.fft.ifft2(lp))
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    dy = float(iy if iy <= T // 2 else iy - T)
    dx = float(ix if ix <= T // 2 else ix - T)
    cands = [(np.real((c[low] * np.exp(2j * np.pi * (fy * sy + fx * sx)[low])).sum()), sy, sx)
             for sy, sx in ((dy, dx), (-dy, -dx))]
    _, dy, dx = max(cands)
    for step in (0.5, 0.25, 0.1, 0.03, 0.01):
        for _ in range(3):
            cand = [(np.real((c[low] * np.exp(2j * np.pi * (fy * (dy + a) + fx * (dx + b))[low])).sum()), dy + a, dx + b)
                    for a in (-step, 0, step) for b in (-step, 0, step)]
            _, dy, dx = max(cand)
    return dy, dx


def rb(v):
    return np.bincount(ridx[axial], v[axial], len(rings))[:len(cent)]


score = [np.abs(mf(crops[0], k))[(f >= 0.15) & (f < 0.30)].mean() for k in tiles]
sel = [tiles[i] for i in np.argsort(score)[::-1][:max(1, len(tiles) // 2)]]
S = np.zeros(len(cent)); N = np.zeros(len(cent))
for g in range(nf // G):
    for a, b in itertools.combinations(range(G), 2):
        for k in sel:
            A, B = mf(crops[g * G + a], k), mf(crops[g * G + b], k)
            c = A * np.conj(B)
            dy, dx = fit_shift(c)
            s = np.real(c * np.exp(2j * np.pi * (fy * dy + fx * dx)))
            S += rb(s)
            N += rb(0.5 * (np.abs(A) ** 2 + np.abs(B) ** 2) - s)
snr = S / N


def band_end(thr):
    for c, v in zip(cent, snr):
        if c > 0.2 and v < thr:
            return round(float(c), 3)
    return None


res = {'tile': T, 'unclipped_tiles': len(tiles), 'detail_tiles': len(sel), 'band_end_snr_0.1': band_end(0.1),
       'band_end_snr_0.02': band_end(0.02), 'snr_by_ring': {('%.3f' % c): round(float(v), 4) for c, v in zip(cent, snr)},
       'snr_0.45_0.50': float(snr[(cent >= 0.45) & (cent < 0.50)].mean()),
       'signal_0.45_0.50_over_0.25_0.30': float(S[(cent >= 0.45) & (cent < 0.50)].mean() / S[(cent >= 0.25) & (cent < 0.30)].mean())}
print('unclipped tiles', len(tiles), 'detail', len(sel), 'band end 0.1', res['band_end_snr_0.1'], '0.02', res['band_end_snr_0.02'])
print(' '.join('%.3f:%.3f' % (c, v) for c, v in zip(cent, snr) if c >= 0.25))
print('S(0.45-0.50)/S(0.25-0.30) = %.4f' % res['signal_0.45_0.50_over_0.25_0.30'])
json.dump(res, open(outp, 'w'), indent=1)
