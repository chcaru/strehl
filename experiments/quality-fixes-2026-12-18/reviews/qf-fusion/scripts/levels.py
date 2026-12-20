"""qf-review-fusion: the fused stripe's level beside the band, per windowed master (shift given per master).

    python -I levels.py <master>:<dx>:<dy> [...]

Box (5380, 4740, 60 x 250), the stripe beside the band edge (its depth index 94, the band's 93): the median luma,
the 99th percentile luma and the share of pixels over 4 x white.
"""
import sys

import numpy as np
import tifffile

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
for spec in sys.argv[1:]:
    p, dx, dy = spec.rsplit(':', 2)
    dx, dy = int(dx), int(dy)
    a = np.asarray(tifffile.memmap(p, mode='r')[4740 + dy:4990 + dy, 5380 + dx:5440 + dx]).astype(np.float32)
    y = a @ LUMA
    print('%s (%+d,%+d): median %.2f, p99 %.2f, share over 4 x white %.3f' % (
        p, dx, dy, np.median(y), np.percentile(y, 99), (y > 4).mean()))
