"""P1's controls: a planted level series and the comparison of masters on 16 px cells.

    python -I p1.py plant <out file> <planes> [rms] [lag1] [seed]   an AR(1) series p_k (default 2 % rms, lag-1 0.34:
                                                                    the round's unsettled lamp at an 11.5 s cadence),
                                                                    lines "<index> <p>" for STREHL_PLANE_LEVEL_PLANT
    python -I p1.py compare <master A> <master B> [...]            green of B over green of A on 16 px cells, lit cells
                                                                    only (A's cell mean above its 20th percentile of
                                                                    lit cells... see below): ratio - 1, rms, 99th
                                                                    percentile of |.|, largest |.|; pairs (A, B1), (A, B2)

Lit cells: A's cell mean above 2 % of A's 99.9th percentile of cell means (the black ground left out).
How it can be fooled: a ratio of two masters hides what both share, and 16 px cells say nothing of fine detail.
"""
import sys

import numpy as np


def plant(out, n, rms=0.02, lag=0.34, seed=11):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    x[0] = rng.normal()
    for i in range(1, n):
        x[i] = lag * x[i - 1] + np.sqrt(1 - lag ** 2) * rng.normal()
    x -= x.mean()
    p = 1.0 + rms * x / x.std()
    with open(out, 'w') as f:
        for k, v in enumerate(p):
            f.write('%d %.8f\n' % (k, v))
    print('planted %d planes: rms %.4f, peak to peak %.4f, neighbour steps rms %.4f' % (
        n, p.std(), p.max() - p.min(), np.diff(p).std()))


def cells(path):
    import tifffile
    a = tifffile.imread(path)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
        a = np.moveaxis(a, 0, -1)
    g = a[..., 1].astype(np.float64)
    h, w = (g.shape[0] // 16) * 16, (g.shape[1] // 16) * 16
    return g[:h, :w].reshape(h // 16, 16, w // 16, 16).mean(axis=(1, 3))


def compare(ref, others):
    A = cells(ref)
    lit = A > 0.02 * np.percentile(A, 99.9)
    print('reference %s: %d lit cells of %d' % (ref, lit.sum(), lit.size))
    for o in others:
        B = cells(o)
        r = B[lit] / A[lit] - 1.0
        print('%s: ratio - 1 rms %.5f %%, |.| 99th percentile %.5f %%, largest %.5f %%, mean %.5f %%' % (
            o, 100 * r.std(), 100 * np.percentile(np.abs(r), 99), 100 * np.abs(r).max(), 100 * r.mean()))


if __name__ == '__main__':
    if sys.argv[1] == 'plant':
        plant(sys.argv[2], int(sys.argv[3]), *[float(v) for v in sys.argv[4:6]],
              *([int(sys.argv[6])] if len(sys.argv) > 6 else []))
    else:
        compare(sys.argv[2], sys.argv[3:])
