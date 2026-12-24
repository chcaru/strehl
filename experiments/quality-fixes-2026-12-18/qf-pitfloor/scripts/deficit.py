"""Which scale loses the light, and why.    FOLD_DEV=cpu python -B deficit.py <tag>      (light; the cells are the review's, as in choice.py)

The fold before its last clamp is a sum over scales. Each scale's part is brought up to level 0 and its mean light in a cell is taken (green, the four sites' mean), for the fold and for every
captured plane by itself. For a plane the parts add up to that plane's own light. So the light that is missing splits exactly: part of the fold less part of plane A, scale by scale.
  missing   median over the cells, over plane A's light; negative = the fold has less
  lowest    share of cells where the fold's part is among the lowest tenth of all planes' parts at that scale; 0.10 is chance
  far       planes between A and the plane whose part is nearest to the fold's, median
Printed for the lost cells, for the lost cells whose grain the sum still holds, and for the sound ones as the control."""
import sys

import numpy as np

import choice
import fold

tag = sys.argv[1]
fold.CUT.clear()
S = fold.opened(tag)
RCF = choice.RCF


def parts(bands):
    """Per level: the part brought up to level 0, one channel."""
    out = []
    for k, b in enumerate(bands):
        for q in range(k - 1, -1, -1):
            b = fold.up(b, *bands[q].shape[1:])
        out.append(b[0].cpu().numpy())
    return out


base = {'today': {}, 'rule cf': RCF}
keep, g = {}, {}
got = fold.fold(S, base | {n + ', no last clamp': a | dict(clamp=0) for n, a in base.items()}, parts=keep)[0]
for n, v in got.items():
    g[n] = fold.picture(v, 1)
inner = (lambda v: v[256:2816, 2048:]) if tag == 'beF' else (lambda v: v)
J = choice.Judge(tag, inner(g['today']), inner(fold.picture(S.device(), 1)))
half = (lambda v: v[128:1408, 1024:]) if tag == 'beF' else (lambda v: v)
cell = lambda v: half(v)[:J.R * 24, :J.K * 24].reshape(J.R, 24, J.K, 24).mean((1, 3))      # noqa: E731
P = np.empty((S.n, 8, J.R, J.K), np.float32)
for j in range(S.n):
    v = fold.torch.from_numpy(S.raw(j)[:12]).to(fold.DEV)[fold.SLOTS[1]].mean(0)[None]
    P[j] = [cell(p) for p in parts(fold.lap(fold.gauss(v)))]
A = np.take_along_axis(P, J.pair[None, None].clip(0), 0)[0]
light = A.sum(0)
gr, r = J.score(inner(g['today, no last clamp']))[:2]
sets = {'lost': J.lost, 'lost, the sum holds the grain': J.lost & (gr > .7) & (r > .8), 'sound': J.all & ~J.lost}
Y, X = np.mgrid[:J.R, :J.K]
for n in base:
    F = np.stack([cell(p) for p in parts([b[fold.SLOTS[1][0]][None] if S.lift else b[fold.SLOTS[1]].mean(0)[None] for b in keep[n + ', no last clamp']])])
    print('%s, %s: the parts add up to the fold within %.3f DN' % (tag, n, np.abs(F.sum(0) - cell((fold.picture(got[n + ', no last clamp'], 1)[::2, ::2] + fold.picture(got[n + ', no last clamp'], 1)[1::2, ::2]
          + fold.picture(got[n + ', no last clamp'], 1)[::2, 1::2] + fold.picture(got[n + ', no last clamp'], 1)[1::2, 1::2]) / 4)).max()))
    near = np.abs(P - F[None]).argmin(0)
    rank = (P < F[None]).mean(0)
    for t, m in sets.items():
        if m.sum() < 5:
            continue
        d = ((F - A) / light)[:, m]
        print('  %-30s %4d cells, light of the sum %.2f' % (t, m.sum(), np.median((F.sum(0) / light)[m])))
        print('     missing ' + ' '.join('%6.2f' % q for q in np.median(d, 1)))
        print('     lowest  ' + ' '.join('%6.2f' % q for q in (rank[:, m] <= .1).mean(1)))
        print('     highest ' + ' '.join('%6.2f' % q for q in (rank[:, m] >= .9).mean(1)))
        print('     far     ' + ' '.join('%6.0f' % q for q in np.median(np.abs(near - J.pair)[:, m], 1)))
