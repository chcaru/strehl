from sim import *
for n in ('dragonfly', 'beetle'):
    l = Layer(n); Z = np.minimum(l.Z**4, 1e30)
    for P in PLACES[n]:
        i, j = map(int, l.w.site(*P)); w = np.array([weight_px[j, i] for weight_px in (grow(z, *l.m.shape) for z in Z)]); c = Z[:, j//8, i//8]; k = int(w.argmax()); A = np.array(l.L[:, j-2:j+3, i-2:i+3]); e = np.array([((a-blur(np.array(l.L[q, j-12:j+13, i-12:i+13]), 1.)[10:15, 10:15])**2).mean() for q, a in enumerate(A)])
        print(n, P, 'site', i, j, 'cell plane', int(c.argmax()), 'pixel weight plane', k, 'share %.3f' % (w[k]/w.sum()), 'own sharpest', int(e.argmax()), 'light there %.0f at layer plane %.0f' % (l.L[int(e.argmax()), j, i], l.L[k, j, i]), 'merge %.0f layer %.0f core %.2f mask %.2f' % (l.m[j, i], l.g[j, i], l.core[j, i], l.mask[j, i]), 'own core within 5: %.2f' % l.core[j-2:j+3, i-2:i+3].max())
