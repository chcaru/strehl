"""Crops of the merges that pits.py left: the sharp plane, the merge as it stands, by the rule, by its placebo.

    BENCH_HOME=<the folder of pits.py> python -B crops.py <kept windows' folder> <out.png>

A row for each place: 64 px round it at four times (each pixel repeated), then the same native. One white for a row. Linear
light under the camera's own white, before the glint layer, the restoration and the tone: a merge, not a picture.
"""
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                          # noqa: E402
from bench.detail import picture, save_png                            # noqa: E402

HOME, KEPT = pathlib.Path(os.environ['BENCH_HOME']), pathlib.Path(sys.argv[1])
ROWS = (('scarab', 4500, 4720, 126), ('scarab', 4137, 4517, 140), ('scarab', 4371, 4937, 131), ('scarab', 3889, 5698, 142),
        ('beetle', 4950, 3580, 83))
WHITE, H = np.array([2, 1, 1.6]), 32
rows = []
for name, x, y, sharp in ROWS:
    w = bench.Window(KEPT / name, None, HOME / 'store', 1).wide
    x0, y0 = w.where(0, 0)
    at = np.s_[y - y0 - H:y - y0 + H, x - x0 - H:x - x0 + H]
    cuts = [w.planes[w.numbers.index(sharp)][at]]
    cuts += [np.load(HOME / f'lights/{name}-{arm}.npy', mmap_mode='r')[at] for arm in ('today', 'rule', 'placebo')]
    top = 5 * float(np.median(cuts[1][..., 1]))
    tiles = [picture(np.asarray(c) * WHITE, 0, top) for c in cuts]
    grey = lambda h, v: np.full((h, v, 3), 90, np.uint8)
    big = np.concatenate([np.concatenate([t.repeat(4, 0).repeat(4, 1), grey(256, 4)], 1) for t in tiles], 1)
    small = np.concatenate([np.concatenate([t, grey(64, 4)], 1) for t in tiles], 1)
    rows += [np.concatenate([big, np.concatenate([small, grey(192, small.shape[1])], 0)], 1), grey(6, big.shape[1] + small.shape[1])]
save_png(np.concatenate(rows, 0), sys.argv[2])
