"""qf-specks: sites that light up for a few shots running and then stop (neither a one-shot speck nor a fixed site).

    python -I bursts.py <stack name|darks npz> <out txt>

Every shot in time order (every tier): sites over their eight same-colour neighbours by 60 DN and more, on dark ground
(median of the eight under 15 DN). By sensor site: how many shots show it, over what span of shots, at what levels."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

L = []


def say(s):
    L.append(s)
    print(s, flush=True)


if sys.argv[1].endswith('.npz'):
    z = np.load(sys.argv[1])
    names = [str(n) for n in z['names']]
    E = z['exc']
    E = E[E[:, 3] >= 60]
    T = E[:, 0].astype(int), E[:, 2].astype(np.int64) * sp.W + E[:, 1].astype(np.int64), E[:, 3]
    label = lambda i: names[i].rsplit('\\', 2)[-2][-12:] + '/' + names[i][-10:-4]
    secs = z['meta'][:, 0]
    say('dark frames: %d shots' % len(names))
else:
    folder = sp.STACKS[sys.argv[1]]
    J = [(g['ordinal'], g['shutter'], g['iso'], f, m) for g in sorted(sp.groups(folder), key=lambda g: g['ms']) for m, f in enumerate(g['files'])]

    def one(i):
        a = sp.decode(folder, J[i][3])
        y, x, nb = sp.lone(a, J[i][2])
        v = a[y, x].astype(np.float32) - nb
        q = (v >= 60) & (nb < 60)
        y, x, v = y[q], x[q], v[q]
        md = np.array([np.median(a[j - 4:j + 5, k - 4:k + 5]) for j, k in zip(y, x)]) if len(y) else np.zeros(0)
        q = md < 15
        return np.full(q.sum(), i), y[q].astype(np.int64) * sp.W + x[q], v[q]
    with ThreadPoolExecutor(4) as ex:
        R = list(ex.map(one, range(len(J))))
    T = tuple(np.concatenate([r[k] for r in R]) for k in range(3))
    label = lambda i: 'plane %d %.3gs shot %d' % (J[i][0], J[i][1], J[i][4] + 1)
    say('%s: %d shots' % (sys.argv[1], len(J)))
f, k, v = T
u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
say('sites with an excursion of 60 DN and more: %d; seen in one shot %d, in two %d, three %d, four to ten %d, over ten %d' % (
    len(u), (cnt == 1).sum(), (cnt == 2).sum(), (cnt == 3).sum(), ((cnt > 3) & (cnt <= 10)).sum(), (cnt > 10).sum()))
for T0 in (100, 129, 200, 400):
    b = np.array([v[inv == i].max() for i in np.flatnonzero(cnt > 1)]) if (cnt > 1).any() else np.zeros(0)
    o = v[cnt[inv] == 1]
    say('  over %d DN: one shot only %d sites; more than one %d sites' % (T0, (o >= T0).sum(), (b >= T0).sum()))
for i in sorted(np.flatnonzero(cnt > 1), key=lambda i: -v[inv == i].max())[:25]:
    q = np.flatnonzero(inv == i)
    q = q[np.argsort(f[q])]
    say('  site (%d, %d): %d shots over %d: %s' % (u[i] % sp.W, u[i] // sp.W, len(q), f[q[-1]] - f[q[0]] + 1, '; '.join('%s %d' % (label(f[j]), v[j]) for j in q[:8])))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
