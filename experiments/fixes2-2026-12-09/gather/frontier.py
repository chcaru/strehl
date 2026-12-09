"""Matched-noise B3 gain of kernel arms over Catmull-Rom's restoration frontier, paired bootstrap (gather lane, fix round 2026-12-09).

  python frontier.py <bt out.json> <cr arm> <cr sharper arm> <arm> [<arm> ...] [--band=B3] [--min-snr=4]

From the audit's merge/bt.py output (same tile selection as its summarize.py: band signal S above
min_snr x N / sqrt(bins)). Catmull-Rom's frontier is the straight line through its two arms (the default
target and a sharper one) in (noise, T); for each kernel arm, the gain is T_arm / T_CR(noise of the arm)
- 1, with noise measured two ways:
  U      subject tiles' excess power (pooled sum (P_M - T_tile^2 S) / sum N), the noise the restored
         master carries ON the subject;
  ground median over ground tiles of P_M / N (dark flat ground; can bend near black, where values are
         clamped at zero).
Tiles resampled together for every arm (paired), 2000 draws, 90 % interval. Ground tiles are resampled
independently of subject tiles.
"""
import json
import sys

import numpy as np

d = json.load(open(sys.argv[1]))
args = [a for a in sys.argv[2:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[2:] if a.startswith('--')}
band = opt.get('band', 'B3')
min_snr = float(opt.get('min-snr', 4))
cr0, cr1, arms = args[0], args[1], args[2:]
lo, hi = d['bands'][band]
T = d['T']
f = np.fft.fftfreq(T)
fr = np.hypot(f[:, None], f[None, :])
ax = (np.abs(f)[:, None] < 1.5 / T) | (np.abs(f)[None, :] < 1.5 / T)
nb = int(((fr >= lo) & (fr < hi) & ~ax).sum())
subj = [t for t in d['tiles'] if t['kind'] == 'subject' and t['S'][band] > 0
        and t['S'][band] > min_snr * max(t['N'][band], 0) / np.sqrt(nb)]
ground = [t for t in d['tiles'] if t['kind'] == 'ground']
S = np.array([t['S'][band] for t in subj])
N = np.array([max(t['N'][band], 1e-30) for t in subj])
names = [cr0, cr1] + arms
C = {a: np.array([t['arms'][a]['C'][band] for t in subj]) for a in names}
PM = {a: np.array([t['arms'][a]['PM'][band] for t in subj]) for a in names}
G = {a: np.array([t['arms'][a]['PM'][band] / max(t['N'][band], 1e-30) for t in ground]) for a in names}


def est(i, j):
    out = {}
    for a in names:
        Tt = C[a][i] / S[i]
        out[a] = (C[a][i].sum() / S[i].sum(),
                  (PM[a][i] - Tt ** 2 * S[i]).sum() / N[i].sum(),
                  np.median(G[a][j]))
    res = {}
    for a in arms:
        for k, name in ((1, 'U'), (2, 'ground')):
            x0, x1 = out[cr0][k], out[cr1][k]
            t0, t1 = out[cr0][0], out[cr1][0]
            tcr = t0 + (out[a][k] - x0) * (t1 - t0) / (x1 - x0)
            res[(a, name)] = out[a][0] / tcr - 1
    return out, res


rng = np.random.default_rng(7)
out0, res0 = est(np.arange(len(subj)), np.arange(len(ground)))
draws = [est(rng.integers(0, len(subj), len(subj)), rng.integers(0, len(ground), len(ground)))[1]
         for _ in range(2000)]
print(f'{band}: {len(subj)} subject tiles, {len(ground)} ground tiles; frontier {cr0} -> {cr1}')
for a in names:
    print(f'  {a:14s} T {out0[a][0]:.3f}  U {out0[a][1]:.2f}  ground {out0[a][2]:.3f}')
for a in arms:
    for name in ('U', 'ground'):
        v = np.array([r[(a, name)] for r in draws])
        lo5, hi95 = np.percentile(v, [5, 95])
        print(f'  {a:14s} gain over the frontier at matched {name:6s}: {100 * res0[(a, name)]:+.1f} % '
              f'[{100 * lo5:+.1f}, {100 * hi95:+.1f}] (T, amplitude)')
