"""Summarise bt.py output: per arm and band, the tile-pooled detail transfer T and excess U.

  python summarize.py <bt.json> [--min-snr=4] [--by-pair]

Pooled over subject tiles whose band holds signal (S > min_snr * N / sqrt(bins): the planes' common
signal stands clear of their noise; otherwise T is a ratio of noise). Pooled T = sum C / sum S and
pooled U = sum (P_M - T_tile^2 S) / sum N, both sums over tiles (energy-weighted), with a 90 % bootstrap
interval over tiles. Ground tiles: P_M / N (master noise in units of one plane's, flat ground) and
S / N (must read about 0: the control that ground carries no common signal).
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
opt = {a[2:].split('=')[0]: (a.split('=')[1] if '=' in a else True) for a in sys.argv[2:] if a.startswith('--')}
min_snr = float(opt.get('min-snr', 4))
bands = list(d['bands'])
T = d['T']
fr = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None, :])
ax = (np.abs(np.fft.fftfreq(T))[:, None] < 1.5 / T) | (np.abs(np.fft.fftfreq(T))[None, :] < 1.5 / T)
nbins = {b: int(((fr >= lo) & (fr < hi) & ~ax).sum()) for b, (lo, hi) in d['bands'].items()}
subj = [t for t in d['tiles'] if t['kind'] == 'subject']
ground = [t for t in d['tiles'] if t['kind'] == 'ground']
arms = [a for a in (subj[0]['arms'] if subj else []) if all(a in t['arms'] for t in subj)]  # arms every tile has
rng = np.random.default_rng(1)


def pooled(tiles, arm, b):
    ok = [t for t in tiles if t['S'][b] > min_snr * max(t['N'][b], 0) / np.sqrt(nbins[b]) and t['S'][b] > 0]
    if len(ok) < 3:
        return None
    C = np.array([t['arms'][arm]['C'][b] for t in ok])
    S = np.array([t['S'][b] for t in ok])
    N = np.array([max(t['N'][b], 1e-30) for t in ok])
    PM = np.array([t['arms'][arm]['PM'][b] for t in ok])
    Tt = C / S
    Ux = PM - Tt ** 2 * S
    est = lambda i: (C[i].sum() / S[i].sum(), Ux[i].sum() / N[i].sum(), (N[i] / 2).sum() / S[i].sum())
    t0 = est(np.arange(len(ok)))
    bs = np.array([est(rng.integers(0, len(ok), len(ok))) for _ in range(400)])
    lo, hi = np.percentile(bs, [5, 95], 0)
    return t0, lo, hi, len(ok)


def table(tiles, title):
    print('\n' + title + ' (%d tiles)' % len(tiles))
    print('%-16s %s' % ('arm', ' | '.join('%-34s' % ('%s: T [90%%]   U   bias n' % b) for b in bands)))
    for arm in arms:
        cells = []
        for b in bands:
            r = pooled(tiles, arm, b)
            cells.append('%-34s' % ('-' if r is None else '%.3f [%.3f,%.3f] %.2f %.3f %d' % (
                r[0][0], r[1][0], r[2][0], r[0][1], r[0][2], r[3])))
        print('%-16s %s' % (arm, ' | '.join(cells)))


table(subj, 'subject tiles')
if opt.get('by-pair'):
    for a in sorted({t['a'] for t in subj}):
        table([t for t in subj if t['a'] == a], 'pair a=%d' % a)
if ground:
    print('\nground tiles (%d): per band, median over tiles of P_M / N and S / N' % len(ground))
    for arm in arms:
        cells = []
        for b in bands:
            r = np.median([t['arms'][arm]['PM'][b] / max(t['N'][b], 1e-30) for t in ground])
            s = np.median([t['S'][b] / max(t['N'][b], 1e-30) for t in ground])
            cells.append('%s %.3f (S/N %.3f)' % (b, r, s))
        print('%-16s %s' % (arm, '  '.join(cells)))
sh = np.array([t['shift_a'] + t['shift_b'] for t in subj]) if subj else np.zeros((0, 4))
if len(sh):
    print('\nsub-pixel shift of planes a, b against the ref arm (px): rms a %.3f, b %.3f; a-b rms %.3f' % (
        np.sqrt((sh[:, :2] ** 2).sum(1).mean()), np.sqrt((sh[:, 2:] ** 2).sum(1).mean()),
        np.sqrt(((sh[:, :2] - sh[:, 2:]) ** 2).sum(1).mean())))
