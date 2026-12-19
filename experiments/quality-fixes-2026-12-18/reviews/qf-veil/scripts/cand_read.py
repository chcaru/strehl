"""Review qf-review-veil, attack 2: read candmap.py's maps in named windows.

    python -I cand_read.py <cand npz> <windows json> [levels json for the eye band]

windows json: [{"name":..., "x":..., "y":..., "s":...}] in MASTER px (level 1 = master / 4). With a levels json, adds
the eye's band 8-24 and 32-48 master px left of the reference edges. Per window, over level-1 coefficients where the
lane's family would act (a candidate bin GAP=3 or more in front of the fold's level-1 selection): the share that acts,
the median candidate-minus-fold distance in bins, the median lum_gap (candidate bin's own luminance over today's;
under 1 means the candidate is darker) and the share of acting coefficients with lum_gap under 1, and the median
coherence (std of the candidate bin over 9 x 9, bins).
"""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
win = json.load(open(sys.argv[2]))
cand, fold, coh, gap = z['cand_bin'], z['fold_bin'], z['coherence'], z['lum_gap']
c1 = z['cut1']
masks = {}
for w in win:
    x0, y0, n = w['x'] // 4 - c1[0], w['y'] // 4 - c1[1], max(w['s'] // 4, 1)
    m = np.zeros(cand.shape, bool)
    if x0 >= 0 and y0 >= 0 and x0 + n <= cand.shape[1] and y0 + n <= cand.shape[0]:
        m[y0:y0 + n, x0:x0 + n] = True
        masks[w['name']] = m
if len(sys.argv) > 3:
    lv = json.load(open(sys.argv[3]))
    for name, (lo, hi) in (('eye band 8-24 master px', (4, 12)), ('eye band 32-48 master px', (16, 24))):
        m = np.zeros(cand.shape, bool)
        for y, e in zip(range(*lv['rows']), lv['ref_edges']):
            yy = y // 2 - c1[1]
            for x in range(e - hi, e - lo + 1):
                xx = x // 2 - c1[0]
                if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1]:
                    m[yy, xx] = True
        masks[name] = m
out = {}
for name, m in masks.items():
    act = m & np.isfinite(cand) & np.isfinite(fold) & ((cand - fold) >= 3)
    a = act[m].mean()
    r = {'coefficients': int(m.sum()), 'acts': round(float(a), 3)}
    if act.any():
        r.update(front_by_bins=round(float(np.median((cand - fold)[act])), 2),
                 lum_gap_median=round(float(np.nanmedian(gap[act])), 3),
                 darker_share=round(float(np.nanmean(gap[act] < 1)), 3),
                 coherence_median=round(float(np.nanmedian(coh[act])), 2))
    out[name] = r
    print(name, r)
