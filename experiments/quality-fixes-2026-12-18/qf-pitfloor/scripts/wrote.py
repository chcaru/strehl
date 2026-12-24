"""What wrote each px of a window, from the engine's own files, no replay.    python -B wrote.py <window folder> <x,y,pair> ...    light, on the processor

Upright places. On plain skin (as discs.py): share of the px at the least of all planes (lower clamp) or the greatest, to the bit; per scale the engine's own plane with the most weight,
the share of px within 4 planes of the pair, and the share where no plane has weight, so the mean of all planes is taken; the least plane by colour; colour of the fold and of the pair."""
import json
import sys

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import fold

P = sys.argv[1].rstrip('/') + '/'
W = json.load(open(P + 'window.json'))
A, F = np.load(P + 'planes.npy', mmap_mode='r'), np.load(P + 'fold-planes.npy')
T = [np.load(P + 'took-%d.npy' % k)[0] for k in range(8)]
H = 18
for q in sys.argv[2:]:
    ux, uy, j = map(int, q.split(','))
    y, x = (ux - W['rect_px'][1]) // 2, (9503 - uy - W['rect_px'][0]) // 2
    c = np.s_[y - H:y + H, x - H:x + H]
    a = np.asarray(A[(slice(None), slice(0, 12)) + c])
    g = a[:, fold.SLOTS[1]].mean(1)
    s = gaussian_filter(g[max(j - 4, 0):j + 5].mean(0), 1.5)
    m = np.zeros(s.shape, bool)
    m[6:-6, 6:-6] = True
    m &= ~binary_dilation(s > 1.25 * np.percentile(s[6:-6, 6:-6], 30), iterations=2)
    f = F[(slice(None),) + c]
    lo, hi = (f == a.min(0))[:, m], (f == a.max(0))[:, m]
    n = a.argmin(0)
    col = lambda v: [np.median(v[list(z)][:, m]) for z in fold.SLOTS]      # noqa: E731
    f3, p3, l3 = col(f), col(a[j]), col(a[max(j - 4, 0):j + 6].min(0))
    print('%d,%d pair %d, %d half-size px of plain skin' % (ux, uy, j, m.sum()))
    print('  at the least of all planes, red green blue: %s   at the greatest: %.2f   the least is on plane %s' % (' '.join('%.2f' % lo[list(z)].mean() for z in fold.SLOTS), hi.mean(), [int(np.median(n[list(z)][:, m])) for z in fold.SLOTS]))
    print('  DN red green blue: fold %s, plane %s, least of the ten near planes %s' % tuple(' '.join('%.0f' % v for v in z) for z in (f3, p3, l3)))
    yy, xx = np.mgrid[y - H:y + H, x - H:x + H]
    z = [t[(yy >> k).clip(0, t.shape[0] - 1), (xx >> k).clip(0, t.shape[1] - 1)][m] for k, t in enumerate(T)]
    print('  scale: plane (right; mean of all): ' + '  '.join('%d: %.0f (%.2f; %.2f)' % (k, np.median(v[v >= 0]) if (v >= 0).any() else -1, (np.abs(v - j - .5) <= 4.5).mean(), (v < 0).mean()) for k, v in enumerate(z)))
