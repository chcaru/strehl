"""Lane relief: what Relief does to the subject's tones, by tenths of today's shown light (whole photograph).

  python deciles.py <tag> [m_dir]
For each tenth of the subject (today's display-linear light over 1e-3), today's 8-bit grey code (BT.709 luma of the
8-bit codes) and the change in stops of shown light, median, with Relief 1.00 and 1.25; and the fine noise (the grey
less its Gaussian blur at 1 px, rms in 8-bit codes) in that tenth.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

SCR = pathlib.Path('C:/strehl-scratch/impl/relief')
tag = sys.argv[1]
M = SCR / (sys.argv[2] if len(sys.argv) > 2 else 'm') / tag
W, H = json.loads((M / 'report-0.00.json').read_text())['size_full']
Y = np.array([0.2126, 0.7152, 0.0722], np.float32)


def load(s):
    a = np.fromfile(M / f'sdr-full-{s}.u16', np.uint16).reshape(H, W, 3)
    a8 = ((a.astype(np.uint32) + 128) // 257).astype(np.float32)
    v = a.astype(np.float32) / 65535
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return v @ Y, a8 @ Y


L0, g0 = load('0.00')
m = L0 > 1e-3
n0 = g0 - ndi.gaussian_filter(g0, 1.0)
edges = np.percentile(L0[m], np.arange(0, 101, 10))
rows = []
for s in ('1.00', '1.25'):
    L, g = load(s)
    n = g - ndi.gaussian_filter(g, 1.0)
    ch = np.log2(np.maximum(L, 1e-7) / np.maximum(L0, 1e-7))
    for i in range(10):
        sel = m & (L0 >= edges[i]) & (L0 <= edges[i + 1])
        rows.append({'strength': s, 'tenth': i + 1, 'today_light': [float(edges[i]), float(edges[i + 1])],
                     'today_grey_code_median': float(np.median(g0[sel])),
                     'after_grey_code_median': float(np.median(g[sel])),
                     'change_stops_median': float(np.median(ch[sel])),
                     'fine_noise_rms_codes_today_after': [float(np.sqrt((n0[sel] ** 2).mean())),
                                                          float(np.sqrt((n[sel] ** 2).mean()))]})
    del L, g, n, ch
out = {'tag': tag, 'm': M.parent.name, 'rows': rows}
(SCR / 'results' / f'deciles-{tag}-{M.parent.name}.json').write_text(json.dumps(out, indent=1))
for r in rows:
    print(r['strength'], r['tenth'], '%.4f-%.4f' % tuple(r['today_light']), 'grey %.0f -> %.0f' %
          (r['today_grey_code_median'], r['after_grey_code_median']), 'stops %+.2f' % r['change_stops_median'],
          'noise %.2f -> %.2f' % tuple(r['fine_noise_rms_codes_today_after']))
