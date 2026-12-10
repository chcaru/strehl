"""Veil lane, part 2: photosites with a large frame-to-frame swing (two-level or burst noise), from
lamp-off frames, and whether they are the dotted trails on the master's ground.

  python rts_sites.py <dark capture folder> <out.npz> [--master master.tiff] [--block y0 x0 h w]

hot_sites.py found the sites that read high in a four-frame mean are mostly not steady: their
excess does not repeat between shutters. This script measures the swing. Every frame is decoded
(active area, black removed), each CFA lattice's frame mean removed (the frame's black error), and
per site the standard deviation and the largest deviation over the frames are kept. Printed: how
many sites have a temporal sd over set levels (an ordinary site: READ about 1.3 DN; chance of sd
over 3.5 DN with 12 frames is under 1e-9 per site), how many single-frame samples lie beyond set
levels, and the share of the frame's total temporal variance those sites carry.
With --master: as hot_sites.py, the share of the block's swinging sites with a master outlier
(beyond 10 robust sigma of the 7 x 7 median residual, either sign) within 2 px, against two placebos
(sites moved by (+37, -23) and (-51, +44) px).
"""
import argparse
import pathlib
import sys

import numpy as np
from scipy.ndimage import maximum_filter, median_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('out')
ap.add_argument('--master', default=None)
ap.add_argument('--block', type=int, nargs=4, default=[60, 60, 940, 2940])
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-rts')
a = ap.parse_args()

names = [n for g in common.groups(a.folder) for n in g['files']]
s1 = s2 = mx = None
tail = {t: 0 for t in (8, 12, 20, 40, 100)}
for name in names:
    cfa, clip, pattern, meta = common.decode(a.folder, name, a.scratch)
    cfa = cfa.astype(np.float32)
    for sy in (0, 1):
        for sx in (0, 1):
            cfa[sy::2, sx::2] -= cfa[sy::2, sx::2].mean()
    if s1 is None:
        s1, s2, mx = np.zeros_like(cfa), np.zeros_like(cfa), np.zeros_like(cfa)
    s1 += cfa
    s2 += cfa * cfa
    np.maximum(mx, np.abs(cfa), out=mx)
    for t in tail:
        tail[t] += int((np.abs(cfa) > t).sum())
n = len(names)
mean = s1 / n
sd = np.sqrt(np.maximum(s2 / n - mean * mean, 0) * n / (n - 1))
total_var = float((sd.astype(np.float64) ** 2).sum())
print('%d frames; median temporal sd %.3f DN; samples beyond +-t in one frame (mean per frame): %s' % (
    n, float(np.median(sd[::5, ::5])), '  '.join('%d DN: %.0f' % (t, c / n) for t, c in tail.items())))
for t in (3.5, 5, 7, 10, 15, 25, 50):
    sel = sd > t
    print('   temporal sd over %4.1f DN: %7d sites (%.4f %% of the frame), carrying %.2f %% of all temporal variance; steady excess among them (|mean| > 3 DN): %d'
          % (t, int(sel.sum()), 100 * sel.mean(), 100 * float((sd[sel].astype(np.float64) ** 2).sum()) / total_var, int((np.abs(mean[sel]) > 3).sum())))
steady = (np.abs(mean) > 4) & (sd < 3.5)
print('   steady sites (|mean| over 4 DN, sd under 3.5): %d (positive %d)' % (int(steady.sum()), int((mean[steady] > 0).sum())))
sel = (sd > 3.5) | steady
ys, xs = np.nonzero(sel)
np.savez_compressed(a.out, y=ys.astype(np.int32), x=xs.astype(np.int32), sd=sd[ys, xs], mean=mean[ys, xs], peak=mx[ys, xs])
print('saved', len(ys), 'sites')

if a.master:
    import tifffile
    m = tifffile.memmap(a.master)
    y0, x0, h, w = a.block
    g = np.asarray(m[y0:y0 + h, x0:x0 + w, :]).astype(np.float64)
    out = np.zeros((h, w), bool)
    for c in range(3):
        res = g[:, :, c] - median_filter(g[:, :, c], size=7)
        s = 1.4826 * np.median(np.abs(res))
        out |= np.abs(res) > 10 * s
    near = maximum_filter(out, size=5)
    print('master block y %d x %d, %d x %d: outlier pixels (any channel) %.3f %% of the block; within 2 px of one %.2f %%' % (y0, x0, h, w, 100 * out.mean(), 100 * near.mean()))
    v = sd[ys, xs]
    for lo, hi in ((3.5, 5), (5, 7), (7, 10), (10, 15), (15, 25), (25, 1e9)):
        cl = (v >= lo) & (v < hi)
        row = []
        for dy, dx in ((0, 0), (37, -23), (-51, 44)):
            yy, xx = ys[cl] + dy - y0, xs[cl] + dx - x0
            ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
            row.append((int(ok.sum()), float(near[yy[ok], xx[ok]].mean()) if ok.any() else float('nan')))
        print('   sites with sd %g-%g DN in the block: %d, on a trail %.3f; placebo %.3f, %.3f' % (lo, hi, row[0][0], row[0][1], row[1][1], row[2][1]))
