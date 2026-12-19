"""Review qf-restack, the replacement: fine-detail gain of two masters against the published one, by rule.

    python -I finegain.py <published master> <reviewed master> <desktop master> <tiles.txt from masterdiff>

Places chosen by rule from masterdiff's tile list (reviewed master's fine rms, lit tiles only, mean cube-root
code over 0.2): the tiles at the 50th, 75th, 90th and 99th percentile of fine rms (typical to glinty detail),
and first the flattest lit tile (the control: there a gain is noise, not detail). Per place, on cube-root
luma: the fine band (rms of code - G1(code)) of each master and its ratio to the published one, and the mean
code (a level check). Also the largest per-pixel |reviewed - desktop| in cube-root code over the place.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

K = np.array([0.2126, 0.7152, 0.0722], np.float32)
P, A, B = (tifffile.memmap(p, mode='r') for p in sys.argv[1:4])
rows = []
for line in open(sys.argv[4], encoding='utf-8'):
    if line.startswith('#'):
        continue
    w = line.split()
    rows.append((float(w[3]), float(w[5]), int(w[6]), int(w[7])))
lit = sorted([r for r in rows if r[1] > 0.2])
fr = np.array([r[0] for r in lit])
picks = [('flattest lit (control)', lit[0])]
for q in (50, 75, 90, 99):
    i = int(np.argmin(np.abs(fr - np.percentile(fr, q))))
    picks.append(('p%d of fine rms' % q, lit[i]))


def fine(m, x, y):
    c = np.cbrt(np.maximum(np.asarray(m[y:y + 256, x:x + 256]).astype(np.float32) @ K, 0))
    return float(np.sqrt(((c - ndi.gaussian_filter(c, 1)) ** 2).mean())), float(c.mean()), c


print('# place x y | fine rms published / reviewed / desktop | ratio reviewed, desktop to published | mean code '
      'p / r / d | max |r - d|')
for name, (_, _, x, y) in picks:
    fp, mp, _ = fine(P, x, y)
    fa, ma, ca = fine(A, x, y)
    fb, mb, cb = fine(B, x, y)
    print('%-24s %5d %5d | %.5f %.5f %.5f | %.3f %.3f | %.4f %.4f %.4f | %.5f' % (
        name, x, y, fp, fa, fb, fa / fp, fb / fp, mp, ma, mb, float(np.abs(ca - cb).max())))
