"""Which planes carry the weight in a glint's core, size by size, today and with round 1's mend, and why: each plane's detail (energy), its noise and what they give.
    python -B core.py <x,y> ...        upright px"""
from merge import *
from mine import guard

guard(6)
P = [tuple(map(int, a.split(','))) for a in sys.argv[1:]]
for arm in ('today', 'mend'):
    w = Kept(arm)
    m = R.Merge(w, RECIPE)
    out = light(m)
    seen = {}
    for q in range(m.n):
        d = w._read(q)
        L = R.gaussian(.5 * (d[1] + d[2]), m.bands)
        V = R.gaussian(d[-1], m.bands)
        beta = m._beta(q)
        ev = None
        for k, lv in enumerate(R.differences(L)[:m.bands]):
            unit = np.maximum(beta[k] * np.maximum(V[k], 0), 1)
            en = R._smooth(lv * lv)
            z = en / unit
            ev = z if k == 0 else 2 * R.reduce(ev) + z
            for x, y in P:
                r, c = [v >> k for v in place(x, y)]
                seen[x, y, k, q] = (L[k][r, c], np.sqrt(en[r, c]), np.sqrt(unit[r, c]), ev[r, c])
    for x, y in P:
        r, c = place(x, y)
        top = {q: seen[x, y, 0, q][0] for q in range(m.n)}
        sharp = max(top, key=top.get)
        box = np.s_[r - 6:r + 7, c - 6:c + 7]
        print('%s %d,%d: sharp plane %d, green there %.0f; fold %.0f (range of the planes %.0f to %.0f)' % (arm, x, y, sharp, top[sharp], out[1:3, r, c].mean(), m.low[1:3, r, c].mean(), m.high[1:3, r, c].mean()))
        for k in range(m.bands):
            i, j = r >> k, c >> k
            v = m.weights[k][:, i, j].astype(float)
            s = v / v.sum()
            best = np.argsort(-s)[:3]
            tell = lambda q: 'plane %d share %.2f light %.0f detail %.0f noise %.0f evidence %.0f' % (q, s[q], *seen[x, y, k, q])
            b = m.chosen[k]
            print('   size %d chosen %.2f | %s | sharp: %s' % (k, 1 if b is None else b[i, j], '; '.join(tell(q) for q in best), tell(sharp)))
print('peak %.2f' % guard.peak)
