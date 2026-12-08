"""Fine-band energy by mask class in the display domain, beside region-stats.py's linear figure.

  python fine-display.py <off master> <on master> <glint dump prefix> <render log.txt>

region-stats.py sums the squared fine band (DoG 0.7 - 1.6 px) of LINEAR green, so a glare spot at
20 x the tone white outweighs everything else in its class, though the delivered picture clips it.
Here the same band and classes are taken on display green: clip(green / white, 0, 1), sRGB curve,
with `white` the render's own tone white (its log's `tone : ... white W (linear)` line). Also the
median over 128 px blocks (mask share >= 0.25) of the per-block on/off energy ratio, so that a few
blocks cannot carry the figure. The tone's contrast and shoulder are not applied (ARGUED: both are
monotone and the same for both arms).
"""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
white = float(re.search(r'^tone +: black \S+, white ([0-9.]+) \(linear\)', open(sys.argv[4]).read(), re.M).group(1))
H, W = A.shape[:2]
S = 128
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def disp(g):
    v = np.clip(g / white, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


acc = {c: [0, 0.0, 0.0] for c in ('core', 'ring', 'outside')}
ratios = []
for y0 in range(0, H - H % S, 1024):
    y1 = min(y0 + 1024, H - H % S)
    ya, yb = max(0, y0 - 8), min(H, y1 + 8)
    a = disp(np.asarray(A[ya:yb, :, 1]).astype(np.float64))
    b = disp(np.asarray(B[ya:yb, :, 1]).astype(np.float64))
    ea = band(a)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    eb = band(b)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    m = np.repeat(np.repeat(mask[y0 // 2:y1 // 2], 2, 0), 2, 1)[:, :W - W % S]
    for c, sel in (('core', m >= 0.99), ('ring', (m > 0) & (m < 0.99)), ('outside', m <= 0)):
        acc[c][0] += int(sel.sum())
        acc[c][1] += float(ea[sel].sum())
        acc[c][2] += float(eb[sel].sum())
    h, w = m.shape
    r = lambda f: f.reshape(h // S, S, w // S, S).sum((1, 3))
    inm = (m > 0).astype(np.float64)
    share, sa, sb = r(inm) / (S * S), r(ea * inm), r(eb * inm)
    sel = (share >= 0.25) & (sa > 0)
    ratios.extend((sb[sel] / sa[sel]).tolist())
tot = sum(v[0] for v in acc.values())
out = {'white': white}
for c, (n, ea, eb) in acc.items():
    out[c] = {'share': round(n / tot, 4), 'display_fine_on_over_off': round(eb / ea, 4) if ea else None}
out['blocks'] = len(ratios)
out['block_ratio_median'] = round(float(np.median(ratios)), 4) if ratios else None
out['block_ratio_p10'] = round(float(np.percentile(ratios, 10)), 4) if ratios else None
print(json.dumps(out))
