"""Lane qf-veil-surface, round 2: where the veil treatment acts (the criterion in the record, committed in
3530770e6 before this code), applied to the review's whole-frame surface (its wsurf.py npz, run unchanged), and the
composite recomputed with the new matte.

    python -I criterion.py <dump prefix> <region> <wsurf npz> <out npz> [VARIANT=1]

The output has the keys the review's audit.py and voids.py read (today1, diff1, near, cut1, T, mode), plus alpha,
D_near and the near frames' level-1 level.

Criterion (level-1 grid; T, S = 3 T, R = 24 from the recipe):
1. in focus inside the stack: Dm at least T from both stack ends, C >= 0.7;
2. a large dark near surface: connected components (8-connected) of the review's near_dark (step rule + darker
   test) restricted by 1, at least R^2 = 576 px;
3. an extended bright far source: with Dc the component's median depth, confident pixels with Dm <= Dc - S cover
   at least 1/4 of the disc of radius R round the pixel, and their mean today level is at least 2 x the near frames'
   level at the pixel; the component's pixels that pass are the seeds;
4. extent: the same surface (confident, in focus inside the stack, |Dm - Dc| <= 2 T) connected to the seeds, alpha
   1 out to 3/4 of the base reach and a linear ramp to 0 at the reach (half the base cell, in level-1 px);
5. the composite at level 1 is held at or above the near frames' own level there.
"""
import pathlib
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt, label
from scipy.signal import fftconvolve

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'reviews' / 'qf-veil-surface' / 'scripts'))
from wsurf import RDump, collapse_to  # noqa: E402  (the review's, imported, not edited)

prefix, region, zp, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
opts = dict(a.split('=', 1) for a in sys.argv[5:])
VARIANT = int(opts.get('VARIANT', 1))
R = 24
z = np.load(zp)
d = RDump(prefix, region)
fr = np.array(d.frames, np.float64)
T, S = float(z['T']), float(z['S'])
Dm, C = z['Dm'].astype(np.float64), z['C'].astype(np.float64)
today1 = z['today1'].astype(np.float64)
nearlum = z['near_lum'].astype(np.float64)
near_dark = z['near_dark']
H, W = Dm.shape
surf = np.isfinite(Dm) & (C >= 0.7)
inside = surf & (Dm >= fr.min() + T) & (Dm <= fr.max() - T)

# 1-2
cand = near_dark & inside
L, n = label(cand, structure=np.ones((3, 3)))
areas = np.bincount(L.ravel(), minlength=n + 1)
big = [i for i in range(1, n + 1) if areas[i] >= R * R]

# 3
yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
disc = ((yy ** 2 + xx ** 2) <= R * R).astype(np.float64)
disc /= disc.sum()
# v1 took half the base cell (32 level-1 px, 128 master px on the close-up); the record registered 64 level-1 px
# (256 master px). v2 and later use the registered 64 (the base cell in level-1 px).
reach = max(1, (1 << (d.nb - 1)) // 2) if VARIANT == 1 else (1 << (d.nb - 1))
# v2 and later: the near layer and the floor take only frames from the near depth to T nearer (f - D in [0, T]);
# frames deeper than the near surface's focus see the far bright surface sharper and carry its spill.
WLO = -T if VARIANT == 1 else 0.0
alpha = np.zeros((H, W))
Dnear = np.full((H, W), np.nan)
report = []
for i in big:
    comp = L == i
    Dc = float(np.median(Dm[comp]))
    far = surf & (Dm <= Dc - S)
    frac = fftconvolve(far.astype(np.float64), disc, mode='same')
    fsum = fftconvolve(np.where(far, np.nan_to_num(today1), 0.0), disc, mode='same')
    fmean = np.where(frac > 0, fsum / np.maximum(frac, 1e-12), 0)
    seeds = comp & (frac >= 0.25) & (fmean >= 2 * np.nan_to_num(nearlum, nan=np.inf))
    if not seeds.any():
        report.append((i, int(areas[i]), round(Dc, 1), 0, 0))
        continue
    # 4: same surface, connected to the seeds, within the reach
    same = inside & (np.abs(Dm - Dc) <= 2 * T)
    if VARIANT >= 3:
        # v3: grow only over the dark near surface itself: its own frames' level at most twice the seeds' median
        # (v2 grew across onto the brighter fringe at the same depth and brightened it)
        same &= np.nan_to_num(nearlum, nan=np.inf) <= 2 * float(np.nanmedian(nearlum[seeds]))
    Ls, _ = label(same | seeds, structure=np.ones((3, 3)))
    keep = np.isin(Ls, np.unique(Ls[seeds]))
    dist = distance_transform_edt(~seeds)
    a = np.clip((reach - dist) / (0.25 * reach), 0, 1) * keep
    grow = a > 0
    alpha = np.maximum(alpha, a)
    Dnear = np.where(grow & ~np.isfinite(Dnear), Dm, Dnear)
    report.append((i, int(areas[i]), round(Dc, 1), int(seeds.sum()), int(grow.sum())))
near = alpha > 0.5

# composite: levels 2 and coarser from frames within T of D_near (the recipe's near layer), and the near frames'
# own level-1 level for the floor
c1 = d.meta[1]['cut']
valid = np.isfinite(Dnear)
delta = {k: np.zeros(d.shape(k)) for k in d.levels}
acc = np.zeros((H, W))
cnt = np.zeros((H, W))
if valid.any():
    from scipy.ndimage import uniform_filter
    today_lv = {}
    for k in d.levels:
        sz = 1 << (k - 1)
        ck = d.meta[k]['cut']
        if k >= 2:
            num = uniform_filter(np.where(valid, Dnear, 0.0), sz, mode='constant')
            cn = uniform_filter(valid.astype(np.float64), sz, mode='constant')
            ys = np.clip(np.arange(ck[1], ck[3]) * sz - c1[1], 0, H - 1)
            xs = np.clip(np.arange(ck[0], ck[2]) * sz - c1[0], 0, W - 1)
            n_k, c_k = num[np.ix_(ys, xs)], cn[np.ix_(ys, xs)]
            Dk = np.where(c_k > 1e-6, n_k / np.maximum(c_k, 1e-12), np.nan)
        tn = td = tl = 0.0
        nn = nd = 0.0
        for f in d.frames:
            w = d.load(f, k, 'w')
            l = d.load(f, k, 'l')
            tn = tn + w * l
            td = td + w
            tl = tl + l
            if k >= 2:
                inw = np.isfinite(Dk) & (f - Dk >= WLO) & (f - Dk <= T)
                if inw.any():
                    nn = nn + np.where(inw, w * l, 0)
                    nd = nd + np.where(inw, w, 0)
        today_lv[k] = np.where(td > 0, tn / np.where(td > 0, td, 1), tl / len(fr))
        if k >= 2:
            nd = np.broadcast_to(np.asarray(nd, np.float64), today_lv[k].shape)
            nn = np.broadcast_to(np.asarray(nn, np.float64), today_lv[k].shape)
            ok = nd > 0
            delta[k] = np.where(ok, nn / np.where(ok, nd, 1), today_lv[k]) - today_lv[k]
    # the near frames' own level-1 picture (each frame collapsed to level 1), within T of D_near
    Dz = np.nan_to_num(Dnear, nan=-1e9)
    for f in d.frames:
        m = (f - Dz >= WLO) & (f - Dz <= T)
        if not m.any():
            continue
        gl = collapse_to(d, {k: d.load(f, k, 'l') for k in d.levels}, 1)
        acc += np.where(m, np.nan_to_num(gl), 0)
        cnt += m
d1 = np.nan_to_num(collapse_to(d, delta, 1))
own = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
diff1 = alpha * d1
floor = np.where(np.isfinite(own), own - today1, -np.inf)  # composite >= own  <=>  diff >= own - today
diff1 = np.where(alpha > 0, np.maximum(diff1, np.minimum(floor, 0)), 0.0)
if VARIANT >= 3:
    diff1 = np.minimum(diff1, 0.0)  # v3: a veil only adds light, so the treatment never brightens
np.savez_compressed(outp, today1=today1.astype(np.float32), diff1=diff1.astype(np.float32), near=near,
                    alpha=alpha.astype(np.float32), D_near=Dnear.astype(np.float32), own=own.astype(np.float32),
                    cut1=np.array(c1), T=T, S=S, mode='criterion-v%d' % VARIANT)
print('variant', VARIANT, 'T', T, 'components', n, 'large', len(big), 'reach', reach,
      '(component, area, depth, seeds, grown):', report, 'alpha>0 share', round(float((alpha > 0).mean()), 5))
