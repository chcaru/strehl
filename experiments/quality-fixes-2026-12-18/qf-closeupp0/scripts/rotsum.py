"""qf-closeupp0: is the ordinary map's slow rotation real? The rotation between neighbours measured without the engine
(pairscale.py), summed along the stack, against the change the two maps claim over the same planes.
python -I rotsum.py <pairscale csv> <frames.csv>. The error is the pairs' scatter about their median, summed as a walk."""
import sys

import numpy as np

a = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
t = np.genfromtxt(sys.argv[2], delimiter=',', names=True)
a = a[np.isfinite(a['rot'])]
pos = list(t['focus'])
q = [k for k in range(len(a)) if a['focus'][k] in pos and a['next'][k] in pos]
a = a[q]
i, j = [pos.index(x) for x in a['focus']], [pos.index(x) for x in a['next']]
s = a['rot'].sum()
sd = 1.4826 * np.median(np.abs(a['rot'] - np.median(a['rot'])))
print('%s: %d pairs; own rotation summed %+.2e +- %.1e rad; ordinary map over the same pairs %+.2e; in-focus map %+.2e' % (
    sys.argv[1].split('/')[-1], len(a), s, sd * np.sqrt(len(a)), (t['ord_rot'][j] - t['ord_rot'][i]).sum(), (t['rot'][j] - t['rot'][i]).sum()))
print('   scale the same way: own %+.4f, ordinary %+.4f, in-focus %+.4f' % (a['g'].sum(), (np.log1p(t['ord_g'][j]) - np.log1p(t['ord_g'][i])).sum(), (np.log1p(t['g'][j]) - np.log1p(t['g'][i])).sum()))
