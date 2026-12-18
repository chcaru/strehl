"""Lane qh-shadow, test 4: colour focus (the F3 branch's STREHL_COLOUR_FOCUS=on) against off on the close-up, both
rendered at default settings by the F3 build (off is byte-identical to candidate 19 here).

    python test4.py <off master> <on master> <out.json>

256 px tiles on a grid; subject tiles are those whose OFF green band power 0.06-0.30 is at least 20 x its power past
0.47 cycles/px (the tile's own noise reading; qh-compute's 'rich' rule in spirit), chosen on OFF only. Readings:
- fine detail by channel: amplitude on / off, sqrt of band power, bands 0.06-0.15 and 0.15-0.30, median and 10th
  percentile over subject tiles (counts noise too; on subject tiles at 8 s the signal dominates these bands);
- share of subject tiles whose red power in 0.06-0.15 fell by more than 2 % (F3's acceptance 7);
- colour fringe at edges: on samples whose OFF luminance gradient is in the top 2 % of the tile (edges chosen on OFF),
  the energy of (R - G) and (B - G) after removing their 9 px local mean (the coloured edge, not the body's hue):
  on / off;
- colour shift: tile mean R / G and B / G, on / off, on subject tiles and on smooth tiles (a cast would show there).
"""
import json
import sys

import numpy as np
from scipy.ndimage import sobel, uniform_filter

import shadow as S

off, on = S.master(sys.argv[1]), S.master(sys.argv[2])
out = sys.argv[3]
B = [(0.06, 0.15), (0.15, 0.30)]
rows = []
for y in range(128, 6336 - 256, 256):
    for x in range(128, 9504 - 256, 256):
        a = S.crop(off, y, x, 256)
        g = a[..., 1]
        if g.mean() < 0.004:
            continue
        sig = S.band_power(g, 0.06, 0.30)
        nz = S.band_power(g, 0.47, 0.50)
        b = S.crop(on, y, x, 256)
        r = dict(y=y, x=x, subject=bool(sig > 20 * nz), smooth=bool(sig < 3 * nz))
        for ci, c in enumerate('RGB'):
            for lo, hi in B:
                r['%s%.2f' % (c, lo)] = float(np.sqrt(S.band_power(b[..., ci], lo, hi) /
                                                      max(S.band_power(a[..., ci], lo, hi), 1e-30)))
        L = S.lum(a)
        gm = np.hypot(sobel(L, 0), sobel(L, 1))
        edge = gm >= np.percentile(gm, 98)
        for c, ci in (('RG', 0), ('BG', 2)):
            ea = a[..., ci] - a[..., 1]
            eb = b[..., ci] - b[..., 1]
            ea = ea - uniform_filter(ea, 9)
            eb = eb - uniform_filter(eb, 9)
            r['fringe_' + c] = float((eb[edge] ** 2).mean() / max((ea[edge] ** 2).mean(), 1e-30))
        ma, mb = a.reshape(-1, 3).mean(0), b.reshape(-1, 3).mean(0)
        r['RG_shift'] = float((mb[0] / mb[1]) / (ma[0] / ma[1]))
        r['BG_shift'] = float((mb[2] / mb[1]) / (ma[2] / ma[1]))
        rows.append(r)
subj = [r for r in rows if r['subject']]
smooth = [r for r in rows if r['smooth']]
res = dict(tiles=len(rows), subject=len(subj), smooth=len(smooth))
for c in 'RGB':
    for lo, _ in B:
        k = '%s%.2f' % (c, lo)
        v = np.array([r[k] for r in subj])
        res['amp_' + k] = [round(float(np.percentile(v, 10)), 4), round(float(np.median(v)), 4)]
res['red_tiles_power_down_2pct_band0.06'] = int(sum(r['R0.06'] ** 2 < 0.98 for r in subj))
res['red_worst_power_band0.06'] = round(float(min(r['R0.06'] ** 2 for r in subj)), 3)
for k in ('fringe_RG', 'fringe_BG'):
    v = np.array([r[k] for r in subj])
    res[k + '_median_p10_p90'] = [round(float(np.median(v)), 4), round(float(np.percentile(v, 10)), 4),
                                  round(float(np.percentile(v, 90)), 4)]
for k in ('RG_shift', 'BG_shift'):
    res[k + '_subject'] = round(float(np.median([r[k] for r in subj])), 4)
    res[k + '_smooth'] = round(float(np.median([r[k] for r in smooth])), 4) if smooth else None
best = sorted(subj, key=lambda r: -r['R0.06'])[:5]
worst = sorted(subj, key=lambda r: r['R0.06'])[:5]
res['red_gain_best_tiles'] = [(r['y'], r['x'], round(r['R0.06'], 3)) for r in best]
res['red_gain_worst_tiles'] = [(r['y'], r['x'], round(r['R0.06'], 3)) for r in worst]
print(json.dumps(res, indent=1))
json.dump(dict(summary=res, rows=rows), open(out, 'w'))
