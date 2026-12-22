"""qf-hotsites: one site's excess in every shot of each pass, one group an entry, from series.py's boxes.

    python blink.py <x> <y> <name>=<series npz> [...]

Excess over the median of its eight nearest same-colour neighbours, DN. `on` counts shots over half the 95th percentile, among
shots whose neighbours scatter like noise."""
import sys

import numpy as np

x, y = int(sys.argv[1]), int(sys.argv[2])
o = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)] if (x + y) % 2 else \
    [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
for spec in sys.argv[3:]:
    name, f = spec.split('=', 1)
    z = np.load(f)
    i = int(np.nonzero((z['x'] == x) & (z['y'] == y))[0][0])
    b = z['box'][:, i].astype(np.float32)
    r = np.stack([b[:, 3 + p, 3 + q] for p, q in o], -1)
    m = np.median(r, -1)
    e, quiet = b[:, 3, 3] - m, r.std(-1) <= 2 * np.sqrt(.404 * np.maximum(m, 0) + 1.8)
    on = e > np.percentile(e[quiet], 95) / 2
    print('%s: %d shots, %d with quiet neighbours, on in %.0f %% of them; median on %.0f DN, off %.0f DN; surroundings %.0f DN; changes state %d times'
          % (name, len(e), quiet.sum(), 100 * on[quiet].mean(), np.median(e[quiet & on]), np.median(e[quiet & ~on]), np.median(m),
             (np.diff(on[quiet].astype(int)) != 0).sum()))
    e = e.reshape(-1, 4).astype(int)
    for k in range(0, len(e), 6):
        print('  ' + '  '.join('%3d:' % z['plane'][4 * j] + ','.join('%4d' % v for v in e[j]) for j in range(k, min(k + 6, len(e)))))
