"""qf-review-specks: verdicts by the setting that would take the site (first look only and all).

    python -I arms.py <patches npz of the pool> <probe npz>"""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import classify
z, p = np.load(sys.argv[1]), np.load(sys.argv[2])
v = classify.verdict(classify.read(z))
V = {tuple(int(a) for a in s[:4]): (w, s[4]) for s, w in zip(z['sites'], v) if s[4] < 3}
fin = {tuple(int(a) for a in h[:4]) for h in p['hits_final']}
print('arm           sites  strike real open unknown | first look only: sites strike real open | not in final: strike real open')
for n in p.files:
    if not n.startswith('hits_'):
        continue
    H = p[n].astype(int)
    def c(L):
        r = [V.get(tuple(h[:4]), ('unknown', 0))[0] for h in L]
        return [r.count(k) for k in ('strike', 'real', 'open', 'unknown')]
    print('%-12s %5d' % (n[5:], len(H)), c(H), '|', (H[:, 7] == 0).sum(), c(H[H[:, 7] == 0])[:3], '|', c([h for h in H if tuple(h[:4]) not in fin])[:3])
