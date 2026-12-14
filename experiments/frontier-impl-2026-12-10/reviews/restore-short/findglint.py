"""Review of lane restore-gear, second pass: the arm's worst place beside glints, for a native crop. Glint cores
on the base's green (measure.glints); per glint, the annulus 3 to 8 px from the core; a sample is darkened when the
arm's green there is under half the base's (the lane's round 3 reading 2). Prints the share over all glints and
the three 400 px windows (non-overlapping) with the most darkened samples.

  python findglint.py <base tag> <arm tag>
"""
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, pathlib.Path(__file__).resolve().parent.as_posix())
from measure import OUT, glints  # noqa: E402

yy, xx = np.mgrid[-8:9, -8:9]
RR = np.hypot(yy, xx)
ANN = (RR >= 3) & (RR <= 8)


def green(tag):
    return np.ascontiguousarray(tifffile.imread(str(OUT / tag / 'master.tiff'), maxworkers=4)[..., 1].astype(np.float32))


def main(base, arm):
    b = green(base)
    pts = glints(b)
    a = green(arm)
    rows = []
    tot = dark = 0
    for y, x in pts:
        wb = b[y - 8:y + 9, x - 8:x + 9][ANN]
        wa = a[y - 8:y + 9, x - 8:x + 9][ANN]
        d = int((wa < 0.5 * wb).sum())
        tot += ANN.sum()
        dark += d
        rows.append((d, y, x))
    print('%s over %s: %d glints, darkened share of the annulus %.2f %%' % (arm, base, len(pts), 100 * dark / max(tot, 1)))
    rows.sort(reverse=True)
    used = []
    for d, y, x in rows:
        if any(abs(y - u[0]) < 400 and abs(x - u[1]) < 400 for u in used):
            continue
        y0, x0 = max(0, y - 200), max(0, x - 200)
        n = sum(r[0] for r in rows if y0 <= r[1] < y0 + 400 and x0 <= r[2] < x0 + 400)
        used.append((y, x))
        print('window origin y %d x %d: %d darkened samples (worst glint %d at y %d x %d)' % (y0, x0, n, d, y, x))
        if len(used) == 3:
            break


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
