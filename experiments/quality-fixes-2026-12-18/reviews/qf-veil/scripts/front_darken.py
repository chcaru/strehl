"""Review qf-review-veil, attack 3: the reviewer's experiment, on the engine's region dump (Python only).

    python -I front_darken.py <dump prefix> <region> <out.npz> DARKEN=0|1 [GAP=3] [ZMIN=4] [BIN=4] [LEVEL=2]

The lane's arm 3 (`front` with the gap rule, without the support test) re-implemented on the dump, and the same arm
with ONE added condition, fixed before any reading:

  DARKEN=1: a coarse coefficient is composed from the candidate bin only where that bin's own low-pass (the mean of
  its frames' Gaussian at the coefficient's level) is DARKER than today's fold's low-pass there.

Why (ARGUED): light from a defocused bright surface behind a near opaque one only adds light; where the near surface
is the one in focus, its own frames show it darker than any veiled mixture. The failure that ended arm 3 on the
glittering weevil went the other way: the candidate there was a glint's bokeh in front of a DARK deep gap, and
composing from it made the gap lighter (teal haze). A bright hair in front of a darker surface is lighter in its own
frames, so it is never composed (only darkening is allowed).

Arm 3 as the lane built it (pyramid-depth-step.rs, `front_shares`, support off): bins of BIN frames by stack index;
per bin the largest level-1 pooled evidence of its frames; at level k >= LEVEL (base included) each coefficient's
candidate is the nearest (highest) bin, 1 .. nb-2, whose evidence averaged over the coefficient's level-1 footprint
is at least ZMIN * pooled_levels(2, 1) = 3 * ZMIN and an interior peak; it is used only if the fold's own selection
(its weight-weighted mean bin at that coefficient) lies GAP bins or more behind it; the coefficient is then the bin's
weighted mean coefficient sum(w L) / sum(w) over the bin's frames. Not reproduced: the ensemble blend and the hull
(the rebuild leaves them out for today too), so compare the arm with today's REBUILD.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
opt = dict(DARKEN=1, GAP=3, ZMIN=4.0, BIN=4, LEVEL=2)
for kv in sys.argv[4:]:
    k, v = kv.split('=')
    opt[k] = float(v)
DARKEN, GAP, BIN, LEVEL = int(opt['DARKEN']), opt['GAP'], int(opt['BIN']), int(opt['LEVEL'])
FLOOR = opt['ZMIN'] * 3.0
d = DL.Dump(prefix, region)
fr = np.array(d.frames)
nb = int(fr.max()) // BIN + 1
binof = fr // BIN
M = d.meta


def expand_one(a, k):
    """Level k+1 cut array onto level k's cut."""
    return DL.expand_cut(a, M[k + 1]['cut'], M[k + 1]['level'], M[k]['cut'])


# today's fold, level by level; per bin sums at the composed levels; per frame Gaussians at the composed levels
F, num, den, gbin, cnt = {}, {}, {}, {}, np.zeros(nb)
for k in d.levels:
    # frame by frame in float64: the fold's weights span many decades (a float32 product overflows)
    shape = d.shape(k)
    tn, td, tl = np.zeros(shape), np.zeros(shape), np.zeros(shape)
    if k >= LEVEL:
        num[k] = np.zeros((nb,) + shape)
        den[k] = np.zeros((nb,) + shape)
    for i, f in enumerate(d.frames):
        w = d.load(f, k, 'w').astype(np.float64)
        l = d.load(f, k, 'l').astype(np.float64)
        tn += w * l
        td += w
        tl += l
        if k >= LEVEL:
            num[k][binof[i]] += w * l
            den[k][binof[i]] += w
    F[k] = np.where(td > 0, tn / np.where(td > 0, td, 1), tl / len(fr))
# per-frame Gaussian at each composed level (collapse of the frame's own coefficients from the base down), summed
# per bin (unweighted mean of the bin's frames)
for k in d.levels:
    if k >= LEVEL:
        gbin[k] = np.zeros((nb,) + F[k].shape)
for i, f in enumerate(d.frames):
    g = d.load(f, d.nb, 'l').astype(np.float64)
    gbin[d.nb][binof[i]] += g
    for k in range(d.nb - 1, LEVEL - 1, -1):
        g = d.load(f, k, 'l').astype(np.float64) + expand_one(g, k)
        gbin[k][binof[i]] += g
    cnt[binof[i]] += 1
for k in gbin:
    gbin[k] /= np.maximum(cnt, 1)[:, None, None]

# today's Gaussian at each level
G = {d.nb: F[d.nb]}
for k in range(d.nb - 1, -1, -1):
    G[k] = F[k] + expand_one(G[k + 1], k)
today = G[0]

# per-bin level-1 evidence
ev = d.stack(1, 'ev').astype(np.float32)
bev = np.zeros((nb,) + ev.shape[1:], np.float32)
for i in range(len(fr)):
    bev[binof[i]] = np.maximum(bev[binof[i]], ev[i])
del ev
c1 = M[1]['cut']

Fa = dict(F)
report = {}
for k in d.levels:
    if k < LEVEL:
        continue
    s = 1 << (k - 1)
    hw = max(s // 2, 1)
    ck = M[k]['cut']
    ys = np.clip(np.arange(ck[1], ck[3]) * s - c1[1], 0, bev.shape[1] - 1)
    xs = np.clip(np.arange(ck[0], ck[2]) * s - c1[0], 0, bev.shape[2] - 1)
    z = np.stack([uniform_filter(bev[b], 2 * hw + 1, mode='nearest')[np.ix_(ys, xs)] for b in range(nb)])
    cond = np.zeros_like(z, bool)
    cond[1:-1] = (z[1:-1] >= FLOOR) & (z[1:-1] > z[:-2]) & (z[1:-1] >= z[2:])
    idx = np.arange(nb)[:, None, None]
    pick = np.where(cond, idx, -1).max(0)
    dsum = den[k].sum(0)
    sel = np.where(dsum > 0, (den[k] * idx).sum(0) / np.where(dsum > 0, dsum, 1), np.nan)
    behind = (pick >= 0) & np.isfinite(sel) & (pick - sel >= GAP)
    pc = np.clip(pick, 0, nb - 1)
    dn = np.take_along_axis(den[k], pc[None], 0)[0]
    nm = np.take_along_axis(num[k], pc[None], 0)[0]
    ok = behind & (dn > 0)
    rep = {'candidate': float(ok.mean())}
    if DARKEN:
        gb = np.take_along_axis(gbin[k], pc[None], 0)[0]
        ok = ok & (gb < G[k])
    rep['composed'] = float(ok.mean())
    Fa[k] = np.where(ok, nm / np.where(dn > 0, dn, 1), F[k])
    report[k] = rep
arm = DL.collapse(d, Fa)
np.savez_compressed(outp, today=today.astype(np.float32), arm=arm.astype(np.float32), cut0=np.array(M[0]['cut']),
                    opt=np.array([DARKEN, GAP, opt['ZMIN'], BIN, LEVEL]))
print('opt', opt, 'bins', nb, 'per level', {k: {a: round(b, 4) for a, b in v.items()} for k, v in report.items()})
