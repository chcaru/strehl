"""How much of the grain that single planes hold is still in the masters.

    python -B kept.py [half]
The grain is read as contrast in a fine band (Gaussian 0.8 px less Gaussian 3 px, over the 3 px mean), green, on the calm pixels round the place (3 px mean
under twice its median). Two planes A and B are separate exposures, so their covariance holds scene and no noise. Kept = cov(master, A) / cov(B, A): 1 when the master
holds what a single plane holds, 0 when it holds none of it, over 1 when it is sharpened. A is always a plane beside the best, never the best itself.
Controls that must read near 0: 'moved' (the master moved by 9 px); 'far' (correlation of A with a plane 24 away). A step edge can add to a covariance, so the number is
read with the crops. Best plane = the largest covariance with its neighbour, found by this script over the planes read.
"""
import sys

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import look
import raws
from raws import G, PLACES, Stack
from sheet import plane_green

half = int(sys.argv[1]) if len(sys.argv) > 1 else 24
PAD = 12


def band(v):
    lo = gaussian_filter(v, 3)
    return (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6)


def cov(a, b, m):
    a, b = a[m], b[m]
    return float(((a - a.mean()) * (b - b.mean())).mean())


print('place  best pair  pixels  grain %   r(A,B)  r(A,far)   kept ' + ' ' * 14 + 'moved')
for a, arms in (('cy', ('ci', 'cr', 'cf')), ('be', ('bi', 'bf'))):
    S = Stack(a)
    have = {p.stem for p in (G / 'raw' / a).glob('f*.npz')}
    ps = [i for i in range(len(S.G)) if 'f%06d' % S.files(i, [1])[0][1] in have]
    for place, q in PLACES[a].items():
        H = half + PAD
        v = {i: plane_green(S, a, i, place, H).astype(np.float64) for i in ps}
        inner = np.zeros((2 * H, 2 * H), bool)
        inner[PAD:-PAD, PAD:-PAD] = True
        w = {i: band(x) for i, x in v.items()}
        pairs = [(i, i + 1) for i in ps if i + 1 in v]

        def mask(i):
            lo = gaussian_filter(v[i], 3)
            return inner & ~binary_dilation(lo > 2 * np.median(lo[inner]), iterations=4)
        A, B = max(pairs, key=lambda t: cov(w[t[0]], w[t[1]], mask(t[0])))
        m = mask(A)
        c = cov(w[A], w[B], m)
        far = min(ps, key=lambda i: abs(abs(i - A) - 24))
        r = lambda i, j: cov(w[i], w[j], m) / np.sqrt(cov(w[i], w[i], m) * cov(w[j], w[j], m))        # noqa: E731
        kept, moved = [], []
        for arm in arms:
            u = band(look.crop(look.path(arm), *q, H)[..., 1].astype(np.float64))
            kept.append('%s %.2f' % (arm, cov(u, w[A], m) / c))
            moved.append('%.2f' % (cov(np.roll(u, 9, 1), w[A], m) / c))
        print('%s %s  %3d,%3d  %6d  %6.2f   %.2f  %6.2f     %s   %s' % (a, place, A, B, m.sum(), 100 * np.sqrt(max(c, 0)), r(A, B), r(A, far), ', '.join(kept), ' '.join(moved)))
