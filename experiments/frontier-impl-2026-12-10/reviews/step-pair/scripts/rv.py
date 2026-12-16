"""Review step-pair: the review's own measures on the night-7 masters, built on the lane's an.py (copied unchanged).

    python -I rv.py links                      hard links of every master into the read dir (no copy, no write)
    python -I rv.py lane                       the lane's selection and pairs, re-run (reproduction)
    python -I rv.py select                     the review's selection (rules below, fixed before any pair is read)
    python -I rv.py pair <R> <X> [<X> ...]     per-tile B1-B3 transfer T, correlation rho, power ratio P
    python -I rv.py report <R> <X> [...]       the tables

THE REVIEW'S SELECTION (written 2026-12-16 before any pair was read; the two amendments below were made before any pair, in this order):
- positions, tile size, window, bands and the level-dependent power floor: the lane's (64 px on a 32 px grid);
- focus: F1's AND F2's depth maps both measured and agreeing within 8 units (one fine step), after removing the
  smooth offset between them (median of F2 - F1 in 48-unit bins of F1's focus, interpolated); focus = F1's (the
  reference whose nominal planes the arms share). Amendment 1, still before any pair was read: depth.py found
  F2's depth reading 0.6 to 13 units above F1's, falling through the band (C1 and P the same shape), so a plain
  8-unit agreement would have dropped most early-band tiles for a drift, not for an unreliable depth;
- detail: subject (mean level over 0.05 x F1's 99th-percentile tile level, the lane's subject rule), B2 power over
  100 x the floor in F1 AND in F2, focus 48 units or more inside the band (24 071 to 24 455). No dark-key rule;
- brightness: each tile's brightest green sample, averaged over F1 and F2; terciles over the detail tiles, glint
  tiles (the brightest 5 %) INCLUDED in the bright third and also reported alone;
- far: subject tiles whose focus reads at the band's last plane in both (24 499 or more) with B2 power over 10 x
  the floor in F1: the subject past the band, drawn from the same last plane (24 503) in every full-band arm.
  Amendment 2, before any pair was read: that rule found 0 tiles, because the depth maps leave a tile unmeasured
  (filled) where no plane is in focus. Far is now: subject tiles with no measured depth in F1 or F2 and B2 power over
  10 x the floor in F1 (the far half of the weevil, plus any textureless subject);
- window: detail tiles (same rules) with focus 24 263 to 24 327 (48 units inside the windows 24 215 to 24 375),
  and window-far tiles: focus 24 399 or more (past the windows' last plane, 24 375 or 24 371); window-near tiles:
  focus 24 191 or less (before the windows' common first plane, 24 215; added before the first selection ran, because
  the windows' last planes differ by 4 units between step 8 and step 12 and their first planes do not).
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/review-step-pair')
READ = SCR / 'm'
os.environ['STEP_PAIR_RENDER'] = str(READ)
os.environ['STEP_PAIR_AN'] = str(SCR / 'an-lane')
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import tifffile  # noqa: E402

import an  # noqa: E402

RIG = pathlib.Path('C:/strehl-scratch/impl/rig-night7/render/out')
MINE = SCR / 'render'
AN = SCR / 'an'
START, END = 24023, 24503
MARGIN = 48
STEPS = {'F1': 8, 'F2': 8, 'C1': 12, 'P': 12, 'F1k3': 24, 'F1k4-fit': 32, 'F1k4g2-fit': 32}


def links():
    READ.mkdir(parents=True, exist_ok=True)
    srcs = {t: RIG / t for t in ('F1', 'C1', 'F2', 'P')}
    for d in MINE.iterdir():
        if (d / 'master.tiff').exists():
            srcs[d.name] = d
    for t, d in srcs.items():
        o = READ / t
        o.mkdir(exist_ok=True)
        for n in ('master.tiff', 'result.depth.tif', 'result.depth.json'):
            if (d / n).exists() and not (o / n).exists():
                os.link(d / n, o / n)
    print(sorted(srcs))


def per_image(tag, ys, xs):
    g = an.green(tag)
    F = an.spectra(g, ys, xs)
    P2 = an.bandpow(F, 'B2')
    del F
    lv = np.array([max(float(g[y:y + an.S, x:x + an.S].mean()), 1e-7) for y, x in zip(ys, xs)])
    mx = np.array([float(g[y:y + an.S, x:x + an.S].max()) for y, x in zip(ys, xs)])
    edges = np.quantile(np.log(lv), np.linspace(0, 1, 21))
    b = np.clip(np.searchsorted(edges, np.log(lv)) - 1, 0, 19)
    cen = np.array([np.log(lv[b == k]).mean() if np.any(b == k) else np.nan for k in range(20)])
    flo = np.array([np.percentile(P2[b == k], 10) if np.any(b == k) else np.nan for k in range(20)])
    ok = np.isfinite(cen) & np.isfinite(flo)
    floor = np.exp(np.interp(np.log(lv), cen[ok], np.log(flo[ok])))
    d = tifffile.imread(str(READ / tag / 'result.depth.tif')).astype(np.float64)
    meta = json.loads((READ / tag / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    idx, con = d[0], d[1]
    foc = np.full(len(ys), np.nan)
    for i, (y, x) in enumerate(zip(ys, xs)):
        c = idx[y // cell:(y + an.S) // cell + 1, x // cell:(x + an.S) // cell + 1]
        k = con[y // cell:(y + an.S) // cell + 1, x // cell:(x + an.S) // cell + 1] > 0
        if k.mean() >= 0.5:
            foc[i] = START + 8 * float(np.median(c[k]))
    return dict(P2=P2, lv=lv, mx=mx, floor=floor, foc=foc)


def select():
    AN.mkdir(parents=True, exist_ok=True)
    H, W = 6336, 9504
    ys, xs = np.meshgrid(np.arange(an.EDGE, H - an.S - an.EDGE + 1, an.G),
                         np.arange(an.EDGE, W - an.S - an.EDGE + 1, an.G), indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()
    a, b = per_image('F1', ys, xs), per_image('F2', ys, xs)
    top = np.percentile(a['lv'], 99)
    subject = a['lv'] > 0.05 * top
    both = np.isfinite(a['foc']) & np.isfinite(b['foc']) & subject
    dif = b['foc'] - a['foc']
    cen, med = [], []
    for lo in np.arange(START, END, 48):
        s = both & (a['foc'] >= lo) & (a['foc'] < lo + 48)
        if s.sum() > 50:
            cen.append(lo + 24)
            med.append(float(np.median(dif[s])))
    off = np.interp(a['foc'], cen, med)
    agree = both & (np.abs(dif - off) <= 8)
    foc = np.where(agree, a['foc'], np.nan)
    print('F2 - F1 depth offset by bin:', list(zip(cen, np.round(med, 1))))
    rich = (a['P2'] > 100 * a['floor']) & (b['P2'] > 100 * b['floor']) & subject & agree
    detail = rich & (foc >= START + MARGIN) & (foc <= END - MARGIN)
    mx = (a['mx'] + b['mx']) / 2
    t1, t2 = np.percentile(mx[detail], [100 / 3, 200 / 3])
    gthr = np.percentile(mx[detail], 95)
    far = subject & ~np.isfinite(a['foc']) & ~np.isfinite(b['foc']) & (a['P2'] > 10 * a['floor'])
    win = rich & (foc >= 24263) & (foc <= 24327)
    wfar = subject & agree & (foc >= 24399) & (a['P2'] > 10 * a['floor'])
    wnear = subject & agree & (foc <= 24191) & (a['P2'] > 10 * a['floor'])
    np.savez(AN / 'select.npz', ys=ys, xs=xs, foc=foc, focF1=a['foc'], focF2=b['foc'], mx=mx, lvF1=a['lv'],
             detail=detail, far=far, win=win, wfar=wfar, wnear=wnear, subject=subject, agree=agree, t1=t1, t2=t2, gthr=gthr,
             P2F1=a['P2'], floorF1=a['floor'])
    rec = dict(positions=int(len(ys)), subject=int(subject.sum()), agree=int(agree.sum()),
               detail=int(detail.sum()), far=int(far.sum()), win=int(win.sum()), wfar=int(wfar.sum()), wnear=int(wnear.sum()),
               terciles=[float(t1), float(t2)], glint_threshold=float(gthr),
               detail_focus_p0_p50_p100=np.percentile(foc[detail], [0, 50, 100]).round(1).tolist())
    (AN / 'select.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec))


def load_sel():
    z = np.load(AN / 'select.npz')
    return {k: z[k] for k in z.files}


def pair(R, Xs):
    sel = load_sel()
    use = sel['detail'] | sel['far'] | sel['win'] | sel['wfar'] | sel['wnear']
    ys, xs = sel['ys'][use], sel['xs'][use]
    est = (sel['detail'] | sel['far'] | sel['win'])[use]
    Rimg = an.green(R)
    FW = an.spectra(Rimg, ys, xs)
    k = sel['detail']
    box = (max(0, int(sel['ys'][k].min()) - 256), int(sel['ys'][k].max()) + an.S + 256,
           max(0, int(sel['xs'][k].min()) - 256), int(sel['xs'][k].max()) + an.S + 256)
    (AN / 'pairs').mkdir(exist_ok=True)
    for X in Xs:
        Ximg = an.green(X)
        gm = an.geom(Rimg, Ximg, box)
        field = an.local_field(Rimg, Ximg, gm, ys, xs, est)
        FXf = an.cut(Ximg, gm, ys, xs, field[:2])
        ry, rx = an.refine(FW, FXf)
        FXl = FXf * np.exp(2j * np.pi * (an.FY[None] * ry[:, None, None] + an.FX[None] * rx[:, None, None])).astype(
            np.complex64)
        tf, tl = an.transfer(FW, FXf), an.transfer(FW, FXl)
        np.savez(AN / 'pairs' / ('%s__%s.npz' % (R, X)), use=use, ry=ry, rx=rx,
                 **{k: v.astype(np.float32) for k, v in tl.items()},
                 **{'fld_' + k: v.astype(np.float32) for k, v in tf.items()})
        (AN / 'pairs' / ('%s__%s.json' % (R, X))).write_text(json.dumps(dict(geom=gm, field=field[2])) + '\n')
        print('%s vs %s geom rms %.3f field scatter %.3f' % (X, R, gm['rms'], field[2]['scatter_rms']), flush=True)
        del Ximg, FXf, FXl


def q(v, p):
    v = v[np.isfinite(v)]
    return float(np.percentile(v, p)) if len(v) else float('nan')


def report(R, Xs):
    sel = load_sel()
    out = []
    for X in Xs:
        z = np.load(AN / 'pairs' / ('%s__%s.npz' % (R, X)))
        use = z['use']
        cls = {k: sel[k][use] for k in ('detail', 'far', 'win', 'wfar', 'wnear')}
        mx, foc = sel['mx'][use], sel['foc'][use]
        T2, R2, T3, P2 = z['TB2'], z['RB2'], z['TB3'], z['PB2']
        d, f = cls['detail'], cls['far']
        row = dict(R=R, X=X, n=int(d.sum()), nfar=int(f.sum()),
                   T2=q(T2[d], 50), T2p10=q(T2[d], 10), R2=q(R2[d], 50), R2p10=q(R2[d], 10), T3=q(T3[d], 50),
                   P2=q(P2[d], 50), T2far=q(T2[f], 50), T3far=q(T3[f], 50))
        row['T2ratio'] = row['T2'] / row['T2far']
        row['T3ratio'] = row['T3'] / row['T3far']
        terc = [d & (mx < sel['t1']), d & (mx >= sel['t1']) & (mx < sel['t2']), d & (mx >= sel['t2'])]
        row['R2p10_terc'] = [q(R2[m], 10) for m in terc]
        row['R2p50_terc'] = [q(R2[m], 50) for m in terc]
        row['T2_terc'] = [q(T2[m], 50) for m in terc]
        g = d & (mx >= sel['gthr'])
        row['glint'] = dict(n=int(g.sum()), R2=q(R2[g], 50), R2p10=q(R2[g], 10), T2=q(T2[g], 50))
        fr = z['fld_RB2']
        row['R2p10_terc_fieldonly'] = [q(fr[m], 10) for m in terc]
        sh = np.hypot(z['ry'], z['rx'])
        row['refine_p90_terc'] = [q(sh[m], 90) for m in terc]
        w, wf = cls['win'], cls['wfar']
        if w.sum():
            wn = cls['wnear']
            row['win'] = dict(n=int(w.sum()), nfar=int(wf.sum()), nnear=int(wn.sum()), T2=q(T2[w], 50),
                              T2far=q(T2[wf], 50), T2near=q(T2[wn], 50), T3near=q(T3[wn], 50),
                              R2=q(R2[w], 50), R2p10=q(R2[w], 10), T3=q(T3[w], 50), T3far=q(T3[wf], 50),
                              R2p10_terc=[q(R2[w & t], 10) for t in (
                                  mx < sel['t1'], (mx >= sel['t1']) & (mx < sel['t2']), mx >= sel['t2'])])
        st = STEPS.get(X)
        if st and st > 8:
            dist = np.abs(((foc - START) + st / 2) % st - st / 2)
            edges = np.linspace(0, st / 2, 5)
            row['phase'] = [dict(lo=float(edges[i]), hi=float(edges[i + 1]),
                                 n=int((d & (dist >= edges[i]) & (dist < edges[i + 1] + 1e-9)).sum()),
                                 T2=q(T2[d & (dist >= edges[i]) & (dist < edges[i + 1] + 1e-9)], 50))
                            for i in range(4)]
        out.append(row)
        print(json.dumps(row))
    with open(AN / 'report.jsonl', 'a', encoding='utf-8') as fh:
        for r in out:
            fh.write(json.dumps(r) + '\n')


def lane():
    an.select('F1')
    an.pair('F1', ['F2', 'C1', 'P'])
    z = np.load(SCR / 'an-lane' / 'select.npz')
    det = z['kept'] & ~z['glint']
    use = z['kept'] | z['flat'] | z['beyond']
    for X in ('F2', 'C1', 'P'):
        p = np.load(SCR / 'an-lane' / 'pairs' / ('F1__%s.npz' % X))
        mx = z['mx'][use]
        d = det[use]
        t = np.percentile(mx[d], [100 / 3, 200 / 3])
        terc = [d & (mx < t[0]), d & (mx >= t[0]) & (mx < t[1]), d & (mx >= t[1])]
        print('lane rule F1__%s rho2 p10 by brightness tercile: %s | T2 median %s' % (
            X, ' '.join('%.3f' % np.percentile(p['RB2'][m], 10) for m in terc),
            ' '.join('%.3f' % np.median(p['TB2'][m]) for m in terc)), flush=True)


def boot(R, X1, X2, cls='detail', key='TB2', nb=1000):
    """Paired block bootstrap (512 px blocks, the same draw for both pairs) of median(X2) - median(X1), and each
    median's 5-95 % interval: the sampling error of a tile-set median, not the capture-to-capture spread."""
    sel = load_sel()
    za = np.load(AN / 'pairs' / ('%s__%s.npz' % (R, X1)))
    zb = np.load(AN / 'pairs' / ('%s__%s.npz' % (R, X2)))
    use = za['use']
    assert (use == zb['use']).all()
    m = sel[cls][use]
    ys, xs = sel['ys'][use][m], sel['xs'][use][m]
    blk = (ys // 512) * 100 + xs // 512
    ub, inv = np.unique(blk, return_inverse=True)
    a, b = za[key][m], zb[key][m]
    rng = np.random.default_rng(7)
    ma, mb, dd = [], [], []
    members = [np.nonzero(inv == k)[0] for k in range(len(ub))]
    for _ in range(nb):
        pick = np.concatenate([members[k] for k in rng.integers(0, len(ub), len(ub))])
        x, y = np.median(a[pick]), np.median(b[pick])
        ma.append(x)
        mb.append(y)
        dd.append(y - x)
    r = dict(R=R, X1=X1, X2=X2, cls=cls, key=key, n=int(m.sum()), blocks=int(len(ub)),
             m1=float(np.median(a)), m1_5_95=np.percentile(ma, [5, 95]).round(4).tolist(),
             m2=float(np.median(b)), m2_5_95=np.percentile(mb, [5, 95]).round(4).tolist(),
             diff=float(np.median(b) - np.median(a)), diff_5_95=np.percentile(dd, [5, 95]).round(4).tolist())
    print(json.dumps(r))
    with open(AN / 'boot.jsonl', 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(r) + '\n')


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'links':
        links()
    elif c == 'lane':
        lane()
    elif c == 'select':
        select()
    elif c == 'pair':
        pair(sys.argv[2], sys.argv[3:])
    elif c == 'boot':
        boot(*sys.argv[2:])
    elif c == 'report':
        report(sys.argv[2], sys.argv[3:])
    else:
        raise SystemExit(__doc__)
