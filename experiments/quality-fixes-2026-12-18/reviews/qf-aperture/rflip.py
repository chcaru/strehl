"""Review qf-review-aperture, part 3: does sparse sampling with a free ring width make the comparison flip, and does
the lane's cure (a ring's width tied to the focus band's, or a finer spacing) stop it?

    python -I rflip.py

Data: this review's coherent curves (ran.py's estimator, probe r2-f630) over all 33 positions, round 1, f/5.6,
f/7.1 and f/8, on ran.py's tiles. The product's sampling is imitated on them: f/8 (the reference) every 2nd frame
(30 units), the compared aperture every 5th frame (75 units) at each of the five start offsets; nine frames each
about the tile's focus as the calibration takes them (the run's central 9 of the subsample nearest the focus).
Per tile, per arm:
- focus fit: A exp(-(z - z0)^2 / 2 s^2) on the focus band (0.10-0.20), z0 on a 1-unit grid, s from 10 to 80 by 2
  (the product's S_MIN, S_MAX, S_STEP);
- each band's height at that z0 by three rules:
  `free`  : its own width, free from s = 10 (the product today);
  `tied`  : the focus band's own fitted s (the lane's cure 2);
  `floor` : its own width, but never below the arm's spacing (the cure's other form).
Then the lane's cure 1: the compared arm every 2nd frame (30 units) at both start offsets, `free` and `tied`.
The verdict quantity is the band ratio sum h_X / sum h_8 (amplitude, coherent), by band, and its spread over the five
offsets. The dense answer (every frame, ran.py's at_focus) is the reference it should approach.
A rule is fair if its five offsets agree with each other and with the dense answer.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ran  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
POS = np.arange(33) * 15.0
S_GRID = np.arange(10, 80.01, 2.0)
BANDS = [2, 3, 4, 5, 6]          # 0.10 .. 0.35 starts


def fit_focus(c, z):
    """c (n_frames, tiles). Returns A, z0, s per tile (the product's grid search, z0 within 30 units outside)."""
    nt = c.shape[1]
    best = np.full(nt, np.inf)
    A, Z0, S = np.zeros(nt), np.zeros(nt), np.zeros(nt)
    cc = (np.nan_to_num(c) ** 2).sum(0)
    cn = np.nan_to_num(c)
    z0s = np.arange(z.min() - 30, z.max() + 31, 1.0)
    for s in S_GRID:
        g = np.exp(-(z[:, None, None] - z0s[None, :, None]) ** 2 / (2 * s * s))     # (f, z0, 1)
        gg = (g ** 2).sum(0)                                                         # (z0, 1)
        cg = np.einsum('fz,ft->zt', g[:, :, 0], cn)                                  # (z0, tiles)
        a = np.maximum(cg / gg, 0)
        r = cc[None] - 2 * a * cg + a * a * gg
        j = np.argmin(r, 0)
        rb = r[j, np.arange(nt)]
        bt = rb < best
        best = np.where(bt, rb, best)
        A = np.where(bt, a[j, np.arange(nt)], A)
        Z0 = np.where(bt, z0s[j], Z0)
        S = np.where(bt, s, S)
    return A, Z0, S


def height(c, z, z0, smin, sfix=None):
    nt = c.shape[1]
    cn = np.nan_to_num(c)
    cc = (cn ** 2).sum(0)
    best = np.full(nt, np.inf)
    A = np.zeros(nt)
    for s in S_GRID:
        g = np.exp(-(z[:, None] - z0[None]) ** 2 / (2 * s * s))
        gg = (g ** 2).sum(0)
        a = (cn * g).sum(0) / np.maximum(gg, 1e-300)
        r = cc - 2 * a * (cn * g).sum(0) + a * a * gg
        allowed = (s >= smin) if sfix is None else (np.abs(s - sfix) < 1e-9)
        bt = (r < best) & allowed
        best = np.where(bt, r, best)
        A = np.where(bt, a, A)
    return A


def arm(cfull, zf, step, off):
    """The 9 frames of the subsample (every `step`th from `off`) nearest the tile's focus index, per tile."""
    sub = np.arange(off, 33, step)
    nt = cfull.shape[1]
    out = np.full((9, nt, cfull.shape[2]), np.nan)
    zz = np.full((9, nt), np.nan)
    for t in range(nt):
        j = np.argsort(np.abs(sub - zf[t]))[:9]
        j = np.sort(sub[j])
        out[:len(j), t] = cfull[j, t]
        zz[:len(j), t] = POS[j]
    return out, zz


def per_tile_heights(cs, zz, rule, spacing):
    nt = cs.shape[1]
    hs = np.zeros((nt, cs.shape[2]))
    foc = cs[:, :, 2] + cs[:, :, 3]
    for t in range(nt):
        ok = ~np.isnan(zz[:, t])
        z = zz[ok, t]
        A, z0, s = fit_focus(foc[ok, t][:, None], z)
        for b in range(cs.shape[2]):
            c = cs[ok, t, b][:, None]
            if rule == 'free':
                hs[t, b] = height(c, z, z0, 10)[0]
            elif rule == 'tied':
                hs[t, b] = height(c, z, z0, 10, sfix=s[0])[0]
            else:
                hs[t, b] = height(c, z, z0, spacing)[0]
    return hs


def main():
    cand = np.load(ran.OUT / 'candidates.npy')
    keys = [ran.run_key(r, f) for r in (1, 2) for f in ran.FS]
    clip = np.zeros(len(cand), bool)
    inside = np.ones(len(cand), bool)
    for k in keys:
        clip |= ran.stats(k)['max'][:, cand].max(0) >= 15000
        z, _ = ran.focus(k, cand)
        inside &= (z >= 2) & (z <= 30)
    keep = ~clip & inside
    full = {}
    zf = {}
    for f in (560, 710, 800):
        c, _, _ = ran.coherent(ran.run_key(1, f), 'r2-f630', cand, None, absolute=True)
        full[f] = c[:, keep]
        zf[f] = ran.focus(ran.run_key(1, f), cand)[0][keep]
    out = {}
    lines = []

    def say(s):
        print(s, flush=True)
        lines.append(s)

    say('bands start: ' + ' '.join('%.2f' % ran.E[b] for b in BANDS))
    c8, z8 = arm(full[800], zf[800], 2, 0)
    h8 = {rule: per_tile_heights(c8, z8, rule, 30.0) for rule in ('free', 'tied', 'floor')}
    for f in (560, 710):
        out[f] = {}
        for rule in ('free', 'tied', 'floor'):
            rows = []
            for off in range(5):
                cx, zx = arm(full[f], zf[f], 5, off)
                hx = per_tile_heights(cx, zx, rule, 75.0)
                rows.append([float(hx[:, b].sum() / h8[rule][:, b].sum()) for b in BANDS])
            rows = np.array(rows)
            out[f][rule] = rows.tolist()
            say('f/%g %-5s by offset: %s' % (f / 100, rule, ' | '.join(' '.join('%.2f' % v for v in r) for r in rows)))
            say('        %-5s spread (max/min) %s' % (rule, ' '.join('%.2f' % v for v in rows.max(0) / rows.min(0))))
        # the lane's cure 1: the compared arm sampled as densely as the reference (every 2nd frame, 30 units)
        for rule in ('free', 'tied'):
            rows = []
            for off in range(2):
                cx, zx = arm(full[f], zf[f], 2, off)
                hx = per_tile_heights(cx, zx, rule, 30.0)
                rows.append([float(hx[:, b].sum() / h8[rule][:, b].sum()) for b in BANDS])
            rows = np.array(rows)
            out[f]['dense30_' + rule] = rows.tolist()
            say('f/%g %-5s every 2nd frame, by offset: %s' % (f / 100, rule, ' | '.join(' '.join('%.2f' % v for v in r) for r in rows)))
        # dense reference: every frame, focus-fit heights with the tied rule and at_focus
        cxd, zxd = arm(full[f], zf[f], 1, 0)
        c8d, z8d = arm(full[800], zf[800], 1, 0)
        hd = per_tile_heights(cxd, zxd, 'tied', 15.0)
        h8d = per_tile_heights(c8d, z8d, 'tied', 15.0)
        dense = [float(hd[:, b].sum() / h8d[:, b].sum()) for b in BANDS]
        out[f]['dense_tied'] = dense
        say('f/%g dense (every frame, tied): %s' % (f / 100, ' '.join('%.2f' % v for v in dense)))
    (RES / 'rflip.json').write_text(json.dumps(out, indent=1) + '\n')
    (RES / 'rflip.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
