"""qf-closeupp0: how much of the fine contrast two captures of the same animal share, by scale.

    python -I shared.py <A master> <B master> <reg json A -> B> <out txt> <label> [noise=<of the tile's mean>] [shuffle=1]

256 px tiles (Hann) of the green channel over their own mean, sharp in both (B's 0.1-0.2 power over half of A's), B
resampled onto A (Lanczos) and shifted tile by tile to A (upsampled phase correlation, applied in Fourier space).
Coherence = |sum AB*|^2 / (sum AA* sum BB*) over tiles and the band: 1 when both show the same structure, lower by the
noise of either capture and by real change (sway, lamp, restoration artefacts). It is a floor on each picture's own
truth. Power A / B says which has more contrast at that scale, noise included. noise= adds white noise to A (must lower
it); shuffle=1 pairs each tile with another one (must read near 0).
"""
import json
import sys

import cv2
import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

pa, pb, reg, out, label, *o = sys.argv[1:]
o = dict(x.split('=') for x in o)
A = np.ascontiguousarray(tifffile.imread(pa)[..., 1])
B = np.ascontiguousarray(tifffile.imread(pb)[..., 1])
M = np.array(json.load(open(reg))['M_close_to_wide'])
B = cv2.warpAffine(B, M, (A.shape[1], A.shape[0]), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
T = 256
w = np.hanning(T)[:, None] * np.hanning(T)[None]
fx, fy = np.fft.fftfreq(T)[None], np.fft.fftfreq(T)[:, None]
f = np.hypot(fx, fy)
bands = ((.02, .05), (.05, .1), (.1, .15), (.15, .2), (.2, .25), (.25, .3), (.3, .4), (.4, .5))
ms = [(f >= lo) & (f < hi) for lo, hi in bands]
rng = np.random.default_rng(1)
fa, fb = [], []
for y in range(T, A.shape[0] - 2 * T, T):
    for x in range(T, A.shape[1] - 2 * T, T):
        p, q = A[y:y + T, x:x + T], B[y:y + T, x:x + T]
        if p.mean() < .01 or np.percentile(p, 99.9) > .8:
            continue
        p, q = p / p.mean() - 1, q / q.mean() - 1
        s, *_ = phase_cross_correlation(p * w, q * w, upsample_factor=20)
        if np.abs(s).max() > 4:
            continue
        if 'noise' in o:
            p = p + rng.normal(0, float(o['noise']), p.shape)
        P, Q = np.fft.fft2(p * w), np.fft.fft2(q * w) * np.exp(-2j * np.pi * (fy * s[0] + fx * s[1]))
        k = (f > .1) & (f < .2)
        if (np.abs(Q[k]) ** 2).mean() < .5 * (np.abs(P[k]) ** 2).mean():
            continue
        fa.append(P), fb.append(Q)
if 'shuffle' in o:
    fb = fb[1:] + fb[:1]
fa, fb = np.array(fa), np.array(fb)
L = ['%s: %d tiles' % (label, len(fa))]
for (lo, hi), m in zip(bands, ms):
    a, b = fa[:, m], fb[:, m]
    aa, bb = (np.abs(a) ** 2).mean(1), (np.abs(b) ** 2).mean(1)
    g = np.abs((a * b.conj()).mean(1)) ** 2 / (aa * bb)
    L.append('  %.2f-%.2f cycles/px: coherence median %.3f (10 %%: %.3f, 90 %%: %.3f); power A / B %.3f' % (lo, hi, *np.percentile(g, [50, 10, 90]), np.median(aa / bb)))
print('\n'.join(L))
open(out, 'a', newline='\n').write('\n'.join(L) + '\n')
