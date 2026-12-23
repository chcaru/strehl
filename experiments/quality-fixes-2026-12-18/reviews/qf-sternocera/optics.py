"""Question 1, without the program: how fast does detail fall with distance from focus?   python optics.py OUT.npz

Pass B, every plane, its four shots put together as measured greens (each photosite of the picture has green in two of the four shots; no demosaic, no fold, no alignment). In tiles of 64 px the energy
of the three bands of dose.py, its noise taken off (the same bands of half the difference of the two greens). OUT: energy[plane, row, column, band] and noise the same."""
import sys

import numpy as np
from scipy import fft

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

hs.ROOT = __import__('pathlib').Path('C:/strehl-scratch/impl/qf-review-sternocera')
hs.TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
CAP = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798032169768-651'
g = [x for x in hs.groups(CAP) if x['tier'] == 'base']
yy, xx = np.mgrid[0:hs.H, 0:hs.W]
isg = (xx + yy) % 2 == 1
s = 64
H, W = hs.H // s, hs.W // s
win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
f = np.fft.fftfreq(s)
r = np.hypot(f[:, None], np.fft.rfftfreq(s)[None])
B = np.array([(r >= a) & (r < b) for a, b in ((.10, .18), (.18, .28), (.28, .40))])
E, N = np.zeros((2, len(g), H, W, 3), np.float32)


def bands(v):
    t = v[:H * s, :W * s].reshape(H, s, W, s).swapaxes(1, 2)
    p = np.abs(fft.rfft2((t - t.mean((2, 3), keepdims=True)) * win, workers=8)) ** 2
    return np.stack([p[..., b].sum(-1) for b in B], -1)


it = hs.frames(CAP, [n for x in g for n in x['files']], workers=5)
for p in range(len(g)):
    a, b = np.zeros((2, hs.H, hs.W), np.float32)
    first = np.ones((hs.H, hs.W), bool)
    for m in range(4):
        sy, sx = hs.SEQ[m]          # member m's photosite q sees what member 0's site q + s sees
        v = np.roll(next(it), (sy, sx), (0, 1))
        k = np.roll(isg, (sy, sx), (0, 1))
        a[k & first] = v[k & first]
        b[k & ~first] = v[k & ~first]
        first &= ~k
    E[p], N[p] = bands((a + b) / 2), bands((a - b) / 2)
    if p % 20 == 0:
        print(p, 'median share of noise in the finest band %.2f' % np.median(N[p, ..., 2] / E[p, ..., 2]), flush=True)
np.savez_compressed(sys.argv[1], E=E, N=N)
