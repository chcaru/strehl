from gl import *
np.set_printoptions(linewidth=170, precision=2, suppress=True)
for n, P in (('dragonfly', PLACES['dragonfly']), ('beetle', PLACES['beetle'])):
    l = Layer(n); print(n, 'mask %.2f %%' % (100*(l.mask > 0).mean()))
    for X, Y in P:
        i, j = l.w.site(X, Y); i, j = int(i), int(j); s = np.s_[j-20:j+21, i-20:i+21]; wt = np.array([grow(np.minimum(l.Z[k]**4, 1e30), *l.m.shape)[j, i] if 0 else np.minimum(l.Z[k][j//8, i//8]**4, 1e30) for k in range(l.K)]); wt = wt/wt.sum()
        top = np.argsort(wt)[::-1][:6]; print('\n', n, (X, Y), 'site', i, j, 'm %.0f g %.0f body %.0f core %.2f mask %.2f ask %.2f cons %.2f' % (l.m[j, i], l.g[j, i], l.b[j, i], l.core[j, i], l.mask[j, i], l.ask[j, i], l.cons[j, i]), 'planes', [(int(t), round(float(wt[t]), 2)) for t in top])
        # local energy: 5 x 5 px of the finest band, over its noise, by plane
        e = []; 
        for k in range(l.K): q = l.L[k][j-24:j+25, i-24:i+25]; d = (q-blur(q, 1.))**2/np.maximum(KV*l.V[k][j-24:j+25, i-24:i+25], 1e-6); e.append(float(d[22:27, 22:27].mean()))
        e = np.array(e); print('  local 5x5 energy over noise: best planes', [(int(t), round(float(e[t]), 1)) for t in np.argsort(e)[::-1][:8]], 'at the layer plane', round(float(e[top[0]]), 1)); print('  curve', np.round(e[::5], 1))
        print('  merge\n', l.m[j-10:j+11:2, i-12:i+13:2].round()); print('  layer\n', l.g[j-10:j+11:2, i-12:i+13:2].round()); print('  core\n', l.core[j-10:j+11:2, i-12:i+13:2])
