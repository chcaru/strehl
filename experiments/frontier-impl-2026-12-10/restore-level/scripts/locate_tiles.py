"""Lane restore-level: an approximate offline replay of the restoration's tile plan and base-range test.

    python -I locate_tiles.py <render dir> [<render dir> ...]

For each night-7 render folder (result.depth.tif + .json, master.tiff), DERIVED only (not the engine's code
path):
- plans tiles as `plan_tiles` does on the depth map: 128 plane px tiles on the grid, excluding the outer ring;
  at least half of the 16 x 16 cells confident (contrast page > 0 stands for "confident"); focus = median depth
  of those cells; kept if a frame lies within 2 of focus (all 61 frames are folded);
- reads the master over each tile's crop (core plus 4 plane px, x2 for master px) and records its brightest
  sample over the three channels, in master units (1.0 = sensor-normalised reference white);
- prints, for thresholds in master units, how many planned tiles have no sample over the threshold, and the
  focus (frame index) of the tiles under a chosen threshold, so a window of planes can be picked that holds them.
Nothing is written.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

TP = 128
MARGIN = 4


def plan(d):
    meta = json.loads((d / 'result.depth.json').read_text())
    pages = tifffile.imread(str(d / 'result.depth.tif'))
    focus_map, contrast = pages[0], pages[1]
    cell = meta['cell_plane_px']
    w, h = meta['analysis_size_plane_px']
    cw = meta['cells'][0]
    per = TP // cell
    n_frames = len(meta['frames'])
    tiles = []
    for ty in range(1, h // TP - 1):
        for tx in range(1, w // TP - 1):
            x0, y0 = tx * TP, ty * TP
            cy0, cx0 = y0 // cell, x0 // cell
            c = contrast[cy0:cy0 + per, cx0:cx0 + per]
            f = focus_map[cy0:cy0 + per, cx0:cx0 + per]
            good = c > 0
            if good.sum() * 2 < per * per:
                continue
            fd = np.sort(f[good].ravel())
            foc = float(fd[len(fd) // 2])
            a = min(range(n_frames), key=lambda k: abs(k - foc))
            b = min((k for k in range(n_frames) if k != a), key=lambda k: abs(k - foc))
            if abs(a - foc) > 2 or abs(b - foc) > 3:
                continue
            tiles.append((good.sum() / (per * per), x0, y0, foc))
    tiles.sort(key=lambda t: -t[0])
    return tiles[:200], cw


def brightest(master, tiles):
    out = []
    for _, x0, y0, foc in tiles:
        ys, ye = 2 * (y0 - MARGIN), 2 * (y0 + TP + MARGIN)
        xs, xe = 2 * (x0 - MARGIN), 2 * (x0 + TP + MARGIN)
        out.append(float(np.asarray(master[ys:ye, xs:xe]).max()))
    return np.array(out)


def main(*dirs):
    for ds in dirs:
        d = pathlib.Path(ds)
        tiles, _ = plan(d)
        master = tifffile.memmap(str(d / 'master.tiff'))
        peak = brightest(master, tiles)
        foc = np.array([t[3] for t in tiles])
        print('==', d.name, 'planned (replay)', len(tiles))
        for thr in (0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.5, 2.0, 4.0, 7.9):
            print('  no sample over %.2f: %d' % (thr, int((peak <= thr).sum())))
        order = np.argsort(peak)
        print('  dimmest 16 tiles: (x0, y0, focus frame, brightest)')
        for i in order[:16]:
            print('    (%d, %d) focus %.1f peak %.3f' % (tiles[i][1], tiles[i][2], foc[i], peak[i]))
        hist = np.histogram(foc, bins=range(0, 64, 4))
        print('  planned tiles by focus frame (bins of 4):', list(zip(hist[1][:-1].tolist(), hist[0].tolist())))


if __name__ == '__main__':
    main(*sys.argv[1:])
