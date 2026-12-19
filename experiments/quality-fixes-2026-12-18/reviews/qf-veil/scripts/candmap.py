"""Review qf-review-veil, attack 2: the "near surface" map that an arm of the lane's family must read, rebuilt from the
engine's region dump at level 1, and one property of it that could tell a surface from a glint's bokeh rim.

    python -I candmap.py <dump prefix> <region> <out.npz> [ZMIN=4] [BIN=4]

Per level-1 coefficient (higher frame index = nearer the camera on these stacks):
- fold_bin: the fold's own selection, the level-1 weighted mean frame / BIN;
- cand_bin: the nearest bin whose evidence (largest level-1 pooled evidence of its frames, noise units) is at least
  ZMIN and an interior local maximum through focus (larger than both neighbour bins): the lane's candidate rule
  without its footprint mean (level-1 resolution);
- coherence: the spread (std, bins) of cand_bin over the 9 x 9 level-1 neighbourhood among coefficients that have a
  candidate. A near SURFACE has a depth that changes slowly across its face; a bokeh rim's peak frame changes with the
  rim's radius, so its candidate depth jumps from place to place (ARGUED; this script measures it);
- lum_gap: the candidate bin's own level-0 luminance (mean of its frames' single-frame collapse) over today's rebuild,
  at level-1 resolution: a near dark surface that the fold veils reads under 1; a bokeh rim reads over 1.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import generic_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
opt = dict(ZMIN=4.0, BIN=4)
for kv in sys.argv[4:]:
    k, v = kv.split('=')
    opt[k] = float(v)
ZMIN, BIN = opt['ZMIN'], int(opt['BIN'])
d = DL.Dump(prefix, region)
fr = np.array(d.frames)
nb = int(fr.max()) // BIN + 1
ev = d.stack(1, 'ev').astype(np.float32)
w1 = d.stack(1, 'w').astype(np.float64)
den = w1.sum(0)
fold_frame = np.where(den > 0, (w1 * fr[:, None, None]).sum(0) / np.where(den > 0, den, 1), np.nan)
fold_bin = fold_frame / BIN
bev = np.zeros((nb,) + ev.shape[1:], np.float32)
for i, f in enumerate(fr):
    b = f // BIN
    bev[b] = np.maximum(bev[b], ev[i])
del ev
interior = np.zeros_like(bev, bool)
interior[1:-1] = (bev[1:-1] > bev[:-2]) & (bev[1:-1] > bev[2:])
strong = interior & (bev >= ZMIN)
idx = np.arange(nb)[:, None, None]
cand = np.where(strong, idx, -1).max(0).astype(np.float64)
cand[cand < 0] = np.nan


def nanstd(v):
    v = v[np.isfinite(v)]
    return np.std(v) if v.size >= 10 else np.nan


coh = generic_filter(cand, nanstd, size=9, mode='nearest')

# luminance: today's rebuild and each bin's single-frame mean, both reduced to level 1 by 2x2 means
fused = DL.fuse_levels(d)
today = DL.collapse(d, fused)
c0, c1 = d.meta[0]['cut'], d.meta[1]['cut']


def to1(a):
    out = np.full((c1[3] - c1[1], c1[2] - c1[0]), np.nan)
    for j, Y in enumerate(range(c1[1], c1[3])):
        for i, X in enumerate(range(c1[0], c1[2])):
            ys, xs = 2 * Y - c0[1], 2 * X - c0[0]
            if 0 <= ys and ys + 2 <= a.shape[0] and 0 <= xs and xs + 2 <= a.shape[1]:
                out[j, i] = a[ys:ys + 2, xs:xs + 2].mean()
    return out


t1 = to1(today)
binlum = np.full((nb,) + t1.shape, np.nan)
for b in range(nb):
    fs = [f for f in d.frames if f // BIN == b]
    if not fs:
        continue
    acc = sum(DL.single_frame(d, f) for f in fs) / len(fs)
    binlum[b] = to1(acc)
ci = np.nan_to_num(cand, nan=0).astype(int)
cl = np.take_along_axis(binlum, ci[None], 0)[0]
lum_gap = np.where(np.isfinite(cand), cl / np.maximum(uniform_filter(np.nan_to_num(t1), 1), 1e-12), np.nan)
np.savez_compressed(outp, fold_bin=fold_bin.astype(np.float32), cand_bin=cand.astype(np.float32),
                    coherence=coh.astype(np.float32), lum_gap=lum_gap.astype(np.float32), today1=t1.astype(np.float32),
                    bev=bev, cut0=np.array(c0), cut1=np.array(c1), opt=np.array([ZMIN, BIN]))
print('bins', nb, 'with a candidate', float(np.isfinite(cand).mean()),
      'candidate >= 3 bins in front of the fold', float(np.nanmean((cand - fold_bin) >= 3)))
