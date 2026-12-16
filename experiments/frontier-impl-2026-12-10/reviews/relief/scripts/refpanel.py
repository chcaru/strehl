"""Review of lane relief, point 1: the build's Relief against the picture the owner approved.

The approved panel (screen-rest, d4match.py): 400 px crops, 6 px gaps: today at x 0, unmatched at 406, matched
(approved) at 812. Ours from review-relief-dump's full-size SDR renditions, 8-bit by rounding the 16-bit codes
(the panel's transform: sr.panel wrote 8-bit from the 16-bit develop TIFF; checked by today = today).

  python refpanel.py <tag> <x> <y>
"""
import json
import sys

import numpy as np
from PIL import Image

import rr

tag, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
name = {'harl': 'harl', 'scarab': 'scarab'}[tag]
WT = rr.pathlib.Path('C:/strehl-scratch/impl/wt/review-relief/experiments/frontier-impl-2026-12-10')
ref = np.asarray(Image.open(WT / 'screen-rest/pictures' /
                            f'd4-{name}-full-x{x}-y{y}-s400-today-vs-specstage-relief0.6-unmatched-vs-matched.png')
                 .convert('RGB'))
r_today, r_un, r_app = ref[:400, :400], ref[:400, 406:806], ref[:400, 812:1212]
sz = rr.sizes(tag)


def crop(s):
    return rr.to8(rr.u16(tag, f'sdr-full-{s}.u16', sz['full'])[y:y + 400, x:x + 400])


t, b1, b125 = crop('0.00'), crop('1.00'), crop('1.25')
lt, la, lb = rr.light8(t), rr.light8(r_app), rr.light8(b1)
m = lt > 1e-3
res = {'tag': tag, 'x': x, 'y': y, 'today_vs_panel_today_max_codes': int(np.abs(t.astype(int) - r_today).max())}
d = np.abs(b1.astype(int) - r_app).max(-1)
res['build_vs_approved_codes_mean_p95_p99_max'] = [float(d.mean()), float(np.percentile(d, 95)),
                                                    float(np.percentile(d, 99)), int(d.max())]
lr = np.log2(np.maximum(lb[m], 1e-6) / np.maximum(la[m], 1e-6))
res['log2_build_over_approved_p5_p50_p95'] = [float(np.percentile(lr, q)) for q in (5, 50, 95)]


def change(a):
    return [float(np.percentile(np.log2(np.maximum(a[m], 1e-6) / np.maximum(lt[m], 1e-6)), q)) for q in (5, 50, 95)]


res['change_stops_p5_p50_p95_build_approved'] = [change(lb), change(la)]
# By tenths of today's light in the crop: the median change, build and approved.
q = np.quantile(lt[m], np.linspace(0, 1, 11))
rows = []
for i in range(10):
    sel = m & (lt >= q[i]) & (lt <= q[i + 1])
    rows.append([i + 1, round(float(np.median(lt[sel])), 5),
                 round(float(np.median(np.log2(np.maximum(lb[sel], 1e-6) / lt[sel]))), 3),
                 round(float(np.median(np.log2(np.maximum(la[sel], 1e-6) / lt[sel]))), 3)])
res['tenths_today_light_median_change_build_approved'] = rows
# What one exposure factor on the build's result would give (approximate: linear light scaled per channel,
# no shoulder; DERIVED): the factor that matches the crop's subject mean light, and the codes left.
k = float(la[m].mean() / lb[m].mean())
lin = rr.lin8(b1) * k
enc = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.clip(lin, 0, 1), 1 / 2.4) - 0.055)
b1k = np.clip(np.round(enc * 255), 0, 255).astype(np.uint8)
dk = np.abs(b1k.astype(int) - r_app).max(-1)
res['one_factor_stops'] = float(np.log2(k))
res['after_one_factor_codes_mean_p95_p99'] = [float(dk.mean()), float(np.percentile(dk, 95)),
                                              float(np.percentile(dk, 99))]
diff = np.clip(np.abs(b1.astype(int) - r_app.astype(int)) * 8, 0, 255).astype(np.uint8)
p = rr.panel(rr.PICS / f'ref-{tag}-x{x}-y{y}-s400-today-approved-build1.00-build1.25-absdiffx8.png',
             [t, r_app, b1, b125, diff])
res['panel'] = str(p)
print(json.dumps(res, indent=1))
(rr.RES / f'ref-{tag}.json').write_text(json.dumps(res, indent=1))
