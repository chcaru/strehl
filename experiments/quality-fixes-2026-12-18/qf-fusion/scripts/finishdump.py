"""qf-fusion: read the finish dumps (STREHL_QF_FINISH_DUMP) of one or more renders.

    python -I finishdump.py <dump dir> <call> <box x0 y0 w h in master px> [<dump dir> <call> ...]

The dump holds the twelve site planes of the region (level-0 plane coordinates; a site plane's pixel (X, Y)
with site (dx, dy) is the master's pixel (2X + dx, 2Y + dy)). Slots (pyramid.rs SITE_LIFT_SLOTS, site order
(0,0), (1,0), (0,1), (1,1)): red 0 6 8 10, green 4 1 2 11, blue 5 7 9 3. Values are camera-native DN above
black, before the colour matrix.

Printed per render, inside the box: the green speckle count (the review's rule on camera green: over 1.5 x its
7 x 7 median and over 1.3 x the larger of red and blue; the 0.02 floor is applied to green / white, white the
level the master calls 1.0, read from the meta's `white` or taken as 15871 DN); where speckle pixels and the
other pixels sit against the hull (at lo, at hi, inside); the share of pixels the clamp moved and by how much;
per level, the green contribution's mean and spread over the box (the selected merge and the frames' plain
mean); the pre-clamp green against the hull.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

SLOTS = {'r': [0, 6, 8, 10], 'g': [4, 1, 2, 11], 'b': [5, 7, 9, 3]}
SITES = [(0, 0), (1, 0), (0, 1), (1, 1)]


def mosaic(planes, ch):
    """Full-resolution image of one colour from its four site planes, [..., h, w] -> [..., 2h, 2w]."""
    sl = SLOTS[ch]
    h, w = planes.shape[-2:]
    out = np.zeros(planes.shape[:-3] + (2 * h, 2 * w), np.float32)
    for s, (dx, dy) in zip(sl, SITES):
        out[..., dy::2, dx::2] = planes[..., s, :, :]
    return out


def load(d, call):
    d = pathlib.Path(d)
    meta = json.loads((d / ('f%d-meta.json' % call)).read_text())
    arr = {n: np.load(d / ('f%d-%s.npy' % (call, n))) for n in
           ('pre', 'post', 'lo', 'hi', 'contrib', 'mean_contrib', 'blend') if (d / ('f%d-%s.npy' % (call, n))).exists()}
    return meta, arr


def main():
    args = sys.argv[1:]
    while args:
        d, call = args[0], int(args[1])
        bx, by, bw, bh = (int(v) for v in args[2:6])
        args = args[6:]
        meta, a = load(d, call)
        x0, y0 = meta['roi'][0] * 2, meta['roi'][1] * 2
        sx, sy = bx - x0, by - y0
        sel = (slice(sy, sy + bh), slice(sx, sx + bw))
        white = meta.get('white', 15871.0)
        img = {k: {c: mosaic(a[k], c) for c in 'rgb'} for k in ('pre', 'post', 'lo', 'hi')}
        g = img['post']['g']
        pad = 4
        selp = (slice(sy - pad, sy + bh + pad), slice(sx - pad, sx + bw + pad))
        gp = g[selp]
        med = ndi.median_filter(gp, 7)
        sp = (gp > 1.5 * med) & (gp > 0.02 * white) & (gp > 1.3 * np.maximum(img['post']['r'][selp],
                                                                           img['post']['b'][selp]))
        sp = sp[pad:-pad, pad:-pad]
        pre, lo, hi, post = (img[k]['g'][sel] for k in ('pre', 'lo', 'hi', 'post'))
        tol = 1e-3 * white
        at_lo = np.abs(post - lo) <= tol
        at_hi = (np.abs(post - hi) <= tol) & ~at_lo
        below = pre < lo - tol
        above = pre > hi + tol
        print('== %s call %d (frames %d, lift %s) box (%d,%d %dx%d) master px' % (
            d, call, meta['frames'], meta['lift'], bx, by, bw, bh))
        print('  green speckle per 10 000 px: %.1f (%d px)' % (1e4 * sp.mean(), sp.sum()))
        for name, m in (('speckle', sp), ('other', ~sp)):
            n = max(m.sum(), 1)
            print('  %-8s px %6d: pre under lo %.3f, pre over hi %.3f; post at lo %.3f, at hi %.3f; '
                  'post/white median %.4f' % (name, m.sum(), (below & m).sum() / n, (above & m).sum() / n,
                                               (at_lo & m).sum() / n, (at_hi & m).sum() / n,
                                               np.median(post[m]) / white if m.any() else np.nan))
        print('  green / white over the box: pre median %.4f p5 %.4f p95 %.4f | lo median %.4f | hi median %.4f '
              'p95 %.4f | post median %.4f' % tuple(v / white for v in (
                  np.median(pre), np.percentile(pre, 5), np.percentile(pre, 95), np.median(lo), np.median(hi),
                  np.percentile(hi, 95), np.median(post))))
        for key in ('contrib', 'mean_contrib'):
            if key not in a:
                continue
            c = mosaic(a[key], 'g')  # [levels, 2h, 2w]
            row = []
            for k in range(c.shape[0]):
                v = c[k][sel] / white
                row.append('L%d %+.4f(%.4f)' % (k, v.mean(), v.std()))
            print('  %-12s per level, green / white mean(sd): %s' % (key, ' '.join(row)))
            tot = c.sum(0)[sel]
            if key == 'contrib':
                print('  sum of levels vs pre: max |diff| / white %.2e' % (np.abs(tot - pre).max() / white))
        if 'blend' in a:
            b = a['blend'][:, sy // 2:(sy + bh) // 2, sx // 2:(sx + bw) // 2]
            print('  ensemble blend per level (mean over box): %s' % ' '.join('%.2f' % b[k].mean()
                                                                              for k in range(b.shape[0])))


if __name__ == '__main__':
    main()
