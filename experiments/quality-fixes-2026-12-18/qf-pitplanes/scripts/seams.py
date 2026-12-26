"""The edge of the mask at the merge, by the bench's `seam`: with the soft mask, with a hard one, and with a planted patch 8 % brighter (must fail). Reference: the range fold itself, the change made everywhere."""
from common import *
import folds
R = {}
for n in ('six', 'left', 'top'):
    w = folds.inner(n); O = D / n; cure = np.load(O / 'cure.npy', mmap_mode='r')
    for p in folds.pits(n):
        s = f"{p['x']}-{p['y']}"; z = np.load(D / f'mask-{n}-{s}.npz'); c, m = folds.cut(w, cure, p), np.load(O / f'{s}-mine.npy'); h = z['hard'].astype('f4')
        for k, a in (('soft', z['soft']), ('hard', h), ('planted', None)):
            light = c * (1 - a[..., None]) + m * a[..., None] if a is not None else m * (1 + .08 * h[..., None])
            q = bench.sys.modules['bench.measure'].seam(light, h if a is None else a, m)
            if len(np.atleast_1d(q.step)): R.setdefault(k, []).append((np.median(q.step), np.median(q.beside), np.percentile(q.step, 90), len(q.step), q.dropped))
        t = z['soft']; ring = (t > .15) & (t < .85); lo = lambda a: blur(np.ascontiguousarray(a[..., 1], 'f4'), 4.); d = np.abs(lo(m) - lo(c))[ring] / np.maximum(lo(c)[ring], 5); R.setdefault('light', []).append((np.median(d), np.percentile(d, 90)))
for k, v in R.items(): v = np.array(v); print(k, len(v), 'pits; middles:', np.round(np.median(v, 0), 3), 'worst:', np.round(v.max(0), 3))
print('soft, soft beside, soft 1 in 10, pieces judged, pieces left out for a glint. light: how far the two folds\' smooth light (blur 4 px) lie apart along the ring, middle and 1 in 10')
