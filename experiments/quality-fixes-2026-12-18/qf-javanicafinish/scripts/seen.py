"""How much of two finished pictures differs to the eye, and whether one has faults the other has not.

    python seen.py <A avif> <B avif> [<spots json: [{x, y, area}, ...] in full-size pixels>]

Works at full size or Web size (both files the same size). Difference: delta E ITP (BT.2124: 720 times the distance in ICtCp with
half the weight on Ct; 1 is just noticeable side by side at the best adaptation). Printed: pixels over 1, 3 and 10, connected
spots of 4 px or more over 3 and over 10, channels at the 1000 nit limit, and for every place of the spots file whether it
differs by more than 3 on 4 px or more within 6 px (at Web size within 3 px, 1 px or more).
"Hard edges": the 99.9th percentile, inside the changed spots grown by 2 px, of the step between neighbours in ITP units.
Control: A against itself gives 0, and A against A times 1.02 must be seen everywhere light is (printed first).
"""
import json
import sys

import cv2
import numpy as np

import pairs as P

LMS = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]], np.float32) / 4096
ITP = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]], np.float32) / 4096


def itp(a):
    v = P.pq_enc(np.maximum(a, 0) @ LMS.T).astype(np.float32) @ ITP.T
    v[..., 1] *= .5
    return 720 * v


def de(a, b):
    return np.sqrt(((a - b) ** 2).sum(-1))


A, B = P.load(sys.argv[1]).astype(np.float32), P.load(sys.argv[2]).astype(np.float32)
c = A[A.shape[0] // 4:A.shape[0] // 2, A.shape[1] // 4:A.shape[1] // 2]
q = de(itp(c), itp(c * 1.02))
print('control: same picture %.3f; 2 %% more light, share over 0.1: %.2f, median %.2f' % (de(itp(c), itp(c)).max(), (q > .1).mean(), np.median(q)))
a, b = itp(A), itp(B)
d = de(a, b)
print('size', d.shape[::-1], 'pixels over 1: %d, over 3: %d, over 10: %d' % tuple((d > t).sum() for t in (1, 3, 10)))
for t in (3, 10):
    st = cv2.connectedComponentsWithStats((d > t).astype(np.uint8), connectivity=8)[2][1:, 4]
    print('  spots over %d: %d, of 4 px or more: %d' % (t, len(st), (st >= 4).sum()))
near = cv2.dilate((d > 3).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
for n, v, raw in (('A', a, A), ('B', b, B)):
    step = np.maximum(np.pad(de(v[1:], v[:-1]), ((0, 1), (0, 0))), np.pad(de(v[:, 1:], v[:, :-1]), ((0, 0), (0, 1))))
    print('  %s: pixels with a channel at 999 nits or more %d; hard edges %.0f (median step %.1f)' % (
        n, (raw.max(-1) >= 999).sum(), np.percentile(step[near], 99.9), np.median(step[near])))
if len(sys.argv) > 3:
    s = json.load(open(sys.argv[3]))
    f = d.shape[1] / 9504
    r, need = (6, 4) if f == 1 else (3, 1)
    hit = []
    for p in s:
        x, y = int(p['x'] * f), int(p['y'] * f)
        w = d[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1]
        hit.append((int((w > 3).sum() >= need), float(w.max()), p.get('pinned')))
    h = np.array([(v[0], v[1]) for v in hit])
    print('  places seen: %d of %d' % (h[:, 0].sum(), len(h)))
    if hit[0][2] is not None:
        u = np.array([v[2] == 0 for v in hit])
        print('  of the %d places with no burnt site: %d seen, median largest difference %.1f; the others: %d of %d, %.1f' % (
            u.sum(), h[u, 0].sum(), np.median(h[u, 1]), h[~u, 0].sum(), (~u).sum(), np.median(h[~u, 1])))
