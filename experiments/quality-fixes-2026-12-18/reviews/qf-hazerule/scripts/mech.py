"""Why is a place bright?   python -B mech.py <tag> <rect> <x>,<y> ...      picture px, master orientation; under locked.py

For each place and level 2 to the base (7): the greatest level-0 evidence M over the noise floor (2 units) and its plane; the ramp t; for today's weight and for the rule's the
planes that carry the sum, with their share, r, the plane's own light there (its Gaussian level, green, DN) and its fine contrast; the slots' shares after the rule and the tail's; what the
two half-stacks finish at. Then the finished light: default, exact rule, slots; the rule at one level only; each half-stack alone; the greatest light of any plane, and its plane;
the light of the planes round the nearest textured block's sharp plane.
"""
import sys

import numpy as np
import torch

import st as T
from st import S
from stageb import Q, SL, U

tag, r = sys.argv[1], int(sys.argv[2])
P = T.load(tag, r)
x0, y0, w, h = S.RECTS[tag][r]
n = len(P['W2'])
light = T.light(P)
con, ab = T.contrast(P, tag, r)
print('noise line: variance = %.4f light + %.2f' % ab)
W = {q: P['W%d' % q].double() for q in range(2, 7)}
W[7] = torch.stack([Q.blur5(x[None], 2)[0] for x in P['W6']]).double()
fin = lambda b: S.green(S.finish(P, b).numpy())  # noqa: E731
A = {'default': fin(S.bands(P, None)), 'exact': fin(S.bands(P, {})), 'slots': fin(SL.bands(P, {}))}
for q in '234567':
    A['only %s' % q] = fin(S.bands(P, {}, only=q))


def half(k, spec):
    """One half-stack alone, its own greatest evidence not used: the shared one, as in the fold."""
    out = []
    for q in range(2, 8):
        v = W[q] * (U.factor(P, q, **U.III) if spec else 1)
        v, L = v[k::2], P['L%d' % q][k::2]
        d = v.sum(0)
        s = (torch.einsum('jyx,jcyx->cyx', v, L.double()) / d.clamp(min=1e-300)).float()
        m = P['L%d' % q].mean(0)
        out.append(torch.where(d > 0, m + P['blend%d' % q] * (s - m), m))
    return out


for k in (0, 1):
    A['rule, half %d' % k] = fin(half(k, True))
    A['default, half %d' % k] = fin(half(k, False))
J = T.Judge(tag, r)
from scipy.ndimage import distance_transform_edt  # noqa: E402
kb = J.k[tuple(distance_transform_edt(~J.tex, return_distances=False, return_indices=True))]
for a in sys.argv[3:]:
    X, Y = map(int, a.split(','))
    x, y = X // 2 - x0, Y // 2 - y0
    print('\n=== %d,%d (rectangle px %d,%d); nearest textured block\'s plane %d' % (X, Y, x, y, kb[min(y // 16, J.bh - 1), min(x // 16, J.bw - 1)]))
    print('finished green, mean of 9 x 9: ' + '; '.join('%s %.1f' % (k, v[y - 4:y + 5, x - 4:x + 5].mean()) for k, v in A.items()))
    c = light[2][:, y >> 2, x >> 2].numpy()
    print('planes\' own light (level 2): greatest %.1f at plane %d; ' % (c.max(), c.argmax()) + ' '.join('%d:%.0f' % (j, c[j]) for j in range(0, n, max(n // 26, 1))))
    for q in range(2, 8):
        i = (slice(None), y >> q, x >> q)
        e, ww, li = P['e0_%d' % q][i], W[q][i], light[q][i]
        M = e.max()
        f = U.factor(P, q, **U.III)[i]
        t = float(((M / Q.GATE - .7) / .7).clamp(0, 1))
        o = []
        for v in (ww, ww * f):
            s = v / v.sum().clamp(min=1e-300)
            top = s.argsort(descending=True)[:4]
            o.append('light %.1f by ' % (s * li).sum() + ' '.join('%d(%.2f, r %.2f, %.0f DN, contrast %.3f)' % (j, s[j], e[j] / M, li[j], con[q][i][j]) for j in top.tolist()))
        sl = [SL.Slots((1, 1), 1) for _ in range(2)]
        for j in range(n):
            sl[j % 2].add(e[j].view(1, 1), ww[j].float().view(1, 1), li[j].float().view(1, 1, 1))
        sl[0].join(sl[1])
        _, g = sl[0].gains(**U.III)
        z = (g[:, 0, 0] * sl[0].S[:, 0, 0, 0])
        tail = float(z[-1] / z.sum().clamp(min=1e-38))
        ok, m = sl[0].finish(**U.III)
        h2 = [float((ww * f)[k::2] @ li[k::2].double() / (ww * f)[k::2].sum().clamp(min=1e-300)) for k in (0, 1)]
        print(' level %d: M %.2f floors, plane %d; t %.2f; blend %.2f | today: %s | rule: %s | slots %.1f, tail\'s share %.3f | halves %.1f %.1f' % (
            q, M / Q.GATE, e.argmax(), t, P['blend%d' % q][y >> q, x >> q], *o, float(m), tail, *h2))
