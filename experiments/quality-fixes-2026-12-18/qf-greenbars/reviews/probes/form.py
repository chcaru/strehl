"""Two forms of the rule on the px of rule.py: the value follows its own blue plus green beside less green here, in counts, or in ratios. Which is nearer, and is it only on the filled rows?"""
from base import *
z = np.load(OUT / 'rule.npz'); A, Y, K = z['A'].astype(float), z['Y'].astype(float), z['K']; T, TH, BV, G, GH, GV, GW, R = np.maximum(A.T, 5); Gn = (GH + GV) / 2; near = (TH + BV) / 2
rob = lambda v: 1.48 * np.median(abs(v - np.median(v))); rng = np.random.default_rng(2)
for e, nm in enumerate(('filled', 'same rest', 'others')):
    m = np.nonzero(K == e)[0]; e0 = (Y - T) / T; X1 = np.stack([(Gn - G) / T, (near - T) / T], 1); X2 = np.stack([np.log(Gn / G), np.log(near / T)], 1); L = np.log(np.maximum(Y, 5) / T); o = []
    for X, y in ((X1, e0), (X2, L)):
        def fit(q):
            w_ = np.ones(len(q)); 
            for _ in range(15): c = np.linalg.lstsq(X[q] * w_[:, None], y[q] * w_, rcond=None)[0]; r = y[q] - X[q] @ c; w_ = 1 / np.sqrt(1 + (r / (2 * rob(r))) ** 2)
            return c
        c = fit(m); h = np.std([fit(rng.choice(m, len(m))) for _ in range(20)], 0); o.append(f'green beside less green here {c[0]:+.2f}({h[0]:.2f}), blue around less blue here {c[1]:+.2f}({h[1]:.2f}), spread {rob(y[m]):.3f} -> {rob(y[m] - X[m] @ c):.3f}')
    print(f'{nm:10} {len(m)}\n   counts:', o[0], '\n   ratios:', o[1])
    for lo, hi in ((-9, -.15), (-.15, -.05), (-.05, .05), (.05, .15), (.15, 9)): q = m[(np.log(Gn / G)[m] > lo) & (np.log(Gn / G)[m] <= hi)]; print(f'      green beside against green here {lo:+.2f} to {hi:+.2f}: {len(q)} px, blue reads {np.median(Y[q] / T[q]):.3f} of the true')
