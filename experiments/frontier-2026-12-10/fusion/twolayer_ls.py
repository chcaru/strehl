"""Fusion lane: the matched filter with two layers per pixel.

  python twolayer_ls.py <raw name> <run.json> --kind edge [--lag 18 --cap 16]

Per pixel the luma's through-focus energy (levels 1 + 2, as core.depth_map) gives the strongest peak z1 and,
where one exists at least SEP planes away with at least MIN2 of its energy and a valley between, a second
peak z2. On the three finest levels the planes are modelled as L_k = h(k - z1) S1 + h(k - z2) S2 and solved by
least squares per coefficient (2 x 2 normal equations; h zero under 0.3); the estimate is S1 + S2. Where no
second peak exists it is the one-layer matched filter. Coarser levels and the base are the election's.
Reported as glints.py reports: fine detail (levels 0 + 1, rms) against the election inside and outside the
zones where a second layer was found, after one gain per level and tile onto the election.
"""
import argparse
import json

import numpy as np
from scipy import ndimage

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('run')
ap.add_argument('--kind', default='edge')
ap.add_argument('--lag', type=int, default=18)
ap.add_argument('--cap', type=float, default=16.0)
ap.add_argument('--sep', type=float, default=6.0)
ap.add_argument('--min2', type=float, default=0.15)
a = ap.parse_args()
R = json.load(open(a.run))
root = fz.SCR / 'raw' / a.name
meta = json.load(open(root / 'tiles-meta.json'))
planes = sorted(int(p.stem) for p in (root / 'crops').glob('[0-9]*.npy') if '.part' not in p.name)
arrs = {k: np.load(root / 'crops' / ('%04d.npy' % k), mmap_mode='r') for k in planes}
s_ring = np.array(R['s_ring'])
s_ring = np.where(np.isfinite(s_ring), s_ring, np.nanmedian(s_ring))
s_level = core.level_widths_from_rings(s_ring)
c = slice(fz.M, fz.M + fz.T)


def refine(E, i, kz):
    ii, jj = np.indices(i.shape)
    i = np.clip(i, 1, len(kz) - 2)
    lm, l0, lp = (np.log(np.maximum(E[i + d, ii, jj], 1e-30)) for d in (-1, 0, 1))
    den = lm - 2 * l0 + lp
    off = np.where(den < 0, 0.5 * (lm - lp) / np.where(den < 0, den, -1), 0.0)
    return kz[i] + np.clip(off, -1, 1)


for t in [t for t, m in enumerate(meta) if m['kind'] == a.kind]:
    rep = {k: [np.asarray(arrs[k][t, :, :, 0], float), np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}
    tl = core.prepare(planes, rep, a.lag)
    if tl is None:
        continue
    ks = [k for k in tl.near if abs(k - tl.D) <= a.cap]
    kz = np.array(ks, float)
    sp, _ = core.spatial_estimates(tl, ks, s_level, em_smooth=3.0, want=())
    lum = {k: sum(tl.img[k]) / 2 for k in ks}
    pyr = {k: core.lap(lum[k], core.NLEV) for k in ks}
    E = []
    for k in ks:
        e1 = pyr[k][0][1] ** 2
        e2 = core.expand(pyr[k][0][2] ** 2, e1.shape)
        E.append(ndimage.gaussian_filter(ndimage.uniform_filter(e1 + e2, 4, mode='reflect'), 2.0))
    E = np.stack(E)
    i1 = np.argmax(E, 0)
    z1 = refine(E, i1, kz)
    # second peak: the largest energy at least SEP planes from the first
    far = np.abs(kz[:, None, None] - kz[i1][None]) >= a.sep
    E2 = np.where(far, E, -1)
    i2 = np.argmax(E2, 0)
    ii, jj = np.indices(i1.shape)
    e1v, e2v = E[i1, ii, jj], E[i2, ii, jj]
    # a valley between the two (the minimum between them under 0.6 of the second) and a local maximum at i2
    lo, hi = np.minimum(i1, i2), np.maximum(i1, i2)
    idx = np.arange(len(ks))[:, None, None]
    between = (idx > lo[None]) & (idx < hi[None])
    valley = np.where(between, E, np.inf).min(0)
    i2c = np.clip(i2, 1, len(ks) - 2)
    localmax = (E[i2c, ii, jj] >= E[i2c - 1, ii, jj]) & (E[i2c, ii, jj] >= E[i2c + 1, ii, jj])
    two = (e2v >= a.min2 * e1v) & (valley < 0.6 * e2v) & localmax & (i2 == i2c)
    two = ndimage.binary_opening(two, iterations=1)
    two = ndimage.binary_dilation(two, iterations=2)
    z2 = refine(E, i2, kz)
    out = {}
    for label in ('one layer', 'two layers'):
        res = []
        for r in range(2):
            rp = [core.lap(tl.img[k][r], core.NLEV) for k in ks]
            el, eb = core.lap(sp['election'][r], core.NLEV)
            lv = list(el)
            for lev in range(3):
                shp = rp[0][0][lev].shape
                Z1 = core.level_depth(z1, lev, shp)
                Z2 = core.level_depth(z2, lev, shp)
                T2 = core.level_depth(two.astype(float), lev, shp) > 0.5 if lev != 0 else core.expand(two.astype(float), shp) > 0.5
                s = s_level[lev]
                A1 = A2 = 0
                G11 = G22 = G12 = 0
                for n, k in enumerate(ks):
                    t1 = np.exp(-(k - Z1) ** 2 / (2 * s * s))
                    t1 = np.where(t1 >= 0.3, t1, 0.0)
                    t2 = np.exp(-(k - Z2) ** 2 / (2 * s * s))
                    t2 = np.where(t2 >= 0.3, t2, 0.0)
                    L = rp[n][0][lev]
                    A1 = A1 + t1 * L
                    A2 = A2 + t2 * L
                    G11 = G11 + t1 * t1
                    G22 = G22 + t2 * t2
                    G12 = G12 + t1 * t2
                one = np.where(G11 > 0, A1 / np.where(G11 > 0, G11, 1), el[lev])
                if label == 'one layer':
                    lv[lev] = one
                else:
                    det = G11 * G22 - G12 * G12
                    ok = T2 & (det > 0.05 * G11 * G22) & (G22 > 0)
                    S1 = (A1 * G22 - A2 * G12) / np.where(ok, det, 1)
                    S2 = (A2 * G11 - A1 * G12) / np.where(ok, det, 1)
                    lv[lev] = np.where(ok, S1 + S2, one)
            res.append(core.collapse(lv, eb))
        out[label] = sum(res) / 2
    E_img = sum(sp['election']) / 2
    EM = sum(sp['energy-matched']) / 2
    zone = np.kron(two, np.ones((2, 2))) > 0
    zone = ndimage.binary_dilation(zone, iterations=4)[c, c]
    le, _b = core.lap(E_img, 2)
    fine_e = (le[0] + core.expand(le[1], le[0].shape))[c, c]
    line = []
    for label, img in (('energy-matched', EM), ('one-layer depth window', out['one layer']), ('two-layer least squares', out['two layers'])):
        lm, bm = core.lap(img, 3)
        l3, _ = core.lap(E_img, 3)
        for lev in range(3):
            cc = slice(fz.M >> lev, (fz.M + fz.T) >> lev)
            lm[lev] = lm[lev] * float((l3[lev][cc, cc] * lm[lev][cc, cc]).sum() / (lm[lev][cc, cc] ** 2).sum())
        g = core.collapse(lm, bm)
        l2, _b = core.lap(g, 2)
        fine_m = (l2[0] + core.expand(l2[1], l2[0].shape))[c, c]
        line.append('%s %.3f / %.3f' % (label, fine_m[zone].std() / fine_e[zone].std(), fine_m[~zone].std() / fine_e[~zone].std()))
    print('tile %d: second layer found on %.3f of the tile (zone with 4 px margin %.3f); separation median %.1f planes; fine detail against the election inside / outside the zone: %s' % (
        t, float(two[fz.M // 2:(fz.M + fz.T) // 2, fz.M // 2:(fz.M + fz.T) // 2].mean()), float(zone.mean()),
        float(np.median(np.abs(z1 - z2)[two])) if two.any() else float('nan'), '; '.join(line)), flush=True)
