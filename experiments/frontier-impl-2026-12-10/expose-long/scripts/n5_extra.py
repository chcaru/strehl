"""Lane expose-long, night 5: the product-path D1 against the assembled D arms, and C1 with and without its rungs,
read through independent partners; and how many master pixels the highlight fusion moved.

  python n5_extra.py <reduce2.npz>
"""
import sys

import numpy as np
import tifffile

import n5_measure as m

r = m.R(sys.argv[1])
for a, b, p in (('D1', 'D3', 'A1'), ('D1', 'D3', 'A2'), ('P', 'D1', 'A1'), ('P', 'D1', 'A2'), ('P', 'D3', 'A1'),
                ('P', 'D3', 'A2'), ('C1', 'C1-off', 'A1'), ('C1', 'C1-off', 'B2'), ('D1', 'D1-off', 'A2'),
                ('D3', 'D3-off', 'A2')):
    v = m.boot(lambda i: np.sqrt(np.clip(r.c(a, p)[i].sum(0), 0, None) / r.c(b, p)[i].sum(0)), r.cls['textured'])
    print('%-6s over %-6s through %s, textured, B1/B2/B3: %s' % (a, b, p, m.fmt(v)))
OUT = m.OUT
for a, b in (('D1', 'D1-off'), ('D3', 'D3-off'), ('C1', 'C1-off')):
    A = tifffile.memmap(str(OUT / a / 'master.tiff'))
    B = tifffile.memmap(str(OUT / b / 'master.tiff'))
    big, mx = 0, 0.0
    for y in range(0, A.shape[0], 512):
        d = np.abs(np.asarray(A[y:y + 512], np.float32) - np.asarray(B[y:y + 512], np.float32)).max(2)
        big += int((d > 0.01).sum())
        mx = max(mx, float(d.max()))
    print('%s against %s: %d of %d pixels differ by more than 0.01 (master units), largest %.3f' % (
        a, b, big, A.shape[0] * A.shape[1], mx))
