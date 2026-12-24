"""Is the PLAIN skin's texture in the frames, or under their noise?    python -B plainskin.py <kept windows> <referee's json> <master> [<master> ...]     light

referee.py's windows hold bright points, which every plane shares; they can carry its figure. Here only px whose 3 px surround, in the mean of 9 planes, is under 1.25 times the 30 % point of
the window, and 5 px off anything brighter. Two bands: fine (0.8 less 3 px) and coarse (2 less 6 px). r(A,B): two neighbouring frames, one shot each. r(far): 24 planes away, so chance.
grain: the shared part, % of the light; noise: the rest of one frame. 4 shots: the r that four shots joined would have, DERIVED from r(A,B). kept/alike as in referee.py."""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, gaussian_filter

keep, log, masters = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3:]
z = np.load(keep + '/plane-000.npz')
xy, H = z['xy'], z['w'].shape[1] // 2
W = np.stack([np.load('%s/plane-%03d.npz' % (keep, i))['w'] for i in range(181)])
p = log['places']
pairs = [q['planes'][0] for q in (p.values() if isinstance(p, dict) else p)]
M = [tifffile.memmap(p, mode='r') for p in masters]
band = lambda v, a, b: ((lo := gaussian_filter(v.astype(np.float64), b)), (gaussian_filter(v.astype(np.float64), a) - lo) / np.maximum(lo, 1e-6))[1]      # noqa: E731
print('%-13s %5s %5s | per band: r(A,B) r(far), grain %% noise %%, 4 shots, kept/alike of each master' % ('upright', 'px', 'DN'))
for q, (x, y) in enumerate(xy):
    A = pairs[q]
    s = gaussian_filter(W[max(A - 4, 0):A + 5, q].mean(0), 3)
    inner = np.zeros(s.shape, bool)
    inner[12:-12, 12:-12] = True
    m = inner & ~binary_dilation(s > 1.25 * np.percentile(s[inner], 30), iterations=5)
    line = '%5d,%5d   %5d %5.0f |' % (y, 9503 - x, m.sum(), np.median(W[A, q][m]) if m.sum() else 0)
    if m.sum() < 150:
        print(line, 'too little plain skin in the window')
        continue
    cov = lambda a, b: float(((a[m] - a[m].mean()) * (b[m] - b[m].mean())).mean())      # noqa: E731
    for f in ((.8, 3), (2, 6)):
        w = {i: band(W[i, q], *f) for i in (A, A + 1, max(A - 24, 0), min(A + 24, 180), max(A - 32, 0))}
        r = lambda i: cov(w[A], w[i]) / np.sqrt(cov(w[A], w[A]) * cov(w[i], w[i]))      # noqa: E731
        c, v, R = cov(w[A], w[A + 1]), cov(w[A], w[A]), r(A + 1)
        far = np.sqrt(np.mean([r(i) ** 2 for i in w if abs(i - A) > 20]))
        line += '  %.2f %.2f, %4.1f %4.1f, %.2f,' % (R, far, 100 * max(c, 0) ** .5, 100 * max(v - c, 0) ** .5, 4 * R / (1 + 3 * R) if R > 0 else 0)
        for t in M:
            u = band(np.asarray(t[y - H:y + H, x - H:x + H, 1]), *f)
            line += ' %.2f/%.2f' % (cov(u, w[A]) / c, cov(u, w[A]) / np.sqrt(cov(u, u) * c)) if c > 0 else ' -'
        line += '  |'
    print(line)
