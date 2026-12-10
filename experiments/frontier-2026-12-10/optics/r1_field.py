"""Optics lane, part 2: field dependence of the lens transfer from the R1 aperture sweeps.

  python r1_field.py <reduced root> <classes.json> <out.json>

The object cancels in a ratio of two apertures at one tile, so per PLA tile (valid in every arm):
  * transfer ratio f/5.6 : f/8, f/7.1 : f/8 and f/8 : f/11 in B1 and B2 (fitted through-focus peak);
  * the tile's B2 best focus at f/5.6 minus that at f/8 (the aperture focus shift, by field);
  * astigmatism: best focus of detail varying along y (cross_v) minus along x (cross_h), per arm;
  * the same split by direction of detail for the transfer ratios.
Binned by image radius (fraction of the half diagonal) and by quadrant; the tile's radial direction
decides which of v / h is tangential. What fools it: the PLA covers the left 60 % of the frame, so
"radius" is confounded with the left side; the subject is tilted, so a tile's z0 itself is depth,
only DIFFERENCES between arms or directions are optics; drift between arms adds a constant.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from r1_transfer import ARMS, class_mask, fit, load  # noqa: E402

T = 256
H, W = 6336, 9504


def fits(a, key):
    z, S, CF = a['z'], a[key], a['CF']
    step = 6.0
    F, ny, nx, nb = S.shape
    out = np.full((ny, nx, 2, 3), np.nan)
    for j in range(ny):
        for i in range(nx):
            V = CF[:, j, i] == 0
            for b in (0, 1):
                p = fit(z, S[:, j, i, b], V, step)
                if p is not None:
                    out[j, i, b] = p[:3]
    return out


def main():
    root, classes_path, out = sys.argv[1:4]
    classes = json.load(open(classes_path))
    arms = {}
    for lab in ('f56a', 'f71', 'f8', 'f11', 'f56b'):
        d = pathlib.Path(root) / lab
        G = json.load(open(d / 'groups.json'))
        recs = []
        for i, g in enumerate(G):
            f = d / ('%04d.npz' % i)
            if f.exists():
                z = np.load(f)
                recs.append((float(g['target'] if g.get('target') is not None else g['focus'][0]), z['pair_cross'], z['pair_auto'],
                             z['pair_cross_v'], z['pair_cross_h'], z['clip_frac']))
        recs.sort(key=lambda r: r[0])
        a = dict(z=np.array([r[0] for r in recs]), S=np.stack([r[1] for r in recs]), AU=np.stack([r[2] for r in recs]),
                 SV=np.stack([r[3] for r in recs]), SH=np.stack([r[4] for r in recs]), CF=np.stack([r[5] for r in recs]))
        a['f'] = fits(a, 'S')
        a['fv'] = fits(a, 'SV')
        a['fh'] = fits(a, 'SH')
        n1 = np.median(a['AU'] - a['S'], 0)
        zz = a['z']
        a['ok'] = np.isfinite(a['f'][..., 1, 0]) & (a['f'][..., 1, 0] > 8 * n1[..., 1]) & (a['f'][..., 1, 1] > zz.min() + 12) & (a['f'][..., 1, 1] < zz.max() - 12)
        arms[lab] = a
        print(lab, int(a['ok'].sum()), flush=True)
    ny, nx = arms['f8']['ok'].shape
    ok = class_mask(classes, 'pla', ny, nx)
    for a in arms.values():
        ok &= a['ok']
    jj, ii = np.nonzero(ok)
    yc, xc = (jj + 0.5) * T - H / 2, (ii + 0.5) * T - W / 2
    rad = np.hypot(yc, xc) / np.hypot(H / 2, W / 2)
    # the tile's radial direction: detail varying along y is "radial-varying" (tangential lines) when |yc| > |xc|
    vert_radial = np.abs(yc) > np.abs(xc)
    res = {'tiles': int(ok.sum())}

    def col(lab, key, b, k):
        return arms[lab][key][jj, ii, b, k]

    def table(name, v, bins=((0, 0.35), (0.35, 0.55), (0.55, 0.75), (0.75, 1.01))):
        row = []
        for lo, hi in bins:
            m = (rad >= lo) & (rad < hi) & np.isfinite(v)
            if m.sum() < 5:
                row.append(None)
                continue
            bs = [np.median(v[m][np.random.default_rng(s).integers(0, m.sum(), m.sum())]) for s in range(200)]
            row.append((float(np.median(v[m])), float(np.std(bs)), int(m.sum())))
        res[name] = row
        print('%-34s' % name + '  '.join('   -          ' if r is None else '%+7.3f+-%.3f (%3d)' % r for r in row))

    print('radius bins (fraction of the half diagonal): 0-0.35, 0.35-0.55, 0.55-0.75, 0.75-1')
    for b, bn in ((0, 'B1'), (1, 'B2')):
        table('f/5.6 : f/8 power %s' % bn, col('f56a', 'f', b, 0) / col('f8', 'f', b, 0))
        table('f/7.1 : f/8 power %s' % bn, col('f71', 'f', b, 0) / col('f8', 'f', b, 0))
        table('f/8 : f/11 power %s' % bn, col('f8', 'f', b, 0) / col('f11', 'f', b, 0))
        table('f/5.6 repeat : first power %s' % bn, col('f56b', 'f', b, 0) / col('f56a', 'f', b, 0))
    table('z0 f/5.6 - z0 f/8 (B2), units', col('f56a', 'f', 1, 1) - col('f8', 'f', 1, 1))
    table('z0 f/8 - z0 f/11 (B2), units', col('f8', 'f', 1, 1) - col('f11', 'f', 1, 1))
    table('z0 f/5.6 repeat - first, units', col('f56b', 'f', 1, 1) - col('f56a', 'f', 1, 1))
    for lab in ('f56a', 'f71', 'f8', 'f11'):
        dv = col(lab, 'fv', 1, 1) - col(lab, 'fh', 1, 1)          # y-varying detail minus x-varying detail
        table('astig %s: z0(v) - z0(h) B2' % lab, dv)
        # signed so that + means radially varying detail (tangential lines) focuses higher
        table('astig %s: radial - tangential' % lab, np.where(vert_radial, dv, -dv))
    for lab in ('f56a', 'f8'):
        q = (col(lab, 'fv', 1, 0) / col(lab, 'fh', 1, 0)) / (col('f11', 'fv', 1, 0) / col('f11', 'fh', 1, 0))
        table('%s v/h power over f/11 v/h, B2' % lab, q)
        table('%s radial/tangential over f/11' % lab, np.where(vert_radial, q, 1 / q))
    # quadrant medians of the f/5.6 : f/8 ratio (decentring shows as a left-right or up-down gradient)
    for name, m in (('top-left', (yc < 0) & (xc < 0)), ('bottom-left', (yc >= 0) & (xc < 0)), ('top-right', (yc < 0) & (xc >= 0)), ('bottom-right', (yc >= 0) & (xc >= 0))):
        if m.sum() >= 5:
            v = col('f56a', 'f', 1, 0)[m] / col('f8', 'f', 1, 0)[m]
            d = (col('f56a', 'f', 1, 1) - col('f8', 'f', 1, 1))[m]
            print('%-13s tiles %3d  f/5.6:f/8 B2 %.3f   z0 shift %+.1f' % (name, m.sum(), np.median(v), np.median(d)))
            res['quad_' + name] = (int(m.sum()), float(np.median(v)), float(np.median(d)))
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
