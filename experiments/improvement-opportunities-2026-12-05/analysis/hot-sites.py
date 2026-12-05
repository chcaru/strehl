"""Are the sensor's hot photosites a thermometer, and does the picture's walk follow it?

  python hot-sites.py <twin folder with restored ARWs> <twins.json> <series.jsonl> <out.json>

The twin passes hold 2.5 s exposures spread over 65 minutes, through a warm-up, ten minutes with the
lamp off and ten minutes with the camera off. A hot photosite's dark current rises steeply with the
sensor's temperature (it roughly doubles every 6 to 7 K in silicon), so the mean excess of the hot
sites that lie on the unlit ground is a relative thermometer inside every frame, with no hardware.

Hot sites: on the ground (the darkest quarter of the first frame by a 65 px blurred level, shrunk
by 20 px; the ground carries 5 to 7 DN of veil, so no absolute threshold), a photosite whose excess
over the mean of its same-colour neighbours (9 x 9, itself included, so the excess is 80/81 of the
true one) is above 8 DN (4.3 sigma of the ground's noise) in each of four frames taken from four
different passes. Read in every pass on three frames (the first, fifth and last focus position).

Controls: (1) the same statistic on the same number of ground sites displaced by 6 px from each hot
site (not hot) must stay at zero; (2) the ground's mean level per frame is given beside it (a black
level or veil change would show there, not in the excess); (3) the three frames of a pass must agree.

Reported per pass: minutes, hot excess (mean and median over sites, DN), the control, the ground
level, and beside them the picture's vertical walk and scale from twins.json, so the two can be laid
against each other. The lamp-off and camera-off marks are copied from series.jsonl.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

folder, twins, series, out = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]
t0 = twins['reference_began_unix']
passes = [('twin-p1', t0)] + [(p['label'], p['began_unix']) for p in sorted(twins['passes'], key=lambda p: p['began_unix'])]
drift = {p['label']: p for p in twins['passes']}
FRAMES = (1, 5, 10)


def excess(cfa):
    e = np.empty_like(cfa)
    for y in (0, 1):
        for x in (0, 1):
            p = cfa[y::2, x::2]
            e[y::2, x::2] = p - ndimage.uniform_filter(p, 9, mode='nearest')
    return e


def path(label, k):
    return folder / label / ('frame-%06d.ARW' % k)


first = raws.load(path('twin-p1', 1))
smooth = ndimage.uniform_filter(first['cfa'], 65, mode='nearest')
ground = ndimage.binary_erosion(smooth < np.percentile(smooth, 25), iterations=20)
print('ground share', round(float(ground.mean()), 3), flush=True)
cand = ground.copy()
for label in ('twin-p1', 'twin-p6', 'twin-p10-prelamp', 'twin-p15-precam'):
    d = raws.load(path(label, 5))
    cand &= (excess(d['cfa']) > 8.0) & ~d['clip']
ys, xs = np.nonzero(cand)
H, W = ground.shape
keep = (ys + 6 < H) & (xs + 6 < W)
keep &= ground[np.minimum(ys + 6, H - 1), np.minimum(xs + 6, W - 1)] & ~cand[np.minimum(ys + 6, H - 1), np.minimum(xs + 6, W - 1)]
ys, xs = ys[keep], xs[keep]
print('hot sites', len(ys), flush=True)
rows = []
for label, began in passes:
    per = []
    for k in FRAMES:
        d = raws.load(path(label, k))
        e = excess(d['cfa'])
        hot = e[ys, xs] * 81 / 80
        ctl = e[ys + 6, xs + 6] * 81 / 80
        per.append((float(hot.mean()), float(np.median(hot)), float(ctl.mean()), float(d['cfa'][ground].mean()), float(np.percentile(hot, 90))))
    per = np.array(per)
    f = [x for x in drift[label]['fits'] if x] if label in drift else []
    m = lambda key: float(np.median([x[key] for x in f])) if f else 0.0
    rows.append({'label': label, 'minutes': round((began - t0) / 60, 1), 'hot_mean_dn': round(float(per[:, 0].mean()), 2),
                 'hot_median_dn': round(float(per[:, 1].mean()), 2), 'hot_p90_dn': round(float(per[:, 4].mean()), 1),
                 'hot_mean_by_frame': [round(float(v), 2) for v in per[:, 0]],
                 'control_mean_dn': round(float(per[:, 2].mean()), 3), 'ground_level_dn': round(float(per[:, 3].mean()), 3),
                 'ty': round(m('ty'), 2), 'scale_ppm': round(m('scale_ppm'), 1)})
    print(json.dumps(rows[-1]), flush=True)
marks = []
for line in open(series):
    r = json.loads(line)
    if r.get('label') in ('light', 'camera'):
        marks.append({'minutes': round((r['unix'] - t0) / 60, 1), 'what': r['label'], 'on': r['on']})
h = np.array([r['hot_mean_dn'] for r in rows])
ty = np.array([r['ty'] for r in rows])
sc = np.array([r['scale_ppm'] for r in rows])
res = {'hot_sites': int(len(ys)), 'ground_share': round(float(ground.mean()), 3), 'marks': marks, 'rows': rows,
       'correlation_hot_with_walk': round(float(np.corrcoef(h, ty)[0, 1]), 3),
       'correlation_hot_with_scale': round(float(np.corrcoef(h, sc)[0, 1]), 3),
       'walk_fit_on_hot': {'slope_px_per_dn': round(float(np.polyfit(h, ty, 1)[0]), 3),
                           'rms_residual_px': round(float(np.std(ty - np.polyval(np.polyfit(h, ty, 1), h))), 3),
                           'walk_rms_px': round(float(np.std(ty)), 3)}}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
