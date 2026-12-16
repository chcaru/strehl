"""Where do neighbouring pixels swap order under Relief? Density, light today, and one crop at the densest place.
  python reversals.py <tag>"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
import rr
tag = sys.argv[1]
sz = rr.sizes(tag); W, H = sz['full']
L0 = rr.light16(rr.u16(tag, 'sdr-full-0.00.u16', (W, H)))
L1 = rr.light16(rr.u16(tag, 'sdr-full-1.00.u16', (W, H)))
m = L0 > 1e-3
lg0, lg1 = np.log2(np.maximum(L0, 1e-6)), np.log2(np.maximum(L1, 1e-6))
rev = np.zeros((H, W), bool)
pairs = 0
lo_light = []
for ax in (0, 1):
    d0, d1 = np.diff(lg0, axis=ax), np.diff(lg1, axis=ax)
    both = (m[1:] & m[:-1]) if ax == 0 else (m[:, 1:] & m[:, :-1])
    big = both & (np.abs(d0) > 0.25)
    r = big & (np.sign(d1) != np.sign(d0)) & (np.abs(d1) > 0.05)
    pairs += int(big.sum())
    if ax == 0:
        rev[:-1] |= r
    else:
        rev[:, :-1] |= r
res = {'tag': tag, 'pairs': pairs, 'reversed_px': int(rev.sum())}
lt = L0[rev]
res['light_today_of_reversed_p5_p50_p95'] = [float(np.percentile(lt, q)) for q in (5, 50, 95)]
res['share_in_ease_band_1e-3_4e-3'] = float(((lt > 1e-3) & (lt < 4e-3)).mean())
den = ndi.uniform_filter(rev.astype(np.float32), 200)
cy, cx = np.unravel_index(np.argmax(den), den.shape)
res['densest_200_xy'] = [int(cx - 100), int(cy - 100)]
print(json.dumps(res, indent=1))
(rr.RES / f'reversals-{tag}.json').write_text(json.dumps(res, indent=1))
