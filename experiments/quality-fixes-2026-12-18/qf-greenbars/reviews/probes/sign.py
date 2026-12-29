"""Is there a sign in THIS stack's own light that the listed rows are not plain readings? Even places only, px that lie nearly on a sensor px. Noise along a blue row (against the blue two px before
and behind it, the same shot's next blue px), over the light; how alike it is two px on; and what it shares with green. By kind of row, and with the list slid."""
from base import *
from scipy.ndimage import uniform_filter
BINS = [(60, 150), (150, 400), (400, 1000), (1000, 3000)]; R = {}
for n in range(0, len(NUM), 3):
    p = plane(n); row, col = sensor(NUM[n], True); ok = (abs(row - np.rint(row)) < .15)[None, :] & (abs(col - np.rint(col)) < .15)[:, None]
    G, B = p[..., 1], p[..., 2]; Rr = p[..., 0]; m = np.zeros(B.shape, bool); m[8:-8, 8:-8] = ok[8:-8, 8:-8]
    d = lambda a: a - (np.roll(a, 2, 0) + np.roll(a, -2, 0)) / 2
    smooth = uniform_filter(G, 9); rough = np.sqrt(uniform_filter((G - smooth) ** 2, 9)); lev = uniform_filter(B, 5); even = rough < 1.6 * np.sqrt(4 + .2 * np.maximum(smooth, 1))   # even in green, whatever blue does
    db, dg, dr = d(B), d(G), d(Rr); b2, b4 = np.roll(db, -2, 0), np.roll(db, -4, 0); up = np.roll(B, 2, 1); f = feeds(row); odd = np.rint(row).astype(int) % 2 == 1
    for sh in (0, 6, 2):
        k = kind(row, sh)
        for e in range(3):
            c = m & even & (k == e)[None, :]
            for q, (lo, hi) in enumerate(BINS):
                s = c & (lev >= lo) & (lev < hi) & (abs(db) < 8 * np.sqrt(4 + .4 * lev)); x, y = db[s], lev[s]
                a = R.setdefault((sh, q, e), np.zeros(9)); a += [len(x), (x * x / (y * .39 + 4)).sum(), (x * b2[s] / (y * .39 + 4)).sum(), (x * dg[s] / (y * .39 + 4)).sum(), (dg[s] ** 2 / (y * .39 + 4)).sum(), (dr[s] ** 2 / (y * .39 + 4)).sum(), (b2[s] ** 2 / (y * .39 + 4)).sum(), (x * dr[s] / (y * .39 + 4)).sum(), x.sum()]
print('list slid | blue light | sites: filled, same, other | noise of blue over filled/other, same/other | control green, red filled/other | alike two on: filled same other | with green: filled same other | with red')
for sh in (0, 6, 2):
    for q in range(len(BINS)):
        a = [R[sh, q, e] for e in range(3)]; v = [x[1] / x[0] for x in a]; g = [x[4] / x[0] for x in a]; r = [x[5] / x[0] for x in a]
        print(sh, BINS[q], [int(x[0]) for x in a], '| %.3f %.3f' % (v[0] / v[2], v[1] / v[2]), '| %.3f %.3f' % (g[0] / g[2], r[0] / r[2]), '|', *['%.3f' % (x[2] / np.sqrt(x[1] * x[6])) for x in a], '|', *['%.3f' % (x[3] / np.sqrt(x[1] * x[4])) for x in a], '|', *['%.3f' % (x[7] / np.sqrt(x[1] * x[5])) for x in a])
