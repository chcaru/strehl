"""Square boxes round small glints: how large and how square a small glint's bright spot is against the sharp shot's. From the finished arrays, no card.
    python -B boxes.py
The 200 smallest glints of each subject. Spot: the joined px over half the glint's own top (3 x 3 mean), in green. Printed: its size over the shot's; how much of the smallest upright box round it it fills (a round or slanted spot 0.6 to 0.8, a box 1); glints that fill over 0.9 of a box of at least 5 x 5 px; and the steepest step from one px to the next at its edge, over its top.
Must fail: "made", the shot itself with its spot widened to its box."""
import cv2
from scipy import ndimage as nd

from fin import *

b3 = lambda v: cv2.blur(np.ascontiguousarray(v), (3, 3))


def spot(c, raw=False):
    g = c[..., 1]
    m = b3(g)[42:54, 42:54]
    i, j = np.unravel_index(m.argmax(), m.shape)
    lab, _ = nd.label(g >= m[i, j] / 2)
    k = lab[42 + i, 42 + j]
    if not k:
        return None
    s = lab == k
    b = nd.find_objects(s.astype(int))[0]
    h, w = (q.stop - q.start for q in b)
    step = max(np.abs(np.diff(g[b], axis=0)).max(initial=0), np.abs(np.diff(g[b], axis=1)).max(initial=0)) / m[i, j]
    return s.sum(), s.sum() / (h * w), min(h, w), step, b


for name in SUBJECTS:
    if name == 'beetle':
        z = np.load(OUT / name / 'glints.npz')
        P, cuts = z['P'], z['cuts']
    else:
        P = np.load(R3 / name / 'found.npz')['P']
        cuts = np.zeros((len(P), 96, 96, 3), 'f4')
        for f in (R3 / name / 'part').glob('*.npz'):
            z = np.load(f)
            if len(z['which']):
                cuts[z['which']] = z['cuts']
    base = [spot(c) if c.any() else None for c in cuts]
    ks = sorted((k for k in range(len(P)) if base[k]), key=lambda k: (base[k][0], k))[:200]
    print('%s, the 200 smallest glints: %d to %d px in the shot' % (name, base[ks[0]][0], base[ks[-1]][0]))
    A = {a: arm(name, a) for a in ARMS[name]}
    for a in ('the shot', *A, 'made'):
        r = []
        for k in ks:
            i, j, _ = P[k]
            if a in A:
                c = A[a][i - 48:i + 48, j - 48:j + 48]
            else:
                c = cuts[k].copy()
                if a == 'made':
                    q = base[k][4]
                    s = np.s_[max(q[0].start - 1, 0):q[0].stop + 1, max(q[1].start - 1, 0):q[1].stop + 1]
                    c[s] = c[s].max((0, 1))
            q = spot(c)
            if q:
                r.append((q[0] / base[k][0], q[1], q[1] > .9 and q[2] >= 5, q[3]))
        r = np.array(r, float)
        print('  %-18s size over the shot\'s %.2f, fills %.2f of its box, %3d boxes, steepest step %.2f' % (a, *np.median(r[:, :2], 0), r[:, 2].sum(), np.median(r[:, 3])), flush=True)
