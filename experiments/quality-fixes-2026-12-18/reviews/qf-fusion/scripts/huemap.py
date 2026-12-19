"""qf-review-fusion: where bright colours change hue between two masters (A reference, B arm).

    python -I huemap.py <A> <B> [top]

Per 64 px tile, over pixels whose largest channel in A is over 0.5: the count whose hue (log2 R/G, log2 B/G)
moves by over 0.25 stops, and the median move; then the top tiles, with A's and B's median luma there.
"""
import sys

import numpy as np
import tifffile

T = 64
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
ma, mb = tifffile.memmap(sys.argv[1], mode='r'), tifffile.memmap(sys.argv[2], mode='r')
top = int(sys.argv[3]) if len(sys.argv) > 3 else 15
H, W = ma.shape[:2]
res = []
for y in range(0, H // T * T, T):
    a = np.asarray(ma[y:y + T]).astype(np.float32)
    b = np.asarray(mb[y:y + T]).astype(np.float32)
    for x in range(0, W // T * T, T):
        aa, bb = a[:, x:x + T], b[:, x:x + T]
        m = (aa.max(-1) > 0.5) & (aa.min(-1) > 1e-4) & (bb.min(-1) > 1e-4)
        if m.sum() < 20:
            continue
        ha = np.stack([np.log2(aa[m][:, 0] / aa[m][:, 1]), np.log2(aa[m][:, 2] / aa[m][:, 1])], -1)
        hb = np.stack([np.log2(bb[m][:, 0] / bb[m][:, 1]), np.log2(bb[m][:, 2] / bb[m][:, 1])], -1)
        d = np.sqrt(((hb - ha) ** 2).sum(-1))
        dm = (hb - ha).mean(0)
        res.append(((d > 0.25).sum(), float(np.median(d)), x, y, int(m.sum()), float(np.median(aa[m] @ LUMA)),
                    float(np.median(bb[m] @ LUMA)), dm))
res.sort(key=lambda r: -r[0])
print('tiles with bright pixels: %d; with >= 50 px moved over 0.25 stops: %d' % (
    len(res), sum(1 for r in res if r[0] >= 50)))
for n, med, x, y, k, la, lb, dm in res[:top]:
    print('  (%d,%d): %d of %d px over 0.25 stops, median move %.3f, mean move R/G %+.2f B/G %+.2f; median luma '
          'A %.2f B %.2f' % (x, y, n, k, med, dm[0], dm[1], la, lb))
