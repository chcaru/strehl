"""Lane qf-veil-surface (c): compose a near layer over today's fold with surface.py's depth and matte, outside the
engine, on a region dump.

    python -I composite.py <dump prefix> <region> <surface npz> <out.npz>

Near layer: the fold rebuilt (the lane's dumplib rebuild: no ensemble blend, no hull) with every coefficient of
level 2 and coarser, the base included, taken only from frames within T (surface.py's measured depth of field) of
the near surface's depth D_near at that coefficient; levels 0 and 1 are today's. D_near at level k is the
confidence-free mean of the defined D_near samples under the coefficient's level-1 footprint (2^(k-1) wide); where
none is defined, or no frame in the window carries weight, the coefficient is today's.
Output, at level 0 (full resolution of the fold): alpha * near + (1 - alpha) * today, alpha the level-1 matte
expanded by 2 (bilinear). Saves 'today', 'arm' (the composite) and 'near' on the dump's level-0 cut.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import uniform_filter, zoom

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
import dumplib as DL  # noqa: E402

prefix, region, sp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
d = DL.Dump(prefix, region)
s = np.load(sp)
T = float(s['T'])
Dn = s['D_near'].astype(np.float64)
alpha1 = s['alpha'].astype(np.float64)
fr = np.array(d.frames, np.float64)
M = d.meta
c1 = M[1]['cut']
valid = np.isfinite(Dn)

today_lv, near_lv, report = {}, {}, {}
for k in d.levels:
    shape = d.shape(k)
    tn = np.zeros(shape)
    td = np.zeros(shape)
    tl = np.zeros(shape)
    if k >= 2:
        # D_near at this level's coefficients: mean of the defined level-1 samples under the footprint
        sz = 1 << (k - 1)
        num = uniform_filter(np.where(valid, Dn, 0.0), sz, mode='constant')
        cnt = uniform_filter(valid.astype(np.float64), sz, mode='constant')
        ck = M[k]['cut']
        ys = np.clip(np.arange(ck[1], ck[3]) * sz - c1[1], 0, Dn.shape[0] - 1)
        xs = np.clip(np.arange(ck[0], ck[2]) * sz - c1[0], 0, Dn.shape[1] - 1)
        n_k, c_k = num[np.ix_(ys, xs)], cnt[np.ix_(ys, xs)]
        Dk = np.where(c_k > 1e-6, n_k / np.maximum(c_k, 1e-12), np.nan)
        nn = np.zeros(shape)
        nd = np.zeros(shape)
    for i, f in enumerate(d.frames):
        w = d.load(f, k, 'w').astype(np.float64)
        l = d.load(f, k, 'l').astype(np.float64)
        tn += w * l
        td += w
        tl += l
        if k >= 2:
            inw = np.isfinite(Dk) & (np.abs(f - Dk) <= T)
            nn += np.where(inw, w * l, 0)
            nd += np.where(inw, w, 0)
    today_lv[k] = np.where(td > 0, tn / np.where(td > 0, td, 1), tl / len(fr))
    if k >= 2:
        ok = nd > 0
        near_lv[k] = np.where(ok, nn / np.where(ok, nd, 1), today_lv[k])
        report[k] = round(float(ok.mean()), 4)
    else:
        near_lv[k] = today_lv[k]
today = DL.collapse(d, today_lv)
near = DL.collapse(d, near_lv)
# alpha onto level 0
c0 = M[0]['cut']
a0 = zoom(alpha1, 2, order=1, mode='nearest')
oy, ox = c0[1] - 2 * c1[1], c0[0] - 2 * c1[0]
a0 = a0[oy:oy + today.shape[0], ox:ox + today.shape[1]]
arm = a0 * near + (1 - a0) * today
np.savez_compressed(outp, today=today.astype(np.float32), arm=arm.astype(np.float32), near=near.astype(np.float32),
                    alpha0=a0.astype(np.float32), cut0=np.array(c0), T=T)
print('T', round(T, 2), 'near-layer coefficients with a window, per level', report,
      'alpha > 0.5 share', round(float((a0 > 0.5).mean()), 4))
