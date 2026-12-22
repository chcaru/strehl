"""How much added noise an arm lets through: the arm with haze-replay's HAZE_NOISE less the arm without, green, over the default's.

    python noise.py <rect> <name> [...]        arms/r<rect>-<name>.f32 and arms/n<rect>-<name>.f32; the first is the reference
rms in the band under 3 px and in 3 to 9 px, over held dark blocks, lost blocks and the dimmest tenth of the held ones. Includes a change of choice caused by the
noise. Fooled by: a blurred arm would look quiet (read with the texture measure).
"""
import sys

import numpy as np
from scipy.ndimage import uniform_filter

import blocks as B
import fold as F

r = int(sys.argv[1])
R = B.Rect(r)
_, _, w, h = F.RECTS[r]
ld = lambda p, n: np.fromfile('C:/strehl-scratch/impl/qf-haze/arms/%s%d-%s.f32' % (p, r, n), np.float32).reshape(12, h, w)[F.SLOTS['g']].mean(0)  # noqa: E731
bl = lambda v: v[:R.k.shape[0] * 16, :R.k.shape[1] * 16].reshape(R.k.shape[0], 16, R.k.shape[1], 16).mean((1, 3))  # noqa: E731
base = None
for n in sys.argv[2:]:
    a = ld('r', n)
    d = ld('n', n) - a
    f, m = d - uniform_filter(d, 3), uniform_filter(d, 3) - uniform_filter(d, 9)
    li = bl(a)
    if base is None:
        g = {'held, dark': R.held, 'its dimmest tenth': R.held & (li < np.percentile(li[R.held], 10)), 'lost': R.lost}
    v = {k: [np.sqrt(np.median(bl(q ** 2)[z])) for q in (f, m)] for k, z in g.items()}
    base = base or v
    print('%-12s' % n, ' | '.join('%s: fine %.2f DN (%.2f of default), mid %.2f (%.2f)' % (k, x[0], x[0] / base[k][0], x[1], x[1] / base[k][1]) for k, x in v.items()))
