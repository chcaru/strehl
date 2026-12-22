"""qf-hotsites: the level of the strong sites through a pass, from series.py's boxes.

    python warm.py <name>=<series npz> [...]

Per group: the median over the mapped sites of (excess over the ring's median, mean of four shots) over that site's median in
the first file. Sites over 50 DN there. Printed with the minutes since the first shot."""
import sys

import numpy as np

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
ref = None
for spec in sys.argv[1:]:
    name, f = spec.split('=', 1)
    z = np.load(f)
    b, g = z['box'].astype(np.float32), (z['x'] + z['y']) % 2 == 1
    ring = np.where(g[None, :, None], np.stack([b[:, :, 3 + p, 3 + q] for p, q in GR], -1), np.stack([b[:, :, 3 + p, 3 + q] for p, q in RB], -1))
    e = b[:, :, 3, 3] - np.median(ring, -1)
    e[ring.std(-1) > 2 * np.sqrt(.404 * np.maximum(np.median(ring, -1), 0) + 1.8)] = np.nan
    e = e[:len(e) // 4 * 4].reshape(-1, 4, e.shape[1])
    with np.errstate(all='ignore'):
        e = np.nanmean(e, 1)
        if ref is None:
            ref = np.nanmedian(e, 0)
            keep = ref > 50
        r = np.nanmedian(e[:, keep] / ref[keep], 1)
    t = (z['ms'][:len(r) * 4:4] - z['ms'][0]) / 6e4
    print('%s: %d sites, median of the pass %.3f; first group %.2f' % (name, keep.sum(), np.median(r), r[0]))
    pick = sorted({0, 1, 2, 3, 5, 8, 12, 16, 20, 30, 45, 60, 75, 90, len(r) - 1})
    print('   minutes', ' '.join('%5.1f' % t[i] for i in pick))
    print('   level  ', ' '.join('%5.2f' % r[i] for i in pick))
