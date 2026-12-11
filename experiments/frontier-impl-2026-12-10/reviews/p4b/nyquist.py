"""Review of p4b bar 6, question 7: a period-two pattern in flat areas. The exact assembly uses one kernel per output
parity; parities that differ in transfer or level print a pattern at the frame's Nyquist corners. For the 60
flattest tiles (256 px, ranked on the mean of both masters): power in the 3x3 bins around (0.5, 0), (0, 0.5),
(0.5, 0.5) cycles/px over the mean power of the ring 0.40-0.48 that surrounds them, per channel; 1 = no pattern.
And the mean level difference between the four parities of each tile, over the tile's noise per pixel.

  python nyquist.py <default master> <exact master>
"""
import sys

import numpy as np
import tifffile

T, STEP, NT = 256, 192, 60
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]
REF = (FR >= 0.40) & (FR < 0.48)
c = T // 2
SPOTS = {'(0.5,0)': (c, 0), '(0,0.5)': (0, c), '(0.5,0.5)': (c, c)}
A = tifffile.imread(sys.argv[1]).astype(np.float32)[..., :3]
B = tifffile.imread(sys.argv[2]).astype(np.float32)[..., :3]
lum = 0.5 * (A.mean(2) + B.mean(2))
h, w = lum.shape
top = np.percentile(lum, 99.9)
cand = []
for y in range(64, h - T - 64, STEP):
    for x in range(64, w - T - 64, STEP):
        t = lum[y:y + T, x:x + T]
        lvl = float(t.mean())
        if not (0.02 * top <= lvl <= 0.6 * top):
            continue
        hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        cand.append(((hp ** 2).mean() / lvl, y, x))
cand.sort()
for name, M in (('default', A), ('exact', B)):
    spot = {k: [] for k in SPOTS}
    par = []
    for _, y, x in cand[:NT]:
        for ch in range(3):
            t = M[y:y + T, x:x + T, ch].astype(np.float64)
            P = np.abs(np.fft.fft2((t - t.mean()) * HANN)) ** 2
            ref = P[REF].mean()
            for k, (iy, ix) in SPOTS.items():
                ys = [(iy + d) % T for d in (-1, 0, 1)]
                xs = [(ix + d) % T for d in (-1, 0, 1)]
                spot[k].append(P[np.ix_(ys, xs)].mean() / ref)
            m = [t[py::2, px::2].mean() for py in (0, 1) for px in (0, 1)]
            sd = (t - np.roll(t, 1, 1)).std() / np.sqrt(2)
            par.append((max(m) - min(m)) / (sd / 64.0))       # in units of the parity mean's own noise (64^2 px each... )
    print('%-8s Nyquist-spot power over the 0.40-0.48 ring, median (95th pct): %s | parity level spread over its noise: median %.2f, 95th %.2f' % (
        name, '  '.join('%s %.2f (%.2f)' % (k, np.median(v), np.percentile(v, 95)) for k, v in spot.items()),
        np.median(par), np.percentile(par, 95)))
