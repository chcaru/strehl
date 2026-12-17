"""Lane c4-pair: the tables for one set of three renders, from c4an.py's saved pairs.

    python -I c4rep.py <set name> <A> <B> <C> [<Y2>]

A: the f/8 arm (G1), B: the f/7.1 arm (G2), C: the null (G3, f/8). Needs the pairs (C, A), (C, B), (B, A), (B, C),
(A, B), (A, C) from `c4an.py pair`. Optional Y2: a planted arm made from A (a blur, the unsharp mask, the noise), read
as g(Y2 : A | C) and g(Y2 : A | B) with its own noise, beside the real arms.

Per class (detail, glint, the three brightness thirds of detail): for bands B1-B3
- g(B : A | C)   f/7.1 over f/8 through the repeat;
- g(C : A | B)   the null, the repeat over f/8 through f/7.1;
- g(B : C | A)   f/7.1 over the repeat through f/8;
median of per-tile ratios with a 5-95 % block bootstrap (512 px blocks, 400 draws), the ratio of sums, the 10th and
1st percentiles (the tail). Noise: B3 and B4 power on flat tiles (flat-dim, -mid, -bright, ground), median of the
arm's own tiles over A's. Q (detail at equal noise) per band: g^2 x N_Y / N_X with N from a log-log fit of each arm's
flat-tile noise against level, read at each detail tile's level. Phase: g(B : A | C) and the null by where the tile's
surface lies between the arm's own planes (its own depth map, fractional plane index mod 1, quarters).
Writes results/report-<set>.json and prints the tables.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4an  # noqa: E402
import numpy as np  # noqa: E402
import tifffile  # noqa: E402

AN = c4an.AN
RES = HERE.parent / 'results'
CLASSES = ('detail', 'glint', 'dim', 'middle', 'bright')
FLATS = ('flat_dim', 'flat_mid', 'flat_bright', 'ground')
rng = np.random.default_rng(1216)


def P(Z, X):
    return np.load(AN / 'pairs' / ('%s__%s.npz' % (Z, X)))


def boot(v, blk, n=400):
    ok = np.isfinite(v)
    v, blk = v[ok], blk[ok]
    ub = np.unique(blk)
    idx = {b: np.nonzero(blk == b)[0] for b in ub}
    meds = []
    for _ in range(n):
        pick = rng.choice(ub, len(ub))
        meds.append(np.median(v[np.concatenate([idx[b] for b in pick])]))
    return [float(np.percentile(meds, 5)), float(np.percentile(meds, 95))]


def own_phase(tag, ys, xs):
    # renders with the restoration off write no depth map: use the product render's of the same capture
    src = tag if (c4an.RENDER / tag / 'result.depth.tif').exists() else 'rig' + tag.replace('rig', '')[:2]
    d = tifffile.imread(str(c4an.RENDER / src / 'result.depth.tif')).astype(np.float64)
    meta = json.loads((c4an.RENDER / src / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    idx, con = d[0], d[1]
    ph = np.full(len(ys), np.nan)
    for i, (y, x) in enumerate(zip(ys, xs)):
        c = idx[y // cell:(y + 64) // cell + 1, x // cell:(x + 64) // cell + 1]
        k = con[y // cell:(y + 64) // cell + 1, x // cell:(x + 64) // cell + 1] > 0
        if k.mean() >= 0.5:
            ph[i] = float(np.median(c[k])) % 1.0
    return ph


def main(setname, A, B, C, Y2=None):
    sel = c4an.load_sel()
    u = c4an.used(sel)
    ys, xs = sel['ys'][u], sel['xs'][u]
    lv = sel['lv'][u]
    cls = {k: sel['c_' + k][u] for k in CLASSES + FLATS}
    blk = (ys // 512) * 100 + xs // 512
    trip = {'f/7.1 over f/8 (B:A|C)': (B, A, C), 'null (C:A|B)': (C, A, B), 'f/7.1 over repeat (B:C|A)': (B, C, A)}
    if Y2:
        trip['plant %s over A (Y2:A|C)' % Y2] = (Y2, A, C)
        trip['plant %s over A (Y2:A|B)' % Y2] = (Y2, A, B)
    rep = dict(set=setname, A=A, B=B, C=C, Y2=Y2, counts={k: int(v.sum()) for k, v in cls.items()}, gain={},
               noise={}, Q={}, phase={}, place={})
    # placement quality
    for Z, X in ((C, A), (C, B), (B, A), (B, C), (A, B), (A, C)):
        j = json.loads((AN / 'pairs' / ('%s__%s.json' % (Z, X))).read_text())
        rep['place']['%s on %s' % (X, Z)] = dict(affine_rms=j['geom']['rms'], scatter=j['field']['scatter_rms'],
                                                  refine_p90=j['refine_p90'])
    print('== %s: A %s, B %s, C %s' % (setname, A, B, C))
    for name, (X, Y, Z) in trip.items():
        px, py = P(Z, X), P(Z, Y)
        rep['gain'][name] = {}
        for k in CLASSES:
            m = cls[k]
            rep['gain'][name][k] = {}
            for b in ('B1', 'B2', 'B3'):
                g = px['C_' + b][m] / py['C_' + b][m]
                rep['gain'][name][k][b] = dict(
                    median=float(np.median(g)), ci=boot(g, blk[m]), ratio_of_sums=float(px['C_' + b][m].sum() /
                                                                                       py['C_' + b][m].sum()),
                    p10=float(np.percentile(g, 10)), p1=float(np.percentile(g, 1)), n=int(m.sum()))
        d = rep['gain'][name]
        print('%-34s ' % name + ' | '.join('%s B2 %.3f [%.3f,%.3f] B3 %.3f p10 %.3f' % (
            k, d[k]['B2']['median'], d[k]['B2']['ci'][0], d[k]['B2']['ci'][1], d[k]['B3']['median'],
            d[k]['B2']['p10']) for k in ('detail', 'glint', 'bright')))
    # noise: each arm's own power on flat tiles (as probe Z it is unshifted)
    own = {A: P(B, A), B: P(A, B), C: P(A, C)}
    ownZ = {A: (P(A, B), 'PZ_'), B: (P(B, A), 'PZ_'), C: (P(C, A), 'PZ_')}
    if Y2:
        ownZ[Y2] = (P(C, Y2), 'PX_')
    for t, (pz, pre) in ownZ.items():
        rep['noise'][t] = {}
        for k in FLATS:
            m = cls[k]
            rep['noise'][t][k] = {b: float(np.median(pz[pre + b][m])) for b in ('B2', 'B3', 'B4')}
    for t in ownZ:
        print('noise %-14s ' % t + ' | '.join('%s B3 %.3f B4 %.3f' % (
            k, rep['noise'][t][k]['B3'] / rep['noise'][A][k]['B3'], rep['noise'][t][k]['B4'] / rep['noise'][A][k]['B4'])
            for k in FLATS) + '   (over %s)' % A)
    # noise model against level, per arm, per band (log-log fit over flat tiles of all three flat classes)
    flat = cls['flat_dim'] | cls['flat_mid'] | cls['flat_bright']
    model = {}
    for t, (pz, pre) in ownZ.items():
        model[t] = {}
        for b in ('B1', 'B2', 'B3'):
            yv = np.log(pz[pre + b][flat])
            xv = np.log(lv[flat])
            model[t][b] = np.polyfit(xv, yv, 1)
    for name, (X, Y, Z) in trip.items():
        px, py = P(Z, X), P(Z, Y)
        rep['Q'][name] = {}
        for k in CLASSES:
            m = cls[k]
            rep['Q'][name][k] = {}
            for b in ('B1', 'B2', 'B3'):
                g = px['C_' + b][m] / py['C_' + b][m]
                nx = np.exp(np.polyval(model[X][b], np.log(lv[m])))
                ny = np.exp(np.polyval(model[Y][b], np.log(lv[m])))
                q = np.sign(g) * g ** 2 * ny / nx
                rep['Q'][name][k][b] = dict(median=float(np.median(q)), ci=boot(q, blk[m]),
                                            noise_ratio=float(np.median(nx / ny)))
        d = rep['Q'][name]
        print('Q %-32s ' % name + ' | '.join('%s B2 %.3f [%.3f,%.3f] B3 %.3f (N %.3f/%.3f)' % (
            k, d[k]['B2']['median'], d[k]['B2']['ci'][0], d[k]['B2']['ci'][1], d[k]['B3']['median'],
            d[k]['B2']['noise_ratio'], d[k]['B3']['noise_ratio']) for k in ('detail', 'bright')))
    # Detail at equal noise on the detail tiles themselves (no flat tiles): with three captures of one scene, the
    # coherent power of X is S_X = C(X,Y) C(X,Z) / C(Y,Z) (each C a sum over the band), the rest of its power
    # N_X = P_X - S_X is what X shares with neither (noise, misplacement, real differences such as focus), and
    # SNR_X = S_X / N_X. A linear filter on X scales S_X and N_X alike: sharpening cannot raise SNR. Fooled DOWN
    # for an arm whose detail the other two do not carry (it counts as N), and by misplacement.
    pr = {}
    for Z in (A, B, C):
        for X in (A, B, C):
            if X != Z:
                pr[(Z, X)] = P(Z, X)
    rep['snr'] = {}
    for k in CLASSES:
        m = cls[k]
        rep['snr'][k] = {}
        for b in ('B1', 'B2', 'B3'):
            out = {}
            for X, Y, Z in ((A, B, C), (B, A, C), (C, A, B)):
                cxy, cxz = pr[(X, Y)]['C_' + b][m], pr[(X, Z)]['C_' + b][m]
                cyz = pr[(Y, Z)]['C_' + b][m]
                px = pr[(X, Y)]['PZ_' + b][m]
                s_sum = cxy.sum() * cxz.sum() / cyz.sum()
                out[X] = dict(S_over_P_sum=float(s_sum / px.sum()), snr_sum=float(s_sum / (px.sum() - s_sum)))
                sx = cxy * cxz / cyz
                out[X]['S_over_P_median'] = float(np.median(sx / px))
            rep['snr'][k][b] = out
        print('SNR %-8s ' % k + ' | '.join('%s S/P %s' % (b, ' '.join('%s %.3f' % (t[:6], rep['snr'][k][b][t]['S_over_P_sum'])
                                                                       for t in (A, B, C))) for b in ('B2', 'B3')))
    # by where in the run the tile's plane was taken (G1's depth: plane = (focus - 24175) / 8 + 1)
    foc = sel['foc'][u]
    rep['by_plane'] = {}
    for lo, hi in ((24223, 24271), (24271, 24319), (24319, 24368)):
        m = cls['detail'] & (foc >= lo) & (foc < hi)
        row = {}
        for name, (X, Y, Z) in list(trip.items())[:3]:
            px, py = P(Z, X), P(Z, Y)
            row[name] = dict(B2=float(np.median(px['C_B2'][m] / py['C_B2'][m])),
                             B3=float(np.median(px['C_B3'][m] / py['C_B3'][m])), n=int(m.sum()))
        rep['by_plane']['%d-%d (planes %d-%d)' % (lo, hi, (lo - 24175) // 8 + 1, (hi - 1 - 24175) // 8 + 1)] = row
        print('planes %d-%d ' % ((lo - 24175) // 8 + 1, (hi - 1 - 24175) // 8 + 1) + ' | '.join(
            '%s B2 %.3f B3 %.3f' % (nm[:14], r['B2'], r['B3']) for nm, r in row.items()))
    # phase between the arm's own planes
    for name, (X, Y, Z) in list(trip.items())[:2]:
        px, py = P(Z, X), P(Z, Y)
        m = cls['detail']
        ph = own_phase(X, ys[m], xs[m])
        g = px['C_B2'][m] / py['C_B2'][m]
        g3 = px['C_B3'][m] / py['C_B3'][m]
        rows = []
        dist = np.minimum(ph, 1.0 - ph)   # distance to the nearest own plane, in steps (0 at a plane, 0.5 midway)
        for q0 in (0.0, 0.125, 0.25, 0.375):
            mm = np.isfinite(dist) & (dist >= q0) & (dist < q0 + 0.125 + (1e-9 if q0 == 0.375 else 0))
            rows.append(dict(quarter=q0, n=int(mm.sum()), B2=float(np.median(g[mm])), B3=float(np.median(g3[mm])),
                             B2_p10=float(np.percentile(g[mm], 10))))
        rep['phase'][name] = dict(own_depth_of=X, rows=rows)
        print('phase %-28s ' % name + ' | '.join('q%.2f n %d B2 %.3f B3 %.3f p10 %.3f' % (
            r['quarter'], r['n'], r['B2'], r['B3'], r['B2_p10']) for r in rows))
    RES.mkdir(parents=True, exist_ok=True)
    (RES / ('report-%s.json' % setname)).write_text(json.dumps(rep, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
