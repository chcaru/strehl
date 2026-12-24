"""Point 8 of the proposal: is the light that moves in the calmest cells right or wrong?    FOLD_DEV=cpu python -B calm.py      (light; after hold.py)
The very cells of the lane's small.py (its rule and its places, from its saved arms). Against plane A of hold.py: is the light (Gauss 6 px) nearer A in the form than under the haze rule, px by px,
and how far off is it; the same against the range of the 17 planes round A, which no choice of a wrong pair in the cell can spoil."""
import sys
import cv2
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-pitfloor/experiments/quality-fixes-2026-12-18/qf-pitfloor/scripts')
import stage      # noqa: E402
import own        # noqa: E402
G = lambda v, s: cv2.GaussianBlur(v.astype(np.float32), (0, 0), s)      # noqa: E731
con = lambda u: (ndi.gaussian_filter(u, 1) - ndi.gaussian_filter(u, 5)) / np.maximum(ndi.gaussian_filter(u, 5), 8)      # noqa: E731
for tag, X, Y in (('beP', 2560, 2048), ('dfly2', None, None)):
    z = np.load('G:/strehl-work/qf-pitfloor/stage/small-%s-next.npz' % tag)
    h = np.load(own.OUT + 'out/hold-%s.npz' % tag)
    X, Y = int(z['x']), int(z['y'])
    t, light = con(z['today']), ndi.gaussian_filter(z['today'], 6)
    H, W = t.shape
    shown = [(9503 - uy - 2 * X, ux - 2 * Y) for ux, uy in stage.PLACES.get(tag[:2], {}).values()]
    cells = sorted((float(t[y:y + 96, x:x + 96].std()), y, x) for y in range(80, H - 176, 96) for x in range(80, W - 176, 96)
                   if np.median(light[y:y + 96, x:x + 96]) > 40 and all(np.hypot(y + 48 - b, x + 48 - a) > 150 for a, b in shown))[:10]
    A, r, k, f = G(h['A'], 6), np.kron(h['r'], np.ones((48, 48), np.float32)), G(z['rule cf'], 6), G(z['all, foreign .1'], 6)
    f3 = G(z['all, foreign .03'], 6)
    print(tag, 'cell upright | r of the pair | light of A | off A, %: today, haze, form .03, form .1 | of px that move by over 5 %: share, nearer A in the form | out of the 17 planes, % of px: haze, form')
    for s, y, x in cells:
        c = np.s_[y:y + 96, x:x + 96]
        off = lambda v: 100 * (np.abs(v[c] - A[c]) / np.maximum(A[c], 8)).mean()      # noqa: E731
        m = np.abs(f[c] - k[c]) > .05 * np.maximum(k[c], 8)
        n = (np.abs(f[c] - A[c]) < np.abs(k[c] - A[c]))[m].mean() if m.any() else -1
        out = [100 * ((G(z[q], 1.5)[c] > 1.05 * h['top'][c] + 2) | (G(z[q], 1.5)[c] < h['low'][c] / 1.05 - 2)).mean() for q in ('rule cf', 'all, foreign .1')]
        print('  (%5d, %5d) %.2f %6.0f | %5.1f %5.1f %5.1f %5.1f | %.2f %5.2f | %5.1f %5.1f' % (2 * Y + y + 48, 9503 - 2 * X - x - 48, r[c].mean(), A[c].mean(), off(light), off(k), off(f3), off(f), m.mean(), n, *out))
