"""Where two masters differ beyond rounding: samples whose |a - b| exceeds `k` ulps of the
neighbourhood's scale (the 5x5 max of |a| in that channel), their count, and the largest such
places with their levels.

  python diff-where.py <a.tiff> <b.tiff> [k=16]
"""
import sys

import numpy as np
import tifffile


def max5(x):
    from numpy.lib.stride_tricks import sliding_window_view
    p = np.pad(x, 2, mode='edge')
    return sliding_window_view(p, (5, 5)).max((2, 3))


a = tifffile.imread(sys.argv[1]).astype(np.float32)
b = tifffile.imread(sys.argv[2]).astype(np.float32)
k = float(sys.argv[3]) if len(sys.argv) > 3 else 16.0
for c in range(3):
    ac, bc = a[..., c], b[..., c]
    d = np.abs(ac.astype(np.float64) - bc)
    scale = np.spacing(max5(np.abs(ac)).astype(np.float32)).astype(np.float64)
    big = d > k * scale
    n = int(big.sum())
    print(f'channel {c}: {n} samples over {k:g} ulps of the 5x5 scale; '
          f'max |d|/scale {float((d / scale).max()):.1f}')
    if n:
        ys, xs = np.nonzero(big)
        r = d[big] / np.maximum(np.abs(ac[big]), 1e-6)
        order = np.argsort(-d[big])[:8]
        for i in order:
            print(f'   (x {xs[i]}, y {ys[i]}) a {ac[ys[i], xs[i]]:.6g} b {bc[ys[i], xs[i]]:.6g} |d| {d[ys[i], xs[i]]:.3g} rel {r[i]:.3g}')
        # Clustering: 64 px blocks holding them.
        blocks = {(int(y) // 64, int(x) // 64) for y, x in zip(ys, xs)}
        print(f'   in {len(blocks)} blocks of 64 px; bbox x {xs.min()}..{xs.max()}, y {ys.min()}..{ys.max()}')
