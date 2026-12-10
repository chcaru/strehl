"""Veil lane, part 2: are the dotted trails on the master's ground drawn by the sensor's noisy sites?

  python trail_xcorr.py <rts_sites.npz> <dark capture folder (for the CFA pattern)> <master.tiff> [--block y0 x0 h w] [--sd 7]

A site fixed on the sensor lands at a different master pixel in every frame (drift, magnification),
so its marks lie on a path through its sensor position; a site that swings only now and then leaves
a dotted path. The test is the cross-correlogram: for every lag (dy, dx) within +-MAXLAG px, the
share of the block's noisy sites (temporal sd over --sd in the darks, by CFA colour) that have a
master outlier in a given channel at site + lag. A real link shows as a ridge through the origin in
the matching channel (R sites against the master's R outliers) well over the block's outlier
density. Controls: R sites against the B channel and B sites against the R channel (a sensor site
marks its own colour first); and the sites mirrored left to right inside the block (no link).
Outlier: beyond 10 robust sigma of the channel's 7 x 7 median residual, either sign.
"""
import argparse
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import median_filter
from scipy.signal import fftconvolve

MAXLAG = 160

ap = argparse.ArgumentParser()
ap.add_argument('sites')
ap.add_argument('folder')
ap.add_argument('master')
ap.add_argument('--block', type=int, nargs=4, default=[60, 60, 940, 2940])
ap.add_argument('--sd', type=float, default=7.0)
a = ap.parse_args()
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

g0 = common.groups(a.folder)[0]
_, _, pattern, _ = common.decode(a.folder, g0['files'][0], 'C:/strehl-scratch/frontier/veil/tmp-xc')
z = np.load(a.sites)
y0, x0, h, w = a.block
m = tifffile.memmap(a.master)
blk = np.asarray(m[y0:y0 + h, x0:x0 + w, :]).astype(np.float64)
outl = []
for c in range(3):
    res = blk[:, :, c] - median_filter(blk[:, :, c], size=7)
    s = 1.4826 * np.median(np.abs(res))
    outl.append((np.abs(res) > 10 * s).astype(np.float32))
    print('channel %s: outlier density %.4f' % ('RGB'[c], outl[-1].mean()))
sel = (z['sd'] > a.sd) & (z['y'] >= y0) & (z['y'] < y0 + h) & (z['x'] >= x0) & (z['x'] < x0 + w)
ys, xs = z['y'][sel] - y0, z['x'][sel] - x0
col = np.array(['RGB'.index(pattern[(y + y0) % 2][(x + x0) % 2][0]) for y, x in zip(ys, xs)])


def correlogram(sy, sx, o):
    smap = np.zeros((h, w), np.float32)
    smap[sy, sx] = 1
    # C(lag) = sum_p S(p) O(p + lag) / n
    full = fftconvolve(o, smap[::-1, ::-1], mode='full')
    cy, cx = h - 1, w - 1
    return full[cy - MAXLAG:cy + MAXLAG + 1, cx - MAXLAG:cx + MAXLAG + 1] / max(len(sy), 1)


def describe(name, C, dens):
    k = np.unravel_index(np.argmax(C), C.shape)
    centre = C[MAXLAG - 2:MAXLAG + 3, MAXLAG - 2:MAXLAG + 3].max()
    far = np.concatenate([C[:20].ravel(), C[-20:].ravel()])
    # ridge: the direction through the origin with the largest mean over lags 4..120 px
    best = (0, 0)
    for th in np.arange(0, 180, 2.0):
        t = np.arange(4, 121)
        vals = []
        for sgn in (1, -1):
            yy = np.round(MAXLAG + sgn * t * np.sin(np.radians(th))).astype(int)
            xx = np.round(MAXLAG + sgn * t * np.cos(np.radians(th))).astype(int)
            vals.append(C[yy, xx].mean())
        if max(vals) > best[0]:
            best = (max(vals), th if vals[0] >= vals[1] else th + 180)
    print('  %-34s density %.4f | at the origin (+-2 px) %.4f | far lags mean %.4f | peak %.4f at lag (dy %+d, dx %+d) | best line through the origin: mean %.4f toward %.0f deg'
          % (name, dens, centre, far.mean(), C[k], k[0] - MAXLAG, k[1] - MAXLAG, best[0], best[1]))
    return best


print('noisy sites in the block (sd over %g DN): R %d, G %d, B %d' % (a.sd, (col == 0).sum(), (col == 1).sum(), (col == 2).sum()))
for sc, oc, tag in ((0, 0, 'R sites x R outliers'), (2, 2, 'B sites x B outliers'), (1, 1, 'G sites x G outliers'),
                    (0, 2, 'control: R sites x B outliers'), (2, 0, 'control: B sites x R outliers')):
    k = col == sc
    describe(tag, correlogram(ys[k], xs[k], outl[oc]), outl[oc].mean())
k = col == 0
describe('control: R sites mirrored x R', correlogram(ys[k], w - 1 - xs[k], outl[0]), outl[0].mean())
k = col == 2
describe('control: B sites mirrored x B', correlogram(ys[k], w - 1 - xs[k], outl[2]), outl[2].mean())
