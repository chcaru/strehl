"""Review of lane relief, point 6: does the Develop view at fit show the Relief the export makes?

The view at fit develops the 1600 px overview with a field built on the overview; the export is the truth. Here:
the change Relief makes (stops, display light, by tenths of today's subject) in the view and in the export
reduced to the same size, and where the two disagree most (a 200 px window), for the owner's judgement.

  python fit.py <tag>
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
sz = rr.sizes(tag)
VW, VH = sz['view_fit']
EW, EH = sz['export_fit']
assert (VW, VH) == (EW, EH), (sz['view_fit'], sz['export_fit'])
res = {'tag': tag, 'size': [VW, VH]}
v = {s: np.asarray(rr.u8(tag, f'view-fit-{s}.u8', (VW, VH))) for s in ('0.00', '1.00', '1.25')}
e = {s: np.asarray(rr.u8(tag, f'export-fit-{s}.u8', (VW, VH))) for s in ('0.00', '1.00', '1.25')}
lv0, le0 = rr.light8(v['0.00']), rr.light8(e['0.00'])
m = (le0 > 1e-3) & (lv0 > 1e-3)
q = np.quantile(le0[m], np.linspace(0, 1, 11))
for s in ('1.00', '1.25'):
    lv, le = rr.light8(v[s]), rr.light8(e[s])
    cv = np.log2(np.maximum(lv, 1e-6) / np.maximum(lv0, 1e-6))
    ce = np.log2(np.maximum(le, 1e-6) / np.maximum(le0, 1e-6))
    rows = []
    for i in range(10):
        sel = m & (le0 >= q[i]) & (le0 <= q[i + 1])
        rows.append([i + 1, round(float(np.median(cv[sel])), 3), round(float(np.median(ce[sel])), 3)])
    d_off = np.abs(v['0.00'].astype(int) - e['0.00']).max(-1)
    d_on = np.abs(v[s].astype(int) - e[s]).max(-1)
    # The difference Relief adds: (view on - view off) against (export on - export off), codes.
    added = np.abs((v[s].astype(int) - v['0.00']) - (e[s].astype(int) - e['0.00'])).max(-1)
    win = ndi.uniform_filter(added.astype(np.float32), 200, mode='constant')
    cy, cx = np.unravel_index(np.argmax(win), win.shape)
    res[s] = {'tenths_median_change_view_export': rows,
              'view_vs_export_codes_mean_off_on': [float(d_off.mean()), float(d_on.mean())],
              'added_by_relief_mean_p99_max': [float(added[m].mean()), float(np.percentile(added[m], 99)),
                                               int(added.max())],
              'worst_200px_window_xy': [int(max(0, cx - 100)), int(max(0, cy - 100))],
              'worst_window_added_mean': float(win[cy, cx])}
    x0, y0 = res[s]['worst_200px_window_xy']
    sl = (slice(y0, y0 + 200), slice(x0, x0 + 200))
    rr.panel(rr.PICS / f'fit-{tag}-x{x0}-y{y0}-s200-view-off-on{s}-export-off-on{s}.png',
             [v['0.00'][sl], v[s][sl], e['0.00'][sl], e[s][sl]])
print(json.dumps(res, indent=1))
(rr.RES / f'fit-{tag}.json').write_text(json.dumps(res, indent=1))
