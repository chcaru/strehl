"""The ten-plane test T1 (hardly any travel) with the switch on: its map against both dark sets.   python t1.py MAP.txt"""
import sys

import numpy as np

from common import hs, sites

G = 'G:/strehl-work/qf-review-hotguard/'
T = [(d, t, np.load(G + 'dark-%s-%d.npy' % (d, t), mmap_mode='r')) for d in ('D1', 'D2') for t in (6, 25)]
s = 5 * float(hs.sigma(0)) * np.sqrt(1.25) / 2
x, y, lo, hi, n = sites(sys.argv[1])
h = np.any([t[y, x] > s for _, _, t in T], 0)
p = np.any([t[np.clip(y + 6, 0, 6335), np.clip(x + 10, 0, 9503)] > s for _, _, t in T], 0)
print('sites', len(x), 'real', h.sum(), 'false', (~h).sum(), 'placebo', p.sum())
for i in np.flatnonzero(~h):
    print('  false', (x[i], y[i]), 'colour', 'G' if (x[i] + y[i]) % 2 else 'RB'[y[i] % 2], 'excess %.0f to %.0f' % (lo[i], hi[i]), 'groups', n[i], 'dark', [round(float(t[y[i], x[i]]), 1) for _, _, t in T])
if len(sys.argv) > 2:          # the places of a second map (today's program) that the first one leaves out
    a = set(zip(x.tolist(), y.tolist()))
    for q in zip(*(v.tolist() for v in sites(sys.argv[2]))):
        if (q[0], q[1]) not in a:
            d = [round(float(t[q[1], q[0]]), 1) for _, _, t in T]
            print('  left out', q[:2], 'G' if (q[0] + q[1]) % 2 else 'RB'[q[1] % 2], 'excess %.0f to %.0f' % q[2:4], 'groups', q[4], 'dark D1 6 s, 25 s, D2 6 s, 25 s', d, 'REAL' if max(d) > s else 'false')
