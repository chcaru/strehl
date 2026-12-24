"""As clampcause.py, at the lane's named places and the reviewer's own (48 px window, own pair at the place).    python -B clampplaces.py      light
DN: the grain of the fold in DN against a plane's (1 = all of it); r: how alike; light: median light over the plane's. 'clamp off' tells what the scales alone had put together.
Calm px only: 3 px mean of the plane under twice its median, 4 px off anything brighter, so that glints do not carry the figure; 'all px' in the last line of each block says how many are left.
'light only s': a probe, not a remedy: the last clamp's correction (today less clamp off) smoothed by a Gaussian of s px before it is added, so that it lifts the light and leaves the grain."""
import numpy as np
import own
from scipy.ndimage import binary_dilation, gaussian_filter
S = 'G:/strehl-work/qf-pitfloor/stage/'
P = {'cyA': ('cy/w0', 'first', {'P1': (3970, 3936), 'P2': (3976, 4053), 'P3': (3961, 3783), 'F2': (4096, 4180), 'F3': (3616, 3596), 'R1': (3842, 4094), 'R2': (3180, 4470)}),
     'beF': ('beF', 'first', {'F1': (3800, 3130), 'F2': (2080, 2850), 'F3': (2505, 2850), 'F4': (2980, 3230)}),
     'beP': ('be/w0', 'edges', {'P1': (4950, 3580), 'P2': (4587, 3810), 'R3': (5276, 3958), 'R4': (4266, 4248)})}
for tag, (name, kind, places) in P.items():
    W = own.opened(name)
    L = np.load(own.OUT + 'out/least-%s.npz' % ('cyR-w0' if tag == 'cyA' else name.replace('/', '-')))
    Z = np.load(S + '%s-%s.npz' % (tag, kind))
    off = (256, 2048) if tag == 'beF' and Z['today'].shape[1] != W.h else (0, 0)
    ref = {}
    for q, (ux, uy) in places.items():
        w = L['win_' + q][:, 1].astype(np.float64)
        b = [own.dog(v, rel=False)[4:-4, 4:-4] for v in w]
        t = [own.dog(v)[4:-4, 4:-4] for v in w]
        A = int(np.argmax([np.mean((t[i] - t[i].mean()) * (t[i + 1] - t[i + 1].mean())) for i in range(W.n - 1)]))
        lo = gaussian_filter(w[A], 3)
        m = ~binary_dilation(lo > 2 * np.median(lo), iterations=4)[4:-4, 4:-4]
        ref[q] = b[A], b[A + 1], np.median(w[A][4:-4, 4:-4][m]), m
    print(tag, 'arm, then grain in DN / r / light at ' + '  '.join('%-15s' % q for q in places))
    arms = {k: Z[k][1].astype(np.float64) for k in Z}
    if 'clamp off' in arms:
        arms |= {'light only %g' % s: arms['clamp off'] + gaussian_filter(arms['today'] - arms['clamp off'], s) for s in (2, 4)}
        lo = L['lo'][1] if off == (0, 0) else None
        for s in (2, 4):
            if lo is not None:
                u = arms['light only %g' % s]
                under = (lo - u)[80:-80, 80:-80]
                print('   light only %g: px under the least of all planes by over 10 %% of it: %.3f, by over 30 %%: %.3f' % (s, (under > .1 * np.maximum(lo[80:-80, 80:-80], 5)).mean(), (under > .3 * np.maximum(lo[80:-80, 80:-80], 5)).mean()))
    for k, g in arms.items():
        o = []
        for q, (ux, uy) in places.items():
            r, c = W.at(ux, uy)
            v = g[off[0] + r - 36:off[0] + r + 36, off[1] + c - 36:off[1] + c + 36].astype(np.float64)
            a, b, l, m = ref[q]
            d = own.dog(v, rel=False)[16:-16, 16:-16][m]
            a, b = a[m], b[m]
            cv = lambda x, y: np.mean((x - x.mean()) * (y - y.mean()))      # noqa: E731
            s, n = (cv(d, a) + cv(d, b)) / 2, cv(a, b)
            o.append('%5.2f/%4.2f/%5.2f' % (s / n, s / np.sqrt(cv(d, d) * n), np.median(v[16:-16, 16:-16][m]) / l))
        print('   %-18s ' % k + '  '.join(o))
    print('   calm px of 1600: ' + ' '.join('%s %d' % (q, r[3].sum()) for q, r in ref.items()))
