"""Review of qh-compute: the repeat set through the engine (restoration off) as independent arms.

    python -I masters_xspec.py <master a> <master b> <label> <out.json> [<master c> <master d> <label2>]

Two masters of the same scene from disjoint RAWs (groups 1-2 against 9-10; groups 1-8 against 9-16) have
independent noise. Per colour, per 256 px tile of the whole frame (tiles with any sample over half the
channel's frame maximum in either master dropped: pinned glints put harmonics past any cutoff, the failure
input found on the RAWs first), the translation between the two fitted from the phase under 0.06 and
removed; S = Re(A conj(B)), N = (|A|^2 + |B|^2) / 2 - S (one master's noise). Rings of 0.01 over all
directions (a master is full-resolution RGB, so no mosaic replicas; 0.55-0.70 lies in the corners where
nothing can pass: the null).
Readings: per colour S/N by ring on the detail tiles (the top share XSPEC_TOP, default half, by S/N 0.15-0.30, chosen on the first pair), where S/N first falls under
0.1 and under 0.02 (the band end at this noise), the null's mean and sd; and, with a second pair, the ratio of
the two pairs' noise and signal by band (averaging: 8 groups against 2 should give noise power x 1/4 and the
same signal).
"""
import json
import sys

import numpy as np
import tifffile

T = 256
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
f = np.hypot(fx, fy)
win = np.outer(np.hanning(T), np.hanning(T))
rings = np.arange(0.0, 0.71, 0.01)
ridx = np.digitize(f, rings) - 1
cent = 0.5 * (rings[1:] + rings[:-1])
low = (f > 0) & (f < 0.06)


def rb(v):
    return np.bincount(ridx.ravel(), v.ravel(), len(rings))[:len(cent)]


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


def pair_spectra(pa, pb):
    A = tifffile.memmap(pa)
    B = tifffile.memmap(pb)
    H, W, _ = A.shape
    out = {}
    for c in range(3):
        a = np.asarray(A[:, :, c], np.float32)
        b = np.asarray(B[:, :, c], np.float32)
        top = 0.5 * max(float(a.max()), float(b.max()))
        per = []
        for y in range(T, H - 2 * T, T):
            for x in range(T, W - 2 * T, T):
                ta = a[y:y + T, x:x + T].astype(np.float64)
                tb = b[y:y + T, x:x + T].astype(np.float64)
                if ta.max() > top or tb.max() > top or ta.mean() <= 0:
                    continue
                Fa = np.fft.fft2((ta - ta.mean()) * win)
                Fb = np.fft.fft2((tb - tb.mean()) * win)
                cc = Fa * np.conj(Fb)
                dy, dx = fit_shift(cc)
                s = np.real(cc * np.exp(2j * np.pi * (fy * dy + fx * dx)))
                n = 0.5 * (np.abs(Fa) ** 2 + np.abs(Fb) ** 2) - s
                per.append(((y, x), rb(s), rb(n), ta.mean()))
        out[c] = per
    return out


FRAC = float(__import__('os').environ.get('XSPEC_TOP', '0.5'))


def summarise(per, sel=None):
    if sel is None:
        q = [(s[(cent >= 0.15) & (cent < 0.30)].sum() / n[(cent >= 0.15) & (cent < 0.30)].sum()) for _, s, n, _ in per]
        order = np.argsort(q)[::-1][:max(1, int(len(per) * FRAC))]
        sel = {per[i][0] for i in order}
    S = sum(s for k, s, n, _ in per if k in sel)
    N = sum(n for k, s, n, _ in per if k in sel)
    return S, N, sel


def band_end(snr, thr):
    for c, v in zip(cent, snr):
        if c > 0.2 and v < thr:
            return round(float(c), 3)
    return None


args = sys.argv[1:]
res = {}
pa, pb, la, outp = args[:4]
first = pair_spectra(pa, pb)
second = pair_spectra(*args[4:6]) if len(args) > 6 else None
for c, name in enumerate('RGB'):
    S, N, sel = summarise(first[c])
    snr = S / N
    null = snr[(cent >= 0.55) & (cent < 0.70)]
    row = {'tiles': len(first[c]), 'detail_tiles': len(sel),
           'band_end_snr_0.1': band_end(snr, 0.1), 'band_end_snr_0.02': band_end(snr, 0.02),
           'null_mean_sd': [float(null.mean()), float(null.std())],
           'snr_by_ring': {('%.3f' % k): round(float(v), 4) for k, v in zip(cent, snr)}}
    print('%s %s: band end S/N<0.1 %s, <0.02 %s, null %.4f +- %.4f' % (la, name, row['band_end_snr_0.1'],
          row['band_end_snr_0.02'], null.mean(), null.std()))
    print('   ', ' '.join('%.3f:%.3f' % (k, v) for k, v in zip(cent, snr) if 0.30 <= k <= 0.62))
    if second is not None:
        S2, N2, _ = summarise(second[c], sel)
        rat = {}
        for lo, hi in ((0.05, 0.15), (0.15, 0.30), (0.30, 0.40), (0.40, 0.50), (0.55, 0.70)):
            m = (cent >= lo) & (cent < hi)
            rat['%.2f-%.2f' % (lo, hi)] = {'noise_second_over_first': float(N2[m].sum() / N[m].sum()),
                                           'signal_second_over_first': float(S2[m].sum() / S[m].sum())}
        row['second_pair_ratio'] = rat
        snr2 = S2 / N2
        row['second_band_end_snr_0.1'] = band_end(snr2, 0.1)
        row['second_band_end_snr_0.02'] = band_end(snr2, 0.02)
        row['second_snr_by_ring'] = {('%.3f' % k): round(float(v), 4) for k, v in zip(cent, snr2)}
        null2 = snr2[(cent >= 0.55) & (cent < 0.70)]
        row['second_null_mean_sd'] = [float(null2.mean()), float(null2.std())]
        print('  %s %s: band end S/N<0.1 %s, <0.02 %s, null %.4f +- %.4f' % (args[6], name, row['second_band_end_snr_0.1'],
              row['second_band_end_snr_0.02'], null2.mean(), null2.std()))
        print('   ', ' '.join('%.3f:%.3f' % (k, v) for k, v in zip(cent, snr2) if 0.30 <= k <= 0.62))
        print('   noise and signal, second pair over first, by band:',
              {k: (round(v['noise_second_over_first'], 3), round(v['signal_second_over_first'], 3)) for k, v in rat.items()})
    res[name] = row
json.dump(res, open(outp, 'w'), indent=1)
