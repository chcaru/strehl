"""Round 2, point 1: the ground and the tones under looks far from the photograph's default.

For each look variant (m/<tag>-<variant>/sdr-full-0.00 and -1.00): pixels at code 0 today lit; pixels outside
today's matte (light under 0.9e-3) changed; for the harlequin, ground rectangles chosen by eye (codes today and
with Relief); and the change by tenths of today's subject light, against the owner's own look.

  python varground.py <tag> <variant>...
"""
import json
import sys

import numpy as np

import rr

tag, variants = sys.argv[1], sys.argv[2:]
RECTS = {'harl': {'top-left': (0, 0, 2600, 1200), 'bottom-right': (7800, 4600, 9504, 6336),
                  'top-right': (8000, 0, 9504, 400)}}
out = {}
for v in [tag] + [f'{tag}-{x}' for x in variants]:
    sz = rr.sizes(v)
    W, H = sz['full']
    a0 = np.asarray(rr.u16(v, 'sdr-full-0.00.u16', (W, H)))
    a1 = np.asarray(rr.u16(v, 'sdr-full-1.00.u16', (W, H)))
    L0, L1 = rr.light16(a0), rr.light16(a1)
    c0, c1 = rr.to8(a0), rr.to8(a1)
    z0 = (c0 == 0).all(-1)
    m = L0 > 1e-3
    r = {'code0_today': int(z0.sum()), 'code0_today_lit': int((z0 & (c1 > 0).any(-1)).sum()),
         'outside_matte_changed': int(((L0 < 0.9e-3) & (a1 != a0).any(-1)).sum()),
         'subject_px': int(m.sum())}
    q = np.quantile(L0[m][::7], np.linspace(0, 1, 11))
    ch = np.log2(np.maximum(L1, 1e-6) / np.maximum(L0, 1e-6))
    r['tenths_change_stops'] = [round(float(np.median(ch[m & (L0 >= q[i]) & (L0 <= q[i + 1])])), 3)
                                for i in range(10)]
    r['tenths_light_today'] = [round(float(x), 5) for x in q]
    for name, (x0, y0, x1, y1) in RECTS.get(tag, {}).items():
        d = c1[y0:y1, x0:x1].astype(int) - c0[y0:y1, x0:x1]
        r[name] = {'codes_today_p50_p99_max': [int(np.percentile(c0[y0:y1, x0:x1].max(-1), q)) for q in (50, 99)]
                   + [int(c0[y0:y1, x0:x1].max())],
                   'changed': int((d != 0).any(-1).sum()), 'up': int((d > 0).any(-1).sum()),
                   'mean_up_codes': round(float(d.max(-1).mean()), 3), 'max_up': int(d.max())}
    out[v] = r
    print(v, json.dumps(r), flush=True)
(rr.RES / f'varground-{tag}.json').write_text(json.dumps(out, indent=1))
