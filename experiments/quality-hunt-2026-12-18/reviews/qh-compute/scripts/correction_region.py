"""Review of qh-compute-02: rebuild the lane's level correction on one region and read what it changes,
by tone (dark gaps, mid, bright texture, glints) and in display codes; write matched native crops.

    python -I correction_region.py <restored> <unrestored> <lead1.json> <y> <x> <size> <black> <white> <out prefix>

The correction is the lane's (qh-compute/scripts/level_bias.py: linear_ref, smooth_bias with the glint split
and exclusion, 4 px Gaussian), imported from the lane's script file text so that the same code runs.
Display transform for every panel: (v - black) / (white - black), clipped, sRGB OETF (the lane's lin_crops).
"""
import json
import sys
import types

import numpy as np
import tifffile
from PIL import Image

rp, up, l1p = sys.argv[1:4]
y, x, s = (int(v) for v in sys.argv[4:7])
BLACK, WHITE = float(sys.argv[7]), float(sys.argv[8])
outp = sys.argv[9]
LANE = r'C:\strehl-scratch\impl\wt\qh-review-compute\experiments\quality-hunt-2026-12-18\qh-compute\scripts'
sys.path.insert(0, LANE)
import qhc  # noqa: E402  the lane's helpers, unchanged

src = open(LANE + r'\level_bias.py', encoding='utf-8').read()
head = src.split('S = 4.0')[0]  # the imports, constants and functions only (no run)
mod = types.ModuleType('lb')
mod.__dict__['__file__'] = LANE + r'\level_bias.py'
sys.argv = ['x', rp, up, l1p, 'unused']
exec(compile(head, 'level_bias_head', 'exec'), mod.__dict__)
P = 96
A = np.asarray(mod.a[y - P:y + s + P, x - P:x + s + P, :3], np.float64)
B = np.asarray(mod.b[y - P:y + s + P, x - P:x + s + P, :3], np.float64)
C = np.empty_like(A)
for c in range(3):
    Lc = mod.linear_ref(B[:, :, c], mod.lifts[c], P)
    C[:, :, c] = A[:, :, c] - mod.smooth_bias(A[:, :, c] - Lc, B[:, :, c], 4.0)
A, B, C = (v[P:-P, P:-P] for v in (A, B, C))


def enc(v):
    v = np.clip((v - BLACK) / (WHITE - BLACK), 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


eA, eB, eC = enc(A) * 255, enc(B) * 255, enc(C) * 255
g = B[:, :, 1]
q = np.percentile(g, [25, 75, 99])
body = mod.body_map(g)
glint = g > 4 * body
cls = {'dark (unrestored G under its 25th pct)': (g < q[0]) & ~glint,
       'mid': (g >= q[0]) & (g < q[1]) & ~glint,
       'bright (over 75th pct, not glint)': (g >= q[1]) & ~glint,
       'glint (over 4 x local body)': glint}
res = {'region': [y, x, s], 'tone': [BLACK, WHITE], 'classes': {}}
for name, m in cls.items():
    if m.sum() < 50:
        continue
    res['classes'][name] = {
        'share': float(m.mean()),
        'today_over_unrestored_mean_RGB': (A[m].mean(0) / B[m].mean(0)).tolist(),
        'corrected_over_today_mean_RGB': (C[m].mean(0) / A[m].mean(0)).tolist(),
        'corrected_over_unrestored_mean_RGB': (C[m].mean(0) / B[m].mean(0)).tolist(),
        'codes_corrected_minus_today_mean_RGB': (eC[m] - eA[m]).mean(0).tolist(),
        'codes_corrected_minus_today_p1_p99_G': [float(np.percentile(eC[m][:, 1] - eA[m][:, 1], 1)),
                                                  float(np.percentile(eC[m][:, 1] - eA[m][:, 1], 99))],
        'codes_today_minus_unrestored_mean_G': float((eA[m][:, 1] - eB[m][:, 1]).mean()),
    }
    print(name, json.dumps(res['classes'][name]))
json.dump(res, open(outp + '.json', 'w'), indent=1)
gap = np.ones((s, 6, 3)) * 255
Image.fromarray(np.concatenate([eA, gap, eC], 1).round().clip(0, 255).astype(np.uint8)).save(outp + '-pair.png')
d = np.clip(128 + 16 * (eC - eA), 0, 255)
Image.fromarray(np.concatenate([eA, gap, eC, gap, d], 1).round().astype(np.uint8)).save(outp + '-pair-diff16.png')
print('wrote', outp)
