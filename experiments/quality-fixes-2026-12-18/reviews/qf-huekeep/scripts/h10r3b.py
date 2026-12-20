"""Review qf-huekeep round 3, follow-up: Oklab C/L of each arm against pre's, cores split by the peak,
and the near-grey cores (C/L under 0.1 of pre's). Decoded product files.

usage: python h10r3b.py <dump prefix> <today.avif> <hue-light.avif> [<hue.avif>]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402
from forms import today as today_f  # noqa: E402

WHITE, PEAK = 203.0, 1000.0
prefix, files = sys.argv[1], sys.argv[2:]
idx, rec, flg, meta = col.load_dump(prefix)
W = meta['width']
A = (idx & 0x80000000) != 0
lin = (idx & 0x7FFFFFFF).astype(np.int64)[A]
ys, xs = lin // W, lin % W
pre = rec[A, 0:3].astype(np.float64)
Y = pre @ col.Y709
core = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0) & (Y >= 2)
ovt = ((today_f(pre) @ col.M709_2020.T * WHITE) > PEAK * 1.0001).any(1)


def cl(n):
    lab = col.oklab2020(n)
    return np.hypot(lab[:, 1], lab[:, 2]) / np.maximum(lab[:, 0], 1e-9)


cp = cl(pre @ col.M709_2020.T * WHITE)
names = ['today', 'hue-light', 'hue'][:len(files)]
R = {}
for name, f in zip(names, files):
    L = col.pq_eotf(col.decode(f)[ys, xs].astype(np.float64) / 1023)
    R[name] = cl(L) / np.maximum(cp, 1e-9)
for part, sel in (('cores under the peak today', core & ~ovt), ('cores over the peak today', core & ovt)):
    print(f'{part} (n={sel.sum()}): C/L against pre\'s p5 / p50 / p95, and share under 0.5 and under 0.1')
    for name in names:
        r = R[name][sel]
        print(f'  {name:9s} {col.pc(r)}   under 0.5 {100 * np.mean(r < 0.5):.1f} %  under 0.1 {100 * np.mean(r < 0.1):.1f} %')
