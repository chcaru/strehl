"""Review qf-review-veil-surface, attack 1 (continued): the composite against the eye's own frames further into the
eye than the lane's measure reads (it stops at 80 master px; its baseline sits at 100-150).

    python -I deep_profile.py <dump prefix> <region> <composite npz> <out.json> [ey0 ey1 ex0 ex1]

Reference and edges as texture.py (the lane's reference, edges on it). For d = 0 .. 220 master px into the eye, in
steps of 8, the median over rows of a(d) / ref(d) after a 9-px running mean along the row (removes the texture so
the level shows), for today and the composite; also the matte (alpha) there. A composite that only fixes the strip
inside its matte leaves a step where the matte ends.
"""
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d, zoom

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402
from veil_profile import profile_rows  # noqa: E402

prefix, region, zp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
ey0, ey1, ex0, ex1 = map(int, sys.argv[5:9]) if len(sys.argv) > 8 else (2050, 2125, 350, 380)
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
ax0, ay0 = c0[0], c0[1]
fr = np.array(d.frames)
lo, hi = 40, 55  # the lane's evidence-chosen eye frames on this region (measure_common.py prints them)


def fuse(mask):
    out = {}
    for k in d.levels:
        num = den = tl = 0.0
        for i, f in enumerate(d.frames):
            l = d.load(f, k, 'l').astype(np.float64)
            tl = tl + l
            if mask[i]:
                w = d.load(f, k, 'w').astype(np.float64)
                num = num + w * l
                den = den + w
        out[k] = np.where(den > 0, num / np.where(den > 0, den, 1), tl / len(fr))
    return DL.collapse(d, out)


ref = fuse((fr >= lo) & (fr <= hi))
z = np.load(zp)
today, arm, a0 = z['today'].astype(np.float64), z['arm'].astype(np.float64), z['alpha0'].astype(np.float64)
rows = [ref[y - ay0, ex0 - ax0 - 80:ex1 - ax0 + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
D = np.arange(0, 224, 8)
res = {'d_master_px': D.tolist()}
for nm, a in (('today', today), ('composite', arm), ('alpha', a0)):
    vals = []
    for y, e in zip(range(ey0, ey1), edges.astype(int)):
        c = e - ax0
        r = uniform_filter1d(a[y - ay0], 9) if nm != 'alpha' else a[y - ay0]
        rr = uniform_filter1d(ref[y - ay0], 9)
        vals.append([r[c - dd // 2] / (rr[c - dd // 2] if nm != 'alpha' else 1.0) for dd in D])
    res[nm] = np.round(np.median(np.array(vals), 0), 3).tolist()
    print(nm, res[nm])
json.dump(res, open(outp, 'w'), indent=1)
