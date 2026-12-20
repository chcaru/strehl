"""Lane qf-huekeep round 4: how large are the signed target's falls in order? For colours that fall,
the largest relative drop of a positive channel between neighbouring exposures (steps of 0.01 over
1..21 times white), and the exposure where it happens.

usage: python r4_fall_size.py <dump> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import load  # noqa: E402
from r4_check import form  # noqa: E402

e = 1.00001 + np.arange(2001) * 0.01
rng = np.random.default_rng(20261220)
for name in sys.argv[1:]:
    idx, pre, light, flg, meta = load(name)
    p = pre[(idx & 0x80000000) != 0]
    blue = (p.argmax(1) == 2) & (p[:, 0] < 0.25 * p[:, 2]) & (p[:, 1] < 0.25 * p[:, 2])
    cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
    for lab, sel in (('deep blue', blue), ('cyan', cyan)):
        ii = rng.choice(np.nonzero(sel)[0], size=min(2000, sel.sum()), replace=False)
        drops = []
        for col in p[ii] / p[ii].max(1, keepdims=True):
            o = form(col[None, :] * e[:, None], 'signed')
            worst = (0.0, 0.0)
            for ch in range(3):
                if col[ch] > 0:
                    d = -np.diff(o[:, ch]) / np.maximum(np.abs(o[1:, ch]), 1e-12)
                    j = int(np.argmax(d))
                    if d[j] > worst[0]:
                        worst = (d[j], e[j + 1])
            if worst[0] > 1e-9:
                drops.append(worst)
        if drops:
            d = np.array(drops)
            print(f'{name} {lab}: {len(d)} of {len(ii)} fall; largest drop p50 {100 * np.median(d[:, 0]):.2f} % '
                  f'max {100 * d[:, 0].max():.1f} %; at exposure p50 {np.median(d[:, 1]):.2f} times white')
