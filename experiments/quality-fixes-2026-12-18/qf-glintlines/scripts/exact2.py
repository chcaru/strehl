"""Which agreement: the shot's light, or its height above the ground (haze taken off)? H, G, area, and the twelve largest changes nearer to / further from a single shot."""
from sim import *
from cls import places, miss
import sys
for n in ('dragonfly', 'beetle', 'scarab'):
    l = Layer(n); acc = {}
    for sh in (.5, .35): acc[sh] = [np.zeros(l.m.shape, F) for _ in range(3)]
    for k in range(l.K):
        room(); y = np.array(l.L[k]); t = hat(y); v = 25*np.array(l.V[k])/np.maximum(t, 1e-6)
        for sh, (b, li, tp) in acc.items(): s = np.where((t > 0) & (t >= sh*y), t-v, 0); u = s > b; b[u] = s[u]; li[u] = y[u]; tp[u] = t[u]
    hm, near = hat(l.m), big(hat(l.g), 2)
    for sh, (b, li, tp) in acc.items():
        for how in ('light', 'height'):
            ref, val = (li, l.m) if how == 'light' else (tp, hm)
            t = np.minimum(hm, b); more = np.clip((t-near)/np.maximum(.2*t, 1e-6), 0, 1); s = np.where((t > 0) & (ref > 0), more*np.clip(2-np.abs(val-ref)/np.maximum(ref, 1e-6)/.12, 0, 1), 0); g = box(big(s, 2), 1); o = []
            for ring, R in (('lowpass', 4), ('layer', 8)):
                A = Arm(l, ring, R); p, q = A.draw(), A.draw(g); h = []
                for P in PLACES[n]: i, j = map(int, l.w.site(*P)); c = np.s_[max(j-6, 0):j+7, i-6:i+7]; h.append(share(q, l.m, i, j) if n != 'scarab' else q[c].sum()/p[c].sum())
                w = [miss(l.L, q, *x)[0]/miss(l.L, p, *x)[0] for x in places(q, p)]; o.append(' '.join('%.3f' % x for x in h)+' | mask %.3f nearer %d further %d' % (float((A.mask*g).sum()/A.mask.sum()), sum(x < .95 for x in w), sum(x > 1.05 for x in w)))
            print(n, sh, how, ' || '.join(o), flush=True)
