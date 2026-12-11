"""Lane pair: the rendered pair per tile against depth, and the places for the crops.

  python depthtiles.py <out.json> <A1> <A2> <B1> <B2> [nullA1 nullA2 nullB1 nullB2]

For every in-span tile (tiles.json): its through-focus peak z* (the fine arm's reductions B5 and B6, band B1 and B2 of
one member's lattices, a Gaussian through the three planes around the maximum, averaged), the distance d from z* to the
coarse arm's nearest plane (the recorded member focus of B7 and B2) and to the fine arm's nearest plane; and per ring the
arm measures of masters.py per tile: detail amplitude sqrt(C_B / C_A), noise N_B / N_A, detail over noise. Binned by d.
The null (the same with the 1 s arm on both sides) is binned by the same d, so a trend the null also shows is not the
step's.
"""
import json
import pathlib
import sys

import numpy as np

import masters as ms
import photons as ph


def zstar(tiles):
    fa = [ph.load('B5'), ph.load('B6')]
    fb = [ph.load('B7'), ph.load('B2')]
    zb = np.unique(np.round(np.concatenate([b['pos'] for b in fb])))
    za = np.unique(np.round(np.concatenate([a['pos'] for a in fa])))
    out = []
    for t in tiles:
        ty, tx = t['y'] // ms.T, t['x'] // ms.T
        zs, sg = [], []
        for k in (0, 1):
            for a in fa:
                z, h, s = ph.gpeak(a['pos'], a['S'][:, ty, tx, k])
                if np.isfinite(z):
                    zs.append(z)
                    sg.append(s)
        if not zs:
            out.append((np.nan, np.nan, np.nan, np.nan))
            continue
        z = float(np.mean(zs))
        out.append((z, float(np.min(np.abs(zb - z))), float(np.min(np.abs(za - z))), float(np.median(sg))))
    return np.array(out)


def per_tile(A, B):
    NA, CA, _, _ = ms.pair_terms(*A)
    NB, CB, _, _ = ms.pair_terms(*B)
    s = ms.chsum
    return s(CA), s(CB), s(NA), s(NB)


def pooled_amp(CA, CB, idx, r, boot=2000, seed=4):
    """sqrt(sum C_B / sum C_A) over the tiles idx, ring r, with a bootstrap over tiles."""
    rng = np.random.default_rng(seed)
    ca = CA[idx, r].sum()
    v = float(np.sqrt(max(CB[idx, r].sum(), 0) / ca)) if ca > 0 else float('nan')
    j = rng.choice(idx, (boot, len(idx)))
    with np.errstate(all='ignore'):
        bs = np.sqrt(np.clip(CB[j, r].sum(1), 0, None) / CA[j, r].sum(1))
    return [v, float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))], bs


def main(out, *tags):
    sel = json.loads((ms.TIL / 'tiles.json').read_text())
    tiles = sel['tiles']
    span = np.array([t['in_span'] for t in tiles])
    Z = zstar(tiles)
    res = dict(tags=list(tags), bins={}, far_over_near={})
    arms = [('pair', tags[0:2], tags[2:4])]
    if len(tags) >= 8:
        arms.append(('null', tags[4:6], tags[6:8]))
    m = span & np.isfinite(Z[:, 1])
    d = Z[:, 1]
    sig = np.nanmedian(Z[m, 3])
    # predicted amplitude for a tile d from the nearest plane, from the measured through-focus width (power sigma)
    pred = np.exp(-d ** 2 / (4 * Z[:, 3] ** 2))
    near, far = np.nonzero(m & (d < 5))[0], np.nonzero(m & (d >= 5))[0]
    res['sigma_power_median'] = float(sig)
    res['predicted_far_over_near'] = float(np.median(pred[far]) / np.median(pred[near]))
    print('in-span tiles %d (near %d, far %d); through-focus sigma (power, bands B1/B2 of the lattices) median %.1f units;'
          ' predicted amplitude at the far tiles over the near ones %.3f' % (m.sum(), len(near), len(far), sig,
                                                                            res['predicted_far_over_near']))
    for name, A, B in arms:
        CA, CB, NA, NB = per_tile(A, B)
        print('%s: B=%s over A=%s' % (name, B, A))
        bins = []
        for lo, hi in ((0, 2.5), (2.5, 5), (5, 7.5), (7.5, 10.01)):
            k = np.nonzero(m & (d >= lo) & (d < hi))[0]
            row = dict(d=[lo, hi], n=int(len(k)))
            if len(k) >= 3:
                row['amp'] = [pooled_amp(CA, CB, k, r)[0] for r in range(4)]
                print('  d %4.1f-%4.1f n %3d  pooled amp %s' % (lo, hi, len(k), '  '.join(ms.fmt(v) for v in row['amp'])))
            bins.append(row)
        res['bins'][name] = bins
        fn = []
        for r in range(4):
            a_far, bf = pooled_amp(CA, CB, far, r)
            a_near, bn = pooled_amp(CA, CB, near, r)
            ratio = bf / np.maximum(bn, 1e-9)
            fn.append([a_far[0] / a_near[0] if a_near[0] > 0 else float('nan'),
                       float(np.nanpercentile(ratio, 2.5)), float(np.nanpercentile(ratio, 97.5))])
        res['far_over_near'][name] = fn
        print('  far (d >= 5) over near (d < 5), pooled amplitude ratio B/A: %s' % '  '.join(ms.fmt(v) for v in fn))
    res['tiles'] = [dict(y=t['y'], x=t['x'], z=float(Z[i, 0]), d_coarse=float(Z[i, 1]), d_fine=float(Z[i, 2]),
                         sigma=float(Z[i, 3]), in_span=bool(t['in_span'])) for i, t in enumerate(tiles) if t['in_span']]
    pathlib.Path(out).write_text(json.dumps(res, indent=0) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], *sys.argv[2:])
