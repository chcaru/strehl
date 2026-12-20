"""qf-depthwin: the level of dim flat boxes in several masters, each registered to the first per box by phase
correlation of log green over a 512 px square about the box (a render that solved its own alignment can differ in
scale as well as position, so one global shift misplaces boxes far from where it was measured).

    python -I level17.py <ref master> <master> [...]

Per master and box: the median green and the median luma, and the box mean of luma after a 9 px running mean
(a coarse level that ignores texture and noise).
"""
import importlib.util
import sys

import numpy as np
import tifffile

spec = importlib.util.spec_from_file_location('wm', 'C:/strehl-scratch/impl/qf-depthwin2/scripts/window-measure.py')
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
BOXES = {'edge': (5500, 4760, 80, 230), 'flat1': (4080, 5320, 80, 230), 'flat2': (6400, 4040, 80, 230),
         'flat3': (3880, 5120, 80, 230), 'flat4': (3520, 4400, 80, 230)}
REG = (4600, 4300, 1300, 1000)


def shift(ref, m, reg):
    x, y, w, h = reg
    a = np.log(np.maximum(np.asarray(ref[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    b = np.log(np.maximum(np.asarray(m[y:y + h, x:x + w, 1]).astype(np.float64), 1e-4))
    a -= a.mean()
    b -= b.mean()
    win = np.outer(np.hanning(h), np.hanning(w))
    fa, fb = np.fft.fft2(a * win), np.fft.fft2(b * win)
    r = fb * np.conj(fa)
    c = np.real(np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)))
    iy, ix = np.unravel_index(np.argmax(c), c.shape)
    return (int(ix if ix < w // 2 else ix - w), int(iy if iy < h // 2 else iy - h), float(c.max()))


ref = tifffile.memmap(sys.argv[1], mode='r')
for p in sys.argv[1:]:
    m = tifffile.memmap(p, mode='r')
    parts = []
    for name, (x, y, w, h) in BOXES.items():
        cx, cy = x + w // 2, y + h // 2
        dx, dy, pk = shift(ref, m, (cx - 256, cy - 256, 512, 512))
        a = np.asarray(m[y + dy:y + dy + h, x + dx:x + dx + w]).astype(np.float32)
        parts.append('%s (%+d,%+d %.2f) G %.4f Y %.4f' % (name, dx, dy, pk, np.median(a[..., 1]),
                                                           np.median(a @ LUMA)))
    print('%s: %s' % (p, ' | '.join(parts)))
