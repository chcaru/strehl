"""4 and 8 % against 6 and 12 %, whole masters, all textured blocks.   python -B number.py <author's meas folder> <my meas folder>      seconds
From whole-*.npz of whole.py. Kept: over the blocks the default fails (E over 0.5), the sum of E held at 1.5, as a share of the plain rule's gain."""
import pathlib
import sys

import numpy as np

A, B = map(pathlib.Path, sys.argv[1:])
c = lambda v: np.minimum(v, 1.5)  # noqa: E731
for t in ('st', 'btf', 'ggs', 'weevil', 'dfly', 'gs', 'jav', 'close'):
    r, f = (np.load(A / 'f' / ('whole-%s-%s.npz' % (t, n))) for n in ('rule', 'floor'))
    s = np.load(next(p for p in [*(A / 'f6').glob('whole-%s*.npz' % t), *B.glob('whole-%s*.npz' % t)]))
    k, e0, e = r['tex'], r['e0'], (r['e1'], f['e1'], s['e1'])
    assert abs(s['e0'] - e0)[k].max() < 1e-3
    q = k & (e0 > .5)
    g = [(c(e0) - c(v))[q].sum() for v in e]
    print('%-6s kept %.0f, %.0f %% | worse than the default by 0.1: rule %d, 4/8 %d, 6/12 %d | better: %d, %d, %d | 6/12 against 4/8: worse %d, better %d' % (
        t, 100 * g[1] / g[0], 100 * g[2] / g[0], *((k & (v - e0 > .1)).sum() for v in e), *((k & (e0 - v > .1)).sum() for v in e), (k & (e[2] - e[1] > .1)).sum(), (k & (e[1] - e[2] > .1)).sum()))
