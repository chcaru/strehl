"""Does the judge's own noise flatter the lower end held?    python -B unseen.py    light, on the processor

In the discs the candidate's px are nearly all the least of the near planes, and the two judging planes A and A + 1 are among them. Here that least value is taken with A and A + 1, and
without them, over the crossed windows' places on plain skin (as discs.py). If 'without' falls far, the gain was shared noise.
Also makes the sheets: today, held, haze rule, rule and held, rule with F5 and held, one captured plane (four shots joined); camera colour with one fixed white balance."""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter

import cv2
import fold
import discs_places as DP

band = lambda v, a, b: ((lo := gaussian_filter(v.astype(np.float64), b)), (gaussian_filter(v.astype(np.float64), a) - lo) / np.maximum(lo, 1e-6))[1]      # noqa: E731
H, rows, z = 36, [], np.load('G:/strehl-work/qf-pitfloor/stage/discs.npz')
print('kept/alike, fine band and coarse band: the least of planes A-4 to A+5; the same without A and A+1; the least of all planes without them')
for tag, places in DP.AT.items():
    S = fold.opened(tag)
    for ux, uy, A, what in places:
        y, x = ux - 2 * S.y, 9503 - uy - 2 * S.x
        c = np.s_[(y - H) // 2:(y + H) // 2, (x - H) // 2:(x + H) // 2]
        a = np.asarray(S.a[(slice(None), slice(0, 12)) + c])
        g = lambda v: fold.picture(v, 1)      # noqa: E731
        near, out = [j for j in range(A - 4, A + 6)], [j for j in range(S.n) if j not in (A, A + 1)]
        s = gaussian_filter(np.mean([g(a[j]) for j in near[:9]], 0), 3)
        inner = np.zeros(s.shape, bool)
        inner[12:-12, 12:-12] = True
        m = inner & ~binary_dilation(s > 1.25 * np.percentile(s[inner], 30), iterations=5)
        cov = lambda p, q: float(((p[m] - p[m].mean()) * (q[m] - q[m].mean())).mean())      # noqa: E731
        t = []
        for v in (a[near].min(0), a[[j for j in near if j not in (A, A + 1)]].min(0), a[out].min(0)):
            for f in ((.8, 3), (2, 6)):
                p, q, u = band(g(a[A]), *f), band(g(a[A + 1]), *f), band(g(v), *f)
                k = max(cov(p, q), 1e-12)
                t.append('%.2f/%.2f' % (cov(u, p) / k, cov(u, p) / np.sqrt(cov(u, u) * k)))
        print('%d,%d %-12s  %s' % (ux, uy, what, '   '.join(' '.join(t[i:i + 2]) for i in (0, 2, 4))))
        cc = np.s_[:, y - H:y + H, x - H:x + H]
        P = [z[tag + '|' + n][cc] for n in ('today', 'held', 'rule cf', 'cf, held', 'cf + F5, held')] + [fold.picture(a[A])]
        w = np.array([2.0, 1.0, 1.55])[:, None, None]
        k = .35 / np.median(P[-1][1])
        rows.append(np.hstack([np.pad((255 * np.clip(np.rot90(np.moveaxis(v * w * k, 0, 2)), 0, 1) ** .55).astype('u1').repeat(4, 0).repeat(4, 1), ((0, 4), (0, 4), (0, 0)), constant_values=128) for v in P]))
for n, q in (('discs-1', rows[:3]), ('discs-2', rows[3:6]), ('discs-3', rows[6:])):
    cv2.imwrite('G:/strehl-work/qf-pitfloor/look/%s.png' % n, np.vstack(q)[..., ::-1])
