"""Optics lane: bootstrap over tiles of the R1 aperture ratios (r1_transfer.py's ring method).

  python boot_ratio.py <reduced root> <classes.json> <out.json>

The 416 PLA tiles valid in every arm are resampled with replacement (100 draws); for each draw the
pooled through-focus curve of each ring is refitted in f/8, f/7.1, f/6.3 and f/5.6 and the in-focus
signal power ratio to f/8 is taken. Printed: the ratio on all tiles and the 16-84 % range of the
draws. This is the spread from which tiles are used, not from noise (the tiles are the same object
in every arm) and not the target's pupil-fill effect.
"""
import json
import sys

import numpy as np

import r1_transfer as rt

root, classes_path, out = sys.argv[1:4]
classes = json.load(open(classes_path))
arms = {}
for lab in ('f8', 'f71', 'f63', 'f56a'):
    a = rt.load(root, lab)
    Z, A, W, ok, step = rt.tile_fits(a)
    a.update(Zt=Z, ok=ok)
    arms[lab] = a
allok = {}
for lab in rt.ARMS:
    if lab in arms:
        continue
    a = rt.load(root, lab)
    allok[lab] = rt.tile_fits(a)[3]
ny, nx = arms['f8']['ok'].shape
common = rt.class_mask(classes, 'pla', ny, nx)
for a in arms.values():
    common &= a['ok']
for ok in allok.values():
    common &= ok
tiles = list(zip(*np.nonzero(common)))
print('tiles', len(tiles))
rings = [4, 6, 8, 11, 13, 14, 15]
rng = np.random.default_rng(3)


def amps(sel):
    out = {}
    for lab, a in arms.items():
        bins, surf, cnt, _ = rt.pooled(a, a['Zt'][..., 1], sel)
        out[lab] = [rt.ring_fit(bins, surf[r], cnt).get('A') for r in rings]
    return out


base = amps(tiles)
draws = {lab: [] for lab in ('f71', 'f63', 'f56a')}
for b in range(100):
    sel = [tiles[i] for i in rng.integers(0, len(tiles), len(tiles))]
    am = amps(sel)
    for lab in draws:
        draws[lab].append([(am[lab][k] / am['f8'][k]) if (am[lab][k] and am['f8'][k]) else np.nan for k in range(len(rings))])
res = {}
print('ring    ' + '   '.join('%-22s' % l for l in draws))
for k, r in enumerate(rings):
    row = '%.2f   ' % rt.CENTRES[r]
    for lab in draws:
        d = np.array(draws[lab])[:, k]
        lo, hi = np.nanquantile(d, [0.16, 0.84])
        v = base[lab][k] / base['f8'][k]
        row += '%.3f (%.3f-%.3f)    ' % (v, lo, hi)
        res['%s_%.2f' % (lab, rt.CENTRES[r])] = [float(v), float(lo), float(hi)]
    print(row)
json.dump(res, open(out, 'w'), indent=1)
