"""Review of qh-compute-01 and -02: what a unit-DC filter in the square-root domain does to the level and to
the band past its own cutoff, on a synthetic texture of known mean and on real unrestored tiles.

    python -I root_domain.py <unrestored master> <restored master> <lead1.json> <out.json>

Kernel: the engine's design rule (strehl-core optical-restore.rs gain_at) with W = 1: gain = max(T, H) / H,
T a Gaussian of 0.70 px, H = MTF_diff(f / 0.44) sinc(fx) sinc(fy), capped at 8, raised-cosine taper from
0.85 x 0.46 to zero at 0.46 (the engine's green cutoff used). Gain 1 at f = 0, zero past 0.46.
Part A, synthetic: a positive log-normal texture of known mean, blurred by H, noise of variance
a x level + b; arms: root domain (the engine's form, (K * sqrt(x + o))^2 - o) and linear (K * x).
Readings: mean and median over the truth's, the blurred's and each arm's; power past 0.47 over the input's.
Part B, real: the same kernel on the lane's rich tiles of the unrestored master (both arms), against the
engine's restored tile: level ratio and the amplitude ratio past the cutoff (0.47-0.55). Also the root arm
run on the tile low-passed at 0.40 (its noise past 0.40 removed): what remains past 0.47 is made from the
in-band picture by the squaring alone.
"""
import json
import sys

import numpy as np
import tifffile

up, rp, l1p, outp = sys.argv[1:5]
OFF = 25.0 / 14848.0


def fgrid(n):
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    return fx, fy, np.hypot(fx, fy)


def mtf_diff(nu):
    nu = np.clip(nu, 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu))


def kernel_gain(n, fc_sys=0.44, fc_k=0.46, sig=0.70, cap=8.0):
    fx, fy, f = fgrid(n)
    h = mtf_diff(f / fc_sys) * np.abs(np.sinc(fx) * np.sinc(fy))
    t = np.exp(-2 * np.pi ** 2 * sig ** 2 * f ** 2)
    g = np.where(h > 1e-4, np.maximum(t, h) / np.maximum(h, 1e-4), 0.0)
    g = np.minimum(g, cap)
    u = np.clip((f - 0.85 * fc_k) / (0.15 * fc_k), 0, 1)
    g = g * 0.5 * (1 + np.cos(np.pi * u))
    g[f >= fc_k] = 0
    g[0, 0] = 1.0
    return g, h, f


def filt(x, g):
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g))


def ring_amp(x, f, lo, hi):
    X = np.fft.fft2((x - x.mean()) * np.outer(np.hanning(x.shape[0]), np.hanning(x.shape[1])))
    m = (f >= lo) & (f < hi)
    return float(np.sqrt((np.abs(X[m]) ** 2).mean()))


res = {}
# ---------------- Part A: synthetic
n = 1024
rng = np.random.default_rng(7)
g, h, f = kernel_gain(n)
A = {}
for contrast in (0.3, 0.6, 1.0):
    z = filt(rng.standard_normal((n, n)), 1.0 / np.maximum(f, 1.0 / n) ** 1.2)
    z = (z - z.mean()) / z.std()
    truth = 0.05 * np.exp(contrast * z - contrast ** 2 / 2)          # mean 0.05 by construction
    blurred = filt(truth, h)                                          # the optics: mean kept
    rows = {}
    for noise in ('none', 'photon'):
        x = blurred.copy()
        if noise == 'photon':
            x = x + rng.standard_normal(x.shape) * np.sqrt(2e-5 * np.maximum(x, 0) + 1e-9)
        root = np.maximum(filt(np.sqrt(np.maximum(x, 0) + OFF), g), 0) ** 2 - OFF
        lin = filt(x, g)
        rows[noise] = {
            'truth_mean': float(truth.mean()), 'blurred_mean_over_truth': float(blurred.mean() / truth.mean()),
            'root_mean_over_input': float(root.mean() / x.mean()), 'lin_mean_over_input': float(lin.mean() / x.mean()),
            'root_median_over_input': float(np.median(root) / np.median(x)),
            'lin_median_over_input': float(np.median(lin) / np.median(x)),
            'truth_median_over_input': float(np.median(truth) / np.median(x)),
            'root_past047_amp_over_input': ring_amp(root, f, 0.47, 0.55) / max(ring_amp(x, f, 0.47, 0.55), 1e-30),
            'lin_past047_amp_over_input': ring_amp(lin, f, 0.47, 0.55) / max(ring_amp(x, f, 0.47, 0.55), 1e-30),
        }
    A['contrast %.1f' % contrast] = rows
    print('synthetic contrast', contrast, json.dumps(rows, indent=None))
res['synthetic'] = A

# ---------------- Part B: real tiles
U = tifffile.memmap(up)
R = tifffile.memmap(rp)
tiles = json.load(open(l1p))['class_tiles']['rich']
N = 256
P = 64
g2, _, f2 = kernel_gain(N + 2 * P)
rows = []
for y, x in tiles:
    if y < P or x < P or y + N + P > U.shape[0] or x + N + P > U.shape[1]:
        continue
    u = np.asarray(U[y - P:y + N + P, x - P:x + N + P, 1], np.float64)
    r = np.asarray(R[y:y + N, x:x + N, 1], np.float64)
    root = (np.maximum(filt(np.sqrt(np.maximum(u, 0) + OFF), g2), 0) ** 2 - OFF)[P:-P, P:-P]
    lin = filt(u, g2)[P:-P, P:-P]
    lp = filt(u, (f2 < 0.40).astype(float) * 1.0)
    root_lp = (np.maximum(filt(np.sqrt(np.maximum(lp, 0) + OFF), g2), 0) ** 2 - OFF)[P:-P, P:-P]
    uc = u[P:-P, P:-P]
    _, _, ft = fgrid(N)
    base = ring_amp(uc, ft, 0.47, 0.55)
    rows.append({
        'engine_level': r.mean() / uc.mean(), 'root_level': root.mean() / uc.mean(), 'lin_level': lin.mean() / uc.mean(),
        'engine_past': ring_amp(r, ft, 0.47, 0.55) / base, 'root_past': ring_amp(root, ft, 0.47, 0.55) / base,
        'lin_past': ring_amp(lin, ft, 0.47, 0.55) / base, 'root_lowpassed_past': ring_amp(root_lp, ft, 0.47, 0.55) / base,
        'engine_inband': ring_amp(r, ft, 0.30, 0.40) / ring_amp(uc, ft, 0.30, 0.40),
        'root_inband': ring_amp(root, ft, 0.30, 0.40) / ring_amp(uc, ft, 0.30, 0.40),
    })
keys = rows[0].keys()
med = {k: float(np.median([r_[k] for r_ in rows])) for k in keys}
corr = float(np.corrcoef([r_['engine_past'] for r_ in rows], [r_['root_past'] for r_ in rows])[0, 1])
res['real_rich_tiles'] = {'n': len(rows), 'median': med, 'corr_engine_root_past': corr}
print('real rich tiles', len(rows), json.dumps(med), 'corr past', round(corr, 3))
json.dump(res, open(outp, 'w'), indent=1)
