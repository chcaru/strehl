"""The second read's sums in 32 bits against the same in 64, on the kept windows, every value.   python sums.py <program>"""
import sys

import numpy as np
from pic import fold, mask

for w in ('beetle', 'scarab', 'dragonfly'):
    a, b = (fold(f'{sys.argv[1]}-{w}-{x}') for x in ('pits', 'pits64'))
    d = np.abs(a - b)
    at = np.unravel_index(d.argmax(), d.shape)
    m = np.abs(mask(f'{sys.argv[1]}-{w}-pits') - mask(f'{sys.argv[1]}-{w}-pits64')).max()
    print('%s: 99.9 %% within %.5f DN, farthest %.3f DN on a light of %.0f; as a share of the light, farthest %.2e; the mask %.1e' % (w, np.quantile(d, .999), d.max(), b[at], (d / np.maximum(b, 20)).max(), m))
