"""qf-closeupp0: two renders of the same frames, fine contrast tile by tile.

    python -I tilecmp.py <A master> <B master> <out txt> <label> [size=512] [plant=<blur sigma>]

Tiles of 512 px of the green channel of the linear masters, each over its own mean; B's tile is moved onto A's by whole
px (phase correlation), so a coverage scale or a slow bend between the maps does not count. Lit, in-focus tiles only (the
top half by fine energy of A plus B). Given: the ratio of band power B / A (median, 10th and 90th percentiles over
tiles), under 1 where B is softer. A and B hold the same frames, so noise is nearly the same in both. plant= blurs B
first: the input the reading must catch. Also the places where B differs most from A, to be looked at.
"""
import sys

import cv2
import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

a, b, out, label, *o = sys.argv[1:]
o = dict(x.split('=') for x in o)
T = int(o.get('size', 512))
A, B = (np.maximum(tifffile.imread(p)[..., 1], 0) for p in (a, b))
if 'plant' in o:
    B = cv2.GaussianBlur(B, (0, 0), float(o['plant']))
w = np.hanning(T)[:, None] * np.hanning(T)[None]
f = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None])
bands = ((.05, .1), (.1, .2), (.2, .3), (.3, .4))
masks = [(f >= lo) & (f < hi) for lo, hi in bands]
rows = []
for y in range(64, A.shape[0] - T - 64, T):
    for x in range(64, A.shape[1] - T - 64, T):
        p, q = A[y:y + T, x:x + T], B[y:y + T, x:x + T]
        if p.mean() < 0.01:
            continue
        s, *_ = phase_cross_correlation(p * w, q * w)
        dy, dx = (int(-v) for v in s)
        if max(abs(dx), abs(dy)) > 60:
            continue
        q = B[y + dy:y + dy + T, x + dx:x + dx + T]
        P, Q = (np.abs(np.fft.fft2((v / v.mean() - 1) * w)) ** 2 for v in (p, q))
        rows.append([x, y, dx, dy, P[masks[2]].mean() + Q[masks[2]].mean()] + [Q[m].mean() / P[m].mean() for m in masks])
R = np.array(rows)
K = R[R[:, 4] >= np.median(R[:, 4])]
L = ['%s: %d tiles read, %d kept; moved by up to %.0f px' % (label, len(R), len(K), np.abs(R[:, 2:4]).max())]
for k, (lo, hi) in enumerate(bands):
    v = K[:, 5 + k]
    L.append('  %.2f-%.2f cycles/px: power B / A median %.3f  [10 %%: %.3f, 90 %%: %.3f]' % (lo, hi, np.median(v), *np.percentile(v, [10, 90])))
i = np.argsort(np.log(K[:, 7]))
L.append('  B softest at ' + ' '.join('(%d,%d):%.2f' % (r[0], r[1], r[7]) for r in K[i[:4]]) + '; B sharpest at '
         + ' '.join('(%d,%d):%.2f' % (r[0], r[1], r[7]) for r in K[i[-3:]]))
print('\n'.join(L))
open(out, 'a', newline='\n').write('\n'.join(L) + '\n')
