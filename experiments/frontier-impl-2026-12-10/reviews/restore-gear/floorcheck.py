"""Review of lane restore-gear, second pass: was green's own fit near 59 800 held by the grid floor (my first pass)
or only red (the lane's round 4)? `fit_cutoff` ported (tiles.py) with the floor as a parameter: today's grid
0.400-0.900 in 0.004 steps against a grid from 0.300 on the same step and window.

  python floorcheck.py <probe dir> > floorcheck.txt
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tiles import C, FIT, SINC, load, mtf_d, ref  # noqa: E402


def fit(sig, floor):
    cube = np.cbrt(np.maximum(sig[FIT], 0.0))
    best = (np.inf, 0)
    for fc in np.arange(floor, 0.9001, 0.004):
        base = (mtf_d(C[FIT] / fc) * SINC[FIT]) ** 2
        for b in range(57):
            al = 0.4 + 0.05 * b
            m = np.cbrt(C[FIT] ** (-al) * base)
            k = (cube * m).sum() / max((m * m).sum(), 1e-30)
            r = np.sqrt(((cube - k * m) ** 2).sum() / FIT.sum())
            if r < best[0]:
                best = (r, fc)
    return best[1]


def main():
    print('%-7s %-15s %-15s' % ('stack', 'green 0.40/0.30', 'red 0.40/0.30'))
    for n in ('held-A', 'furn-A', 'dn1-A', 'dn2-A', 'dn3-A', 'dn4-A', 'prod-A', 'b6-A'):
        t = load(n)['tiles']
        g = [fit(ref(t, 1), f) for f in (0.40, 0.30)]
        r = [fit(ref(t, 0), f) for f in (0.40, 0.30)]
        print('%-7s %.3f / %.3f   %.3f / %.3f' % (n, g[0], g[1], r[0], r[1]))


if __name__ == '__main__':
    main()
