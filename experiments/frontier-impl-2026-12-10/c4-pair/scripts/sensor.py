"""Lane c4-pair: the optics nearly alone. Two adjacent planes per arm (8 RAWs, base exposure only, restoration off),
read only on detail tiles whose G1 focus lies within 12 units of the pair's middle (well inside the depth of field
the calibration measured, 57.5 units at f/8).

    python -I sensor.py <plane> [<plane> ...]      needs c4an pairs among G1p<plane>, G2p<plane>, G3p<plane>

Gains through the probe as c4rep.py: g(G2 : G1 | G3), the null g(G3 : G1 | G2), g(G2 : G3 | G1); medians of per-tile
ratios with a 5-95 % block bootstrap, and the ratio of sums. Writes results/sensor.json.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4an  # noqa: E402
import c4rep  # noqa: E402
import numpy as np  # noqa: E402


def main(planes):
    sel = c4an.load_sel()
    u = c4an.used(sel)
    foc = sel['foc'][u]
    det = (sel['c_detail'] | sel['c_glint'])[u]
    ys, xs = sel['ys'][u], sel['xs'][u]
    blk = (ys // 512) * 100 + xs // 512
    out = []
    for p in planes:
        p = int(p)
        mid = 24175 + 8 * (p - 1) + 4
        m = det & np.isfinite(foc) & (np.abs(foc - mid) <= 12)
        A, B, C = 'G1p%d' % p, 'G2p%d' % p, 'G3p%d' % p
        row = dict(planes=[p, p + 1], focus_mid=mid, n=int(m.sum()))
        for name, (X, Y, Z) in (('f/7.1 over f/8', (B, A, C)), ('null', (C, A, B)), ('f/7.1 over repeat', (B, C, A))):
            px, py = c4rep.P(Z, X), c4rep.P(Z, Y)
            row[name] = {}
            for b in ('B1', 'B2', 'B3'):
                g = px['C_' + b][m] / py['C_' + b][m]
                row[name][b] = dict(median=float(np.median(g)), ci=c4rep.boot(g, blk[m]),
                                    ratio_of_sums=float(px['C_' + b][m].sum() / py['C_' + b][m].sum()))
        out.append(row)
        print('planes %d-%d n %d ' % (p, p + 1, row['n']) + ' | '.join('%s B2 %.3f [%.3f,%.3f] B3 %.3f' % (
            nm, row[nm]['B2']['median'], row[nm]['B2']['ci'][0], row[nm]['B2']['ci'][1], row[nm]['B3']['median'])
            for nm in ('f/7.1 over f/8', 'null', 'f/7.1 over repeat')))
    (HERE.parent / 'results' / 'sensor.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
