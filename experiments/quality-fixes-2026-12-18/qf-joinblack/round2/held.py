"""The chosen form of the join on what it was not chosen on, and the pull without negative lobes beside it.
    python -B held.py rim | c2 <folder> <plane> ... | lobes"""
from forms import *
import cause_linear


def chosen(P):
    return told_apart(P)


def bare(P, w=None, bound=False):
    """Today's rule, or round 1's, with the shorter exposure pulled by the four samples round the place: no negative lobes."""
    S, (sx, sy) = P.exp[1], P.at[1]
    short = P.ratio * P.each(lambda p, c: cause_linear.linear(S.put[c], sx[p], sy[p]))
    w = ramp(P.window) if w is None else w
    if bound:
        short = np.maximum(short, P.low)
    return P.long * (1 - w) + w * short


WAYS = {'today': lambda P: P.today(), 'mend': lambda P: P.mend(), 'own clip': lambda P: P.mend(own=True), 'chosen': chosen}
if sys.argv[1] == 'rim':
    WB = np.array((.56, 1, .39))
    for lost in ((0, 0), (.4, -.3), (-.35, .35), (0, .5), (-.25, 0), (.8, .6)):
        for tops in ((1.5, 3), (4, 12)):
            out = {k: [] for k in WAYS}
            for s in range(100, 150):
                r = np.random.default_rng(s)
                P = faint.Made(s, tuple(WB), 15871 * r.uniform(*tops), r.uniform(1, 3), r.uniform(.25, .8), lost=lost, ground=80.)
                t, at = P.lay(P.true) / WB, P.lay((ramp(P.window) > 0) * 1.).max(2) > 0
                for k, g in WAYS.items():
                    a = P.lay(g(P)) / WB
                    e = ((a[..., (0, 2)] - a[..., (1,)]) - (t[..., (0, 2)] - t[..., (1,)]))[at] / np.maximum(t[at].mean(1, keepdims=True), 300)
                    out[k].append(np.sqrt((e ** 2).mean()))
            print('other seeds, out of place by %5.2f %5.2f px, top %g to %g clips: rim' % (*lost, *tops), {k: '%.3f' % np.mean(v) for k, v in out.items()}, flush=True)
if sys.argv[1] == 'c2':
    n, tot = dict.fromkeys(WAYS, 0), 0
    for a in sys.argv[2:]:
        f, k = a.split(':')
        P = Place(f, int(k))
        at = (ramp(P.window) > 0) & (P.sixteen_own < LO)
        tot += at.sum()
        for w, g in WAYS.items():
            n[w] += ((np.abs(g(P) - P.long) > 4 * noise(P.long)) & at).sum()
    print('changed sites whose colour the long one holds: %d; within 4 noises' % tot, {w: '%.2f %%' % (100 - 100 * v / tot) for w, v in n.items()})
if sys.argv[1] == 'lobes':
    for f, k in ALL:
        P = Place(f, k)
        at = (ramp(P.window) > 0) & (P.sixteen_own < LO)
        row = []
        for w, g in (('today', lambda P: P.today()), ('today, no lobes', bare), ('today, no lobes, not under the darkest of the four', lambda P: bare(P, bound=True)), ('round 1', lambda P: P.mend()), ('chosen', chosen)):
            v = g(P)
            a, b = P.lineA(v)
            row.append('%s: under %d over %d, off by over 4 noises %d' % (w, a.sum(), b.sum(), (np.abs(v - P.long)[at] > 4 * noise(P.long)[at]).sum()))
        print(f[-4:], at.sum(), 'held |', '; '.join(row), flush=True)
print('peak %.2f' % guard.peak)
