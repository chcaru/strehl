"""qf-depthwin2: median luma of boxes in several masters, each registered to the first per box by phase
correlation of log green over a 512 px square about the box (masters of other framings), read only.

    python -I boxlevel.py <ref master> <master> [...] -- name=x,y,w,h [...]
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def shift(ref, m, x, y, w, h):
    a = np.log(np.maximum(np.asarray(ref[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(h), np.hanning(w))
    r = np.fft.fft2(b * win) * np.conj(np.fft.fft2(a * win))
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return int(ix if ix < w // 2 else ix - w), int(iy if iy < h // 2 else iy - h), float(c.max())


k = sys.argv.index('--')
paths, boxes = sys.argv[1:k], sys.argv[k + 1:]
ref = tifffile.memmap(paths[0], mode='r')
for p in paths:
    m = tifffile.memmap(p, mode='r')
    parts = []
    for spec in boxes:
        name, v = spec.split('=')
        x, y, w, h = (int(t) for t in v.split(','))
        cx, cy = x + w // 2, y + h // 2
        dx, dy, pk = (0, 0, 1.0) if p == paths[0] else shift(ref, m, cx - 256, cy - 256, 512, 512)
        a = np.asarray(m[y + dy:y + dy + h, x + dx:x + dx + w]).astype(np.float32) @ LUMA
        parts.append('%s (%+d,%+d %.2f) median %.4f mean %.4f' % (name, dx, dy, pk, np.median(a), a.mean()))
    print('%s: %s' % (p, ' | '.join(parts)))
