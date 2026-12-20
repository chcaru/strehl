"""qf-review-depthwin, the veil prototype's review: how much of a pair's change survives at the owner's Web size.

    python -I vsweb.py <today master> <arm master> [label]

A display stand-in, not the owner's develop: luma reduced by 4 x 4 box means (0.25 of master px; the Web export
is 0.268), v = (luma / W) ** (1 / 2.2), W = today's 99.9th percentile. Counts Web pixels whose |v_arm - v_today|
exceeds 0.004, 0.01 and 0.02 (about 1, 2.5 and 5 eight-bit codes), and the largest connected area over 0.01
(8-connected, Web px), with its place in master px. Fooled by: the stand-in tone (the owner's develop lifts or
crushes shadows differently), and by area: a change spread thinly reads small here.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
t = tifffile.memmap(sys.argv[1], mode='r')
a = tifffile.memmap(sys.argv[2], mode='r')
lab = sys.argv[3] if len(sys.argv) > 3 else sys.argv[2]
H, W = t.shape[0] // 4 * 4, t.shape[1] // 4 * 4
white = float(np.percentile(np.asarray(t[::8, ::8, :3], np.float32) @ LUMA, 99.9))
vt = np.zeros((H // 4, W // 4), np.float32)
va = np.zeros_like(vt)
for y in range(0, H, 512):
    for src, dst in ((t, vt), (a, va)):
        lum = np.asarray(src[y:y + 512, :W, :3], np.float32) @ LUMA
        h = lum.shape[0] // 4 * 4
        dst[y // 4:(y + h) // 4] = lum[:h].reshape(h // 4, 4, W // 4, 4).mean(axis=(1, 3))
d = np.clip(va / white, 0, None) ** (1 / 2.2) - np.clip(vt / white, 0, None) ** (1 / 2.2)
out = [lab, 'Web px %d x %d' % (W // 4, H // 4)]
for th in (0.004, 0.01, 0.02):
    out.append('|dv| > %.3f: %d px' % (th, int((np.abs(d) > th).sum())))
lbl, n = ndi.label(np.abs(d) > 0.01, np.ones((3, 3)))
if n:
    sizes = ndi.sum(np.ones_like(d), lbl, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    ys, xs = np.nonzero(lbl == k)
    out.append('largest area over 0.01: %d Web px at master x %d..%d, y %d..%d (mean dv %+.4f)'
               % (int(sizes[k - 1]), xs.min() * 4, xs.max() * 4, ys.min() * 4, ys.max() * 4,
                  float(d[lbl == k].mean())))
out.append('min dv %+.4f, max dv %+.4f' % (float(d.min()), float(d.max())))
print('; '.join(out))
