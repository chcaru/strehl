"""Review qf-review-veil, attack 1: where the band's light comes from, per pyramid level and per frame group, read on
ABSOLUTE positions (one fixed edge per row for every array), from the engine's region dump.

    python -I levels.py <dump prefix> <region> <ey0> <ey1> <ex0> <ex1> <out.json>

Plane px throughout (level 0 of the fold; the four-shot and member-1 masters are 2x). Distances are printed in master
px (x2). Reuses the lane's dumplib (rebuild: soft-power sum(wL)/sum(w), no ensemble blend, no hull).

1. The reference edge per row is the edge of the eye-frames composite (all levels from frames 36-55, today's weights
   restricted there): the eye's own silhouette where it is sharp. Every array is read on those same columns and on
   the same baseline window (50-75 plane px into the eye). So a moved edge cannot make or hide a band.
2. Exact linear decomposition of D = fold - eye composite at the band: D = sum_k E^k(F_k - Fe_k), where E^k expands
   level k to level 0, and F_k - Fe_k = sum_f s_f (L_f - Fe_k) over frames (s the fold's normalised weights). So each
   level's share of the band, and each frame group's share within each level, add up to the band exactly.
3. Single frames at the same absolute positions, every frame: where the light is physically present, frame by frame.
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
LANE = HERE.parents[2] / 'qf-veil' / 'scripts'
sys.path.insert(0, str(LANE))
import dumplib as DL  # noqa: E402
from veil_profile import profile_rows  # noqa: E402

prefix, region = sys.argv[1], int(sys.argv[2])
ey0, ey1, ex0, ex1 = map(int, sys.argv[3:7])
outp = sys.argv[7]
d = DL.Dump(prefix, region)
c0 = d.meta[0]['cut']
ax0, ay0 = c0[0], c0[1]
fr = np.array(d.frames)
EYE = (fr >= 36) & (fr <= 55)
GROUPS = {'0-11': fr <= 11, '12-23': (fr >= 12) & (fr <= 23), '24-35': (fr >= 24) & (fr <= 35),
          '36-55 (eye)': EYE, '56-63': fr >= 56}


def expand_to0(a, k):
    """Level-k cut array expanded to level 0's cut (the engine's EXPAND, level by level)."""
    g = a
    for j in range(k - 1, -1, -1):
        m1, m0 = d.meta[j + 1], d.meta[j]
        g = DL.expand_cut(g, m1['cut'], m1['level'], m0['cut'])
    return g


L = {k: d.stack(k, 'l').astype(np.float64) for k in d.levels}
W = {k: d.stack(k, 'w').astype(np.float64) for k in d.levels}


def fuse(mask_by_level):
    out = {}
    for k in d.levels:
        w = W[k] * mask_by_level.get(k, np.ones(len(fr)))[:, None, None]
        den = w.sum(0)
        out[k] = np.where(den > 0, (w * L[k]).sum(0) / np.where(den > 0, den, 1), L[k].mean(0))
    return out


F = fuse({})
Fe = fuse({k: EYE.astype(float) for k in d.levels})
fold, eyec = DL.collapse(d, F), DL.collapse(d, Fe)

# reference edges: the eye composite's own edge per row
rows = [eyec[y - ay0, ex0 - ax0 - 80:ex1 - ax0 + 15] for y in range(ey0, ey1)]
_, edges = profile_rows(rows, ex0, ex1, 0.5)
edges = edges.astype(int)
assert len(edges) == ey1 - ey0, 'a row without a baseline'
DS = (-40, -32, -24, -16, -12, -8, -6, -4, -2, 0, 2, 4, 8)  # plane px


def at(a, base_from=None):
    """Median over rows of (a - base)/base at DS from the reference edge; base from base_from (default a) 50-75 in."""
    b = a if base_from is None else base_from
    vals = []
    for y, e in zip(range(ey0, ey1), edges):
        r, rb = a[y - ay0], b[y - ay0]
        base = rb[e - ax0 - 75:e - ax0 - 50].mean()
        vals.append([(r[e - ax0 + dd] - base) / base for dd in DS])
    return {int(2 * dd): round(float(v), 3) for dd, v in zip(DS, np.median(np.array(vals), 0))}


def band_mean(a, lo, hi, base_from):
    """Mean over rows of (a)/base over plane px lo..hi left of the edge (a may be a difference)."""
    vals = []
    for y, e in zip(range(ey0, ey1), edges):
        rb = base_from[y - ay0]
        base = rb[e - ax0 - 75:e - ax0 - 50].mean()
        vals.append(a[y - ay0, e - ax0 - hi:e - ax0 - lo + 1].mean() / base)
    return float(np.median(vals))


res = dict(prefix=prefix, region=region, rows=[ey0, ey1], edge_cols=[ex0, ex1], frames=d.frames,
           ref_edge_median=float(np.median(edges)), ref_edges=[int(e) for e in edges], note='plane px; keys are master px from the eye composite edge')
res['fold'] = at(fold)
res['eye_composite_36_55'] = at(eyec)
res['fold_on_eye_baseline'] = at(fold, eyec)

# 2. decomposition of fold - eye composite, per level and per frame group, in units of the eye composite's baseline
bands = {'near 8-24 master': (4, 12), 'far 32-48 master': (16, 24)}
dec = {}
total = {b: 0.0 for b in bands}
for k in d.levels:
    w = W[k]
    den = w.sum(0)
    s = np.where(den > 0, w / np.where(den > 0, den, 1), 1.0 / len(fr))
    entry = {}
    for g, msk in GROUPS.items():
        part = (s[msk] * (L[k][msk] - Fe[k][None])).sum(0)
        e0 = expand_to0(part, k)
        entry[g] = {b: round(band_mean(e0, lo, hi, eyec), 4) for b, (lo, hi) in bands.items()}
    lev = expand_to0(F[k] - Fe[k], k)
    entry['level total'] = {b: round(band_mean(lev, lo, hi, eyec), 4) for b, (lo, hi) in bands.items()}
    for b in bands:
        total[b] += entry['level total'][b]
    dec['base' if k == d.nb else 'level %d' % k] = entry
dec['sum of levels'] = {b: round(v, 4) for b, v in total.items()}
dec['check: fold - eye composite'] = {b: round(band_mean(fold - eyec, lo, hi, eyec), 4) for b, (lo, hi) in bands.items()}
res['decomposition'] = dec

# 3. single frames at the same absolute positions, each on the eye composite's baseline AND on its own baseline
singles = {}
for f in d.frames:
    sf = DL.single_frame(d, f)
    singles[int(f)] = dict(on_eye_baseline=at(sf, eyec), own_baseline=at(sf))
res['single_frames'] = singles
json.dump(res, open(outp, 'w'), indent=1)
print('ref edge median', res['ref_edge_median'])
print('fold            ', res['fold'])
print('eye composite   ', res['eye_composite_36_55'])
print('fold on eye base', res['fold_on_eye_baseline'])
for name, e in dec.items():
    print(name, e)
for f in (0, 3, 6, 12, 20, 28, 32, 36, 38, 40, 44, 47, 50, 55, 62):
    if f in singles:
        print('frame', f, singles[f]['on_eye_baseline'])
