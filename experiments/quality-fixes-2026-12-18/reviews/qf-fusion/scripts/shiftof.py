"""qf-review-fusion: integer shift of a master against a reference over a region (phase correlation of log green).

    python -I shiftof.py <ref> <master> <x> <y> <w> <h>
"""
import sys

import numpy as np
import tifffile

ref, m = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3])
x, y, w, h = (int(v) for v in sys.argv[3:7])
a = np.log(np.maximum(np.asarray(ref[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
b = np.log(np.maximum(np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
win = np.outer(np.hanning(h), np.hanning(w))
fa, fb = np.fft.fft2((a - a.mean()) * win), np.fft.fft2((b - b.mean()) * win)
r = fb * np.conj(fa)
c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
iy, ix = np.unravel_index(np.argmax(c), c.shape)
dy = iy if iy < h // 2 else iy - h
dx = ix if ix < w // 2 else ix - w
print('%d %d %.3f' % (dx, dy, c.max()))
