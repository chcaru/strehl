"""Lane qf-huekeep round 2: the decoded export against the product's developed light (dump arm, the
light `developed_sample` gives after the peak's map), on every above-white pixel, in PQ codes of 1023.

usage: python export_vs_dev.py <dump> <export.avif> <arm>
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from decode import codes_of  # noqa: E402
from hk import load, pq  # noqa: E402

name, f, arm = sys.argv[1], sys.argv[2], int(sys.argv[3])
idx, pre, light, flg, meta = load(name)
W = meta['width']
ab = (idx & 0x80000000) != 0
i = np.int64(idx[ab] & 0x7FFFFFFF)
c = codes_of(f).astype(np.float64)
dec = c[i // W, i % W]
dev = pq(light[arm][ab]) * 1023
d = np.abs(dec - dev).max(1)
print(f'{name} vs {f} (arm {arm}): above-white {ab.sum()}; |decoded code - developed light code| p50 {np.median(d):.2f} '
      f'p99 {np.percentile(d, 99):.2f} max {d.max():.2f}')
