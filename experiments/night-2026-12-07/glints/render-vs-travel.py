# python render-vs-travel.py <scratch E>
"""Does the render's glint enlargement follow the glint's sideways travel through focus (the merge
assembling one glint from several planes along its path, the specular plan's finding 2) rather than
its depth offset (E14)?

Per glint measured by e14-render-glints.py: render size over own-focus size, against
  * travel: the glint centroid's sideways speed through focus, px per short frame, a line fitted to
    the tracker's centroids within +-3 short frames of the seed (glint-track.py `cen`);
  * |offset|: glint focus minus the surface's, planes (same criterion).
Rank correlations, and medians by tercile of each.
"""
import json, pathlib, sys
import numpy as np
from scipy import stats
E = pathlib.Path(sys.argv[1])
r = np.load(E / 'render-glints.npz')
s = np.load(E / 'same-metric.npz')
g = np.load(E / 'glints.npz')
idx = s['idx'][s['good']][r['t']]
ratio = r['render'] / r['own']
off = np.abs(r['off'])
cen = g['cen'][idx].astype(np.float64)        # (n, O, 2) absolute centroids
offs = g['offsets']
K = (len(offs) - 1) // 2
speed = np.full(len(idx), np.nan)
for i in range(len(idx)):
    o = np.arange(K - 3, K + 4)
    c = cen[i, o]
    m = np.isfinite(c).all(1)
    if m.sum() >= 4:
        vy = np.polyfit(offs[o][m], c[m, 0], 1)[0]
        vx = np.polyfit(offs[o][m], c[m, 1], 1)[0]
        speed[i] = np.hypot(vy, vx)
ok = np.isfinite(ratio) & np.isfinite(speed)
res = {'n': int(ok.sum()),
       'spearman_ratio_vs_travel': [round(float(v), 4) for v in stats.spearmanr(ratio[ok], speed[ok])],
       'spearman_ratio_vs_abs_offset': [round(float(v), 4) for v in stats.spearmanr(ratio[ok], off[ok])],
       'travel_px_per_short_frame': [round(float(v), 3) for v in np.percentile(speed[ok], [25, 50, 75])]}
for name, v in (('travel', speed), ('abs_offset', off)):
    t = np.nanpercentile(v[ok], [33.3, 66.7])
    res[f'ratio_by_{name}_tercile'] = [round(float(np.median(ratio[ok & (v <= t[0])])), 3),
                                       round(float(np.median(ratio[ok & (v > t[0]) & (v <= t[1])])), 3),
                                       round(float(np.median(ratio[ok & (v > t[1])])), 3)]
    res[f'{name}_tercile_edges'] = [round(float(x), 3) for x in t]
print(json.dumps(res, indent=1))
(E / 'render-vs-travel.json').write_text(json.dumps(res, indent=1))
