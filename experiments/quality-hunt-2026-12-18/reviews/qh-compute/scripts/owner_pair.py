"""Review of qh-compute-02: the owner pair, today against the lane's level correction weighted by where the
engine restored (a stand-in for the gate the lane's engine proposal names; the lane's prototype corrects gated
samples too and moved a smooth dark gradient by up to 12 codes at the 99th percentile, see native_pairs.py).

    python -I owner_pair.py <restored> <unrestored> <lead1.json> <black> <white> <out dir> <y,x> ...

Weight k = clip(G4|today - unrestored| / G4|linear reference - unrestored|, 0, 1): 0 where the engine left the
unrestored value (its gate held), 1 where it restored as much as the linear reference. Corrected =
today - k x (the lane's smoothed bias). Panels: today | corrected, one transform, 384 px; and the readings.
"""
import json
import os
import sys
import types

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

rp, up, l1p = sys.argv[1:4]
BLACK, WHITE = float(sys.argv[4]), float(sys.argv[5])
outd = sys.argv[6]
specs = sys.argv[7:]
LANE = r'C:\strehl-scratch\impl\wt\qh-review-compute\experiments\quality-hunt-2026-12-18\qh-compute\scripts'
sys.path.insert(0, LANE)
src = open(LANE + r'\level_bias.py', encoding='utf-8').read()
mod = types.ModuleType('lb')
mod.__dict__['__file__'] = LANE + r'\level_bias.py'
sys.argv = ['x', rp, up, l1p, 'unused']
exec(compile(src.split('S = 4.0')[0], 'level_bias_head', 'exec'), mod.__dict__)
S, P = 384, 96


def enc(v):
    v = np.clip((v - BLACK) / (WHITE - BLACK), 0, 1)
    return 255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


os.makedirs(outd, exist_ok=True)
res = {}
for spec in specs:
    y, x = (int(v) for v in spec.split(','))
    A = np.asarray(mod.a[y - P:y + S + P, x - P:x + S + P, :3], np.float64)
    B = np.asarray(mod.b[y - P:y + S + P, x - P:x + S + P, :3], np.float64)
    C = np.empty_like(A)
    for c in range(3):
        Lc = mod.linear_ref(B[:, :, c], mod.lifts[c], P)
        bias = mod.smooth_bias(A[:, :, c] - Lc, B[:, :, c], 4.0)
        k = np.clip(gaussian_filter(np.abs(A[:, :, c] - B[:, :, c]), 4.0) /
                    np.maximum(gaussian_filter(np.abs(Lc - B[:, :, c]), 4.0), 1e-9), 0, 1)
        C[:, :, c] = A[:, :, c] - k * bias
    A, B, C = (v[P:-P, P:-P] for v in (A, B, C))
    eA, eC = enc(A), enc(C)
    g = B[:, :, 1]
    q = np.percentile(g, [25, 75])
    row = {'origin_xy': [x, y], 'size': S,
           'level_corrected_over_today_mean_RGB': (C.mean((0, 1)) / A.mean((0, 1))).tolist(),
           'today_over_unrestored_mean_RGB': (A.mean((0, 1)) / B.mean((0, 1))).tolist(),
           'codes_mean_signed_RGB': (eC - eA).mean((0, 1)).tolist(),
           'codes_p1_p99_G': [float(np.percentile(eC[:, :, 1] - eA[:, :, 1], 1)), float(np.percentile(eC[:, :, 1] - eA[:, :, 1], 99))],
           'codes_dark_quarter_mean_G': float((eC[:, :, 1] - eA[:, :, 1])[g < q[0]].mean()),
           'codes_bright_quarter_mean_G': float((eC[:, :, 1] - eA[:, :, 1])[g >= q[1]].mean())}
    res['x%d-y%d' % (x, y)] = row
    print(x, y, json.dumps({k_: (np.round(v, 4).tolist() if isinstance(v, list) else round(v, 3)) for k_, v in row.items()}))
    gap = np.full((S, 6, 3), 255.0)
    Image.fromarray(np.concatenate([eA, gap, eC], 1).round().clip(0, 255).astype(np.uint8)).save(
        os.path.join(outd, 'entry02-today-left-levelkept-right-x%d-y%d-384px.png' % (x, y)))
json.dump(res, open(os.path.join(outd, 'entry02-owner-pairs.json'), 'w'), indent=1)
