"""Optics lane: the rig night's aperture sweeps (R1, matte PLA at closest focus) read ring by ring.

  python r1_transfer.py <reduced root> <classes.json> <out.json>

Input: the reductions of fixes-2026-12-09/rig (reduce.py): per four-shot group, per 256 px tile, the
two-green cross and auto contrast power in 24 rings of 0.02 cy/px (0.02..0.50), read only.

Per arm: tiles of the PLA class whose B2 through-focus fit peaks inside the sweep (the rig lane's
rule) in EVERY arm. Per ring the pooled through-focus profile: every tile's ring power placed at
dz = z - z0(tile, B2 fit of that arm), averaged over tiles in 6-unit bins. A Gaussian plus constant
fitted to each pooled profile gives the ring's in-focus signal A (above the floor c, which holds the
bias that does not move with focus: read-noise correlation, veil, defocused detail), its centre
against the B2 peak, its width, and a skewness of the profile about its centre.

What can fool it: (1) the floor is taken as constant with focus; real defocused detail under the
floor is counted as bias, so A is a lower bound at the lowest rings (their profile is wider than the
sweep); (2) the tiles' z0 comes from B2, so a ring whose best focus differs keeps its amplitude but
shows a shifted centre (that shift is a result, not an error); (3) pooled profiles are broadened by
the error of each tile's z0 (about 1 unit, small against widths of 60-200).
"""
import json
import pathlib
import sys

import numpy as np
from scipy import optimize

T = 256
EDGES = np.round(np.arange(0.02, 0.5001, 0.02), 4)
CENTRES = 0.5 * (EDGES[:-1] + EDGES[1:])
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
ARMS = ['f56a', 'f63', 'f71', 'f8', 'f11', 'f11iso', 'f56b']


def gauss(zz, A, z0, W, c):
    return A * np.exp(-4 * np.log(2) * (zz - z0) ** 2 / W ** 2) + c


def fit(z, y, valid, step, wmax=60):
    zz, yy = z[valid], y[valid]
    if len(zz) < 8:
        return None
    sm = np.convolve(np.pad(yy, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    k = int(np.argmax(sm))
    p0 = [max(sm[k] - np.median(yy), 1e-12), zz[k], 10 * step, float(np.median(yy[:3]))]
    lo = [0, z.min(), 2 * step, -abs(yy).max() - 1e-12]
    hi = [10 * abs(yy).max() + 1e-12, z.max(), wmax * step, abs(yy).max() + 1e-12]
    p0 = [min(max(v, l + 1e-15), h - 1e-15) for v, l, h in zip(p0, lo, hi)]
    try:
        p, _ = optimize.curve_fit(gauss, zz, yy, p0=p0, bounds=(lo, hi), maxfev=4000)
        return p
    except Exception:  # noqa: BLE001
        return None


def class_mask(classes, name, ny, nx):
    m = np.zeros((ny, nx), bool)
    for (t, l, h, w) in classes.get(name, []):
        for j in range(ny):
            for i in range(nx):
                if j * T >= t and (j + 1) * T <= t + h and i * T >= l and (i + 1) * T <= l + w:
                    m[j, i] = True
    return m


def load(root, label):
    d = pathlib.Path(root) / label
    G = json.load(open(d / 'groups.json'))
    recs = []
    for i, g in enumerate(G):
        f = d / ('%04d.npz' % i)
        if not f.exists():
            continue
        z = np.load(f)
        recs.append((float(g['target'] if g.get('target') is not None else g['focus'][0]), z['pair_cross'], z['pair_auto'],
                     z['pair_prof_cross'], z['pair_prof_auto'], z['clip_frac'], z['pair_level'], z['res_global']))
    recs.sort(key=lambda r: r[0])
    z = np.array([r[0] for r in recs])
    return dict(z=z, S=np.stack([r[1] for r in recs]), AU=np.stack([r[2] for r in recs]),
                PS=np.stack([r[3] for r in recs]), PA=np.stack([r[4] for r in recs]),
                CF=np.stack([r[5] for r in recs]), L=np.stack([r[6] for r in recs]), res=np.stack([r[7] for r in recs]))


def tile_fits(a):
    z, S, CF = a['z'], a['S'], a['CF']
    N = a['AU'] - S
    step = float(np.median(np.diff(np.unique(z))))
    F, ny, nx, nb = S.shape
    Z = np.full((ny, nx, nb), np.nan)
    A = np.full((ny, nx, nb), np.nan)
    W = np.full((ny, nx, nb), np.nan)
    for j in range(ny):
        for i in range(nx):
            V = CF[:, j, i] == 0
            for b in (0, 1):
                p = fit(z, S[:, j, i, b], V, step)
                if p is not None:
                    A[j, i, b], Z[j, i, b], W[j, i, b] = p[0], p[1], p[2]
    n1 = np.median(N, 0)
    ok = np.isfinite(A[..., 1]) & (A[..., 1] > 8 * n1[..., 1]) & (Z[..., 1] > z.min() + 2 * step) & (Z[..., 1] < z.max() - 2 * step)
    return Z, A, W, ok, step


def pooled(a, Z2, tiles, half=96, step=6):
    """Pooled through-focus surface: rings x dz bins, mean over tiles; also the noise near focus."""
    z = a['z']
    bins = np.arange(-half, half + step, step)
    nb = len(bins)
    nr = a['PS'].shape[-1]
    sig = np.zeros((nr, nb))
    cnt = np.zeros(nb)
    noise = np.zeros(nr)
    ncnt = 0
    for j, i in tiles:
        dz = z - Z2[j, i]
        k = np.rint(dz / step).astype(int) + half // step
        V = (a['CF'][:, j, i] == 0) & (k >= 0) & (k < nb)
        for f in np.nonzero(V)[0]:
            sig[:, k[f]] += a['PS'][f, j, i]
            cnt[k[f]] += 1
            if abs(dz[f]) <= 1.5 * step:
                noise += a['PA'][f, j, i] - a['PS'][f, j, i]
                ncnt += 1
    return bins, sig / np.maximum(cnt, 1), cnt, noise / max(ncnt, 1)


def ring_fit(bins, prof, cnt):
    V = cnt > 0.3 * cnt.max()
    p = fit(bins.astype(float), prof, V, 6.0, wmax=100)
    if p is None:
        return dict(A=None)
    A, z0, W, c = [float(v) for v in p]
    resid = prof[V] - gauss(bins[V].astype(float), *p)
    # skewness of the profile above the floor about its centre, within +-W
    m = V & (np.abs(bins - z0) <= W)
    y = np.maximum(prof[m] - c, 0)
    d = bins[m] - z0
    sk = float((y * d ** 3).sum() / max((y * d ** 2).sum(), 1e-30) / max(np.sqrt((y * d ** 2).sum() / max(y.sum(), 1e-30)), 1e-9))
    # the direct reading: mean of the three bins nearest the centre minus the mean of the outer bins
    k0 = int(np.argmin(np.abs(bins - z0)))
    near = float(prof[max(k0 - 1, 0):k0 + 2].mean())
    far = float(prof[V & (np.abs(bins - z0) >= 72)].mean()) if (V & (np.abs(bins - z0) >= 72)).any() else float('nan')
    return dict(A=A, z0=z0, W=W, c=c, rms=float(np.sqrt((resid ** 2).mean())), skew=sk, near=near, far=far)


def main():
    root, classes_path, out = sys.argv[1:4]
    classes = json.load(open(classes_path))
    arms = {}
    for lab in ARMS:
        a = load(root, lab)
        Z, A, W, ok, step = tile_fits(a)
        a.update(Zt=Z, At=A, Wt=W, ok=ok)
        arms[lab] = a
        print(lab, 'groups', len(a['z']), 'valid tiles', int(ok.sum()), flush=True)
    ny, nx = arms['f8']['ok'].shape
    pla = class_mask(classes, 'pla', ny, nx)
    common = pla.copy()
    for lab in ARMS:
        common &= arms[lab]['ok']
    tiles = list(zip(*np.nonzero(common)))
    print('common PLA tiles', len(tiles))
    res = {'centres': CENTRES.tolist(), 'tiles': len(tiles), 'arms': {}}
    for lab in ARMS:
        a = arms[lab]
        bins, surf, cnt, noise = pooled(a, a['Zt'][..., 1], tiles)
        rings = [ring_fit(bins, surf[r], cnt) for r in range(surf.shape[0])]
        lev = float(np.median([np.median(a['L'][:, j, i]) for j, i in tiles]))
        z2 = float(np.median([a['Zt'][j, i, 1] for j, i in tiles]))
        w2 = float(np.median([a['Wt'][j, i, 1] for j, i in tiles]))
        res['arms'][lab] = dict(bins=bins.tolist(), surface=surf.tolist(), count=cnt.tolist(), noise=noise.tolist(), rings=rings,
                                level_DN=lev, z0_B2=z2, W_B2=w2,
                                member_rms=float(np.sqrt((a['res'] ** 2).mean())))
        print(lab, 'level %.0f DN, B2 z0 %.1f W %.0f' % (lev, z2, w2))
        print('   f     A(sig)     floor     near-far   noise1    z0     W    skew')
        for r in range(0, 24):
            g = rings[r]
            if g['A'] is None:
                continue
            print('  %.2f  %.3e %+.2e %+.3e %.2e %+6.1f %5.0f %+5.2f' % (CENTRES[r], g['A'], g['c'], g['near'] - g['far'], noise[r], g['z0'], g['W'], g['skew']))
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    main()
