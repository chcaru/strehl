"""Lane qf-veil-surface, round 2: why V3 leaves a lift within 24 px of the eye's edge. On the lane's level-0
rectangle, read on the reference's edges (the eye's own frames 40-55, as deep_profile.py), split V3's excess over
the reference into the part its fine levels carry (levels 0-1, which V3 keeps from today's fold) and the part its
coarse levels carry (2 and coarser, V3's near layer = composite minus today's fine levels).

    python -I edge_levels.py <dump prefix> <rect region> <V3 rect npz> <out.json>

Readings, median over rows of (x - ref) / ref after a 9-px running mean, at 8 / 16 / 24 / 32 / 48 master px:
- total: V3 composite against the reference;
- fine: today's levels 0-1 minus the reference's levels 0-1 (collapsed, so with V3's own coarse levels removed);
- coarse: the rest (total - fine).
"""
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402
from veil_profile import profile_rows  # noqa: E402

prefix, region, zp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
ey0, ey1, ex0, ex1 = 2050, 2125, 350, 380
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
fr = np.array(d.frames)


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
    return out


ref_lv = fuse((fr >= 40) & (fr <= 55))
tod_lv = fuse(np.ones(len(fr), bool))
ref = DL.collapse(d, ref_lv)


def fine_only(lv):
    z = {k: (lv[k] if k <= 1 else np.zeros_like(lv[k])) for k in d.levels}
    return DL.collapse(d, z)


fine_diff = fine_only(tod_lv) - fine_only(ref_lv)
v3 = np.load(zp)['arm'].astype(np.float64)
rows = [ref[y - c0[1], ex0 - c0[0] - 80:ex1 - c0[0] + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
DS = (8, 16, 24, 32, 48)
res = {}
for name, a in (('total', v3 - ref), ('fine levels 0-1', fine_diff)):
    vals = []
    for y, e in zip(range(ey0, ey1), edges.astype(int)):
        c = e - c0[0]
        r = uniform_filter1d(a[y - c0[1]], 9)
        rr = uniform_filter1d(ref[y - c0[1]], 9)
        vals.append([r[c - dd // 2] / rr[c - dd // 2] for dd in DS])
    res[name] = dict(zip(map(str, DS), np.round(np.median(np.array(vals), 0), 3).tolist()))
res['coarse levels 2+ (total - fine)'] = {k: round(res['total'][k] - res['fine levels 0-1'][k], 3) for k in res['total']}
json.dump(res, open(outp, 'w'), indent=1)
for k, v in res.items():
    print(k, v)
