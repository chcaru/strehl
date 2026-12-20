"""Review qf-review-huekeep: where does `hue-lum` fall with rising exposure, by how much, and is
today's own luminance falling there (a negative channel passed linearly)?

usage: python order.py <dump prefix> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402
from forms import hue, today  # noqa: E402

rng = np.random.default_rng(7)
e = 1.00001 + np.arange(2001) * 0.01
for prefix in sys.argv[1:]:
    idx, rec, flg, meta = col.load_dump(prefix)
    A = (idx & 0x80000000) != 0
    pre = rec[A, 0:3].astype(np.float64)
    pick = rng.choice(pre.shape[0], size=min(2000, pre.shape[0]), replace=False)
    base = pre[pick] / pre[pick].max(1, keepdims=True)
    neg = (base < 0).any(1)
    n_fall_col, worst, ty_fall, fall_m = 0, [], 0, []
    for c, ng in zip(base, neg):
        v = c[None] * e[:, None]
        o = hue(v, lum=True)
        yt = today(v) @ col.Y709
        fell = False
        for ch in range(3):
            if c[ch] > 0:
                d = np.diff(o[:, ch])
                bad = d < -1e-9 * np.abs(o[1:, ch])
                if bad.any():
                    fell = True
                    # total fall from the channel's running maximum, relative
                    run = np.maximum.accumulate(o[:, ch])
                    worst.append(np.max((run - o[:, ch]) / np.maximum(run, 1e-12)))
                    fall_m.append(e[1:][bad].min())
        if fell:
            n_fall_col += 1
            if np.any(np.diff(yt) < 0):
                ty_fall += 1
    print(f'{prefix.split("/")[-1]}: colours with a negative channel {neg.sum()} of {len(base)}; hue-lum falls on '
          f'{n_fall_col} colours; of those, today\'s own luminance falls with exposure on {ty_fall}; largest fall from '
          f'the running maximum p50/p95/max {np.percentile(worst, 50) if worst else 0:.4f}/'
          f'{np.percentile(worst, 95) if worst else 0:.4f}/{max(worst) if worst else 0:.4f}; first fall at exposure '
          f'(times the colour at white) p5/p50 {np.percentile(fall_m, 5) if fall_m else 0:.2f}/'
          f'{np.median(fall_m) if fall_m else 0:.2f}')
