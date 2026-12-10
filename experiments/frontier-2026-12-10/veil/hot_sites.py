"""Veil lane, part 2: warm photosites from lamp-off frames, and whether they are the dotted trails
on the master's ground.

  python hot_sites.py <dark capture folder> <out.npz> [--master master.tiff] [--block y0 x0 h w]

1. Every frame of the dark folder is decoded (active area, black removed) and averaged per shutter.
   A site's excess is its mean less the median of the 5 x 5 same-colour neighbourhood. Printed:
   how many sites exceed set levels at each shutter (and how many fall below the negative of each:
   the chance count), and how the excess scales with exposure time. Sites over 3 DN at the longest
   shutter are saved (y, x, excess per shutter; active-area coordinates).
2. With --master: the master's green over the block (ground only) less its 7 x 7 median; an outlier
   is a pixel beyond 10 robust sigma either way. The master is drawn in the anchor frame's
   coordinates, so a site fixed on the sensor lies on its own trail at its sensor position. Printed
   by level class: the share of warm sites in the block with an outlier within 2 px, and the same
   for the placebo (every site moved by (+37, -23) px, and by (-51, +44) px), and the share of the
   block's outlier pixels within 2 px of ... (not computed: a trail is long, a site is one point).
"""
import argparse
import collections
import pathlib
import sys

import numpy as np
from scipy.ndimage import maximum_filter, median_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
import common  # noqa: E402

LEVELS = (2, 3, 4, 6, 8, 12, 20, 50, 100)

ap = argparse.ArgumentParser()
ap.add_argument('folder')
ap.add_argument('out')
ap.add_argument('--master', default=None)
ap.add_argument('--block', type=int, nargs=4, default=[60, 60, 940, 2940])
ap.add_argument('--scratch', default='C:/strehl-scratch/frontier/veil/tmp-hot')
a = ap.parse_args()

classes = collections.defaultdict(list)
for g in common.groups(a.folder):
    for name in g['files']:
        classes[round(g['shutter'], 4)].append(name)
excess = {}
for sh, names in sorted(classes.items()):
    acc = None
    for name in names:
        cfa, clip, pattern, meta = common.decode(a.folder, name, a.scratch)
        acc = cfa.astype(np.float32) if acc is None else acc + cfa
    acc /= len(names)
    ex = np.zeros_like(acc)
    for sy in (0, 1):
        for sx in (0, 1):
            lat = acc[sy::2, sx::2]
            ex[sy::2, sx::2] = lat - median_filter(lat, size=5, mode='nearest')
    excess[sh] = ex
    noise = 1.4826 * np.median(np.abs(ex[::7, ::7]))
    print('%g s, %d frames: robust sigma of the excess %.3f DN; sites over / under' % (sh, len(names), noise))
    print('   ' + '  '.join('%d DN: %d / %d' % (t, int((ex > t).sum()), int((ex < -t).sum())) for t in LEVELS))
shs = sorted(excess)
long = excess[shs[-1]]
sel = long > 3.0
ys, xs = np.nonzero(sel)
vals = np.stack([excess[s][ys, xs] for s in shs], 1)
np.savez_compressed(a.out, y=ys.astype(np.int32), x=xs.astype(np.int32), shutters=np.array(shs), excess=vals.astype(np.float32))
print('saved', len(ys), 'sites over 3 DN at', shs[-1], 's')
strong = vals[:, -1] > 8
for i in range(len(shs) - 1):
    r = vals[strong, i] / vals[strong, -1]
    print('  sites over 8 DN at %g s (%d): excess at %g s / at %g s: median %.3f (time ratio %.3f; an offset reads 1)' % (shs[-1], strong.sum(), shs[i], shs[-1], np.median(r), shs[i] / shs[-1]))
by_colour = collections.Counter(pattern[y % 2][x % 2] for y, x in zip(ys[vals[:, -1] > 8], xs[vals[:, -1] > 8]))
print('  by site colour (over 8 DN):', dict(by_colour))

if a.master:
    import tifffile
    m = tifffile.memmap(a.master)
    y0, x0, h, w = a.block
    g = np.asarray(m[y0:y0 + h, x0:x0 + w, 1]).astype(np.float64)
    res = g - median_filter(g, size=7)
    s = 1.4826 * np.median(np.abs(res))
    out = np.abs(res) > 10 * s
    near = maximum_filter(out, size=5)
    print('master block y %d x %d, %d x %d: outlier pixels %.3f %% of the block; within 2 px of an outlier %.2f %%' % (y0, x0, h, w, 100 * out.mean(), 100 * near.mean()))
    for lo, hi in ((3, 4), (4, 6), (6, 8), (8, 12), (12, 20), (20, 1e9)):
        cl = (vals[:, -1] >= lo) & (vals[:, -1] < hi)
        row = []
        for dy, dx in ((0, 0), (37, -23), (-51, 44)):
            yy, xx = ys[cl] + dy - y0, xs[cl] + dx - x0
            ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
            row.append((int(ok.sum()), float(near[yy[ok], xx[ok]].mean()) if ok.any() else float('nan')))
        print('   sites %g-%g DN in the block: %d, on a trail %.3f; placebo %.3f (n %d), %.3f (n %d)' % (lo, hi, row[0][0], row[0][1], row[1][1], row[1][0], row[2][1], row[2][0]))
