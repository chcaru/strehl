"""Period-2 peak against its spectral neighbours, so that a softer render cannot pass for a removed zipper.

  python -I zippeak.py <x> <y> <size> <master.tiff> [...]      python -I zippeak.py --control

Green of a linear master (BT.709 float), cube-root coded (closer to how the eye weighs it), minus its 3x3
mean. Along x: each row's |FFT|^2 (Hann window), averaged over rows; the peak is the power at 0.5 cycles/px
and the neighbours are the median power over 0.38-0.47 cycles/px. Along y likewise on columns. A broadband
texture reads about 1 whatever its sharpness; a column (x) or row (y) alternation reads far above 1.
The lane's indicator (power at 0.5 over the whole spectrum's median) falls when a render is merely softer;
this one should not (control 2).
"""
import sys

import numpy as np
from scipy import ndimage as ndi


def peak(g):
    v = np.cbrt(np.maximum(g, 0))
    hp = v - ndi.uniform_filter(v, 3)
    out = []
    for axis in (1, 0):
        n = hp.shape[axis]
        win = np.hanning(n)
        f = np.abs(np.fft.rfft(hp * (win[None, :] if axis == 1 else win[:, None]), axis=axis)) ** 2
        p = f.mean(axis=0 if axis == 1 else 1)
        freqs = np.fft.rfftfreq(n)
        nb = p[(freqs >= 0.38) & (freqs <= 0.47)]
        out.append(p[-1] / max(np.median(nb), 1e-30))
    return out


if sys.argv[1] == '--control':
    rng = np.random.default_rng(3)
    tex = ndi.gaussian_filter(rng.random((96, 96)), 0.8) * 0.4 + 0.3
    print('control 1 texture alone: x %.2f y %.2f' % tuple(peak(tex)))
    z = tex.copy()
    z[:, ::2] *= 1.01
    print('control 1 texture + 1 %% column alternation: x %.2f y %.2f' % tuple(peak(z)))
    zb = ndi.gaussian_filter(z, 0.6)
    print('control 2 the same blurred (sigma 0.6): x %.2f y %.2f  (alternation still read)' % tuple(peak(zb)))
    tb = ndi.gaussian_filter(tex, 0.6)
    print('control 2 texture alone blurred (sigma 0.6): x %.2f y %.2f  (a blur alone does not make a peak)'
          % tuple(peak(tb)))
    sys.exit()
import tifffile  # noqa: E402

x, y, s = (int(v) for v in sys.argv[1:4])
for p in sys.argv[4:]:
    g = np.asarray(tifffile.memmap(p)[y:y + s, x:x + s, 1]).astype(np.float64)
    print('%s box (%d,%d) %d px: period-2 peak over neighbours x %.2f y %.2f' % ((p, x, y, s) + tuple(peak(g))))
