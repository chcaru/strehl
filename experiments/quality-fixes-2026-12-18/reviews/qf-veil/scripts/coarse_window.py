"""Review qf-review-veil, attack 3: one experiment of the reviewer's own, on the engine's region dump (Python only).

    python -I coarse_window.py <dump prefix> <region> <out.npz> [K=2] [WIN=8] [CMIN=5]

Idea (the brief's second suggestion): the coarse levels draw only from frames near the depth that the FINE levels
see, where that depth is smoothed along edges, so a near surface's margin takes the depth of the same surface's
interior and not the muddled depth of the margin itself. Fixed before any reading of the result:

- fine depth d(x): today's level-1 weighted mean frame (the fold's own normalised level-1 weights);
- confidence c(x): the largest level-1 pooled evidence over frames (noise units), divided by 1 + (sd/8)^2 where sd is
  the weighted spread of frames at level 1 (a spread election is a weak one); c = 0 where it is under 3;
- smoothing along edges: a joint bilateral filter on the level-1 grid, weights c, spatial sigma 12 level-1 px (48
  master px on the close-up), range sigma 0.35 in log luminance of today's rebuilt fold reduced to level 1;
- coarse depth D_k, C_k: the confidence-weighted Gaussian REDUCE of (c*D, c) down to level k;
- at levels k >= K (the base included), every frame further than WIN frames from D_k gets weight 0; where C_k is
  under CMIN, or no frame in the window has weight, the coefficient keeps today's value. Levels under K: today's.

Writes today's rebuild, the arm's rebuild (plane px luma, the dump's level-0 cut), d, D and the share of coarse
coefficients changed per level. The rebuild is the lane's (no ensemble blend, no hull): compare arm with today's
REBUILD, not with the master.
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
opt = dict(K=2, WIN=8.0, CMIN=5.0)
for kv in sys.argv[4:]:
    k, v = kv.split('=')
    opt[k] = float(v)
K, WIN, CMIN = int(opt['K']), opt['WIN'], opt['CMIN']
d = DL.Dump(prefix, region)
fr = np.array(d.frames, np.float64)


def reduce_cut(a, cut_src, cut_dst):
    """Gaussian REDUCE (5-tap binomial, the classic Burt kernel) of a level cut onto the next level's cut. Edge
    samples are clamped (an approximation at the cut's margin only)."""
    k5 = np.array([1, 4, 6, 4, 1], np.float64) / 16
    sx0, sy0, sx1, sy1 = cut_src
    dx0, dy0, dx1, dy1 = cut_dst
    h, w = a.shape
    out = np.zeros((dy1 - dy0, dx1 - dx0))
    for j, Y in enumerate(range(dy0, dy1)):
        ys = np.clip(2 * Y + np.arange(-2, 3) - sy0, 0, h - 1)
        row = (k5[:, None] * a[ys]).sum(0)
        for i, X in enumerate(range(dx0, dx1)):
            xs = np.clip(2 * X + np.arange(-2, 3) - sx0, 0, w - 1)
            out[j, i] = (k5 * row[xs]).sum()
    return out


def bilateral(val, conf, guide, ss, sr):
    num = np.zeros_like(val)
    den = np.zeros_like(val)
    r = int(3 * ss)
    h, w = val.shape
    pv = np.pad(val * conf, r)
    pc = np.pad(conf, r)
    pg = np.pad(guide, r, mode='edge')
    for dy in range(-r, r + 1, 2):
        for dx in range(-r, r + 1, 2):
            if dx * dx + dy * dy > r * r:
                continue
            ws = np.exp(-(dx * dx + dy * dy) / (2 * ss * ss))
            sl = (slice(r + dy, r + dy + h), slice(r + dx, r + dx + w))
            wr = np.exp(-((pg[sl] - guide) ** 2) / (2 * sr * sr))
            num += ws * wr * pv[sl]
            den += ws * wr * pc[sl]
    return num, den


L = {k: d.stack(k, 'l').astype(np.float64) for k in d.levels}
W = {k: d.stack(k, 'w').astype(np.float64) for k in d.levels}


def fuse(Wd):
    out = {}
    for k in d.levels:
        den = Wd[k].sum(0)
        out[k] = np.where(den > 0, (Wd[k] * L[k]).sum(0) / np.where(den > 0, den, 1), L[k].mean(0))
    return out


F = fuse(W)
today = DL.collapse(d, F)

# fine depth and confidence at level 1
w1 = W[1]
den1 = w1.sum(0)
s1 = np.where(den1 > 0, w1 / np.where(den1 > 0, den1, 1), 0)
dep = (s1 * fr[:, None, None]).sum(0)
sd = np.sqrt(np.maximum((s1 * (fr[:, None, None] - dep) ** 2).sum(0), 0))
ev1 = d.stack(1, 'ev').astype(np.float64).max(0)
conf = ev1 / (1 + (sd / 8) ** 2)
conf = np.where((ev1 >= 3) & (den1 > 0), conf, 0.0)

# guide: today's rebuild reduced to level 1 (cut of level 1), log luminance
g1 = reduce_cut(today, d.meta[0]['cut'], d.meta[1]['cut'])
pos = g1[g1 > 0]
floor = np.percentile(pos, 1) if pos.size else 1e-6
guide = np.log(np.maximum(g1, floor))
num, den = bilateral(dep, conf, guide, 12.0, 0.35)
Dm = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)

# pyramid of (c*D, c) down to the coarse levels
cd, cc = {1: np.nan_to_num(Dm) * den, }, {1: den}
for k in range(2, d.nb + 1):
    cd[k] = reduce_cut(cd[k - 1], d.meta[k - 1]['cut'], d.meta[k]['cut'])
    cc[k] = reduce_cut(cc[k - 1], d.meta[k - 1]['cut'], d.meta[k]['cut'])

# the confidence at level 1 is a bilateral SUM (not a mean): normalise C_k by the kernel's mass so CMIN is in the
# confidence's own units
mass = bilateral(np.ones_like(dep), np.ones_like(dep), np.zeros_like(guide), 12.0, 0.35)[1].max()
Wa = dict(W)
changed = {}
for k in d.levels:
    if k < K:
        continue
    Dk = np.where(cc[k] > 0, cd[k] / np.where(cc[k] > 0, cc[k], 1), np.nan)
    Ck = cc[k] / mass
    inwin = np.abs(fr[:, None, None] - Dk[None]) <= WIN
    wk = W[k] * inwin
    ok = (Ck >= CMIN) & np.isfinite(Dk) & (wk.sum(0) > 0)
    Wa[k] = np.where(ok[None], wk, W[k])
    changed[k] = float(ok.mean())
arm = DL.collapse(d, fuse(Wa))
np.savez_compressed(outp, today=today.astype(np.float32), arm=arm.astype(np.float32), dep=dep.astype(np.float32),
                    conf=conf.astype(np.float32), D=Dm.astype(np.float32), cut0=np.array(d.meta[0]['cut']),
                    cut1=np.array(d.meta[1]['cut']), opt=np.array([K, WIN, CMIN]))
print('opt', opt, 'coefficients restricted per level', {k: round(v, 3) for k, v in changed.items()})
