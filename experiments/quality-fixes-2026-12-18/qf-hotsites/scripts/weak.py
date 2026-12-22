"""qf-hotsites: how many of the ground's remaining dots lie on tracks of sensor sites too weak for the finder.

    python weak.py <scan npz> <hot-sites txt> <warp map> <cover> <dots npz> <arm> <strikes npz>

Sites by their mean excess over all single shots of the pass (scan.py), not mapped, where the surroundings are dark (under
15 DN) in the mean and the lower half of the noise cannot give it (the mean of 428 shots has a scatter of 0.07 DN). For each class:
the share of the arm's off-track dots within 1.5 px of one of its tracks, chance (the tracks moved by eight offsets), and
the share explained, (on - chance) / (1 - chance), classes taken from the strongest down and all together. Then strikes.py's
largest single excess, dots against null places."""
import sys

import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import hs
import paths

z = np.load(sys.argv[1])
fr = int(z['frames'])
ex, md = z['sum_ex'] / fr, z['sum_med'] / fr
S = np.loadtxt(sys.argv[2], skiprows=2, ndmin=2)[:, :2].astype(int)
ex[S[:, 1], S[:, 0]] = 0
ex[:3], ex[-3:], ex[:, :3], ex[:, -3:] = 0, 0, 0, 0
P, cover = paths.placements(sys.argv[3]), float(sys.argv[4])
d, arm = np.load(sys.argv[5]), sys.argv[6]
D = d[arm + '_xy'][~d[arm + '_on']]
OFF = [(9, 0), (-9, 0), (0, 9), (0, -9), (11, 10), (-11, 10), (11, -10), (-11, -10)]
hit = np.zeros((9, len(D)), bool)
print('%d dots off every mapped track' % len(D))
for lo, hi in ((10, 1e9), (8, 10), (6, 8), (5, 6), (4, 5), (3, 4)):
    y, x = np.nonzero((ex >= lo) & (ex < hi) & (md < 15))
    X, Y = paths.forward(x, y, P, cover)
    m = np.ones((hs.H, hs.W), np.uint8)
    u, v = np.rint(X).astype(int).ravel(), np.rint(Y).astype(int).ravel()
    q = (u >= 0) & (u < hs.W) & (v >= 0) & (v < hs.H)
    m[v[q], u[q]] = 0
    t = cv2.distanceTransform(m, cv2.DIST_L2, 5) <= 1.5
    one = np.zeros_like(hit)
    for i, (dx, dy) in enumerate([(0, 0)] + OFF):
        one[i] = t[np.clip(D[:, 1] + dy, 0, hs.H - 1), np.clip(D[:, 0] + dx, 0, hs.W - 1)]
    hit |= one
    f = lambda h: (100 * h[0].mean(), 100 * h[1:].mean(), 100 * (h[0].mean() - h[1:].mean()) / (1 - h[1:].mean()))        # noqa: E731
    print('mean excess %4.0f to %-4s DN: %6d sites | on a track %.1f %%, chance %.1f %%, explained %.1f %% | with all above: %.1f %%, %.1f %%, %.1f %%' % (
        lo, '' if hi > 1e6 else int(hi), len(x), *f(one), *f(hit)))
s = np.load(sys.argv[7])
o = np.array([np.delete(r[4:], int(r[1])) for r in s['rec']])
lit = (o >= s['best'][:, None] / 2).sum(1)
for t in (20, 30, 40, 60, 100):
    a = [100 * ((s['best'] >= t) & k & (s['dot'] == w)).sum() / (s['dot'] == w).sum() for k in (lit == 0, lit > 0) for w in (True, False)]
    print('largest single excess over %3d DN: in one shot of four: dots %.1f %%, null places %.1f %%; in more: %.1f %%, %.1f %%' % (t, *a))
# a sensor site's own mean, for the sample that read highest at each dot
m = ex[s['rec'][:, 3].astype(int), s['rec'][:, 2].astype(int)]
for w, nm in ((True, 'dots'), (False, 'null places')):
    k = s['dot'] == w
    print('%-12s the highest sample comes from a site whose pass mean is: over 5 DN %.1f %%, 3 to 5 %.1f %%, 1 to 3 %.1f %%, under 1 %.1f %%' % (
        nm, *(100 * ((m[k] >= a) & (m[k] < b)).mean() for a, b in ((5, 1e9), (3, 5), (1, 3), (-1e9, 1)))))
