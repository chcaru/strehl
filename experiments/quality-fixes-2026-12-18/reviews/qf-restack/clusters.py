"""Review qf-restack: multicoloured clusters inside bright glints (the dragonfly's fault at (5765, 2750)).

    python -I clusters.py <a.npy> <out.txt>

On PQ codes (10 bit): a pixel is a colour outlier when its chroma (R - Y, B - Y) departs from the 5 x 5 median
by more than 120 codes and its PQ luma is at least 450 (about 100 nits: inside a glint, not on the ground).
Outliers within 2 px of each other are joined (a dilation by 2, then 8-connectivity); a cluster of at least
6 outlier pixels whose outliers point in at least two opposite hue directions (some with R - Y up, some with
B - Y up) is reported. Prints the count and writes each cluster's centre, outlier count and the share of
each direction, largest first. Fooled by real multicoloured sparkle (iridescent scales): look at each place.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

K = np.array([0.2627, 0.6780, 0.0593], np.float32)
a = np.load(sys.argv[1], mmap_mode='r')
h = a.shape[0]
found = []
for y0 in range(0, h, 512):
    ya, yb = max(0, y0 - 8), min(h, y0 + 520)
    p = np.asarray(a[ya:yb]).astype(np.float32)
    y = p @ K
    c = np.stack([p[..., 0] - y, p[..., 2] - y], -1)
    m = np.stack([ndi.median_filter(c[..., i], 5) for i in range(2)], -1)
    e = c - m
    out = (np.abs(e).max(-1) > 120) & (y >= 450)
    grown = ndi.binary_dilation(out, iterations=2)
    lab, n = ndi.label(grown, structure=np.ones((3, 3)))
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        sel = (lab[sl] == i) & out[sl]
        k = int(sel.sum())
        if k < 6:
            continue
        er, eb = e[sl][..., 0][sel], e[sl][..., 1][sel]
        red, blue = float(np.mean(er > 120)), float(np.mean(eb > 120))
        if red == 0 or blue == 0:
            continue
        cy = (sl[0].start + sl[0].stop) // 2 + ya
        if not (y0 <= cy < y0 + 512):
            continue
        cx = (sl[1].start + sl[1].stop) // 2
        found.append((k, cx, cy, red, blue))
found.sort(reverse=True)
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    f.write('# %s: multicoloured clusters in glints %d\n# outliers x y share_red_up share_blue_up\n' % (
        sys.argv[1], len(found)))
    for r in found:
        f.write('%d %d %d %.2f %.2f\n' % r)
print(sys.argv[1], 'clusters', len(found), found[:5])
