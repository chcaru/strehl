"""Is it there in the captured light? One crop from the finished window, from the evened one, and from single planes of
the tap, each through the same matrix; the single planes share one exposure.

    python -B single.py <control master.tiff> <out.png> <EV of the windows> <EV of the planes> <x,y,w,h> <plane,plane,...>
With `find` for the planes it prints, for every plane, the fine detail inside the crop (a flat plane gives noise only).
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import window as W

master, out, ev, evp, crop, planes = sys.argv[1:]
x, y, w, h = map(int, crop.split(','))
N = 131
tap = np.memmap('G:/strehl-work/tb3-engine-ports/tap.f32', '<f4', 'r', shape=(N, 12, W.H, W.W))
r0, r1, c0, c1 = x // 2, (x + w) // 2, (2 * W.W - y - h) // 2, (2 * W.W - y) // 2


def one(k):
    p = np.asarray(tap[k, :, r0:r1, c0:c1])
    o = np.empty((p.shape[1] * 2, p.shape[2] * 2, 3), 'f4')
    for s, c in enumerate(W.SITES):
        for j in range(3):
            o[s >> 1::2, s & 1::2, j] = p[c[j]]
    return o


if planes == 'find':
    for k in range(N):
        g = one(k)[..., 1]
        d = g - gaussian_filter(g, 3)
        print(k, 'light %.0f DN, fine detail %.1f DN' % (np.median(g), np.median(np.abs(d))))
    sys.exit()
M = W.matrix(master)


def show(o, e):
    z = np.maximum(o @ M, 0) * 2.0 ** e
    z = z / (1 + z)
    z = np.where(z < .0031308, 12.92 * z, 1.055 * np.maximum(z, 1e-9) ** (1 / 2.4) - .055)
    return np.rot90((np.clip(z, 0, 1) * 255).astype('u1'))


full = lambda a: W.rgb(a)[2 * r0:2 * r1, 2 * c0:2 * c1]
row = [show(full(a), float(ev)) for a in ('none', 'even-after', 'even')] + [show(one(int(k)), float(evp)) for k in planes.split(',')]
bar = np.full((row[0].shape[0], 10, 3), 70, 'u1')
Image.fromarray(np.hstack([v for r in row for v in (r, bar)][:-1])).save(out)
