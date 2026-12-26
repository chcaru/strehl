"""Point F: is the shot that vouches in focus there, at the real lines and at the faults the blind judge found returned? The guard's strength written again from its text (the noise term left out:
nothing here is near five noises). Sharpness: fine structure of the root of the luma, pooled over 5 x 5 plane px. A rule with q: only a shot with q of the sharpest shot's sharpness there may vouch.
KEEPS = share of the changed pixels where such a shot still shows 0.8 of the thin thing with its light within 12 %."""
from w import *; from scipy import ndimage as nd
R_ = {'real': dict(dragonfly=[(1820,5552),(3155,4707),(3274,3108),(3332,4087),(2751,3542),(2704,2460),(2759,3314)], scarab=[(4869,4976),(4895,4882)], beetle=[(5294,3247)]),
      'fault': dict(dragonfly=[(2398,4743),(2778,3551),(2784,3198),(2852,2713),(2712,2972),(2779,3450)], scarab=[(4343,5208),(3990,4520),(4143,5224)], beetle=[(3957,3594),(4595,4636),(4347,4102),(5024,3557),(4502,4830)])}
thin = lambda y: y-nd.maximum_filter(nd.minimum_filter(y, 5), 5)
hp = lambda v: (lambda r: np.sqrt(nd.uniform_filter((nd.gaussian_filter(r, .5)-nd.gaussian_filter(r, 1.5))**2, 5)))(np.sqrt(np.maximum(v, 0)/14848+2e-4))
Q = (.5, .7, .8, .9, .95)
for n in ('dragonfly', 'scarab', 'beetle'):
    d = WIN[n]; h = head(d); X, Y = corner(d); K = len(h['frames']); L = [(t, x, y) for t in R_ for x, y in R_[t][n]]; S = {q: [] for q in L}; mids = []
    for k in range(K):
        p = plane(d, h, k); y = up(.5*(p[1]+p[2])); mids.append(None)
        for q in L:
            i, j = (q[2]-Y)//2, (q[1]-X)//2; c = np.s_[i-16:i+17, j-16:j+17]; v = y[c]; t = thin(v); S[q].append((np.where((t > 0) & (t >= .5*v), t, 0), v, hp(v)))
    for q in L:
        s, v, e = (np.array(a) for a in zip(*S[q])); i, j = (q[2]-Y), (q[1]-X); m = np.zeros((33, 33), bool); base = 'today'
        for base in ('today', 'ring-8'):
            a, b = (np.load(G/f'cols/{n}/{z}.npy', mmap_mode='r')[i-i % 2-32:i-i % 2+34, j-j % 2-32:j-j % 2+34] for z in (base, base+'+guard')); ch = np.abs(np.sqrt(np.maximum(a, 0))-np.sqrt(np.maximum(b, 0))).max(2).reshape(33, 2, 33, 2).max((1, 3)) > .02
            m = ch & (np.hypot(*np.mgrid[-16:17, -16:17]) < 6) & (s.max(0) > 0)
            if m.sum() >= 5: break
        if m.sum() < 5: print(n, q, 'no change here'); continue
        w = s.argmax(0); g = np.ogrid[:33, :33]; best, light, es = s[(w, *g)], v[(w, *g)], e[(w, *g)]; r = es/e.max(0); out = []
        for z in Q:
            ok = e >= z*e.max(0); s2 = np.where(ok, s, 0); w2 = s2.argmax(0); b2, l2 = s2[(w2, *g)], v[(w2, *g)]; out.append(f'{(((b2 >= .8*best) & (np.abs(l2-light) <= .12*light))[m]).mean():.2f}')
        print(f'{n:9s} {q[0]:5s} {q[1]},{q[2]} by {base:6s} px {m.sum():3d} | sharpness of the vouching shot over the sharpest: median {np.median(r[m]):.2f}, least tenth {np.percentile(r[m], 10):.2f} | shots {sorted(set(w[m].tolist()))[:6]} sharpest {int(np.median(e.argmax(0)[m]))} | KEEPS at', dict(zip(Q, out)), flush=True)
