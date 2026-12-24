"""What a person would see: the lane's own finished pictures (the bar's recipe; the replay's change carried into the master), haze rule against the form.    python -B eye.py      (light)
Every pit of the beetle's pit window that I could find by eye on today's picture, not the two that the lane shows only. 160 px crops (the committed sheet is native x1): today, haze rule, parts 1 and 2, form (c 0.1).
Printed: change in steps of 255 (greatest of the three colours) inside the middle 60 px, median and 90 %: haze rule against today, form against the haze rule."""
import json
import cv2
import numpy as np
F = 'G:/strehl-work/qf-pitfloor/finished-next/'
w = json.load(open(F + 'where.json'))
p = {n: np.load(F + 'bar-%s.npy' % n)[..., :3] for n in ('today', 'cf', 'cf-1-sure', 'all-foreign')}
p = {n: (v / 257. if v.dtype == np.uint16 else v * 255.) for n, v in p.items()}
print(w, p['today'].shape)
d = lambda a, b: np.abs(p[a] - p[b]).max(2)      # noqa: E731
A, B = d('cf', 'today'), d('all-foreign', 'cf')
for t, v in (('haze rule against today', A), ('form against haze rule', B)):
    print('whole window, %s: over 5 steps %.3f, over 15 steps %.3f of the px; median %.1f' % (t, (v > 5).mean(), (v > 15).mean(), np.median(v)))
cv2.imwrite('G:/strehl-work/qf-review-pitfloor/gr/bar.png', cv2.resize(np.hstack([p['cf'], p['all-foreign']])[..., ::-1].astype(np.uint8), None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA))
PITS = json.load(open('G:/strehl-work/qf-review-pitfloor/gr/pits.json')) if __import__('os').path.exists('G:/strehl-work/qf-review-pitfloor/gr/pits.json') else {}
rows = []
for n, (ux, uy) in PITS.items():
    r, c = uy - w['first_uy'], ux - w['first_ux']
    m = np.s_[r - 30:r + 30, c - 30:c + 30]
    q = lambda v: '%4.1f %5.1f' % (np.median(v[m]), np.percentile(v[m], 90))      # noqa: E731
    print('  %-4s (%d, %d) haze rule against today %s | form against haze rule %s' % (n, ux, uy, q(A), q(B)))
    k = np.s_[r - 80:r + 80, c - 80:c + 80]
    rows.append(np.hstack([np.pad(v[k][..., ::-1].astype(np.uint8).repeat(2, 0).repeat(2, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in p.values()]))
if rows:
    cv2.imwrite('../crops/next-eye.png', np.vstack(rows))
