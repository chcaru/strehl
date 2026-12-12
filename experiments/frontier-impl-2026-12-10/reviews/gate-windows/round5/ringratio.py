"""Ring power of B over A on the most detailed tiles (ranked on the mean of both masters, level 2-80 % of the 99.9th
percentile, no sample over 0.95 of the maximum), and on the flattest tiles (the noise control), per channel, median.
Power, not noise-subtracted: on detailed tiles at this signal level detail dominates; the flat tiles say how much of a
change is noise.

  python ringratio.py <A master> <B master>
"""
import sys

import numpy as np
import tifffile

RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
T = 256
f = np.fft.fftfreq(T)
FR = np.hypot(f[:, None], f[None, :])
H = np.hanning(T)[:, None] * np.hanning(T)[None, :]
A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
la = np.asarray(A[..., :3], np.float32).mean(2)
lb = np.asarray(B[..., :3], np.float32).mean(2)
lum = 0.5 * (la + lb)
top = np.percentile(lum, 99.9)
mx = max(float(np.asarray(A[::4, ::4, :3]).max()), 1e-9)
h, w = lum.shape
cand = []
for y in range(64, h - T - 64, 192):
    for x in range(64, w - T - 64, 192):
        t = lum[y:y + T, x:x + T]
        lvl = float(t.mean())
        if not (0.02 * top <= lvl <= 0.8 * top) or float(np.asarray(A[y:y + T, x:x + T, :3]).max()) > 0.95 * mx:
            continue
        hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        cand.append(((hp ** 2).mean() / lvl, y, x))
cand.sort()


def rp(M, y, x, c):
    t = np.asarray(M[y:y + T, x:x + T, c], np.float64)
    P = np.abs(np.fft.fft2((t - t.mean()) * H)) ** 2
    return np.array([P[(FR >= lo) & (FR < hi)].sum() for lo, hi in RINGS])


for name, sel in (('detailed (60)', cand[-60:]), ('flat (60)', cand[:60])):
    print(name)
    for c, ch in enumerate('RGB'):
        r = np.median([rp(B, y, x, c) / rp(A, y, x, c) for _, y, x in sel], 0)
        print('  %s power B/A %s' % (ch, ' / '.join('%.3f' % v for v in r)))
