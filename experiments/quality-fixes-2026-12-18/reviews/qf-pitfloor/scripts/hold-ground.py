"""The ground of stacks that did not make the form, replay arms.    FOLD_DEV=cpu python -B hold-ground.py      (light)
Ground without a light level of the arms: px where the captured planes' MEAN carries no fine grain (as ground2.py's outline: fine band over 9 px against the noise of its light), joined over
40,000 px, 30 px in from it. Mean, median, 99 % of the green; mean change from the haze rule; share of px up and down by over 1 DN."""
import sys
import cv2
import numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-pitfloor/experiments/quality-fixes-2026-12-18/qf-pitfloor/scripts')
import fold      # noqa: E402
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)      # noqa: E731
for tag, f in (('dfly0', 'cost-dfly0'), ('dfly2', 'small-dfly2-next'), ('weevil1', 'cost-weevil1'), ('weevil0', 'small-weevil0-next'), ('jav1', 'cost-jav1'), ('beF', 'choice-beF-three'), ('cyA', 'choice-cyA-three')):
    z = np.load('G:/strehl-work/qf-pitfloor/stage/%s.npz' % f)
    v = z['today'].astype(np.float32)
    d = G(v, .8) - G(v, 3)
    e = np.sqrt(G(d * d, 9)) / np.sqrt(np.maximum(G(v, 9), 1) + 4)
    dark = (G(v, 9) < 15)
    base = np.median(e[dark]) if dark.sum() > 5000 else 0
    m = ((e < 2 * base) & (G(v, 9) < 25)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 40000]).astype(np.uint8)
    g = cv2.distanceTransform(m, cv2.DIST_L2, 5) > 30
    g[:80], g[-80:], g[:, :80], g[:, -80:] = [False] * 4
    print(tag, 'smooth dark px', g.sum())
    if g.sum() < 3000:
        continue
    for k in z.files:
        if z[k].ndim == 2 and k in ('today', 'rule cf', 'cf from 1', 'cf 1, sure', 'all, foreign .03', 'all, foreign .1'):
            q, c = z[k][g], z['rule cf'][g]
            print('   %-18s %6.2f %6.2f %6.1f | %+.3f | %.2f %% up, %.2f %% down' % (k, q.mean(), np.median(q), np.percentile(q, 99), (q - c).mean(), 100 * (q - c > 1).mean(), 100 * (q - c < -1).mean()))
