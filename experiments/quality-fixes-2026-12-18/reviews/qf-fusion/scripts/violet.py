"""qf-review-fusion: count pixels an arm turns toward violet (magenta) against a reference, whole frame.

    python -I violet.py <A ref> <B arm> [...more arms]

A pixel counts when its luma in B is over 0.05 (lit, not ground), and both log2(R/G) and log2(B/G) rise by over
0.15 stops from A to B (green falls against both red and blue: the violet the ladder's knee shows in the
stripe's gaps). Printed: the count, the count with luma B over 0.5, and the five 256 px tiles holding most.
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 256
ma = tifffile.memmap(sys.argv[1], mode='r')
H, W = ma.shape[:2]
for pb in sys.argv[2:]:
    mb = tifffile.memmap(pb, mode='r')
    tiles = np.zeros((H // T + 1, W // T + 1), np.int64)
    n = nb = 0
    for y in range(0, H, T):
        a = np.maximum(np.asarray(ma[y:y + T]).astype(np.float32), 1e-5)
        b = np.maximum(np.asarray(mb[y:y + T]).astype(np.float32), 1e-5)
        yb = b @ LUMA
        dr = np.log2(b[..., 0] / b[..., 1]) - np.log2(a[..., 0] / a[..., 1])
        db = np.log2(b[..., 2] / b[..., 1]) - np.log2(a[..., 2] / a[..., 1])
        v = (yb > 0.05) & (dr > 0.15) & (db > 0.15)
        n += int(v.sum())
        nb += int((v & (yb > 0.5)).sum())
        cols = np.nonzero(v)[1] // T
        np.add.at(tiles[y // T], cols, 1)
    o = np.argsort(tiles.ravel())[::-1][:5]
    tw = tiles.shape[1]
    print('%s vs %s: violet px %d (lit over 0.5: %d); top tiles %s' % (
        pb, sys.argv[1], n, nb, ' '.join('(%d,%d)%d' % ((i % tw) * T, (i // tw) * T, tiles.ravel()[i]) for i in o)))
