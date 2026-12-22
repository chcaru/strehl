"""qf-review-specks: the pool's verdicts, now by source.   python -I unblind.py <patches npz of the pool>"""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import classify
import sites
z = np.load(sys.argv[1])
W = classify.read(z)
v = classify.verdict(W)
S = z['sites']
N = {1: 'repaired by the switch', 2: 'taken only by looser settings (half the planes)', 3: 'real points, seen by the group', 4: 'places 60 columns aside'}
for k in (1, 2, 3, 4):
    q = S[:, 4] == k
    print('%-48s %3d: ' % (N[k], q.sum()) + '  '.join('%s %d' % (n, (v[q] == n).sum()) for n in ('strike', 'real', 'open')))
q = S[:, 4] == 1
e = sites.events(np.c_[S[q][:, :4], S[q][:, 5]])
r = v[q] == 'real'
n, b = len(set(e)), len({a for a, x in zip(e, r) if x})
print('repaired: events %d, with a real site %d, 95 %% interval %.1f to %.1f %%' % (n, b, *[100 * u for u in classify.upper(b, n)]))
print(' plane shot x y | rise surround | own A 4s before after | verdict, not strike')
for s, w, a in zip(S[q], W[q], v[q]):
    if a != 'strike':
        print(' ', s[:4].tolist(), np.round(w[:7], 2).tolist(), a)
