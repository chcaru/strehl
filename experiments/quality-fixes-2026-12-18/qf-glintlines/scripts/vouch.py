"""Guard with a vouching shot: the light of the plane that shows the line best is kept, and the merge is kept only where it holds that light."""
from cls import *
for n, (l, z, A4, A8) in S.items():
    for key in ('2_0', '2_3', '2_5'):
        k = z['k'+key].astype(int); g2 = np.zeros(l.m.shape, F)
        for a in range(l.K): u = k == a; g2[u] = np.array(l.L[a])[u]
        S[n] = S[n]; z_ = getattr(l, 'g2', {}); z_[key] = g2; l.g2 = z_
def gv(l, z, key, nf, ab, gr, tol, spread):
    t = np.minimum(l.hm, z['m'+key]); h = near[nf](l.hg); s = np.where(t > 1e-3, np.clip(((t-h)/np.maximum(t, 1e-3)-ab[0])/(ab[1]-ab[0]), 0, 1), 0)
    r = np.abs(l.m-l.g2[key])/np.maximum(l.g2[key], 1e-3); s = s*np.clip((2*tol-r)/tol, 0, 1)
    if spread: k = z['k'+key].astype(F); u = (z['m'+key] > 0).astype(F); c = box(u, 1); mean = box(k*u, 1)/np.maximum(c, 1e-6); sd = np.sqrt(np.maximum(box(k*k*u, 1)/np.maximum(c, 1e-6)-mean**2, 0)); s = s*np.clip((2*spread-sd)/spread, 0, 1)*(c > 2.5/9)
    return box(big(s.astype(F), gr), 1)
if __name__ == '__main__':
    for key in ('2_3', '2_5'):
        for nf, ab in (('5x5', (0, .2)), ('5x5', (.1, .3)), ('3x3', (.1, .3))):
            for tol in (.1, .2):
                for spread in (0, 1.5):
                    o = []
                    for n, (l, z, A4, A8) in S.items():
                        g = gv(l, z, key, nf, ab, 2, tol, spread)
                        for A in (A4, A8):
                            p, q = A.draw(), A.draw(g); v = [miss(l.L, q, *x)[0]/miss(l.L, p, *x)[0] for x in places(q, p)]; h = []
                            for P in PLACES[n]: i, j = map(int, l.w.site(*P)); c = np.s_[max(j-6, 0):j+7, i-6:i+7]; h.append(share(q, l.m, i, j) if n != 'scarab' else q[c].sum()/p[c].sum())
                            o.append((' '.join('%.2f' % x for x in h) if n != 'scarab' else '%.3f..%.3f' % (min(h), max(h)))+' +%d -%d' % (sum(x < .95 for x in v), sum(x > 1.05 for x in v)))
                        o.append('%.3f' % float((A8.mask*g).sum()/A8.mask.sum()))
                    print(key, nf, ab, 'tol', tol, 'spread', spread, '|', ' | '.join(o), flush=True)
