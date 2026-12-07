"""Dry check of measure.py on a capture already on disk (no rig): the f/5.6 butterfly stack.

  python dry-check.py <stack folder> <out.json>

1. Registration control: a planted similarity on one member-1 frame reads back.
2. Twin check: member 1 against member 3 of the same group (same focus; the four-shot step is a
   known whole-photosite move, about 1 px) reads a pure shift and zero scale.
3. Through-focus: member 1 of planes 40..60 (step 8 units) as a sweep; each tile's fitted curve.
   Held-out frames (member 3 of planes 45, 50, 55) put through focus_offset must read their own
   position (offset 0 +- a fraction of a unit), and the same frame told it sits 8 units higher must
   read -8: the estimator follows a known offset.
"""
import json
import sys

import numpy as np

import measure as M

folder, out = sys.argv[1], sys.argv[2]
fr = M.frames_of(folder)
by_plane = {}
base = fr[0][4]
for focus, name, gid, member, shutter, _ in fr:
    if shutter == base:
        by_plane.setdefault(focus, {}).setdefault(member, name)
planes = sorted(by_plane)
res = {}
# 1, 2
p = planes[50]
members = sorted(by_plane[p])
d1 = M.load(folder, by_plane[p][members[0]])
ref = M.luma(d1)
tiles = M.pick_tiles(ref)
res['control'] = M.control(ref, tiles)
print('control', res['control']['read'], flush=True)
d3 = M.load(folder, by_plane[p][members[2]])
fit, _ = M.register(ref, M.luma(d3), tiles)
res['twin_member3'] = {k: round(v, 4) for k, v in fit.items()}
print('member 3 vs 1', res['twin_member3'], flush=True)
del ref, d3
# 3
g, delta = M.greens(d1)
keep = M.glint_keep([g])
C = M.Contrast(g.shape[1:], delta, keep)
sweep_planes = planes[40:61]
P = []
for q in sweep_planes:
    d = M.load(folder, by_plane[q][members[0]])
    gg, _ = M.greens(d)
    c, _ = C.powers(gg)
    P.append(c)
    print('plane', q, flush=True)
P = np.array(P)
band = (P[..., 2] + P[..., 3]).reshape(len(sweep_planes), -1)
f = M.fit_curves(np.array(sweep_planes, float), band)
res['sweep'] = {'valid_tiles': int(f['valid'].sum()), 'fwhm_median': float(np.nanmedian(f['fwhm'][f['valid']]))}
print('sweep', res['sweep'], flush=True)
res['held_out'] = []
for q in (sweep_planes[5], sweep_planes[10], sweep_planes[15]):
    d = M.load(folder, by_plane[q][members[2]])
    gg, _ = M.greens(d)
    c, _ = C.powers(gg)
    lp = np.log(np.maximum((c[..., 2] + c[..., 3]).reshape(-1), 1e-30))
    slope = f['coef'][:, 1] + 2 * f['coef'][:, 2] * (q - f['zmid'])
    ins = np.isfinite(f['coef']).all(1) & (f['coef'][:, 2] < 0)
    flank = ins & (np.abs(slope) > np.nanpercentile(np.abs(slope[ins]), 50))
    a = M.focus_offset(f, q, lp, flank)
    b = M.focus_offset(f, q + 8, lp, flank)
    res['held_out'].append({'position': q, 'offset_at_own': a, 'offset_told_plus_8': b})
    print('held out', q, a, b, flush=True)
json.dump(res, open(out, 'w'), indent=1)
