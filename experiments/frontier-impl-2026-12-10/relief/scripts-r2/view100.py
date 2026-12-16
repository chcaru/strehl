"""Lane relief, round 2: the Develop view at 100 % against the export, Relief on.

The view's 8-bit codes over a 2048 px region (relief-dump `view`, r2/m-view) against the SDR rendition the exports
start from (r2/m, its 16-bit codes rounded to 8 bits, the crops' transform). Control first: one view pixel moved by
one code is counted.

  python view100.py <tag>
"""
import json
import sys

import numpy as np

import rr

tag = sys.argv[1]
V = rr.SCR / 'm-view' / tag
sz = json.loads((V / 'sizes.json').read_text())
x0, y0, x1, y1 = sz['view_region']
w, h = sz['view_native']
W, H = rr.sizes(tag)['full']
res = {'tag': tag, 'region': [x0, y0, x1, y1]}
for s in ('1.00', '1.25'):
    view = np.fromfile(V / f'view-native-{s}.u8', np.uint8).reshape(h, w, 3)
    exp = rr.to8(np.memmap(rr.M / tag / f'sdr-full-{s}.u16', np.uint16, 'r', shape=(H, W, 3))[y0:y1, x0:x1])
    d = np.abs(view.astype(np.int16) - exp)
    planted = view.copy()
    planted[7, 7, 0] ^= 1
    res[s] = {'max_codes': int(d.max()), 'pixels_differing': int((d > 0).any(-1).sum()),
              'control_one_planted_counted': int((np.abs(planted.astype(np.int16) - view) > 0).any(-1).sum()),
              'subject_share': float((rr.light8(exp) > 1e-3).mean())}
print(json.dumps(res, indent=1))
(rr.RES / f'view100-{tag}.json').write_text(json.dumps(res, indent=1))
