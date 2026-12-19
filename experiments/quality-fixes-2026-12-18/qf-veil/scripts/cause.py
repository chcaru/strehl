"""Lane qf-veil, step 2: which planes the fold takes in the band at the eye's edge, with what weights, per level, and
whether the light in the band is what those planes carry there.

    python -I cause.py <dump prefix> <region> <ey0> <ey1> <ex0> <ex1> <out.json>

ey0..ey1 rows and ex0..ex1 the edge search columns, in plane px (level 0 of the fold). Reads the dump with dumplib.
Per row the edge is found on the rebuilt fold (as veil_profile does, at plane scale); the band cells are the plane px
4-12 from the edge on the eye side (8-24 master px) and the far band 16-24 (32-48 master px).

Outputs per level k: the weight share of every frame summed over the band (the fold's own normalised weights),
the weighted mean plane, the share from planes >= 44 (the eye's), 23-41 (between), <= 20 (the pronotum's);
and per frame its own luma profile excess (single frame) next to its share. Also the rebuilt fold's profile (to be
checked against the master's) and three counterfactual rebuilds: every level from the eye's planes' weights only
(44-63), only the coarse levels (k >= 2) so, and only the fine levels (k <= 1) so.
"""
import json
import sys

import numpy as np

import dumplib as DL
from veil_profile import profile_array

prefix, region = sys.argv[1], int(sys.argv[2])
ey0, ey1, ex0, ex1 = map(int, sys.argv[3:7])
outp = sys.argv[7]
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
ax0, ay0 = c0[0], c0[1]
fr = np.array(d.frames)


def prof(a, label):
    return profile_array(a[ey0 - ay0:ey1 - ay0], ax0, ex0, ex1, 0, ey1 - ey0, label, scale=0.5)


fused = DL.fuse_levels(d)
today = DL.collapse(d, fused)
res = dict(prefix=prefix, region=region, rows=[ey0, ey1], edge_cols=[ex0, ex1], frames=d.frames)
res['rebuilt'] = prof(today, 'rebuilt fold')
# edges per row on the rebuilt fold, plane px
from veil_profile import profile_rows  # noqa: E402
rows = [today[y - ay0, ex0 - ax0 - 80:ex1 - ax0 + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
edges = edges.astype(int)
singles = {}
for f in d.frames:
    s = DL.single_frame(d, f)
    singles[f] = s
DS = (-40, -32, -24, -16, -12, -8, -4, -2, 0, 4)  # plane px (master px x 0.5 of veil_profile's distances)


def fixed(a):
    """Excess over the baseline (50-75 plane px into the eye) at fixed distances from the rebuilt fold's edges."""
    pr = []
    for y, e in zip(range(ey0, ey1), edges):
        row = a[y - ay0].astype(np.float64)
        base = row[e - ax0 - 75:e - ax0 - 50].mean()
        if base > 0:
            pr.append([row[e - ax0 + dd] / base - 1 for dd in DS])
    med = np.median(np.array(pr), 0)
    return {int(2 * dd): round(float(v), 3) for dd, v in zip(DS, med)}


res['fixed_rebuilt'] = fixed(today)
res['single'] = {int(f): fixed(singles[f]) for f in d.frames}


def band_mask(k, lo, hi):
    """Level-k coefficients whose level-0 footprint centre lies lo..hi plane px left of the row's edge."""
    x0, y0, x1, y1 = d.meta[k]['cut']
    m = np.zeros((y1 - y0, x1 - x0), bool)
    s = 1 << k
    for y, e in zip(range(ey0, ey1), edges):
        yy = y // s - y0
        if not 0 <= yy < m.shape[0]:
            continue
        for x in range(e - hi, e - lo + 1):
            xx = x // s - x0
            if 0 <= xx < m.shape[1]:
                m[yy, xx] = True
    return m


levels = {}
for k in d.levels:
    W = d.stack(k, 'w').astype(np.float64)
    den = W.sum(0)
    share = W / np.where(den > 0, den, 1)
    entry = {}
    for name, (lo, hi) in (('near', (4, 12)), ('far', (16, 24))):
        m = band_mask(k, lo, hi)
        if not m.any():
            continue
        sh = share[:, m].mean(1)
        entry[name] = dict(
            coeffs=int(m.sum()),
            mean_plane=float((sh * fr).sum() / max(sh.sum(), 1e-12)),
            eye_44_63=float(sh[fr >= 44].sum()), between_23_41=float(sh[(fr >= 23) & (fr <= 41)].sum()),
            pron_0_20=float(sh[fr <= 20].sum()), zero_den=float((den[m] <= 0).mean()),
            top=[(int(fr[i]), round(float(sh[i]), 3)) for i in np.argsort(-sh)[:6]])
    levels[int(k)] = entry
res['levels'] = levels

# counterfactuals: keep only the eye's planes' weights at chosen levels
eye = fr >= 44


def arm(ks):
    wts = {}
    for k in d.levels:
        W = d.stack(k, 'w').astype(np.float64)
        if k in ks:
            W = W * eye[:, None, None]
        wts[k] = W
    return DL.collapse(d, DL.fuse_levels(d, wts))


res['arms'] = {
    'eye planes at every level': fixed(arm(set(d.levels))),
    'eye planes at levels >= 2': fixed(arm({k for k in d.levels if k >= 2})),
    'eye planes at levels <= 1': fixed(arm({0, 1})),
}
json.dump(res, open(outp, 'w'), indent=1)
print('rebuilt', res['rebuilt']['excess_over_baseline'], 'fixed', res['fixed_rebuilt'])
for f in (12, 20, 30, 40, 47, 55):
    if f in res['single']:
        print('frame', f, res['single'][f])
for k, e in levels.items():
    print('level', k, {n: (v['mean_plane'], v['eye_44_63'], v['between_23_41'], v['pron_0_20'], v['top'][:3])
                       for n, v in e.items()})
print(json.dumps(res['arms'], indent=1))
