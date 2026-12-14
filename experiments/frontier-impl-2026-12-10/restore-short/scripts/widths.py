"""Lane restore-short: the engine's own focus-curve width, from STREHL_DEPTH_PEAK_WIDTHS.

  python -I widths.py <widths.f32> <measured width W, lens units> <name>

The file holds, per depth cell (8 plane px), the finest band's curve as the focus-peak test smooths it, its width
over 30 % of its peak in frames (NaN where no peak). The sidecar gives the grid and the capture's step. Tiles are the
restoration's (128 plane px = 16 x 16 cells; border tiles skipped as the planner does); a tile's width is the median
over its cells with a peak, kept when at least 64 cells have one. Prints cells' and tiles' widths in lens units
(10th / 50th / 90th percentile, the narrowest tile) and how many frames lie over 30 % at a step of 0.6 W (width / step;
this stays a floor, since the coarser step's own smoothing widens the curve further).
"""
import json
import sys

import numpy as np


def main(path, W, name):
    W = float(W)
    meta = json.loads(open(path + '.json', encoding='utf-8').read())
    cw, ch, step = meta['cw'], meta['ch'], meta['step']
    w = np.fromfile(path, '<f4').reshape(ch, cw).astype(np.float64) * step
    cells = w[np.isfinite(w)]
    tiles = []
    for ty in range(1, ch // 16 - 1):
        for tx in range(1, cw // 16 - 1):
            t = w[ty * 16:(ty + 1) * 16, tx * 16:(tx + 1) * 16]
            v = t[np.isfinite(t)]
            if v.size >= 64:
                tiles.append(float(np.median(v)))
    tiles = np.array(tiles)
    s06 = 0.6 * W
    print('%s: step %.0f, measured width W %.1f units; %d cells with a peak, %d tiles with 64 or more' % (
        name, step, W, cells.size, tiles.size))
    print('  cells: width over 30 %% (units) 10/50/90th %.1f / %.1f / %.1f; over W %.2f / %.2f / %.2f' % (
        *np.percentile(cells, [10, 50, 90]), *(np.percentile(cells, [10, 50, 90]) / W)))
    print('  tiles: narrowest %.1f, 10th %.1f, median %.1f units; over W %.2f / %.2f / %.2f' % (
        tiles.min(), np.percentile(tiles, 10), np.median(tiles), tiles.min() / W, np.percentile(tiles, 10) / W,
        np.median(tiles) / W))
    print('  at a step of 0.6 W (%.1f units): frames over 30 %%: narrowest tile %.1f, 10th %.1f, median %.1f '
          '(the test needs 4); narrowest cell decile %.1f' % (
              s06, tiles.min() / s06, np.percentile(tiles, 10) / s06, np.median(tiles) / s06,
              np.percentile(cells, 10) / s06))


if __name__ == '__main__':
    main(*sys.argv[1:4])
