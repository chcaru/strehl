"""qf-closeupp0: the ground round the animal, in the linear master and in the finished HDR file.

    python -I ground.py <master.tiff> <export.avif or -> <out txt> <label> [plant=<nits>]

The animal: master luminance (Rec.709 weights, 8 x 8 px means) over 0.004, closed over 5 cells, pieces over 400 cells,
grown by nothing. Everything else is outside; the distance to the animal is in native px. Reads:
  1. master: median luminance outside by distance, with the per-pixel standard error unimportant at these counts.
  2. export: light in nits (Rec.2020 luminance, PQ decoded) outside by distance: share of px at exactly 0, share over
     0.05 nits, 99.9th percentile; and the 400 px squares, all of them over 60 px from the animal, holding the most
     light. Hairs, dust and faint out-of-focus parts under the threshold count as outside: they show up as the places
     named, to be looked at.
plant=<nits> adds that light to the export everywhere before reading: the input the reading must catch.
"""
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs as P

mas, exp, out, label, *o = sys.argv[1:]
plant = float(o[0].split('=')[1]) if o else 0.0
a = tifffile.imread(mas) @ np.array([.2126, .7152, .0722], np.float32)
H, W = a.shape
c = cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
m = cv2.morphologyEx((c > 0.004).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
keep = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 400])
d = cv2.distanceTransform((~keep).astype(np.uint8), cv2.DIST_L2, 5) * 8
L = ['%s: animal %.1f %% of the frame, largest distance from it %.0f px' % (label, 100 * keep.mean(), d.max())]
edges = [8, 30, 60, 100, 150, 200, 300, 400, 600, 800, 1200, 2000]
D = cv2.resize(d, (W, H), interpolation=cv2.INTER_NEAREST)
if exp != '-':
    e = P.load(exp) @ P.LUM + plant
for lo, hi in zip(edges[:-1], edges[1:]):
    s = (D >= lo) & (D < hi)
    if s.sum() < 5000:
        continue
    q = '  %4d-%4d px: master median %.6f (10 %%: %.6f, 90 %%: %.6f)' % (lo, hi, *np.percentile(a[s], [50, 10, 90]))
    if exp != '-':
        v = e[s]
        q += '; export black %.2f %%, over 0.05 nits %.3f %%, 99.9th %.3f nits' % (100 * (v <= 0).mean(), 100 * (v > .05).mean(), np.percentile(v, 99.9))
    L.append(q)
if exp != '-':
    far = (D > 60)
    x = np.where(far, e, 0)
    b = cv2.resize(x, (W // 100, H // 100), interpolation=cv2.INTER_AREA)
    g = cv2.boxFilter(b, -1, (4, 4), anchor=(0, 0))
    pts = []
    for _ in range(5):
        y0, x0 = np.unravel_index(np.argmax(g[:-4, :-4]), g[:-4, :-4].shape)
        pts.append('(%d, %d) mean %.3f nits, brightest %.1f' % (x0 * 100, y0 * 100, g[y0, x0], x[y0 * 100:y0 * 100 + 400, x0 * 100:x0 * 100 + 400].max()))
        g[max(y0 - 5, 0):y0 + 6, max(x0 - 5, 0):x0 + 6] = 0
    L.append('  400 px squares with the most light over 60 px from the animal: ' + '; '.join(pts))
print('\n'.join(L))
open(out, 'a', newline='\n').write('\n'.join(L) + '\n')
