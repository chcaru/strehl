"""Review qf-review-veil-surface, attack 3: coherence of the surface over the whole region, and readings at points
chosen from today's picture before the surface was looked at.

    python -I coh.py <wsurf npz> <out.json> [points.json] [argmax npz]

Whole region (level-1 grid), for the surface (Dm, after the median) and for the raw argmax control when given:
- surf: share with C >= 0.7 (a surface);
- front3T: share of the surface lying more than 3 T in front of (higher frame than) the fold's own weight-mean
  frame there. Away from real depth steps that is the surface taking bokeh for a surface; the earlier review's
  reading for the lane's "nearest peak" map was "35-46 bins (140-180 frames) in front on nearly every coefficient";
- front140: share more than 140 frames in front of the fold's choice (that review's yardstick);
- jump: share of the surface whose depth differs from the median of its 33 x 33 neighbourhood (on a 4x reduced
  grid) by more than 3 T: islands and speckle;
- matte: step rule alone, after the darker test, after opening and closing.
Points (master px, with a category): the readings at each (Dm, D_raw, fold depth, C, step rule, matte, change).
"""
import json
import sys

import numpy as np
from scipy.ndimage import median_filter, zoom


def stats(z, Dkey):
    T = float(z['T'])
    D = z[Dkey].astype(np.float64)
    C = z['C'].astype(np.float64)
    fd = z['fold_depth'].astype(np.float64)
    surf = (C >= 0.7) & np.isfinite(D)
    out = dict(T=round(T, 2), surf=round(float(surf.mean()), 4))
    ok = surf & np.isfinite(fd)
    out['front3T'] = round(float((D[ok] - fd[ok] > 3 * T).mean()), 4)
    out['front140'] = round(float((D[ok] - fd[ok] > 140).mean()), 4)
    H, W = D.shape
    h4, w4 = H // 4 * 4, W // 4 * 4
    Dr = np.where(surf, D, np.nan)[:h4, :w4].reshape(h4 // 4, 4, w4 // 4, 4)
    Dr = np.nanmedian(Dr, axis=(1, 3))
    fill = np.where(np.isfinite(Dr), Dr, np.nanmedian(Dr))
    med = median_filter(fill, size=9, mode='nearest')
    medu = zoom(med, 4, order=0)
    mu = np.full((H, W), np.nan)
    mu[:h4, :w4] = medu
    ok2 = surf & np.isfinite(mu)
    out['jump3T'] = round(float((np.abs(D[ok2] - mu[ok2]) > 3 * T).mean()), 4)
    for k in ('near_pre', 'near_dark', 'near'):
        out[k] = round(float(z[k].mean()), 5)
    return out


z = np.load(sys.argv[1])
res = {'surface': stats(z, 'Dm'), 'surface_before_median': stats(z, 'D_raw')}
if len(sys.argv) > 4:
    za = np.load(sys.argv[4])
    res['argmax_control'] = stats(za, 'D_raw')
if len(sys.argv) > 3 and sys.argv[3] != '-':
    pts = json.load(open(sys.argv[3]))['points']
    c1 = z['cut1']
    rows = []
    for p in pts:
        y, x = int(p['y'] // 4 - c1[1]), int(p['x'] // 4 - c1[0])
        if not (0 <= y < z['Dm'].shape[0] and 0 <= x < z['Dm'].shape[1]):
            rows.append(dict(p, outside=True))
            continue
        T1 = float(z['today1'][y, x])
        rows.append(dict(p, Dm=float(z['Dm'][y, x]), D_raw=float(z['D_raw'][y, x]),
                         fold=float(z['fold_depth'][y, x]), C=round(float(z['C'][y, x]), 2),
                         step=bool(z['near_pre'][y, x]), matte=bool(z['near'][y, x]),
                         alpha=round(float(z['alpha'][y, x]), 2),
                         rel_change=round(float(z['diff1'][y, x]) / max(abs(T1), 1e-9), 3)))
    res['points'] = rows
json.dump(res, open(sys.argv[2], 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'points'}, indent=1))
for r in res.get('points', []):
    print(r)
