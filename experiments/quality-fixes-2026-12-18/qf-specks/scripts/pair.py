"""qf-specks: what the switch changes in a master, and whether the brightest points of light move.

    python -I pair.py <off master> <on master> <out txt>

DN of the base exposure (the master times 15871), any channel. The places changed: connected sets over 5 DN. Points of
light: the 500 brightest local peaks (over the 15 x 15 mean) of the off master, at least 25 px apart: how far does the
on master stand from the off master within 1 px of each?"""
import sys
import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

a, b, out = sys.argv[1:4]
A, B = tifffile.imread(a)[..., :3] * 15871, tifffile.imread(b)[..., :3] * 15871
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


D = B - A
d = np.abs(D).max(2)
say('%s against %s: pixels unchanged %.4f, changed over 1 DN %d, over 5 DN %d, over 50 DN %d; largest fall %.0f, largest rise %.0f DN' % (
    b, a, (d == 0).mean(), (d > 1).sum(), (d > 5).sum(), (d > 50).sum(), -D.min(), D.max()))
lab, n = ndi.label(d > 5, np.ones((3, 3)))
m = A.max(2)
soft = cv2.blur(m, (15, 15))
rows = []
for i, s in enumerate(ndi.find_objects(lab)):
    q = d[s] * (lab[s] == i + 1)
    j, k = np.unravel_index(np.argmax(q), q.shape)
    y, x = s[0].start + j, s[1].start + k
    c = int(np.argmax(np.abs(D[y, x])))
    rows.append((d[y, x], x, y, 'RGB'[c], A[y, x, c], B[y, x, c], soft[y, x]))
rows.sort(reverse=True)
say('places changed by over 5 DN: %d; on dark ground (15 x 15 mean under 30 DN) %d' % (n, sum(r[6] < 30 for r in rows)))
for r in rows[:25]:
    say('  (%d, %d) %s: %.0f -> %.0f DN, surroundings %.0f' % (r[1], r[2], r[3], r[4], r[5], r[6]))
p = m - soft
mx = cv2.dilate(p, np.ones((25, 25)))
y, x = np.nonzero((p == mx) & (p > 0))
o = np.argsort(-p[y, x])[:500]
ch = np.array([(np.abs(D[max(v - 1, 0):v + 2, max(u - 1, 0):u + 2]).max() / A[v, u].max()) for v, u in zip(y[o], x[o])])
say('the 500 brightest points of light (%.0f to %.0f DN): largest change %.2e of the peak, 99 %% %.2e, median %.2e; over 1 %%: %d' % (
    m[y[o], x[o]].min(), m[y[o], x[o]].max(), ch.max(), np.percentile(ch, 99), np.median(ch), (ch > .01).sum()))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
