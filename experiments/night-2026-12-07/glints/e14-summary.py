# python e14-summary.py <scratch with glints.npz, <depth>.npz, same-metric.npz> [depth npz name] [out.json]
"""E14 premise summary on one stack, from e14-glint-depth.py and e14-same-metric.py outputs.

Reports, all in base planes (glint focus minus the surface's focus around it; the surface by
fine-band energy in the long frames):
  * the offset by the glint's smallest size and by the same fine-band criterion as the surface;
  * the null: two independent half-annulus estimates of one surface, (left - right) / sqrt 2,
    which is one estimate's disagreement with the truth; the premise needs the glint offsets'
    spread or centre clearly beyond it;
  * a sign test against zero for each criterion;
  * size dependence: mirror curvature predicts the offset grows with the reflecting patch's
    size (a larger in-focus glint is a flatter, larger mirror; the image lies R/2 behind);
    bins of in-focus size and the correlation of sqrt(size) with the offset;
  * the share of glints whose same-criterion offset is beyond 2 and 4 planes against the share
    of null estimates beyond the same;
  * by frame half (a sign that flips across the dome would show).
"""
import json, pathlib, sys
import numpy as np
E = pathlib.Path(sys.argv[1])
dname = sys.argv[2] if len(sys.argv) > 2 else 'e14-depth-wide.npz'
out = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else E / 'e14-summary.json'
d = np.load(E / dname)
s = np.load(E / 'same-metric.npz')
g = np.load(E / 'glints.npz')
bstep = float(s['bstep'])
okb = d['okb']
idx_all = d['idx']
assert (idx_all[okb] == s['idx']).all()
good = s['good']
off_size = s['off_size'][good]
off_en = s['off_energy'][good]
idx = s['idx'][good]
null = ((d['vl'] - d['vr']) / np.sqrt(2))[d['okl'] & d['okr']]   # frames of the base cube = planes


def q(v):
    v = v[np.isfinite(v)]
    if not len(v):
        return {'n': 0}
    m = float(np.median(v))
    mad = 1.4826 * float(np.median(np.abs(v - m)))
    return {'n': int(len(v)), 'median': round(m, 2), 'se': round(1.25 * mad / np.sqrt(len(v)), 2),
            'sigma_mad': round(mad, 2), 'p5': round(float(np.percentile(v, 5)), 2),
            'p95': round(float(np.percentile(v, 95)), 2),
            'share_pos': round(float(np.mean(v > 0)), 3),
            'beyond_2': round(float(np.mean(np.abs(v) > 2)), 3), 'beyond_4': round(float(np.mean(np.abs(v) > 4)), 3)}


C = g['C'].astype(np.float64)
size = 0.5 * (C[idx, :, 0] + C[idx, :, 1])
s0 = np.nanmin(np.where(g['ok'][idx], size, np.nan), 1)
res = {'base_step_units': bstep, 'n_confident': int(len(idx)),
       'offset_by_size_planes': q(off_size), 'offset_same_criterion_planes': q(off_en),
       'null_one_estimate_planes': q(null)}
bins = {}
for lo, hi in ((0, 3), (3, 8), (8, 25)):
    sel = (s0 >= lo) & (s0 < hi)
    bins[f'{lo}-{hi}px2'] = {'size': q(off_size[sel]), 'same_criterion': q(off_en[sel])}
res['by_in_focus_size'] = bins
fin = np.isfinite(s0) & np.isfinite(off_en)
res['corr_sqrt_size_vs_offset_same_criterion'] = round(float(np.corrcoef(np.sqrt(s0[fin]), off_en[fin])[0, 1]), 3)
fin2 = np.isfinite(s0) & np.isfinite(off_size)
res['corr_sqrt_size_vs_offset_by_size'] = round(float(np.corrcoef(np.sqrt(s0[fin2]), off_size[fin2])[0, 1]), 3)
shape = g['shape']
ry = g['seed'][idx, 0] - shape[0] / 2
rx = g['seed'][idx, 1] - shape[1] / 2
res['by_half_same_criterion'] = {'top': q(off_en[ry < 0]), 'bottom': q(off_en[ry >= 0]),
                                 'left': q(off_en[rx < 0]), 'right': q(off_en[rx >= 0])}
out.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
