"""Lane f3-focus: false colour at a depth edge, arm against off, from two half-stack renders each.

  python edge.py <off_even> <off_odd> <arm_even> <arm_odd> x0,y0,x1,y1 [dist=200] [--finish]

The tiles of 256 px whose centre lies within `dist` px of the segment (x0, y0)-(x1, y1) (an occlusion
edge drawn by hand on the picture) are read with halves.py's estimator: the false-colour signal of
(R/mean - G/mean) in 0.05-0.25 cycles/px, and red's and green's B1 and B2 signal. Per tile, the arm
over off; printed per tile and as medians, with the count of tiles where the false colour rose by more
than 10 % (a fringe added).
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import halves as hv  # noqa: E402


def main():
    args = [a for a in sys.argv[1:] if a != '--finish']
    finish = '--finish' in sys.argv
    oe, oo, ae, ao, seg = args[:5]
    dist = float(args[5]) if len(args) > 5 else 200.0
    x0, y0, x1, y1 = (float(v) for v in seg.split(','))
    imgs = [hv.load(p, finish) for p in (oe, oo, ae, ao)]
    H, W = imgs[0].shape[:2]
    T = hv.T
    d = np.array([x1 - x0, y1 - y0])
    L = np.hypot(*d)
    tiles = []
    for ty in range(1, H // T - 1):
        for tx in range(1, W // T - 1):
            c = np.array([tx * T + T / 2 - x0, ty * T + T / 2 - y0])
            t = np.clip(c @ d / L ** 2, 0, 1)
            if np.hypot(*(c - t * d)) <= dist:
                tiles.append((tx, ty))
    rows = []
    for tx, ty in tiles:
        rect = (tx * T, ty * T, (tx + 1) * T, (ty + 1) * T)
        o = hv.tile_spectra(imgs[0], imgs[1], rect)[(ty, tx)]
        a = hv.tile_spectra(imgs[2], imgs[3], rect)[(ty, tx)]
        if o.get('FC', 0) > 0 and a.get('FC', 0) > 0:
            rows.append((tx * T, ty * T, np.sqrt(a['FC'] / o['FC']),
                         np.sqrt(max(a['R']['B1'][0], 0) / o['R']['B1'][0]) if o['R']['B1'][0] > 0 else np.nan,
                         np.sqrt(max(a['R']['B2'][0], 0) / o['R']['B2'][0]) if o['R']['B2'][0] > 0 else np.nan))
    for r in rows:
        print('  tile (%d, %d): false colour %.3f, red B1 %.3f, red B2 %.3f' % r)
    fc = np.array([r[2] for r in rows])
    print('edge tiles %d (finish %s): false colour median %.3f, risen over 10 %%: %d, fallen over 10 %%: %d; '
          'red B1 median %.3f, B2 %.3f' % (len(rows), finish, np.median(fc), int((fc > 1.1).sum()),
                                           int((fc < 0.9).sum()), np.nanmedian([r[3] for r in rows]),
                                           np.nanmedian([r[4] for r in rows])))


if __name__ == '__main__':
    main()
