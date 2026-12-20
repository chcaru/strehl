"""qf-depthwin2: the glare set's level against single in-focus planes (an evaluation; the reviewer's witness idea).

    python -I glarewit.py <glare.npz> <today result.depth.tif> <today master> <plane index>=<plane master> [...]
                          -- <arm name>=<arm master> [...]

For each witness plane k: the glare set's pixels whose cell focus (the plain render's map, read for selection only)
lies within 3 frames of k, in 64 px tiles holding at least 200 such pixels. Per tile the mean luma (BT.709) of
today, the plane and each arm; reported as ratios to the plane: the plane holds the light of its own frame only,
so a level over it is light from other frames. A plane renders the same geometry (same maps); residual offsets of a
few px move a smooth glare tile's mean little (the tiles are smooth by construction: glare on dark ground).
"""
import sys

import numpy as np
import tifffile

L = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 64
args = sys.argv[1:]
cut = args.index('--')
g = np.load(args[0])
sh = tuple(g['shape'])
gl = np.unpackbits(g['mask'])[:sh[0] * sh[1]].reshape(sh).astype(bool)
focus = tifffile.TiffFile(args[1]).pages[0].asarray()
today = tifffile.memmap(args[2], mode='r')
planes = [(float(a.split('=', 1)[0]), tifffile.memmap(a.split('=', 1)[1], mode='r')) for a in args[3:cut]]
arms = [(a.split('=', 1)[0], tifffile.memmap(a.split('=', 1)[1], mode='r')) for a in args[cut + 1:]]
fpx = np.repeat(np.repeat(focus, 16, 0), 16, 1)[:sh[0], :sh[1]]
for k, pm in planes:
    sel = gl & (np.abs(fpx - k) <= 3)
    tiles = []
    for ty in range(0, sh[0] - T + 1, T):
        for tx in range(0, sh[1] - T + 1, T):
            s = sel[ty:ty + T, tx:tx + T]
            if s.sum() >= 200:
                tiles.append((tx, ty, s))
    if not tiles:
        print('plane %g: no glare tile within 3 frames' % k)
        continue

    def mean(m, tx, ty, s):
        return float((np.asarray(m[ty:ty + T, tx:tx + T, :3], np.float32) @ L)[s].mean())

    rows = []
    for tx, ty, s in tiles:
        p = mean(pm, tx, ty, s)
        rows.append([mean(today, tx, ty, s) / p] + [mean(a, tx, ty, s) / p for _, a in arms])
    r = np.array(rows)
    print('plane %g: %d tiles; level over the plane, median (p10..p90): today %.2f (%.2f..%.2f)' % (
        k, len(tiles), np.median(r[:, 0]), *np.percentile(r[:, 0], [10, 90])) + ''.join(
        '; %s %.2f (%.2f..%.2f)' % (n, np.median(r[:, i + 1]), *np.percentile(r[:, i + 1], [10, 90]))
        for i, (n, _) in enumerate(arms)))
