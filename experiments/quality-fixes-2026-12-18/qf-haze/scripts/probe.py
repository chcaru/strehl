"""One small box of the crop, level by level: who carries the weight and what each colour takes, today and under the own rule.

    python probe.py <rect> <own> <sharp plane> <x> <y> <w> <h> [...]          boxes in picture px
Rows: level | today: weight's mean plane, top planes with share, taken R G B, sum so far R G B | own: the same | the sharp plane's sum so far
Every band is expanded to level 0 before the mean, so the sums add up to the light before the clamp.
"""
import sys

import numpy as np
import torch

import fold as F

r, own, kk = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
v = [int(a) for a in sys.argv[4:]]
rx, ry, _, _ = F.RECTS[r]
boxes = [((v[i] // 2 - rx), (v[i + 1] // 2 - ry), v[i + 2] // 2, v[i + 3] // 2) for i in range(0, len(v), 4)]
pas, fin = F.last()
N = F.notes(pas)


def weigh(fr, note, own):
    beta, p, gate, rt = note
    L, V = F.lap(F.gauss(.5 * (fr[1] + fr[2]))), F.gauss(fr[12])
    W, ev = [], None
    for k in range(7):
        bv = beta[k] * V[k].clamp(min=0)
        unit = bv.clamp(min=1.)
        z = F.smooth(L[k] ** 2) / unit
        up = F.reduce(ev) if k else None
        if own is not None and k:
            z = torch.minimum(z, own * up / ((rt ** k - 1) / (rt - 1)))
        ev = z if k == 0 else rt * up + z
        floor = gate * bv
        ex = (unit * ev / ((rt ** (k + 1) - 1) / (rt - 1)) - floor).clamp(min=0)
        a = ex / floor.clamp(min=1.) / F.SNR_REF
        W.append(torch.where(ex > 0, torch.exp((p[k] * torch.log(a.clamp(min=1e-30))).clamp(-60, 80)), torch.zeros_like(a)))
    return W + [F.reduce(W[6])]


sizes = None
num = den = tot = None
sharp, lo = None, None
for j, n in enumerate(N):
    fr = F.raw('p%d-f%03d' % (pas, j), r, 13)
    L = [F.lap(F.gauss(fr[F.SLOTS[c]].mean(0))) for c in 'rgb']
    if num is None:
        sizes = [q.shape for q in L[0]]
        num = [[[torch.zeros(s, dtype=torch.float64) for s in sizes] for _ in 'rgb'] for _ in range(2)]
        den = [[torch.zeros(s, dtype=torch.float64) for s in sizes] for _ in range(2)]
        share = [np.zeros((8, len(boxes), len(N))) for _ in range(2)]
    if j == kk:
        sharp = L
    m = np.array([[[float(fr[F.SLOTS[c], y:y + h, x:x + w].mean()) for c in 'rgb'] for x, y, w, h in boxes]])
    lo = m if lo is None else np.minimum(lo, m)
    for a, o in enumerate((None, own)):
        W = weigh(fr, n[1:], o)
        for k in range(8):
            for c in range(3):
                num[a][c][k] += W[k].double() * L[c][k]
            den[a][k] += W[k]
            for b, (x, y, w, h) in enumerate(boxes):
                f = 2 ** k
                share[a][k, b, j] = W[k].double()[y // f:(y + h - 1) // f + 1, x // f:(x + w - 1) // f + 1].sum()


def up(q, k):
    for t in range(k - 1, -1, -1):
        q = F.expand(q, sizes[t])
    return q


full = [[[up((num[a][c][k] / den[a][k].clamp(min=1e-300)).float(), k) for k in range(8)] for c in range(3)] for a in range(2)]
sh = [[up(sharp[c][k], k) for k in range(8)] for c in range(3)]
for b, (x, y, w, h) in enumerate(boxes):
    print('box %d,%d %dx%d, sharp plane %d; least plane mean RGB %s' % (*v[4 * b:4 * b + 4], kk, np.round(lo[0, b], 1)))
    s = np.zeros((3, 3))
    at = lambda q: float(q[y:y + h, x:x + w].mean())  # noqa: E731
    for k in range(7, -1, -1):
        row = ' %d ' % k
        for a in range(2):
            p = share[a][k, b] / share[a][k, b].sum()
            t = np.array([at(full[a][c][k]) for c in range(3)])
            s[a] += t
            top = ' '.join('%d(%.2f)' % (i, p[i]) for i in np.argsort(-p)[:3])
            row += '| %4.1f %-26s %6.1f %6.1f %6.1f > %6.1f %6.1f %6.1f ' % ((p * np.arange(len(p))).sum(), top, *t, *s[a])
        s[2] += [at(sh[c][k]) for c in range(3)]
        print(row + '| %6.1f %6.1f %6.1f' % tuple(s[2]), flush=True)
