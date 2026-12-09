"""First look: per base group the bevel's fine-detail energy (focus), member residuals, and at the best
plane four-shot vs single-exposure colour panels with one display transform.

  python look.py <m1.npz> <outdir>
"""
import json
import os
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'audit-2026-12-08' / 'capture'))
os.environ.setdefault('AUDIT_SCRATCH', r'C:\strehl-scratch\sw\fix2-razor\audit')
import register  # noqa: E402
import rzlib  # noqa: E402

d = np.load(sys.argv[1])
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
pattern = [list(r) for r in d['pattern']]
table = json.loads(str(d['table']))
rois = json.loads(str(d['rois']))
print('pattern', pattern)
res = []
for roi in ('bevel_a', 'bevel_b'):
    t, l, h, w = rois[roi]
    cfa = d['cfa_' + roi]
    clip = d['clip_' + roi]
    mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
    for gi, g in enumerate(table):
        cf = [cfa[gi, m] for m in range(4)]
        (gy, gx), = rzlib.parity(pattern, 'G1')
        lat = cf[0][gy::2, gx::2]
        hp = lat - ndimage.gaussian_filter(lat, 1.5)
        mk = rzlib.bevel_mask((h, w), t, l, crop=0)[gy::2, gx::2]
        e = float((hp[mk] ** 2).mean() / max(lat[mk].mean(), 1) ** 2)
        reg = register.member_residuals(cf, [clip[gi, m] for m in range(4)], pattern)
        r = [[float(np.mean([reg['global'][(m, c)][i] for c in ('G1', 'G2')])) for i in (0, 1)] for m in range(1, 4)]
        lvl = float(np.median(cf[0][2:-2, 2:-2][mask]))
        clipf = float(clip[gi][:, 2:-2, 2:-2][:, mask].mean())
        res.append({'roi': roi, 'gi': gi, 'plane': g['plane'], 'tier': g['tier'], 'shutter': g['shutter'],
                    'hp_energy': e, 'level_median': lvl, 'clip_frac': clipf, 'residuals': r,
                    'luma_shift': reg['luma_shift']})
        print(roi, gi, g['plane'], g['tier'], g['shutter'], 'hp %.4f' % e, 'lvl %.0f' % lvl, 'clip %.4f' % clipf,
              'res', np.round(r, 3).tolist(), flush=True)
(out / 'look.json').write_text(json.dumps(res, indent=1))
