"""Candidate 24, check d: speck repairs on or near a mapped hot site, with hot sites off and on.

    python -B near24.py <specks run> <both run> <distance in photosites>

Prints each repaired sample of the main fold that lies within the distance of a mapped hot site, with the value the
log prints before the repair in both runs. On a hot site the two must differ by the site's excess at that exposure
(the map's third column); beside one they must be equal. The log prints every repair (142 of 142 in x-on1)."""
import pathlib
import re
import sys

import numpy as np

A, B, R = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), int(sys.argv[3])


def hits(run):
    lines = open(run / 'render.log', encoding='utf-8', errors='replace').read().splitlines()
    last = max(i for i, s in enumerate(lines) if s.startswith('site hits       : reject'))
    return {(f, int(x), int(y)): (int(b), int(a)) for s in lines[last:] if s.startswith('site hits       : plane')
            for f, x, y, b, a in re.findall(r'(\S+) \((\d+), (\d+)\) (\d+) -> (\d+) \(\+', s)}


head = open(B / 'result.tiff.hot-sites.txt', encoding='utf-8').read().splitlines()[:2]
S = np.loadtxt(B / 'result.tiff.hot-sites.txt', skiprows=2, ndmin=2)
print(*head, sep='\n')
a, b = hits(A), hits(B)
both = a.keys() & b.keys()
print('printed repairs: specks only %d, both %d, same samples %d; value before the repair differs in %d of them' % (
    len(a), len(b), len(both), sum(a[k][0] != b[k][0] for k in both)))
n = 0
for k in sorted(a.keys() | b.keys()):
    d = np.maximum(abs(S[:, 0] - k[1]), abs(S[:, 1] - k[2]))
    i = int(d.argmin())
    if d[i] <= R or (k in both and a[k][0] != b[k][0]):
        n += 1
        print(k, 'specks only', a.get(k), 'both', b.get(k), 'nearest hot site', S[i].tolist(), 'at', int(d[i]))
print('%d repairs listed' % n)
