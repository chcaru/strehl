"""Review of qh-compute: matched native crops of today's master against entry 01 (stopband) and entry 02 (the
lane's level correction), at one fixed display transform, on regions the lane did not show: the darkest body
tones, smooth dark gradients and the ground beside the subject, besides rich texture.

    python -I native_pairs.py <restored> <unrestored> <lead1.json> <black> <white> <out dir> <tag> <y,x> ...

Entry 01's arm: the lane's stopband (raised cosine from 0.97 to 1.07 of each colour's band end, R 0.40 /
G 0.43 / B 0.55, qh-compute/scripts/qhc.py stopband) on the restored master. Entry 02's arm: the lane's own
correction code (level_bias.py, loaded as in correction_region.py). Transform for every panel:
(v - black) / (white - black), clipped, sRGB OETF; crops 384 px, origin (x, y) in the file name.
Per region: mean and 99th percentile of |arm - today| in 8-bit codes, per channel.
"""
import json
import os
import sys
import types

import numpy as np
from PIL import Image

rp, up, l1p = sys.argv[1:4]
BLACK, WHITE = float(sys.argv[4]), float(sys.argv[5])
outd, tag = sys.argv[6], sys.argv[7]
specs = sys.argv[8:]
LANE = r'C:\strehl-scratch\impl\wt\qh-review-compute\experiments\quality-hunt-2026-12-18\qh-compute\scripts'
sys.path.insert(0, LANE)
import qhc  # noqa: E402

src = open(LANE + r'\level_bias.py', encoding='utf-8').read()
mod = types.ModuleType('lb')
mod.__dict__['__file__'] = LANE + r'\level_bias.py'
sys.argv = ['x', rp, up, l1p, 'unused']
exec(compile(src.split('S = 4.0')[0], 'level_bias_head', 'exec'), mod.__dict__)
BAND_END = (0.40, 0.43, 0.55)
S = 384
P = 96


def enc(v):
    v = np.clip((v - BLACK) / (WHITE - BLACK), 0, 1)
    return 255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


os.makedirs(outd, exist_ok=True)
res = {}
for spec in specs:
    y, x = (int(v) for v in spec.split(','))
    A = np.asarray(mod.a[y - P:y + S + P, x - P:x + S + P, :3], np.float64)
    B = np.asarray(mod.b[y - P:y + S + P, x - P:x + S + P, :3], np.float64)
    stop = np.empty_like(A)
    lev = np.empty_like(A)
    for c in range(3):
        stop[:, :, c] = qhc.radial_filter(A[:, :, c], qhc.stopband(0.97 * BAND_END[c], 1.07 * BAND_END[c]), pad=32)
        Lc = mod.linear_ref(B[:, :, c], mod.lifts[c], P)
        lev[:, :, c] = A[:, :, c] - mod.smooth_bias(A[:, :, c] - Lc, B[:, :, c], 4.0)
    A, B, stop, lev = (v[P:-P, P:-P] for v in (A, B, stop, lev))
    eA, eB, eS, eL = enc(A), enc(B), enc(stop), enc(lev)
    row = {'origin_xy': [x, y], 'size': S, 'today_mean_code_RGB': eA.mean((0, 1)).tolist()}
    for name, e in (('entry01_stopband', eS), ('entry02_level', eL), ('unrestored', eB)):
        dd = np.abs(e - eA)
        row[name] = {'mean_abs_code_RGB': dd.mean((0, 1)).tolist(), 'p99_abs_code_RGB': np.percentile(dd, 99, (0, 1)).tolist(),
                     'mean_signed_code_RGB': (e - eA).mean((0, 1)).tolist()}
    res['x%d-y%d' % (x, y)] = row
    print(tag, x, y, json.dumps({k: (np.round(v['mean_abs_code_RGB'], 2).tolist(), np.round(v['p99_abs_code_RGB'], 1).tolist())
                                 for k, v in row.items() if isinstance(v, dict)}), 'today mean', np.round(row['today_mean_code_RGB'], 1))
    gap = np.full((S, 6, 3), 255.0)
    panels = [eA, gap, eS, gap, eL]
    Image.fromarray(np.concatenate(panels, 1).round().clip(0, 255).astype(np.uint8)).save(
        os.path.join(outd, '%s-today-stopband-level-x%d-y%d-%dpx.png' % (tag, x, y, S)))
json.dump(res, open(os.path.join(outd, '%s-native-pairs.json' % tag), 'w'), indent=1)
