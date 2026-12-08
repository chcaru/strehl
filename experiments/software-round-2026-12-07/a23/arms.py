"""A23 / A24: how well does each placement model predict where a held-out glint lands?

  python arms.py <out.json> <glints.npz> ...

Inputs are glints.py's centroids. Within a short group (A23), member k's displacement against
member 1 at glint i is d = c_k - c_1 (px, y and x). Arms, each fitted on training glints and scored on
held-out glints of the same member pair:

  T      translation (median of the training glints): what the engine places a short member with
         today (rebuilt highlight groups by their whole-frame fit; the fusion's `measure_shift`).
  A      free affine field over (x, y): the exposure-ladder record's diagnostic
         `STREHL_HIGHLIGHT_REBUILD_FIELDS=measure` (there measured on 4 x 3 tiles; here on the glints).
  L      a straight line in row only (the "local slope", unbounded).
  R      translation plus a smooth function of the row only, bounded: a Gaussian-process posterior
         mean with prior amplitude SIGMA_F px rms and length scale ELL frame heights (one cycle per
         readout), on 64 row bins. Far from glints it returns to the translation.
Controls (each can fail):
  C      R's model along the column instead of the row. Readout time does not run along a column,
         so C must not beat T by more than noise. If it does, R's gain is not time.
  P      placebo: R fitted with the training glints' rows shuffled. Must not beat T.
  plant  a known row-wise displacement PLANT_PX * sin(2 pi y + phi) is added to d_y of every glint
         (train and test); R must hold its score (and recover the plant) while T loses about
         PLANT_PX / sqrt(2) in quadrature.
Cross-validation: random 5-fold over glints, and blocked by 8 row bands (contiguous rows held out:
tests what each model does where it has no glints nearby). Score: rms of held-out residuals per
axis, pooled over member pairs; and per group the mean squared improvement against T, with a
bootstrap over groups. "Consumed" restricts the score to glints where the base partner's member 1
is clipped (where the fusion replaces the base with the companion).

A24: the companion's member 1 against its base partner's member 1 at glints unclipped in the base:
D = c_base - c_1. Arms: T; Rpair (R fitted to the pair's own glints); G, the group's own prediction
with no pair data but the translation: a long base exposure averages the motion, so the base sits
at the group's mean trace and D's row part is (1/4) sum_k f_k(y), f_k the R fit of member k
against member 1 (all of the group's glints). Ladders: the shorter rung's member 1 against the
longer rung's (T against Rpair).
"""
import json
import sys

import numpy as np

SIGMA_F = 0.10   # px rms, the fast motion's measured amplitude (survey 2, section 3.2)
ELL = 0.15       # frame heights: a sinusoid of one cycle per frame height decorrelates over ~1/(2 pi)
BINS = 64
PLANT_PX = 0.10
rng = np.random.default_rng(23)


def gp_fit(pos, r, sigma_n, sigma_f=SIGMA_F, ell=ELL):
    """r (n,) residuals about the translation at positions pos (0..1) -> predictor of the posterior mean."""
    edges = np.linspace(0, 1, BINS + 1)
    idx = np.clip(np.searchsorted(edges, pos, side='right') - 1, 0, BINS - 1)
    cnt = np.bincount(idx, minlength=BINS)
    s = np.bincount(idx, weights=r, minlength=BINS)
    have = cnt > 0
    centre = np.bincount(idx, weights=pos, minlength=BINS)[have] / cnt[have]
    mean = s[have] / cnt[have]
    noise = sigma_n ** 2 / cnt[have]
    K = sigma_f ** 2 * np.exp(-0.5 * (centre[:, None] - centre[None]) ** 2 / ell ** 2)
    alpha = np.linalg.solve(K + np.diag(noise), mean)

    def predict(q):
        k = sigma_f ** 2 * np.exp(-0.5 * (q[:, None] - centre[None]) ** 2 / ell ** 2)
        return k @ alpha
    return predict


def fit(arm, y, x, d, sigma_n):
    """-> predictor (y, x) -> (n, 2)."""
    t = np.median(d, 0)
    if arm == 'T':
        return lambda yy, xx: np.broadcast_to(t, (len(yy), 2))
    if arm in ('A', 'L'):
        A = np.stack([np.ones_like(y), y - 0.5] + ([x - 0.5] if arm == 'A' else []), 1)
        c, *_ = np.linalg.lstsq(A, d, rcond=None)
        return lambda yy, xx: np.stack([np.ones_like(yy), yy - 0.5] + ([xx - 0.5] if arm == 'A' else []), 1) @ c
    if arm in ('R', 'C', 'P'):
        pos = {'R': y, 'C': x, 'P': rng.permutation(y)}[arm]
        f = [gp_fit(pos, d[:, a] - t[a], sigma_n[a]) for a in (0, 1)]
        if arm == 'C':
            return lambda yy, xx: t + np.stack([f[0](xx), f[1](xx)], 1)
        return lambda yy, xx: t + np.stack([f[0](yy), f[1](yy)], 1)
    if arm == 'RC':
        # additive row + column terms (backfitting): if the column adds nothing beyond the row, C's own
        # gain was the glints' layout correlating rows with columns, not time along a column
        gr = [lambda q: 0 * q, lambda q: 0 * q]
        gc = [lambda q: 0 * q, lambda q: 0 * q]
        for _ in range(3):
            res = d - t - np.stack([gc[0](x), gc[1](x)], 1)
            gr = [gp_fit(y, res[:, a], sigma_n[a]) for a in (0, 1)]
            res = d - t - np.stack([gr[0](y), gr[1](y)], 1)
            gc = [gp_fit(x, res[:, a], sigma_n[a]) for a in (0, 1)]
        return lambda yy, xx: t + np.stack([gr[0](yy) + gc[0](xx), gr[1](yy) + gc[1](xx)], 1)
    if arm in ('Q', 'RQ', 'CQ'):
        # a rigid roll between members (survey A10) with the translation; RQ and CQ add R's or C's
        # smooth term, the roll and the term fitted in turn
        def roll_of(yy, xx):
            # displacement per radian of roll, px: dy = theta (x - xc), dx = -theta (y - yc)
            return np.stack([(xx - 0.5) * W_PX, -(yy - 0.5) * H_PX], 1)
        g = [lambda q: 0 * q, lambda q: 0 * q]
        theta, tt = 0.0, t
        for _ in range(3 if arm != 'Q' else 1):
            smooth = np.stack([g[0](y if arm != 'CQ' else x), g[1](y if arm != 'CQ' else x)], 1)
            r = d - smooth
            J = roll_of(y, x)
            rc = r - np.median(r, 0)
            theta = float(np.sum(J * rc) / np.sum(J * J))
            tt = np.median(r - theta * J, 0)
            if arm == 'Q':
                break
            pos = y if arm == 'RQ' else x
            res = d - tt - theta * J
            g = [gp_fit(pos, res[:, a], sigma_n[a]) for a in (0, 1)]
        if arm == 'Q':
            return lambda yy, xx: tt + theta * roll_of(yy, xx)
        sel = (lambda yy, xx: yy) if arm == 'RQ' else (lambda yy, xx: xx)
        return lambda yy, xx: tt + theta * roll_of(yy, xx) + np.stack([g[0](sel(yy, xx)), g[1](sel(yy, xx))], 1)
    raise ValueError(arm)


# the frame's size, px (set per group)
H_PX, W_PX = 6336.0, 9504.0
ARMS = ['T', 'A', 'L', 'R', 'C', 'P', 'Q', 'RQ', 'CQ', 'RC']


def folds(y, kind):
    n = len(y)
    if kind == 'random':
        lab = rng.permutation(n) % 5
    else:
        edges = np.quantile(y, np.linspace(0, 1, 9))
        lab = np.clip(np.searchsorted(edges, y, side='right') - 1, 0, 7)
    return [lab == k for k in np.unique(lab)]


def score_pair(y, x, d, consumed, kind):
    """-> per arm, the held-out squared residuals (n, 2) and the consumed mask."""
    # scatter about the translation, robust (the GP's noise; includes the motion: conservative)
    sigma_n = 1.4826 * np.median(np.abs(d - np.median(d, 0)), 0) + 1e-3
    out = {a: np.full((len(y), 2), np.nan) for a in ARMS}
    for test in folds(y, kind):
        train = ~test
        if train.sum() < 30 or test.sum() < 5:
            continue
        for a in ARMS:
            p = fit(a, y[train], x[train], d[train], sigma_n)
            out[a][test] = (d[test] - p(y[test], x[test])) ** 2
    return out


def clean(d, okm):
    m = okm & np.isfinite(d).all(1)
    med = np.median(d[m], 0)
    mad = 1.4826 * np.median(np.abs(d[m] - med), 0) + 1e-3
    return m & (np.abs(d - med) < np.maximum(5 * mad, 0.3)).all(1) & (np.abs(d - med) < 1.5).all(1)


def groups_of(path):
    z = np.load(path)
    for j in range(int(z['n'])):
        g = {k[4:]: z[k] for k in z.files if k.startswith('%03d_' % j)}
        g['stack'] = path
        yield g


def summarise(res):
    """res: list of (group label, {arm: sq (n,2)}, consumed mask) -> table"""
    out = {}
    for sel in ('all', 'consumed'):
        pooled = {a: [] for a in ARMS}
        per_group = {a: [] for a in ARMS}
        for lab, sq, cons in res:
            m = np.isfinite(sq['T']).all(1) & (cons if sel == 'consumed' else True)
            if m.sum() < 5:
                continue
            for a in ARMS:
                pooled[a].append(sq[a][m])
                per_group[a].append(sq[a][m].sum(1).mean())
        if not pooled['T']:
            continue
        row = {'pairs': len(per_group['T']), 'glints': int(sum(len(v) for v in pooled['T']))}
        base = np.array(per_group['T'])
        for a in ARMS:
            P = np.concatenate(pooled[a])
            g = np.array(per_group[a])
            gain = base - g      # mean squared improvement over T, px^2 (2-D)
            boot = [gain[rng.integers(0, len(gain), len(gain))].mean() for _ in range(2000)]
            row[a] = {'rms_y': round(float(np.sqrt(P[:, 0].mean())), 4), 'rms_x': round(float(np.sqrt(P[:, 1].mean())), 4),
                      'gain_vs_T_px2': round(float(gain.mean()), 5),
                      'gain_ci95': [round(float(v), 5) for v in np.percentile(boot, [2.5, 97.5])],
                      'removed_px': round(float(np.sign(gain.mean()) * np.sqrt(abs(gain.mean()))), 4),
                      'better_pairs': int((gain > 0).sum())}
        out[sel] = row
    return out


def main():
    out_path, paths = sys.argv[1], sys.argv[2:]
    report = {'settings': {'SIGMA_F': SIGMA_F, 'ELL': ELL, 'BINS': BINS, 'PLANT_PX': PLANT_PX}}
    for path in paths:
        tiers = {}
        for g in groups_of(path):
            tiers.setdefault(round(float(g['shutter']), 5), []).append(g)
        for shutter, gs in sorted(tiers.items()):
            key = '%s @ %g s' % (path.split('g-')[-1].replace('.npz', ''), shutter)
            within = {k: [] for k in ('random', 'blocked', 'plant_random', 'plant_blocked')}
            plant_rec = []
            pair = {k: [] for k in ('T', 'Rpair', 'G')}
            ladder = {k: [] for k in ('T', 'Rpair')}
            trace_amp = []
            for g in gs:
                H, W = int(g['H']), int(g['W'])
                global H_PX, W_PX
                H_PX, W_PX = float(H), float(W)
                y_all, x_all = g['iy'] / H, g['ix'] / W
                partners = json.loads(str(g['partners']))
                pclip = np.zeros(len(y_all), bool)
                if 'base' in partners:
                    b = partners.index('base')
                    # the base's window was clipped near the glint: the fusion consumes the companion there
                    pclip = ~g['pok'][b] & (g['ppeak'][b] > 1000)
                fk = []
                for k in (1, 2, 3):
                    d = g['cen'][k] - g['cen'][0]
                    m = clean(d, g['ok'][0] & g['ok'][k])
                    if m.sum() < 60:
                        continue
                    y, x, dd, cons = y_all[m], x_all[m], d[m], pclip[m]
                    for kind in ('random', 'blocked'):
                        within[kind].append((g['ordinal'], score_pair(y, x, dd, cons, kind), cons))
                    phi = rng.uniform(0, 2 * np.pi)
                    plant = np.zeros_like(dd)
                    plant[:, 0] = PLANT_PX * np.sin(2 * np.pi * y + phi)
                    for kind in ('random', 'blocked'):
                        within['plant_' + kind].append((g['ordinal'], score_pair(y, x, dd + plant, cons, kind), cons))
                    # recovered plant: R on all glints with and without it
                    sig = 1.4826 * np.median(np.abs(dd - np.median(dd, 0)), 0) + 1e-3
                    r0 = fit('R', y, x, dd, sig)(y, x)[:, 0]
                    r1 = fit('R', y, x, dd + plant, sig)(y, x)[:, 0]
                    rec = r1 - r0 - np.mean(r1 - r0)
                    pl = plant[:, 0] - plant[:, 0].mean()
                    plant_rec.append((float(np.sqrt(np.mean(pl ** 2))), float(np.sqrt(np.mean(rec ** 2))),
                                      float(np.sum(rec * pl) / np.sum(pl * pl))))
                    # the row trace R reads over the glints' rows (about its mean)
                    rr = fit('R', y, x, dd, sig)(y, x)
                    trace_amp.append(np.sqrt(((rr - rr.mean(0)) ** 2).mean(0)))
                    # for A24's G: f_k over all rows (row-only, about the translation)
                    ff = fit('R', y, x, dd, sig)
                    fk.append(ff)
                # A24: base member 1 against member 1
                if 'base' in partners and len(fk) == 3:
                    b = partners.index('base')
                    D = g['pcen'][b] - g['cen'][0]
                    m = clean(D, g['ok'][0] & g['pok'][b])
                    if m.sum() >= 60:
                        y, x, DD = y_all[m], x_all[m], D[m]
                        sig = 1.4826 * np.median(np.abs(DD - np.median(DD, 0)), 0) + 1e-3
                        grow = lambda yy: sum(f(yy, yy) for f in fk) / 4.0  # noqa: E731
                        sq = {k: np.full((len(y), 2), np.nan) for k in pair}
                        for test in folds(y, 'random'):
                            tr = ~test
                            t = np.median(DD[tr], 0)
                            sq['T'][test] = (DD[test] - t) ** 2
                            sq['Rpair'][test] = (DD[test] - fit('R', y[tr], x[tr], DD[tr], sig)(y[test], x[test])) ** 2
                            gr_tr = grow(y[tr])
                            gr_tr = gr_tr - gr_tr.mean(0)
                            tg = np.median(DD[tr] - gr_tr, 0)
                            gt_ = grow(y[test]) - grow(y[tr]).mean(0)
                            sq['G'][test] = (DD[test] - tg - gt_) ** 2
                        for k in pair:
                            pair[k].append(sq[k])
                if 'longer' in partners:
                    b = partners.index('longer')
                    D = g['pcen'][b] - g['cen'][0]
                    m = clean(D, g['ok'][0] & g['pok'][b])
                    if m.sum() >= 60:
                        y, x, DD = y_all[m], x_all[m], D[m]
                        s = score_pair(y, x, DD, np.zeros(len(y), bool), 'random')
                        ladder['T'].append(s['T'])
                        ladder['Rpair'].append(s['R'])
            entry = {'groups': len(gs)}
            for kind, res in within.items():
                entry['within_' + kind] = summarise(res)
            if plant_rec:
                p = np.array(plant_rec)
                entry['plant_recovery'] = {'planted_rms_px': round(float(p[:, 0].mean()), 4),
                                           'recovered_rms_px': round(float(p[:, 1].mean()), 4),
                                           'regression_slope_median': round(float(np.median(p[:, 2])), 3)}
            if trace_amp:
                entry['R_trace_rms_over_glint_rows_px_median'] = [round(float(v), 4) for v in np.median(trace_amp, 0)]

            def pooled(dct):
                return {k: {'rms_y': round(float(np.sqrt(np.nanmean(np.concatenate(v)[:, 0]))), 4),
                            'rms_x': round(float(np.sqrt(np.nanmean(np.concatenate(v)[:, 1]))), 4),
                            'pairs': len(v), 'glints': int(sum(len(a) for a in v))} for k, v in dct.items() if v}
            entry['A24_base_vs_member1'] = pooled(pair)
            entry['ladder_shorter_vs_longer_member1'] = pooled(ladder)
            report[key] = entry
            print(key, json.dumps(entry)[:4000], flush=True)
    json.dump(report, open(out_path, 'w'), indent=1)


if __name__ == '__main__':
    main()
