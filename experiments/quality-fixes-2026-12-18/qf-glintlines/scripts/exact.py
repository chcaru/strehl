"""The guard as the engine has it, replayed on the site luma: strength = top - 25 var/top where top >= half the light; H, G and the largest changes."""
from sim import *
from cls import places, miss
def exact(n):
    l = Layer(n); best, light = np.zeros(l.m.shape, F), np.zeros(l.m.shape, F)
    for k in range(l.K):
        room(); y = np.array(l.L[k]); t = hat(y); s = np.where((t > 0) & (t >= .5*y), t-25*np.array(l.V[k])/np.maximum(t, 1e-6), 0); u = s > best; best[u] = s[u]; light[u] = y[u]
    t = np.minimum(hat(l.m), best); more = np.clip((t-big(hat(l.g), 2))/np.maximum(.2*t, 1e-6), 0, 1); s = np.where((t > 0) & (light > 0), more*np.clip(2-np.abs(l.m-light)/np.maximum(light, 1e-6)/.12, 0, 1), 0)
    return l, box(big(s, 2), 1)
for n in ('dragonfly', 'beetle', 'scarab'):
    l, g = exact(n); np.save(ME/f'stack/{n}-guard.npy', g.astype(F))
    for ring, R in (('lowpass', 4), ('layer', 8)):
        A = Arm(l, ring, R); p, q = A.draw(), A.draw(g); h = []
        for P in PLACES[n]: i, j = map(int, l.w.site(*P)); c = np.s_[max(j-6, 0):j+7, i-6:i+7]; h.append(share(q, l.m, i, j) if n != 'scarab' else q[c].sum()/p[c].sum())
        print(n, ring, ' '.join('%.3f' % x for x in h), 'of the mask %.3f' % float((A.mask*g).sum()/A.mask.sum()), flush=True)
