"""qf-veilbuild: the three crop places of one published picture, chosen by rule before looking.

    python -I pick_crops.py <audit tiles.npz> <plan dump prefix> <seam table> <master width>

1. largest change: the lit tile (today's mean over 0.01) with the largest mean |d luma| over its mean (the audit's list), the candidate
   for the largest gain or harm;
2. seam: the seam detector's largest component (from the seam table's first listed component);
3. touched, neither: among lit tiles whose plan cells are at least half acted and that changed at all, the one at
   the median of the relative change.
Prints x, y of a 320 px window centred on each.
"""
import re
import sys

import numpy as np

z = np.load(sys.argv[1])
pre, seam, W = sys.argv[2], sys.argv[3], int(sys.argv[4])
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
w, h = int(info['width']), int(info['height'])
act = np.fromfile(pre + '-act.f32', dtype='<f4').reshape(h, w)
mt = z['mt']
dab = z['dab'] / np.maximum(z['mt'], 1e-12)  # mean |d luma| over the tile's mean, as the audit's list
c = int(round(w / mt.shape[1]))
lit = mt > 0.01
share = np.zeros_like(mt)
for ty in range(mt.shape[0]):
    for tx in range(mt.shape[1]):
        share[ty, tx] = (act[ty * c:ty * c + c, tx * c:tx * c + c] > 0).mean()
H = mt.shape[0] * 64


def win(cx, cy):
    return max(0, min(W - 320, int(cx) - 160)), max(0, min(H - 320, int(cy) - 160))


d1 = np.where(lit, dab, -1)
ty, tx = np.unravel_index(np.argmax(d1), d1.shape)
print('1-largest-change %d %d (tile %d, %d: dab %.3f, act share %.2f)' % (win(tx * 64 + 32, ty * 64 + 32) + (
    tx * 64, ty * 64, d1[ty, tx], share[ty, tx])))
m = re.search(r'^\s+(\d+) px at x (\d+)\.\.(\d+), y (\d+)\.\.(\d+)', open(seam).read(), re.M)
if m:
    k, x0, x1, y0, y1 = (int(v) for v in m.groups())
    print('2-seam %d %d (component %d px at x %d..%d, y %d..%d)' % (win((x0 + x1) / 2, (y0 + y1) / 2) + (
        k, x0, x1, y0, y1)))
else:
    print('2-seam none')
cand = lit & (share >= 0.5) & (dab > 0)
if cand.any():
    med = np.median(dab[cand])
    d3 = np.where(cand, np.abs(dab - med), np.inf)
    ty, tx = np.unravel_index(np.argmin(d3), d3.shape)
    d3 = dab
    print('3-touched-neither %d %d (tile %d, %d: dab %.4f, act share %.2f)' % (win(tx * 64 + 32, ty * 64 + 32) + (
        tx * 64, ty * 64, d3[ty, tx], share[ty, tx])))
else:
    print('3-touched-neither none')
