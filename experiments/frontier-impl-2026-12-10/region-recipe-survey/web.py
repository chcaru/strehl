"""Region-recipe survey: the detail place at the owner's Web size (long edge 2546 px).

  python -I web.py <rr out dir> <y> <x>

Both developed pictures (the owner's edits, SDR) reduced to a long edge of 2546 px with PIL's Lanczos (the Web
preset's filter is Mitchell, and it then sharpens by 0.5 at 0.8 px, threshold 0.016; neither is applied here, so this
is the resize alone). In the detail window mapped to that size (384 px at full size becomes about 103 px), the green
channel's power in 0.15-0.30 and 0.30-0.45 cycles/px of the reduced picture, first over asis. A control: the asis
picture against itself reads 1.
"""
import sys

import numpy as np
import tifffile
from PIL import Image

LONG = 2546


def reduced(path):
    a = tifffile.imread(path).astype(np.float32) / 65535.0
    h, w = a.shape[:2]
    s = LONG / max(h, w)
    size = (round(w * s), round(h * s))
    chans = [np.asarray(Image.fromarray(a[..., c]).resize(size, Image.LANCZOS)) for c in range(3)]
    return np.stack(chans, -1), s


def bands(t):
    n = t.shape[0]
    f = np.fft.fftfreq(n)
    fr = np.hypot(f[:, None], f[None, :])
    win = np.outer(np.hanning(n), np.hanning(n))
    p = np.abs(np.fft.fft2((t - t.mean()) * win)) ** 2
    return float(p[(fr >= 0.15) & (fr < 0.30)].sum()), float(p[(fr >= 0.30) & (fr < 0.45)].sum())


def main(out, y, x):
    a, s = reduced(out + '/asis/developed.tiff')
    b, _ = reduced(out + '/first/developed.tiff')
    n = round(384 * s)
    yy, xx = round(int(y) * s), round(int(x) * s)
    pa = bands(a[yy:yy + n, xx:xx + n, 1])
    pb = bands(b[yy:yy + n, xx:xx + n, 1])
    print('Web size: scale %.4f, window %d px at (%d, %d)' % (s, n, yy, xx))
    print('first over asis, green power: 0.15-0.30 %.3f, 0.30-0.45 %.3f' % (pb[0] / pa[0], pb[1] / pa[1]))
    print('control, asis over itself: %.3f' % (pa[0] / pa[0]))


if __name__ == '__main__':
    main(*sys.argv[1:4])
