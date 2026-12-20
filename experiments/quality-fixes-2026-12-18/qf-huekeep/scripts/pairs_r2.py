"""Lane qf-huekeep round 2: the owner pairs' container boxes (colr, av1C, pixi, ispe, clli) on both
sides, and the decoded code difference between the sides.

usage: python pairs_r2.py <dir>   (pairs named <window>-384-today.avif / -hue-light.avif)
"""
import os
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import codes_of  # noqa: E402


def boxes(b, want=(b'colr', b'clli', b'av1C', b'pixi', b'ispe')):
    out = {}
    for w in want:
        i = b.find(w)
        if i >= 4:
            n = int.from_bytes(b[i - 4:i], 'big')
            out[w.decode()] = b[i - 4:i - 4 + n]
    return out


D = sys.argv[1]
for f in sorted(os.listdir(D)):
    if not f.endswith('-today.avif'):
        continue
    w = f[:-len('-today.avif')]
    a, b = open(f'{D}/{f}', 'rb').read(), open(f'{D}/{w}-hue-light.avif', 'rb').read()
    ba, bb = boxes(a), boxes(b)
    same = [k for k in ba if ba[k] == bb.get(k)]
    diff = [k for k in ba if ba[k] != bb.get(k)]

    def clli(x):
        v = x.get('clli')
        return (int.from_bytes(v[8:10], 'big'), int.from_bytes(v[10:12], 'big')) if v else None
    ca, cb = codes_of(f'{D}/{f}').astype(int), codes_of(f'{D}/{w}-hue-light.avif').astype(int)
    d = np.abs(ca - cb).max(2)
    print(f'{w}: sizes {len(a)} / {len(b)} bytes; boxes equal {same}; differ {diff}; clli (MaxCLL, MaxFALL) '
          f'today {clli(ba)} hue-light {clli(bb)}; codes differ on {100 * np.mean(d > 0):.1f} % of pixels, '
          f'over 8 codes on {100 * np.mean(d > 8):.2f} %')
