"""Review of qh-compute-02: against what the restoration is designed to deliver, which arm is right, by tone?

    python -I root_target.py <out.json>

A positive log-normal texture (known mean) through the optics H (diffraction at 0.44 x photosite sinc).
The design target is the truth under the Gaussian T (0.70 px), the engine's target: K = T / H (capped at
8, tapered to zero at 0.46) applied linearly gives T * truth exactly where the cap and taper do not bind.
Arms: root domain (the engine's form) and linear; both noise-free and with photon-like noise. The lane's
correction (subtract a 4 px Gaussian of (root - linear), no glints here) is also read.
Readings per tone of the target (dark under the 25th percentile, mid, bright over the 75th): each arm's
mean over the target's, and the error in 8-bit sRGB codes with the scene's mean at 18 % grey of a white at
4 x the mean (a plain stand-in for a develop).
"""
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

OFF = 25.0 / 14848.0
n = 1024
rng = np.random.default_rng(11)
fy = np.fft.fftfreq(n)[:, None]
fx = np.fft.fftfreq(n)[None, :]
f = np.hypot(fx, fy)


def mtf_diff(nu):
    nu = np.clip(nu, 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu))


H = mtf_diff(f / 0.44) * np.abs(np.sinc(fx) * np.sinc(fy))
T = np.exp(-2 * np.pi ** 2 * 0.70 ** 2 * f ** 2)
K = np.where(H > 1e-4, np.minimum(np.maximum(T, H) / np.maximum(H, 1e-4), 8.0), 0.0)
u = np.clip((f - 0.85 * 0.46) / (0.15 * 0.46), 0, 1)
K = K * 0.5 * (1 + np.cos(np.pi * u))
K[f >= 0.46] = 0
K[0, 0] = 1


def F(x, g):
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g))


def enc(v):
    v = np.clip(v, 0, 1)
    return 255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


out = {}
for contrast in (0.5, 1.0, 1.5):
    z = F(rng.standard_normal((n, n)), 1.0 / np.maximum(f, 1.0 / n) ** 1.3)
    z = (z - z.mean()) / z.std()
    truth = 0.05 * np.exp(contrast * z - contrast ** 2 / 2)
    target = F(truth, np.where(f < 0.46, T, 0) + 0 * f)
    target = F(truth, T * (f < 0.46))
    blurred = F(truth, H)
    white = 4 * truth.mean() / 0.18 * 0.18 * 4  # 18 % grey at the mean is 0.18 of white; white = mean / 0.18 x ...
    white = truth.mean() / 0.18
    for noise in ('none', 'photon'):
        x = blurred if noise == 'none' else blurred + rng.standard_normal(blurred.shape) * np.sqrt(
            2e-5 * np.maximum(blurred, 0) + 1e-9)
        lin = F(x, K)
        root = np.maximum(F(np.sqrt(np.maximum(x, 0) + OFF), K), 0) ** 2 - OFF
        corr = root - gaussian_filter(root - lin, 4.0, mode='wrap')
        q = np.percentile(target, [25, 75])
        cls = {'dark': target < q[0], 'mid': (target >= q[0]) & (target < q[1]), 'bright': target >= q[1]}
        row = {'mean_over_target': {k: float(v.mean() / target.mean()) for k, v in
                                    (('linear', lin), ('root', root), ('root corrected', corr))}}
        for cn, m in cls.items():
            row[cn] = {k: {'mean_over_target': float(v[m].mean() / target[m].mean()),
                           'codes_err_mean': float((enc(v[m] / white) - enc(target[m] / white)).mean()),
                           'codes_err_rms': float(np.sqrt(((enc(v[m] / white) - enc(target[m] / white)) ** 2).mean()))}
                       for k, v in (('linear', lin), ('root', root), ('root corrected', corr))}
        out['contrast %.1f %s' % (contrast, noise)] = row
        print('contrast', contrast, noise, json.dumps({c: {k: round(v['codes_err_mean'], 2) for k, v in row[c].items()}
                                                      for c in ('dark', 'mid', 'bright')}),
              'means', {k: round(v, 4) for k, v in row['mean_over_target'].items()})
json.dump(out, open(sys.argv[1], 'w'), indent=1)
