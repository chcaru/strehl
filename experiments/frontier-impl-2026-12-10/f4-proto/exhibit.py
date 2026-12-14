"""Lane f4-proto: the specification's continuity line on the census exhibit hair (fold.md F4, acceptance).

  python exhibit.py

The exhibit hair in crop bfly8 leg-x8400-y5200 (master origin (8400, 5200)): per row 88..183 of the crop, the
plane-87 ridge maximum within 6 px of the hair's line (from (192, 88) to (165, 184), read off the planes view).
Share of those points where the master's band (0.8..2 px) correlates with plane 87's by 0.6 or more (sigma 2 px
window), for today, the rule and the placebo (step3 composites). The specification takes the line from plane 86
and asks 0.9 or more. Circular for the rule: it inserts the hair's own front plane (85 to 87 here).
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402
import hairs as Hh  # noqa: E402

d = L.load('bfly8', 'leg-x8400-y5200')
c = np.load(L.ROOT / 'step3' / 'bfly8-leg-x8400-y5200-C.npz')
p87 = d['lum'][86]
R, _ = Hh.ridge(p87)
pts = []
for yy in range(88, 184):
    xe = int(round(140 + 52 - 27 * (yy - 88) / 96))
    xs = np.arange(xe - 6, xe + 7)
    pts.append((yy, xs[np.argmax(R[yy, xs])]))
fb = L.band(p87)
for nm, img in (('today', d['master']), ('rule', c['rule']), ('placebo-8', c['placebo-8'])):
    cf, _ = L.local_corr(L.band((img @ L.LUMA).astype(np.float32)), fb)
    v = np.array([cf[y, x] for y, x in pts])
    print('%-9s share of the exhibit line with cf >= 0.6: %.2f (%d points), min cf %.2f' % (nm, (v >= 0.6).mean(),
                                                                                         len(v), v.min()))
