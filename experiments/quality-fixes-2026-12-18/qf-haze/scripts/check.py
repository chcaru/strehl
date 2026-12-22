"""Does the replay give back the device's own finish on the crop, and inside which margin?

    python check.py <pass>
Compared on green, the mean of the four sites, before the clamp in the replay: only where no site of the device's result lies on its
range over the planes (a pixel on the range was clamped, and there the replay must lie outside or on it: counted apart). The
difference is given in DN by distance from the crop's border. The input that must fail: the same replay with one level's weights
moved by one plane.
"""
import sys

import numpy as np
import torch

import fold as F

pas = int(sys.argv[1])
for r in range(len(F.RECTS)):
    S = F.Stack(r, pas, gaussians=False)
    print('rect', r, F.RECTS[r], 'planes', S.n, 'p', S.p, flush=True)
    dev = F.finish(r)
    got = S.running(S.bands())[0]
    sl = F.SLOTS['g']
    on = ((dev[sl] <= S.site_lo[sl]) | (dev[sl] >= S.site_hi[sl])).any(0)
    d = (got - F.quad(dev)).abs()
    h, w = d.shape
    x, y = F.RECTS[r][:2]
    yy, xx = torch.meshgrid(torch.arange(h), torch.arange(w), indexing='ij')
    m = torch.minimum(xx, w - 1 - xx)                           # a side that is the picture's own edge does not count
    if y > 0:
        m = torch.minimum(m, yy)
    if y + h < 3168:
        m = torch.minimum(m, h - 1 - yy)
    print('  on the range (clamped): %.2f %%' % (100 * on.float().mean()))
    for a, b in ((0, 32), (32, 64), (64, 128), (128, 192), (192, 256), (256, 384), (384, 999)):
        q = (m >= a) & (m < b) & ~on
        if q.any():
            v = d[q].numpy()
            print('  %3d to %3d px from the border: median %.4f, 99 %% %.4f, 99.99 %% %.3f, most %.3f DN; light median %.1f' % (
                a, b, np.median(v), np.percentile(v, 99), np.percentile(v, 99.99), v.max(), F.quad(dev)[q].median()))
    q = (m >= 256)
    below = got - S.site_lo[sl].mean(0)
    lowq = (dev[sl] <= S.site_lo[sl]).all(0) & q
    print('  all four green sites on the low bound: %.2f %% of the inner part; the replay is under the bound there in %.1f %%, median %.1f DN' % (
        100 * lowq.sum() / q.sum(), 100 * (below[lowq] < .01).float().mean(), below[lowq].median()))
    if r == 0:
        W = [w.roll(1, 0) if k == 3 else w for k, w in enumerate(S.W)]
        v = (S.running(S.bands(W=W))[0] - F.quad(dev)).abs()[q & ~on].numpy()
        print('  must fail, level 3 one plane off: median %.4f, 99 %% %.3f DN' % (np.median(v), np.percentile(v, 99)))
