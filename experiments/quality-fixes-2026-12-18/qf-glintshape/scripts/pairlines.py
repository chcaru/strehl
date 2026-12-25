"""New weave (weave4.py's count), torn rims (rims.py's), for pictures v-<name>.npy.  python pairlines.py <window> <name> ...   'where' among the names: where the rims tear.
The reviewers' code, their own functions, today's picture taken from my replay."""
import os, sys, numpy as np
W = sys.argv[1]; names = [n for n in sys.argv[2:] if n != 'where']; os.environ['WIN'] = W; keep = sys.argv; sys.argv = ['x']
from common import OUT, REF, window
import weave as v
from scipy import ndimage as nd
w = window(W); X, Y = w.where(0, 0); c0 = v.weave(v.A); A = np.load(OUT / W / 'today.npy'); hot = A[..., 1] > 6000; lab, n = nd.label(hot); sz = nd.sum(hot, lab, range(1, n + 1)); hot = np.isin(lab, 1 + np.flatnonzero(sz >= 12))
k = (nd.distance_transform_edt(~hot) <= 10) & (nd.distance_transform_edt(hot) <= 4); e = 684 if W == 'dragonfly' else 32; k[:e], k[-e:], k[:, :e], k[:, -e:] = [False] * 4
def torn(p):
    out = np.zeros(p.shape[:2], bool)
    for c in range(3): x = np.ascontiguousarray(p[..., c]).astype(np.float32); m = nd.median_filter(x, 5); m1 = np.maximum(m, 20); out |= (x < .5 * m1 - 10) | (x > 2 * m1 + 10)
    return out
T0 = torn(A); print(W, 'glints %d | today: torn rims %.3f %% of %d px' % (len(v.ids), 100 * T0[k].mean(), k.sum()))
for n in names:
    p = np.load(REF / f'{W}-q3-r4.npy') if n == 'ref4' else np.load(OUT / W / f'v-{n}.npy'); c = v.weave(p[..., 1]); new = (c > .04) & (c0 < .02); f = np.bincount(v.own[v.halo & new], minlength=v.N + 1)[v.ids] >= 30; t = torn(p)
    print('  %-12s J new weave on %3d glints (%.1f %%), %.3f %% of the halo | K torn rims %.3f %%' % (n, f.sum(), 100 * f.mean(), 100 * new[v.halo].mean(), 100 * t[k].mean()), flush=True)
    if 'where' in keep:
        import cv2; d = cv2.boxFilter((t & k).astype(np.float32) - (T0 & k), -1, (25, 25), normalize=False); P = []
        for _ in range(8): i, j = np.unravel_index(d.argmax(), d.shape); P.append((X + int(j), Y + int(i), int(d[i, j]))); d[max(i - 40, 0):i + 40, max(j - 40, 0):j + 40] = -9
        print('     worst (x, y, more torn px in 25):', P)
