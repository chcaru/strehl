"""Where does the training loss fall? The held-out loss, recomputed from a saved output, split by frequency.

  python lossdiag.py <name> [est.npy]

On the TEST blocks, per channel and over the pixels outside the guard: mean of ((z - y) / s)^2 against
((x - y) / s)^2 (s = the pixel's noise sd from the input's level), for the whole spectrum and for the parts
under 0.06, 0.06-0.15 (B1), 0.15-0.30 (B2), 0.30-0.50 (B3) and over 0.50 cy/px (the corners of the square).
"""
import sys

import numpy as np
import torch

import lib

n = sys.argv[1]
O = 'C:/strehl-scratch/frontier/learned/out/'
W = 'C:/strehl-scratch/frontier/learned/work/'
x, y = lib.to_t(lib.load(O + n + '-fold-odd/master.tiff')), lib.to_t(lib.load(O + n + '-fold-even/master.tiff'))
z = np.load(sys.argv[2] if len(sys.argv) > 2 else W + n + '-den-cnn-odd.npy', mmap_mode='r')
d = lib.highpass_diff(x, y)
k, r = lib.noise_model(x, y, d=d)
g = lib.mismatch(x, y, lib.noise_map(x, y, d=d, r=r), d=d, grow=lib.GUARD)
del d
s = lib.sd_from(x, k, r)
del k
_, te = lib.blocks(x.shape[1:])
N = lib.BLOCK
f = torch.fft.fftfreq(N, device=x.device)
fr = torch.hypot(f[:, None], f[None, :])
parts = [('all', fr >= 0), ('< 0.06', fr < 0.06), ('B1', (fr >= 0.06) & (fr < 0.15)), ('B2', (fr >= 0.15) & (fr < 0.30)),
         ('B3', (fr >= 0.30) & (fr < 0.50)), ('> 0.50', fr >= 0.50)]
acc = {p: np.zeros((2, 3)) for p, _ in parts}
cnt = 0.0
for y0, x0 in te:
    sl = (slice(None), slice(y0, y0 + N), slice(x0, x0 + N))
    zz = lib.to_t(np.asarray(z[y0:y0 + N, x0:x0 + N], dtype=np.float32))
    w = (1 - g[sl[1:]])
    ez, ex = (zz - y[sl]) / s[sl], (x[sl] - y[sl]) / s[sl]
    Fz, Fx = torch.fft.fft2(ez.double()), torch.fft.fft2(ex.double())
    for p, m in parts:
        bz, bx = torch.fft.ifft2(Fz * m).real, torch.fft.ifft2(Fx * m).real
        acc[p][0] += (w * bz * bz).sum((1, 2)).cpu().numpy()
        acc[p][1] += (w * bx * bx).sum((1, 2)).cpu().numpy()
    cnt += float(w.sum())
print('%s: unguarded share of the test blocks %.1f %%' % (n, 100 * cnt / (len(te) * N * N)))
print('part     | input R G B (mean squared difference from the other half, noise units) | output R G B | output / input')
for p, _ in parts:
    a = acc[p] / cnt
    print('%-8s | %.3f %.3f %.3f | %.3f %.3f %.3f | %.3f %.3f %.3f' % (p, *a[1], *a[0], *(a[0] / a[1])))
