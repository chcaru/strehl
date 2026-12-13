"""Where the oracle's B3 gain lives (question 2): the matched filter with the true transfer, restricted.

    python -I oracle_variants.py <plant2 dir> <variant>

Against A0 (the fold's output) per tile and ring: the full oracle; the oracle applied only where F-A acts
(full-resolution frequencies 0.25-0.4375 cycles/photosite: the lifted planes' levels 0 and 1), A0's
spectrum elsewhere; the same with one width per lifted level (2.28 and 2.38 planes), as F-A's true-depth arm
uses; and A0 with the oracle's own 0.4375-0.50 only. Flat depth only.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import plant2 as p  # noqa: E402

d = pathlib.Path(sys.argv[1]) / sys.argv[2]
meta = json.loads((d / 'meta.json').read_text())
N = p.N
truth = np.fromfile(d / 'truth.f32', dtype='<f4').reshape(N, N).astype(np.float64)
a0 = np.fromfile(d / 'out-s0-a0.f32', dtype='<f4').reshape(N, N).astype(np.float64)
planes = np.fromfile(d / 'planes-s0.f32', dtype='<f4').reshape(len(meta['ks']), N, N).astype(np.float64)
FR = p.FR


def matched(width_of):
    s = width_of(FR)
    num = np.zeros((N, N), complex)
    den = np.zeros((N, N))
    for k, y in zip(meta['ks'], planes):
        H = np.exp(-(k - p.D_FLAT) ** 2 / (2 * s * s))
        num += H * np.fft.fft2(y)
        den += H * H
    num[0, 0] = den[0, 0] = 1.0
    return num / den


Fa0 = np.fft.fft2(a0)
full = matched(p.width)
lvl = matched(lambda f: np.where(f < 0.375, 2.28, 2.38))
band = (FR >= 0.25) & (FR < 0.4375)
FY, FX = np.broadcast_arrays(np.abs(p.fy), np.abs(p.fx))
fold = lambda t: np.where(t <= 0.5, t, 1.0 - t)
G = np.hypot(fold(2 * FX), fold(2 * FY))
# where F-A acts: a lifted plane (a component at or over the quads' Nyquist) at levels 0-1 of the half grid
lifted01 = (np.maximum(FX, FY) >= 0.25) & (G >= 0.125)
top = FR >= 0.4375
arms = {
    'oracle': full,
    'oracle on 0.25-0.4375 only': np.where(band, full, Fa0),
    'oracle on 0.25-0.4375, one width per level': np.where(band, lvl, Fa0),
    'oracle on 0.4375-0.50 only': np.where(top, full, Fa0),
    'oracle where F-A acts (lifted, levels 0-1)': np.where(lifted01, full, Fa0),
    'oracle where F-A acts, one width per level': np.where(lifted01, lvl, Fa0),
}
e0, _ = p.tring(a0, truth)
for name, F in arms.items():
    est = np.fft.ifft2(F).real
    est += p.MEAN - est.mean()
    e, _ = p.tring(est, truth)
    print('%-45s %s' % (name, ' / '.join('%.3f' % x for x in e / e0)))
