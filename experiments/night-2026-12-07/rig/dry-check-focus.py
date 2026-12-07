"""Dry check of the focus estimators on the f/5.6 butterfly stack (no rig).

  python dry-check-focus.py <stack folder> <out.json>

Planes 40..60 (step 8) as a through-focus sweep, twice: from member 1 and from member 3 of each base
group (member 3 is the same exposure moment's neighbour, one photosite away: a different sampling
phase, so aliasing differs; the pessimistic case).
(a) Whole-curve best focus per tile, member 3 against member 1: the paired median must read 0.
(b) Interpolation estimator, leave one out: the sweep from member 1 WITHOUT plane q; plane q's
    member 1 must read 0; told it sits 4 units higher it must read +4 (it follows a known offset).
    Same for member 3 frames against the member-1 sweep (aliasing included).
"""
import json
import sys

import numpy as np

import measure as M

folder, out = sys.argv[1], sys.argv[2]
fr = M.frames_of(folder)
base = fr[0][4]
by_plane = {}
for focus, name, gid, member, shutter, _ in fr:
    if shutter == base:
        by_plane.setdefault(focus, {}).setdefault(member, name)
planes = sorted(by_plane)[40:61]
C = None
L = {1: [], 3: []}
for q in planes:
    for mem in (1, 3):
        d = M.load(folder, by_plane[q][mem])
        g, delta = M.greens(d)
        if C is None:
            C = M.Contrast(g.shape[1:], delta, M.glint_keep([g]))
        c, _ = C.powers(g)
        L[mem].append(np.log(np.maximum((c[..., 2] + c[..., 3]).reshape(-1), 1e-30)))
    print('plane', q, flush=True)
z = np.array(planes, float)
L1, L3 = np.array(L[1]), np.array(L[3])
res = {}
f1 = M.fit_curves(z, np.exp(L1))
f3 = M.fit_curves(z, np.exp(L3))
both = f1['valid'] & f3['valid']
dz = (f3['z0'] - f1['z0'])[both]
res['a_member3_minus_member1_best_focus'] = {'median': float(np.median(dz)), 'tiles': int(both.sum()),
                                             'se': float(1.2533 * 1.4826 * np.median(np.abs(dz - np.median(dz))) / np.sqrt(len(dz))),
                                             'per_tile_mad': float(1.4826 * np.median(np.abs(dz - np.median(dz))))}
print('a', res['a_member3_minus_member1_best_focus'], flush=True)
res['b'] = []
for j in range(3, len(z) - 3, 2):
    keep = np.ones(len(z), bool)
    keep[j] = False
    zs, Ls = z[keep], L1[keep]
    use = M.flank_tiles(zs, Ls, z[j])
    a = M.focus_offset_interp(zs, Ls, z[j], L1[j], use)
    b = M.focus_offset_interp(zs, Ls, z[j] + 4, L1[j], use)
    c = M.focus_offset_interp(zs, Ls, z[j], L3[j], use)
    row = {'position': z[j], 'member1_own': a, 'member1_told_plus4': b, 'member3_own': c}
    res['b'].append(row)
    print('b', json.dumps(row), flush=True)
json.dump(res, open(out, 'w'), indent=1)
