"""qf-review-specks: the other passes as witness C of the rule fixed before the counting, alone and with A and B.

    python -I passes.py <patches npz of the pool> <strikes npy> <engine sites npy> <other npz>=<light ratio> [<other npz>=<ratio>]

C for a site: the largest same-colour sample within 2 sites of the place, less the light round it, in any of the four shots
of the two nearest planes of the other pass, over the site's rise and over the pass's light ratio. It counts as seeing
light at 0.35 of the rise and 4 sigma of its own noise, and as seeing none under 0.20 (or under its 4 sigma)."""
import sys

import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap
import classify
import sites

z = np.load(sys.argv[1])
P, K, G = z['sites'], np.load(sys.argv[2]), np.load(sys.argv[3])
W = classify.read(z)
yy, xx = np.mgrid[-10:11, -10:11]
R = np.maximum(abs(yy), abs(xx))
SAME = {0: (yy % 2 == 0) & (xx % 2 == 0), 1: (yy + xx) % 2 == 0, 2: (yy % 2 == 0) & (xx % 2 == 0)}


def seen(o, src, S, rise, ratio):
    V = o['v'][o['src'] == src].astype(np.float32)
    out = np.full((len(S), 2), np.nan)
    for i, s in enumerate(S):
        m = SAME[int(cap.colour(s[2], s[3]))]
        w = V[i].reshape(8, 21, 21)
        w = w[w[:, 10, 10] > -32768]
        if len(w):
            far = np.median(w[:, m & (R >= 5)], 1)
            j = np.argmax(w[:, m & (R <= 2)].max(1) - far)
            out[i] = (w[j][m & (R <= 2)].max() - far[j]) / rise[i] / ratio, 4 * cap.sigma(far[j]) / rise[i] / ratio
    return out


O = [(np.load(a.split('=')[0]), float(a.split('=')[1])) for a in sys.argv[4:]]
for o, _ in O:
    g = o['log']
    print('overlay: %d plane pairs, %d without a fit; tiles %d to %d, median distance from the fit %.2f px (worst pair %.2f); shift at most %.1f px' % (
        len(g), np.isnan(g[:, 2]).sum(), np.nanmin(g[:, 2]), np.nanmax(g[:, 2]), np.nanmedian(g[:, 3]), np.nanmax(g[:, 3]), np.nanmax(abs(g[:, 5:]))))
C = [seen(o, 0, P, W[:, 0], r) for o, r in O]
D = [seen(o, 1, K, K[:, 4].astype(float), r) for o, r in O]


def say(C):
    see = np.any([(c[:, 0] >= .35) & (c[:, 0] >= c[:, 1]) for c in C], 0)
    none = np.all([np.isnan(c[:, 0]) | (c[:, 0] < .2) | (c[:, 0] < c[:, 1]) for c in C], 0)
    has = np.any([np.isfinite(c[:, 0]) for c in C], 0)
    return np.where(~has, 'unread', np.where(see, 'real', np.where(none, 'strike', 'open')))


names = {1: 'repaired by the switch', 2: 'taken only by looser settings', 3: 'real points', 4: 'places 60 aside'}
cnt = lambda v: '  '.join('%s %d' % (n, (v == n).sum()) for n in ('strike', 'real', 'open', 'unread'))
v0 = classify.verdict(W)
for lab, c in [('pass %d alone' % (i + 2), [c]) for i, c in enumerate(C)] + [('the passes together', C)]:
    v = say(c)
    print(lab)
    for k in names:
        print('   %-32s %3d: %s' % (names[k], (P[:, 4] == k).sum(), cnt(v[P[:, 4] == k])))
v = say(C)
q = P[:, 4] == 1
all3 = np.where((v0 == 'real') | (v == 'real'), 'real', np.where((v0 == 'strike') & np.isin(v, ('strike', 'unread')) | (v0 == 'open') & (v == 'strike'), 'strike', 'open'))
e = sites.events(np.c_[P[q][:, :4], P[q][:, 5]])
bad = {a for a, x in zip(e, all3[q]) if x == 'real'}
print('all witnesses, repaired sites: %s; events %d, with a real site %d, 95 %% interval %.1f to %.1f %%' % (cnt(all3[q]), e.max() + 1, len(bad), *[100 * u for u in classify.upper(len(bad), e.max() + 1)]))
for i in np.nonzero(q)[0]:
    if v0[i] != 'strike' or v[i] not in ('strike',):
        print('  ', P[i, :4].tolist(), 'rise %.0f on %.0f' % tuple(W[i, :2]), 'before', v0[i], '| passes', [np.round(c[i], 2).tolist() for c in C], v[i])
vs = say(D)
hit = np.array([((G[:, 0] == s[0]) & (G[:, 1] == s[1]) & (abs(G[:, 2] - s[2]) <= 2) & (abs(G[:, 3] - s[3]) <= 2)).any() for s in K])
b = K[:, 4] >= 129
print("the reviewer's own list of strikes over 129 DN, by the light round them")
for lo, hi in ((-1e9, 10), (10, 60), (60, 300), (300, 1e9)):
    m = b & (K[:, 5] >= lo) & (K[:, 5] < hi)
    print('  %6.0f to %6.0f DN: repaired %3d (%s); left in %3d (%s)' % (max(lo, -999), min(hi, 99999), (m & hit).sum(), cnt(vs[m & hit]), (m & ~hit).sum(), cnt(vs[m & ~hit])))
