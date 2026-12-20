"""qf-veilbuild: what the pixels that differ outside the plan's support look like.

    python -I support_out.py <today master> <arm master> <plan dump prefix> [halo cells] [tile px]

Outside the support (as support.py): the count of differing pixels, their relative size |arm - today| / max(today,
1e-6) per channel (max, p99, and counts over 1e-6, 1e-4 and 1e-3), their distance to the support (master px), and
whether each lies in a `tile` x `tile` block (default 512, origin 0) that holds support. A downstream step that
works per block of the frame (restoration's tiles) spreads a change across its block; a fold-level difference would
not keep to blocks.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

pt, pa, pre = sys.argv[1:4]
halo = int(sys.argv[4]) if len(sys.argv) > 4 else 3
tile = int(sys.argv[5]) if len(sys.argv) > 5 else 512
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)
mt, ma = tifffile.memmap(pt, mode='r'), tifffile.memmap(pa, mode='r')
H, W = mt.shape[:2]
s = W // gw
sup_c = ndi.binary_dilation(act > 0, structure=np.ones((3, 3), bool), iterations=halo) if halo else act > 0
sup = np.repeat(np.repeat(sup_c, s, 0), s, 1)[:H, :W]
dist = ndi.distance_transform_edt(~sup[::4, ::4]) * 4
bt = np.zeros(((H + tile - 1) // tile, (W + tile - 1) // tile), bool)
ys, xs = np.nonzero(sup[::8, ::8])
bt[(ys * 8) // tile, (xs * 8) // tile] = True
rel_all, d_all, inblock = [], [], 0
n = 0
for y0 in range(0, H, 512):
    y1 = min(y0 + 512, H)
    t = np.asarray(mt[y0:y1], np.float64)
    a = np.asarray(ma[y0:y1], np.float64)
    diff = (t != a).any(axis=2)
    o = diff & ~sup[y0:y1]
    if not o.any():
        continue
    yy, xx = np.nonzero(o)
    n += yy.size
    r = (np.abs(a - t) / np.maximum(np.abs(t), 1e-6)).max(axis=2)[yy, xx]
    rel_all.append(r)
    d_all.append(dist[(yy + y0) // 4, xx // 4])
    inblock += int(bt[(yy + y0) // tile, xx // tile].sum())
print('outside the support (halo %d cells): %d differing px' % (halo, n))
if n:
    r, d = np.concatenate(rel_all), np.concatenate(d_all)
    print('relative size: max %.2e p99 %.2e median %.2e; over 1e-6 %d, over 1e-4 %d, over 1e-3 %d' % (
        r.max(), np.percentile(r, 99), np.median(r), int((r > 1e-6).sum()), int((r > 1e-4).sum()),
        int((r > 1e-3).sum())))
    print('distance to the support: median %.0f px, p99 %.0f, max %.0f; over 1e-4 relative: max distance %.0f' % (
        np.median(d), np.percentile(d, 99), d.max(), d[r > 1e-4].max() if (r > 1e-4).any() else 0))
    print('in a %d px block that holds support: %d of %d (%.4f)' % (tile, inblock, n, inblock / n))
