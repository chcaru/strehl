"""Panels for one group and ROI: four-shot assembly (nominal, residual-compensated), each member's
single-exposure colour, all with ONE display transform (white balance = the bevel mask's mean colour of
the nominal four-shot assembly; scale = its 99.5th percentile of G), native pixels, no resampling.

  python panel.py <m1.npz> <roi> <group index> <outdir> [--sigma S] [--tag T]
"""
import argparse
import json
import os
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\fix2-razor\audit')
import register  # noqa: E402
import rzlib  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('npz')
ap.add_argument('roi')
ap.add_argument('gi', type=int)
ap.add_argument('outdir')
ap.add_argument('--sigma', type=float, default=2.0)
ap.add_argument('--tag', default='')
ap.add_argument('--outline', action='store_true')
a = ap.parse_args()
d = np.load(a.npz)
pattern = [list(r) for r in d['pattern']]
rois = json.loads(str(d['rois']))
table = json.loads(str(d['table']))
t, l, h, w = rois[a.roi]
cf = [d['cfa_' + a.roi][a.gi, m] for m in range(4)]
cl = [d['clip_' + a.roi][a.gi, m] for m in range(4)]
mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
reg = register.member_residuals(cf, cl, pattern)
res = [(0.0, 0.0)] + [tuple(np.mean([reg['global'][(m, c)] for c in ('G1', 'G2')], 0)) for m in range(1, 4)]
fs = rzlib.four_shot_rgb(cf, pattern)
fsc = rzlib.four_shot_rgb(cf, pattern, residuals=res)
mean = np.array([fs[i][mask].mean() for i in range(3)])
wb = mean[1] / mean
scale = np.percentile(fs[1][mask], 99.5)
out = pathlib.Path(a.outdir)
out.mkdir(parents=True, exist_ok=True)
g = table[a.gi]
name = '%s%s-g%02d-p%02d-%s' % (a.tag, a.roi, a.gi, g['plane'], g['tier'])
panels = [('four-shot', fs), ('four-shot-comp', fsc),
          ('four-shot-s%.0f' % a.sigma, rzlib.four_shot_rgb(cf, pattern, sigma=a.sigma))]
for m in range(4):
    panels.append(('member%d-s%.0f' % (m, a.sigma), rzlib.single_rgb(cf[m], pattern, a.sigma)))
meta = {'roi': a.roi, 'roi_box_active': [t, l, h, w], 'crop_offset': 2, 'group': g, 'residuals': res,
        'wb': wb.tolist(), 'scale': float(scale), 'transform': 'x*wb/scale, clip, ^(1/2.2), 8 bit; native', 'files': []}
for tag, rgb in panels:
    img = Image.fromarray(rzlib.display(rgb, wb, scale))
    if a.outline:
        dr = ImageDraw.Draw(img)
        ys = np.arange(0, h - 4)
        for lo in (30, 150):
            xs = rzlib.EDGE[0] * (ys + t + 2) + rzlib.EDGE[1] + lo - (l + 2)
            for y, x in zip(ys[::4], xs[::4]):
                if 0 <= x < w - 4:
                    dr.point((float(x), float(y)), fill=(255, 255, 0))
    f = out / ('%s-%s.png' % (name, tag))
    img.save(f)
    meta['files'].append(f.name)
(out / ('%s.json' % name)).write_text(json.dumps(meta, indent=1))
print(name, 'res', np.round(res, 3).tolist(), 'wb', np.round(wb, 3).tolist(), 'scale', scale)
