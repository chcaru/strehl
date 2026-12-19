"""Lane qf-veil-surface (b): a coherent depth surface and a near-layer matte at depth steps, from a stack's own
evidence (the engine's region dump), outside the engine.

    python -I surface.py <dump prefix> <region> <out.npz>

Every constant below is generic (in noise units, frames measured from the stack, or pixels), written before any
subject was looked at through this script; none is fitted to a scene. All work is on the level-1 grid (plane px / 2,
master px / 4).

1. Evidence. e_f(x) = log(1 + ev_f(x) / 3): the level-1 pooled evidence of frame f in units of its noise expectation
   (pooled_levels(2, 1) = 3), compressed so that a glint's rim, which carries huge energy, cannot outvote a surface by
   its brightness alone.
2. Aggregation (the coherence). E_f = Gaussian (sigma 3 level-1 px, 12 master px) over space of e_f, then Gaussian
   (sigma 1 frame) along focus. A surface in focus at frame f gives evidence at f over the whole window; a bokeh rim
   gives its evidence at a frame that changes with the rim's radius, so over the window it spreads across frames and
   leaves no sharp peak.
3. Depth and confidence. D = argmax_f E_f (frame index, parabolic sub-frame refinement); C = E_max - median_f E_f.
   A pixel has a surface where C >= 0.7 (a peak about twice its frame-wise floor in 1 + ev/3).
4. Depth of field of the stack, T: half the median full width at half prominence of the confident peaks (frames).
   Measured, not set.
5. Edge-aware clean-up: a weighted median of D over 9 x 9, weights C x exp(-(g - g0)^2 / (2 * 0.35^2)), g the log of
   today's rebuilt luminance reduced to level 1. Pixels without a surface keep no depth (NaN).
6. Matte. A depth step is where a surface pixel lies at least S = 3 T frames nearer (higher frame index) than the
   deepest surface within R = 24 level-1 px (96 master px). Those pixels are the near layer (alpha 1); alpha is
   then opened and closed by one pixel (removes specks) and feathered by a 1-px Gaussian. Elsewhere alpha 0.
7. The near depth carried outwards: D_near is D on the near layer, filled outwards by the nearest near-layer value
   up to R, so that a coarse coefficient beside the edge has a depth for the near layer (used by composite.py).
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import (binary_closing, binary_opening, distance_transform_edt, gaussian_filter,
                           gaussian_filter1d, minimum_filter)

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
sys.path.insert(0, str(HERE))
import dumplib as DL  # noqa: E402
import lowmem  # noqa: E402

prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
# Variant 2 (DARK=1, the default after the close-up's ground failed variant 1): the near layer is kept only where
# the near surface's own frames (within T of its depth) are darker, at level 1, than today's fold. A veil from a
# defocused surface only adds light; where the near frames are brighter than today, the "near surface" is a
# defocused bright structure's blur front (or a bright near object, which needs no veil fix) and the matte stays 0.
DARK = int(sys.argv[4].split('=')[1]) if len(sys.argv) > 4 else 1
SIG_S, SIG_F, CMIN, RANGE, S_MULT, R = 3.0, 1.0, 0.7, 0.35, 3.0, 24
d = DL.Dump(prefix, region)
fr = np.array(d.frames, np.float64)

# 1-2. evidence volume, compressed and aggregated (frame by frame to keep memory low)
E = None
for i, f in enumerate(d.frames):
    e = np.log1p(np.maximum(d.load(f, 1, 'ev').astype(np.float64), 0) / 3.0)
    e = gaussian_filter(e, SIG_S, mode='nearest').astype(np.float32)
    if E is None:
        E = np.zeros((len(fr),) + e.shape, np.float32)
    E[i] = e
E = gaussian_filter1d(E, SIG_F, axis=0, mode='nearest')

# 3. depth and confidence
i0 = np.argmax(E, 0)
emax = np.take_along_axis(E, i0[None], 0)[0]
emed = np.median(E, 0)
C = emax - emed
im = np.clip(i0 - 1, 0, len(fr) - 1)
ip = np.clip(i0 + 1, 0, len(fr) - 1)
a = np.take_along_axis(E, im[None], 0)[0]
c = np.take_along_axis(E, ip[None], 0)[0]
den = a - 2 * emax + c
off = np.where((den < 0) & (i0 > 0) & (i0 < len(fr) - 1), 0.5 * (a - c) / np.where(den < 0, den, -1), 0)
D = np.interp(i0 + off, np.arange(len(fr)), fr)
surf = C >= CMIN

# 4. depth of field: half the median full width at half prominence
half = emed + 0.5 * C
above = E >= half[None]
# width of the contiguous run through the peak
idx = np.arange(len(fr))[:, None, None]
below_lo = np.where(~above & (idx < i0[None]), idx, -1).max(0)
below_hi = np.where(~above & (idx > i0[None]), idx, len(fr)).min(0)
width = (below_hi - below_lo - 1).astype(np.float64)
step = np.median(np.diff(fr))
T = float(0.5 * np.median(width[surf]) * step)
del above, E

# 5. edge-aware weighted median of D
fused = lowmem.fuse_levels(d)
today = DL.collapse(d, fused)
c0, c1 = d.meta[0]['cut'], d.meta[1]['cut']
H, W = D.shape
P = 16
tp = np.pad(today, P, mode='edge')
oy, ox = 2 * c1[1] - c0[1] + P, 2 * c1[0] - c0[0] + P
assert oy >= 0 and ox >= 0
g1 = tp[oy:oy + 2 * H, ox:ox + 2 * W].reshape(H, 2, W, 2).mean((1, 3))
pos = g1[np.isfinite(g1) & (g1 > 0)]
floor = np.percentile(pos, 1) if pos.size else 1e-6
g = np.log(np.maximum(np.nan_to_num(g1, nan=floor), floor))
w0 = np.where(surf, C, 0.0)
r = 4
vals, wts = [], []
Dp = np.pad(np.where(surf, D, 0.0), r, mode='edge')
Wp = np.pad(w0, r)
Gp = np.pad(g, r, mode='edge')
for dy in range(-r, r + 1):
    for dx in range(-r, r + 1):
        sl = (slice(r + dy, r + dy + H), slice(r + dx, r + dx + W))
        vals.append(Dp[sl])
        wts.append(Wp[sl] * np.exp(-((Gp[sl] - g) ** 2) / (2 * RANGE ** 2)))
vals, wts = np.array(vals), np.array(wts)
order = np.argsort(vals, 0)
vs = np.take_along_axis(vals, order, 0)
ws = np.take_along_axis(wts, order, 0)
cw = np.cumsum(ws, 0)
tot = cw[-1]
k = np.argmax(cw >= 0.5 * tot[None], 0)
Dm = np.take_along_axis(vs, k[None], 0)[0]
Dm = np.where(surf & (tot > 0), Dm, np.nan)
del vals, wts, vs, ws, cw

# 6. matte
S = S_MULT * T
deep = minimum_filter(np.where(np.isfinite(Dm), Dm, np.inf), size=2 * R + 1, mode='nearest')
near = np.isfinite(Dm) & np.isfinite(deep) & (Dm - deep >= S)
dark_share = None
if DARK:
    # the near frames' own level-1 luminance (each frame collapsed to level 1), against today's at level 1
    acc = np.zeros((H, W))
    cnt = np.zeros((H, W))
    Dz = np.nan_to_num(Dm, nan=-1e9)
    for f in d.frames:
        g = d.load(f, d.nb, 'l').astype(np.float64)
        for k in range(d.nb - 1, 0, -1):
            g = d.load(f, k, 'l').astype(np.float64) + DL.expand_cut(g, d.meta[k + 1]['cut'],
                                                                     d.meta[k + 1]['level'], d.meta[k]['cut'])
        m = np.abs(f - Dz) <= T
        acc += np.where(m, np.nan_to_num(g), 0)
        cnt += m
    t1 = fused[d.nb]
    for k in range(d.nb - 1, 0, -1):
        t1 = fused[k] + DL.expand_cut(t1, d.meta[k + 1]['cut'], d.meta[k + 1]['level'], d.meta[k]['cut'])
    nearlum = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    darker = np.isfinite(nearlum) & np.isfinite(t1) & (nearlum < t1)
    dark_share = round(float((near & darker).sum() / max(near.sum(), 1)), 3)
    near = near & darker
near = binary_closing(binary_opening(near))
alpha = gaussian_filter(near.astype(np.float64), 1.0)
alpha = np.where(near | (alpha > 0.5), alpha, alpha)  # feathered both ways by the 1-px Gaussian

# 7. near depth carried outwards
if near.any():
    dist, (iy, ix) = distance_transform_edt(~near, return_indices=True)
    Dn = np.where(dist <= R, Dm[iy, ix], np.nan)
else:
    Dn = np.full_like(Dm, np.nan)
np.savez_compressed(outp, D=Dm.astype(np.float32), D_raw=D.astype(np.float32), C=C.astype(np.float32),
                    alpha=alpha.astype(np.float32), near=near, D_near=Dn.astype(np.float32), T=T, S=S,
                    cut0=np.array(c0), cut1=np.array(c1), today=today.astype(np.float32))
print('T (frames)', round(T, 2), 'S', round(S, 2), 'surface share', round(float(surf.mean()), 3),
      'near-layer share', round(float(near.mean()), 4), 'variant', 2 if DARK else 1, 'darker share of the step pixels', dark_share)
