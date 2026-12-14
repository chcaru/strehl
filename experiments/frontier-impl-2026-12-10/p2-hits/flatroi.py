"""Lane p2-hits: noise statistics of a flat keyed-ground ROI, off against on.

    python -I flatroi.py <arm off> <arm on> [<arm off> <arm on> ...]

The 512 px tile (stepping 256 px, away from the edges) with the largest share of pixels keyed to exactly black
in the off arm's key-on.tiff; per channel of the linear master: mean, plain sd, and robust sd (1.4826 x MAD).
"""
import sys

import numpy as np
import tifffile

R = 'C:/strehl-scratch/impl/p2-hits/render/'
args = sys.argv[1:]
for base, on in zip(args[::2], args[1::2]):
    a = tifffile.memmap(R + base + '/master.tiff', mode='r')
    b = tifffile.memmap(R + on + '/master.tiff', mode='r')
    k = tifffile.imread(R + base + '/key-on.tiff')[..., :3].max(2) == 0
    best = None
    for y in range(256, a.shape[0] - 768, 256):
        for x in range(256, a.shape[1] - 768, 256):
            f = k[y:y + 512, x:x + 512].mean()
            if best is None or f > best[0]:
                best = (f, x, y)
    f, x, y = best
    print('%s -> %s, ROI (%d, %d) 512 px, keyed share %.3f' % (base, on, x, y, f))
    stats = []
    for m in (a, b):
        t = np.asarray(m[y:y + 512, x:x + 512, :3], np.float64)
        med = np.median(t, axis=(0, 1))
        stats.append((t.mean(axis=(0, 1)), t.std(axis=(0, 1)), np.median(np.abs(t - med), axis=(0, 1)) * 1.4826))
    for name, i in (('mean', 0), ('sd', 1), ('robust sd', 2)):
        r = stats[1][i] / stats[0][i] - 1
        print('  %-9s off %s on %s change %s' % (name, np.array2string(stats[0][i], precision=6),
                                               np.array2string(stats[1][i], precision=6),
                                               ' '.join('%+.2f %%' % (100 * v) for v in r)))
