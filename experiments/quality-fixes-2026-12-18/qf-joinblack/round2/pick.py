"""The last choice: nine real places and 150 made glints (three displacements of 0.5 px)."""
from forms import *
from cause_linear import linear


def read(P, how):
    """The comparison's own light in `L3`, `S3`: how each exposure is read there."""
    all_three(P)
    L, S = P.exp
    (lx, ly), (sx, sy) = P.at
    e = lambda f: np.stack([np.stack([f(c, p) for p in range(P.shape[0])]) for c in range(3)])
    if not hasattr(P, 'kept'):
        P.kept = {'cubic': (P.L3, P.S3), 'cubic bare': (np.clip(e(lambda c, p: pull(L.colour[c], lx[p], ly[p])), 0, None), np.maximum(P.ratio * e(lambda c, p: pull(S.put[c], sx[p], sy[p])), 0)),
                  'linear': (np.maximum(e(lambda c, p: linear(L.colour[c], lx[p], ly[p])), 0), np.maximum(P.ratio * e(lambda c, p: linear(S.put[c], sx[p], sy[p])), 0))}
        P.kept['long linear'] = P.kept['linear'][0], P.kept['cubic bare'][1]
    P.L3, P.S3 = P.kept[how]


def form(P, how, z, r):
    read(P, how)
    return told_apart(P, z, r)


W = {'%s %s %s' % (h, z, r): (lambda P, h=h, z=z, r=r: form(P, h, z, r)) for h in ('cubic', 'cubic bare', 'linear', 'long linear') for z in ((2.5, 3.5), (2, 3)) for r in ((.15, .3), (.2, .3))}
off = {k: [] for k in W}
OUT_ = 'G:/strehl-work/qf-joinblack/out/'
tot = []
for f, k in (*ALL, ('c3860off', 146), ('c4140off', 140), ('c4500off', 126), ('c4628off', 117)):
    P = Place(f, k)
    at = (ramp(P.window) > 0) & (P.sixteen_own < LO)
    tot.append(at.sum())
    for n, g in W.items():
        off[n].append(((np.abs(g(P) - P.long) > 4 * noise(P.long)) & at).sum())
WB = np.array((.56, 1, .39))
rims = {k: [[], [], []] for k in W}
for i, lost in enumerate(((.4, -.3), (-.35, .35), (0, .5))):
    for s in range(50):
        r = np.random.default_rng(s)
        P = faint.Made(s, tuple(WB), 15871 * r.uniform(1.5, 3), r.uniform(1, 3), r.uniform(.25, .8), lost=lost, ground=80.)
        t, at = P.lay(P.true) / WB, P.lay((ramp(P.window) > 0) * 1.).max(2) > 0
        for k, g in W.items():
            a = P.lay(g(P)) / WB
            e = ((a[..., (0, 2)] - a[..., (1,)]) - (t[..., (0, 2)] - t[..., (1,)]))[at] / np.maximum(t[at].mean(1, keepdims=True), 300)
            rims[k][i].append(np.sqrt((e ** 2).mean()))
for k in W:
    o = np.array(off[k])
    t = np.array(tot)
    print('%-38s C2 review\'s five %.2f, other four %.2f, all %.2f | rim %s' % (k, *(100 - 100 * o[a].sum() / t[a].sum() for a in (np.s_[:5], np.s_[5:], np.s_[:])), ['%.4f' % np.mean(v) for v in rims[k]]))
