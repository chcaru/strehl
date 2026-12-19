"""Reviewer qf-review-hdrneg, question E: does the analysis value's curve
(pass or odd) move what the adaptive analysis reads?

The adaptive statistics read luma(developed).max(0) quantiles and a chroma in
which a negative channel is clamped to 0 (so chroma cannot differ). This
reads the luma quantiles of every pixel (in-gamut pixels weighted 16, as the
dump keeps one in 16), pass against odd. Luma from the export's light / white
(Rec.2020 luminance of the same light is BT.709 luminance of the developed
value, before hdr_gamut; the few gamut-mapped pixels are the same in both).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import load  # noqa: E402

Y = np.array([0.2627, 0.6780, 0.0593])
for name in sys.argv[1:]:
    idx, rec, meta = load(name)
    neg = (idx & 0x80000000) != 0
    lp, lo = rec[:, 6:9], rec[:, 9:12]
    yp, yo = np.maximum(lp @ Y / 203, 0), np.maximum(lo @ Y / 203, 0)
    w = np.where(neg, 1.0, 16.0)

    def q(v, p):
        o = np.argsort(v)
        c = np.cumsum(w[o])
        return v[o][np.searchsorted(c, p * c[-1])]

    row = []
    for p in (0.1, 0.5, 0.9, 0.99):
        a, b = q(yp, p), q(yo, p)
        row.append(f'p{int(p * 100)} {a:.5f} -> {b:.5f} ({100 * (b / a - 1) if a > 0 else 0:+.3f} %)')
    rel = np.abs(yo[neg] - yp[neg]) / np.maximum(yp[neg], 1e-6)
    vis = yp[neg] > 0.5 / 203
    print(f'{name}: luma quantiles pass -> odd: ' + '; '.join(row))
    print(f'   negative visible pixels: |luma change| p50 {100 * np.median(rel[vis]):.2f} %, p99 {100 * np.percentile(rel[vis], 99):.2f} %')
