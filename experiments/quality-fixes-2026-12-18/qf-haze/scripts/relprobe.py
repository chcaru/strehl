"""Arm iii's cue on level 3's grid (haze-replay HAZE_SAVE=<ev folder>): how far the greatest fine evidence of all planes stands over the noise floor (2 units), and what
share of it the far planes hold, by class of block.

    python relprobe.py
"""
import numpy as np

import blocks as B
import fold as F
from scipy.ndimage import uniform_filter  # noqa: F401

E = 'C:/strehl-scratch/impl/qf-haze/ev/'
q = lambda v: ' '.join('%.2f' % x for x in np.percentile(v, (5, 25, 50, 75, 95)))  # noqa: E731
print('5, 25, 50, 75, 95 %')
for r in range(3):
    _, _, w, h = F.RECTS[r]
    R = B.Rect(r)
    a = np.stack([np.fromfile(E + 'ev%d-%03d.f32' % (r, j), np.float32).reshape(-(-h // 8), -(-w // 8)) for j in range(107)])
    bh, bw = R.k.shape
    a = a[:, :2 * bh, :2 * bw].reshape(107, bh, 2, bw, 2).mean((2, 4))
    m = a.max(0)
    k = a.argmax(0)
    on = B.K.animal(B.z['L'])[R.s]
    in_ = np.zeros_like(on)
    in_[(12 if F.RECTS[r][1] else 0):-12, 12:-12] = 1
    for n, c in (('lost', R.lost), ('held dark', R.held), ('animal', on & in_), ('ground', ~on & in_)):
        if not c.sum():
            continue
        s = np.take_along_axis(a, R.k[None].astype(int), 0)[0]
        far = np.abs(np.arange(107)[:, None, None] - R.k) > 30
        print('r%d %-9s %5d | greatest over the floor %s | the texture plane\'s part of it %s | the best plane over 30 away %s | its distance from the texture plane %s' % (
            r, n, c.sum(), q(m[c] / 2), q((s / m)[c]), q((np.where(far, a, 0).max(0) / m)[c]), q(np.abs(k - R.k)[c])))
