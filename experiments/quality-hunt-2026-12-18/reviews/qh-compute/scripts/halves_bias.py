"""Review of qh-compute-03: is "signal kept" read from the halves' cross-spectrum biased when the gains are
designed on the halves' own mean?

    python -I halves_bias.py <out.json>

The lane's plant (plant_local.py: power-law texture, bright and faint regions, diffraction at 0.43, the ISO 100
noise model over 26 frames per half; seed 7), its local design (qhc.local_restore, 'lift' and 'shrink',
designed once on the mean M of the halves, frozen, applied to both). The plant knows the answer: the frozen
gains applied to the noise-free blurred image give the TRUE signal each arm delivers. Compared with what the
lane's estimator reads (the real cross-spectrum of the two restored halves), both over today's (the plain lift)
read the same way. A design that chooses its gain from the same noise it is judged on can read signal where
the noise happened to line up in both halves; the lane's placebo (frozen gains on two new noise fields) does
not test that, because there the gains do not depend on the noise they meet.
"""
import json
import sys

import numpy as np

LANE = r'C:\strehl-scratch\impl\wt\qh-review-compute\experiments\quality-hunt-2026-12-18\qh-compute\scripts'
sys.path.insert(0, LANE)
import qhc  # noqa: E402

rng = np.random.default_rng(7)
N = 1024
FC = 0.43


def mtf(f):
    nu = np.clip(f / FC, 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu)) * np.abs(np.sinc(f))


cen = [0.0, 0.11, 0.19, 0.25, 0.29, 0.31, 0.33, 0.35, 0.37, 0.39, 0.41, 0.45, 0.5, 0.71]
gn = [1.0, 1.34, 1.60, 1.84, 2.09, 2.30, 2.56, 2.88, 2.90, 2.08, 1.38, 1.03, 1.0, 1.0]
lift = qhc.interp_gain(cen, gn)
f = qhc.freq_grid(N, N)
amp = np.where(f > 0, np.maximum(f, 1.0 / N) ** -0.6, 0)
tex = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(N, N))) * amp))
tex /= tex.std()
col = np.linspace(0, 1, N)[None, :] * np.ones((N, 1))
contrast = np.where(col < 0.4, 0.35, 0.06)
contrast[:, int(0.8 * N):] = 0.0
level = np.where(col < 0.4, 3000.0, 600.0)
level[:, int(0.8 * N):] = 300.0
truth = level * (1 + contrast * tex)
blurred = np.real(np.fft.ifft2(np.fft.fft2(truth) * mtf(f)))
GAIN, READ, FOLD = 0.404, 1.334, 1.0 / 26
var = (GAIN * np.maximum(blurred, 0) + READ ** 2) * FOLD
res = {}
regions = {'bright': (slice(64, 960), slice(32, 352)), 'faint': (slice(64, 960), slice(448, 768))}
for seed in (1, 2, 3):
    r2 = np.random.default_rng(100 + seed)
    A = blurred + r2.normal(size=blurred.shape) * np.sqrt(var)
    B = blurred + r2.normal(size=blurred.shape) * np.sqrt(var)
    M = 0.5 * (A + B)
    today = [qhc.radial_filter(h, lift) for h in (A, B, blurred)]
    for mode in ('lift', 'shrink'):
        oa, g, _ = qhc.local_restore(A, lift, lambda ff: np.ones_like(ff), FC * 1.07, design_on=M, mode=mode, stop_lo=FC * 1.10)
        ob, _, _ = qhc.local_restore(B, lift, lambda ff: np.ones_like(ff), FC * 1.07, gains=g)
        ot, _, _ = qhc.local_restore(blurred, lift, lambda ff: np.ones_like(ff), FC * 1.07, gains=g)
        for rn, (ys, xs) in regions.items():
            def tile(v):
                return v[ys, xs][:320, :320]
            est_arm = qhc.radial_cross(tile(oa), tile(ob))
            est_today = qhc.radial_cross(tile(today[0]), tile(today[1]))
            true_arm = qhc.radial_power(tile(ot))
            true_today = qhc.radial_power(tile(today[2]))
            row = {}
            for lo, hi in ((0.15, 0.30), (0.30, 0.43)):
                ea = qhc.band(est_arm, lo, hi) / qhc.band(est_today, lo, hi)
                ta = qhc.band(true_arm, lo, hi) / qhc.band(true_today, lo, hi)
                row['%.2f-%.2f' % (lo, hi)] = {'estimated_signal_power_ratio': float(ea), 'true_signal_power_ratio': float(ta)}
            res.setdefault('%s %s' % (mode, rn), []).append(row)
for k, rows in res.items():
    out = {}
    for b in rows[0]:
        e = np.mean([r[b]['estimated_signal_power_ratio'] for r in rows])
        t = np.mean([r[b]['true_signal_power_ratio'] for r in rows])
        out[b] = {'estimated': round(float(e), 4), 'true': round(float(t), 4)}
    print(k, json.dumps(out))
    res[k] = {'per_seed': rows, 'mean': out}
json.dump(res, open(sys.argv[1], 'w'), indent=1)
