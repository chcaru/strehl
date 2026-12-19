"""qf-aperture, step 2: which aperture carries the most fine detail at its own best focus, from scan.py's tiles.

    python -I an.py all          every table (results/an.json, printed)

Inputs: scratch `scan/f<f>-p<ii>.npz` (scan.py), results/units.json (the pipeline's white-noise transfer).

Estimators (fixed before any aperture was compared; see aperture-closeup.md):
- A (per frame, per round): contrast power debiased for noise, A_b = (P_b - N_b(m2)) / m^2. N_b is the temporal
  noise of this capture, measured like for like: on flat tiles, D_b = (P1 + P2) / 2 - C_b (round 1 and round 2 of
  the same aperture and position; the cross C carries no noise) is pure noise; D_b is fitted as a_b + c_b m2 per
  band and aperture. Level enters only through m^2 (contrast) and the noise term.
- B (per aperture, both rounds): the cross-spectrum between the rounds, B_b = C_b / (m1 m2). No noise bias.
- Best focus per tile: a Gaussian A exp(-(z - z0)^2 / 2 s^2) fitted by grid (z0 in 1-unit steps, s on a grid, A
  linear) to the focus band (0.10 to 0.20 cycles/px) over the 9 positions centred on the smoothed curve's
  maximum; each band's height then fitted at that z0 with its own width. A curve per (aperture, round) for A, per
  aperture for B.
- Ratio of an aperture to f/8 in a band: sqrt(sum over tiles of height_X / sum of height_8): an amplitude ratio of
  the total detail; 5 to 95 % from a block bootstrap (512 px blocks, 400 draws).
"""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-aperture')
SCAN = SCR / 'scan'
RES = HERE / 'results'
FS = [560, 630, 710, 800, 1100]
NPOS = 33
NY, NX, T = 99, 148, 64
H, W = 6336, 9504
G_EDGES = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
C_EDGES = [0.05, 0.10, 0.15, 0.20, 0.25]
FOCUS = [2, 3]           # 0.10 to 0.20 cycles/px
NB = 10
SHUTTER = {560: 0.5, 630: 0.6, 710: 0.8, 800: 1.0, 1100: 2.0}
POS = None
_cache = {}


def load():
    if 'd' in _cache:
        return _cache['d']
    global POS
    man = json.loads((pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture') / 'manifest.json').read_text())
    POS = np.array(man['positions'], float)
    d = {}
    keys_r = ['mG', 'm2G', 'PG', 'mR', 'm2R', 'PR', 'mB', 'm2B', 'PB', 'max']
    keys_c = ['CG', 'CGt', 'CR', 'CB', 'dyt', 'dxt', 'fy', 'fx', 'wreg', 'valid']
    for k in keys_r:
        d[k] = [[[None] * NPOS for _ in range(2)] for _ in FS]
    for k in keys_c:
        d[k] = [[None] * NPOS for _ in FS]
    for a, f in enumerate(FS):
        for i in range(NPOS):
            z = np.load(SCAN / ('f%d-p%02d.npz' % (f, i)))
            for k in keys_r:
                for r in (0, 1):
                    d[k][a][r][i] = z['%s_%d' % (k, r + 1)]
            for k in keys_c:
                d[k][a][i] = z[k]
    out = {k: np.array(v) for k, v in d.items()}
    # furnace and time per frame
    fur = np.zeros((len(FS), 2, NPOS), bool)
    tms = np.zeros((len(FS), 2, NPOS))
    for row in man['raws']:
        a = FS.index(row['f_set'])
        i = man['positions'].index(row['position_commanded'])
        fur[a, row['round'] - 1, i] = row['thermostat']['state'] == 1
        tms[a, row['round'] - 1, i] = row['capture_unix_ms'] / 1000
    out['furnace'] = fur
    out['time'] = tms
    _cache['d'] = out
    return out


def tile_xy():
    ty, tx = np.divmod(np.arange(NY * NX), NX)
    return ty * T + T / 2, tx * T + T / 2


def radius():
    yc, xc = tile_xy()
    return np.hypot(yc - H / 2, xc - W / 2) / np.hypot(H / 2, W / 2)


# ------------------------------------------------------------------ noise

def noise_fit(d, flat):
    """Per aperture and band: D = (P1 + P2)/2 - C on flat tiles, every position, fitted a + c m2 (least squares,
    level bins equally weighted). Returns coef[a][b] = (a, c) and the fit's table."""
    coef = np.zeros((len(FS), NB, 2))
    table = {}
    for a, f in enumerate(FS):
        P1, P2, C = d['PG'][a, 0], d['PG'][a, 1], d['CGt'][a]
        m2 = 0.5 * (d['m2G'][a, 0] + d['m2G'][a, 1])
        Dn = 0.5 * (P1 + P2) - C                        # (pos, tiles, bands)
        sel = flat[a]                                   # (pos, tiles)
        x = m2[sel]
        for b in range(NB):
            y = Dn[..., b][sel]
            # equal weight per level decile, so the many dark-ground tiles do not set the slope alone
            edges = np.percentile(x, np.linspace(0, 100, 11))
            idx = np.clip(np.searchsorted(edges, x, side='right') - 1, 0, 9)
            wts = 1.0 / np.bincount(idx, minlength=10)[idx]
            A = np.stack([np.ones_like(x), x], 1) * np.sqrt(wts)[:, None]
            coef[a, b] = np.linalg.lstsq(A, y * np.sqrt(wts), rcond=None)[0]
        table[f] = dict(n=int(sel.sum()), level_p10_p50_p90=[float(v) for v in np.percentile(x, [10, 50, 90])])
    return coef, table


def flat_tiles(d, units):
    """Flat tile-frames: lit (m above 20 DN), unclipped, and coherent power C in 0.05 to 0.20 cycles/px under 3 %
    of the noise the review's per-site model predicts there (0.404 m + 1.78 DN^2 per site through the pipeline).
    The rule reads C only (round-to-round coherent signal), never the band powers it is later tested on."""
    U = np.array(units['UG'])
    out = np.zeros((len(FS), NPOS, NY * NX), bool)
    for a in range(len(FS)):
        m2 = 0.5 * (d['m2G'][a, 0] + d['m2G'][a, 1])
        Nmod = (0.404 * m2 + 1.78)[..., None] * U[None, None, 1:4]
        Cl = d['CGt'][a][..., 1:4]
        ok = (d['mG'][a, 0] > 20) & (d['max'][a, 0] < 15000) & (d['max'][a, 1] < 15000) & d['valid'][a]
        out[a] = ok & (np.abs(Cl).sum(-1) < 0.03 * Nmod.sum(-1))
    return out


# ------------------------------------------------------------------ fits

S_GRID = np.concatenate([np.arange(6, 40, 2), np.arange(40, 120, 5), np.arange(120, 400, 20)]).astype(float)


def gauss_fit(c, z, z0_fixed=None, win=4):
    """c: (npos, ntiles). Per tile, the window of 2 win + 1 positions centred on the [1 2 1]-smoothed curve's
    maximum (kept inside the run); Gaussian by grid. Returns A, z0, s, i_max, r2."""
    npos, nt = c.shape
    cs = c.copy()
    cs[1:-1] = 0.25 * c[:-2] + 0.5 * c[1:-1] + 0.25 * c[2:]
    im = np.argmax(cs, 0)
    lo = np.clip(im - win, 0, npos - 2 * win - 1)
    if z0_fixed is not None:
        lo = np.clip(np.searchsorted(z, z0_fixed) - win, 0, npos - 2 * win - 1)
    idx = lo[None, :] + np.arange(2 * win + 1)[:, None]          # (9, nt)
    cols = np.arange(nt)[None, :]
    cw = c[idx, cols]
    zw = z[idx]
    bestres = np.full(nt, np.inf)
    A = np.zeros(nt)
    Z0 = np.zeros(nt)
    S = np.zeros(nt)
    # z0 on a 1-unit grid within 60 units of the smoothed maximum's position (4 steps of 15)
    z0s = np.arange(-60, 61, 1.0) if z0_fixed is None else [None]
    cc = (cw ** 2).sum(0)
    for s in S_GRID:
        for z0 in z0s:
            zz = z0_fixed if z0 is None else z[im] + z0
            g = np.exp(-(zw - zz) ** 2 / (2 * s * s))
            gg = (g * g).sum(0)
            cg = (cw * g).sum(0)
            a = cg / np.maximum(gg, 1e-30)
            if z0_fixed is None:
                a = np.maximum(a, 0)
            res = cc - 2 * a * cg + a * a * gg
            better = res < bestres
            bestres = np.where(better, res, bestres)
            A = np.where(better, a, A)
            S = np.where(better, s, S)
            Z0 = np.where(better, zz, Z0)
    tot = ((cw - cw.mean(0)) ** 2).sum(0)
    r2 = 1 - bestres / np.maximum(tot, 1e-30)
    return A, Z0, S, im, r2


def curves(d, noise):
    """Contrast curves: A[a][r] (pos, tiles, bands) debiased; B[a] (pos, tiles, bands)."""
    A = np.zeros((len(FS), 2, NPOS, NY * NX, NB), np.float32)
    B = np.zeros((len(FS), NPOS, NY * NX, NB), np.float32)
    for a in range(len(FS)):
        for r in (0, 1):
            m = d['mG'][a, r]
            m2 = d['m2G'][a, r]
            N = noise[a][:, 0][None, None, :] + noise[a][:, 1][None, None, :] * m2[..., None]
            A[a, r] = (d['PG'][a, r] - N) / np.maximum(m, 1)[..., None] ** 2
        B[a] = d['CGt'][a] / np.maximum(d['mG'][a, 0] * d['mG'][a, 1], 1)[..., None]
    return A, B


def fit_all(curv, tiles):
    """Per curve: focus fit on bands FOCUS, then each band at that z0. curv (pos, tiles, bands)."""
    c = curv[:, tiles, :]
    cf = c[..., FOCUS].sum(-1)
    A, z0, s, im, r2 = gauss_fit(cf, POS)
    h = np.zeros((len(tiles), NB))
    sb = np.zeros((len(tiles), NB))
    for b in range(NB):
        # one fixed z0 per tile: loop over unique window starts for vectorisation
        hb = np.zeros(len(tiles))
        sbb = np.zeros(len(tiles))
        for lo in np.unique(np.clip(np.searchsorted(POS, z0) - 4, 0, NPOS - 9)):
            sel = np.clip(np.searchsorted(POS, z0) - 4, 0, NPOS - 9) == lo
            hb[sel], sbb[sel] = fixed_fit(c[:, sel, b], z0[sel])
        h[:, b] = hb
        sb[:, b] = sbb
    return dict(A=A, z0=z0, s=s, im=im, r2=r2, h=h, sb=sb)


def fixed_fit(c, z0):
    npos, nt = c.shape
    lo = np.clip(np.searchsorted(POS, z0) - 4, 0, npos - 9)
    idx = lo[None, :] + np.arange(9)[:, None]
    cols = np.arange(nt)[None, :]
    cw = c[idx, cols]
    zw = POS[idx]
    best = np.full(nt, np.inf)
    A = np.zeros(nt)
    S = np.zeros(nt)
    cc = (cw ** 2).sum(0)
    for s in S_GRID:
        g = np.exp(-(zw - z0[None, :]) ** 2 / (2 * s * s))
        gg = (g * g).sum(0)
        cg = (cw * g).sum(0)
        a = cg / gg
        res = cc - a * cg
        bt = res < best
        best = np.where(bt, res, best)
        A = np.where(bt, a, A)
        S = np.where(bt, s, S)
    return A, S


# ------------------------------------------------------------------ statistics

def blocks(tiles):
    yc, xc = tile_xy()
    return ((yc[tiles] // 512) * 100 + xc[tiles] // 512).astype(int)


def ratio(hx, hy, blk, boots=400, seed=3):
    """sqrt(sum hx / sum hy) and its 5-95 % block bootstrap."""
    def r(ix):
        sy = hy[ix].sum()
        return np.sqrt(max(hx[ix].sum(), 0) / sy) if sy > 0 else np.nan
    allix = np.arange(len(hx))
    val = r(allix)
    ub = np.unique(blk)
    members = {k: np.nonzero(blk == k)[0] for k in ub}
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(boots):
        ix = np.concatenate([members[k] for k in rng.choice(ub, len(ub))])
        bs.append(r(ix))
    bs = np.array(bs)
    return float(val), [float(np.nanpercentile(bs, 5)), float(np.nanpercentile(bs, 95))], float(np.nanstd(bs))


def diffraction(nu, N, k=2.25, lam=0.53, pitch=3.756):
    nc = pitch / (lam * N * k)
    x = np.clip(np.asarray(nu, float) / nc, 0, 1)
    return (2 / np.pi) * (np.arccos(x) - x * np.sqrt(1 - x * x))


def expected_ratio(fx, fy, b, k, lam):
    """Band amplitude ratio by diffraction alone, a 1/f^2 scene weight across the band's bins."""
    lo, hi = G_EDGES[b], G_EDGES[b + 1]
    nus = np.linspace(lo, hi, 21)
    w = 1 / nus ** 2 * nus      # 1/f^2 scene, annulus area ~ f
    num = (w * diffraction(nus, fx / 100, k, lam) ** 2).sum()
    den = (w * diffraction(nus, fy / 100, k, lam) ** 2).sum()
    return np.sqrt(num / den) if den > 0 else np.nan


def noise_fit_ch(d, flat, ch, nb):
    coef = np.zeros((len(FS), nb, 2))
    for a in range(len(FS)):
        P1, P2, C = d['P' + ch][a, 0], d['P' + ch][a, 1], d['C' + ch][a]
        m2 = 0.5 * (d['m2' + ch][a, 0] + d['m2' + ch][a, 1])
        Dn = 0.5 * (P1 + P2) - C
        sel = flat[a] & (d['m' + ch][a, 0] > 5)
        x = m2[sel]
        edges = np.percentile(x, np.linspace(0, 100, 11))
        idx = np.clip(np.searchsorted(edges, x, side='right') - 1, 0, 9)
        wts = 1.0 / np.bincount(idx, minlength=10)[idx]
        for b in range(nb):
            y = Dn[..., b][sel]
            Am = np.stack([np.ones_like(x), x], 1) * np.sqrt(wts)[:, None]
            coef[a, b] = np.linalg.lstsq(Am, y * np.sqrt(wts), rcond=None)[0]
    return coef


def fmt(v):
    return '%.3f' % v if np.isfinite(v) else '  nan'


def main(argv):
    d = load()
    units = json.loads((RES / 'units.json').read_text())
    U = np.array(units['UG'])
    out = dict(bands=[[G_EDGES[b], G_EDGES[b + 1]] for b in range(NB)], apertures=FS)
    lines = []

    def say(s=''):
        print(s, flush=True)
        lines.append(s)

    rad = radius()
    ty, tx = np.divmod(np.arange(NY * NX), NX)
    checker = (ty + tx) % 2 == 0

    # ---------------- flat tiles and the noise model (fit on even checker tiles, test on odd)
    flat = flat_tiles(d, units)
    fit_sel = flat & checker[None, None, :]
    test_sel = flat & ~checker[None, None, :]
    noise, ntab = noise_fit(d, fit_sel)
    say('NOISE MODEL (temporal, D = (P1+P2)/2 - C on flat tiles, even checker): per band c / U_b (DN per DN of level)'
        ' and a / U_b (DN^2); the review\'s per-site model is 0.404 and 1.78')
    out['noise'] = {}
    for a, f in enumerate(FS):
        say('  f/%-4g n %7d  slope/U %s' % (f / 100, ntab[f]['n'], ' '.join('%.3f' % (noise[a, b, 1] / U[b])
                                                                            for b in range(NB))))
        say('  %-6s %9s  icpt/U  %s' % ('', '', ' '.join('%.2f' % (noise[a, b, 0] / U[b]) for b in range(NB))))
        out['noise'][f] = dict(coef=noise[a].tolist(), slope_over_U=(noise[a, :, 1] / U).tolist(),
                               icpt_over_U=(noise[a, :, 0] / U).tolist(), **ntab[f])

    # control 1: held-out flat tiles read zero after the debias (each round alone)
    say('\nCONTROL 1: held-out flat tiles (odd checker), sum(P - N) / sum(N) per band, round 1 | round 2')
    out['control_flat'] = {}
    for a, f in enumerate(FS):
        row = []
        for r in (0, 1):
            sel = test_sel[a]
            m2 = d['m2G'][a, r][sel]
            N = noise[a][:, 0][None] + noise[a][:, 1][None] * m2[:, None]
            P = d['PG'][a, r][sel]
            row.append(((P - N).sum(0) / N.sum(0)).tolist())
        say('  f/%-4g n %6d  r1 %s | r2 %s' % (f / 100, test_sel[a].sum(), ' '.join('%+.3f' % v for v in row[0]),
                                              ' '.join('%+.3f' % v for v in row[1])))
        out['control_flat'][f] = dict(n=int(test_sel[a].sum()), r1=row[0], r2=row[1])

    # ---------------- levels
    lit = np.ones(NY * NX, bool)
    clean = np.ones(NY * NX, bool)
    valid = np.ones(NY * NX, bool)
    for a in range(len(FS)):
        for r in (0, 1):
            lit &= d['mG'][a, r].max(0) > 150
            clean &= d['max'][a, r].max(0) < 15000
        valid &= d['valid'][a].all(0)
    base = lit & clean & valid & (rad < 0.98)
    say('\nTILES: lit (green over 150 DN at its brightest in every run) %d, unclipped in all 330 frames %d, both: %d'
        % (lit.sum(), clean.sum(), base.sum()))
    say('\nLEVELS (green tile mean over every position, median over lit unclipped tiles, against f/8 of the same '
        'round; expected from the settings (8/N)^2 t)')
    out['levels'] = {}
    for a, f in enumerate(FS):
        exp_ = (8 / (f / 100)) ** 2 * SHUTTER[f] / 1.0
        rr = []
        for r in (0, 1):
            lv = d['mG'][a, r][:, base].mean(0) / d['mG'][FS.index(800), r][:, base].mean(0)
            rr.append(float(np.median(lv)))
        r21 = float(np.median(d['mG'][a, 1][:, base].mean(0) / d['mG'][a, 0][:, base].mean(0)))
        say('  f/%-4g %.1f s  expected %.3f  round 1 %.3f  round 2 %.3f  | r2/r1 same aperture %.3f' % (
            f / 100, SHUTTER[f], exp_, rr[0], rr[1], r21))
        out['levels'][f] = dict(expected=exp_, r1=rr[0], r2=rr[1], r2_over_r1=r21)

    # ---------------- curves and fits
    A, B = curves(d, noise)
    cand = np.nonzero(base)[0]
    fits = {}
    for a, f in enumerate(FS):
        for r in (0, 1):
            fits[(f, r)] = fit_all(A[a, r], cand)
        fits[(f, 'x')] = fit_all(B[a], cand)
    # detail tiles: focus-band S/N at the fitted peak over 10 (mean over the ten A curves), peak inside
    # positions 3..29 in every curve, focus fit R^2 over 0.8 in every curve
    snr = np.zeros(len(cand))
    inside = np.ones(len(cand), bool)
    good = np.ones(len(cand), bool)
    for a, f in enumerate(FS):
        for r in (0, 1):
            ft = fits[(f, r)]
            m = d['mG'][a, r][:, cand].mean(0)
            m2 = d['m2G'][a, r][:, cand].mean(0)
            NF = sum(noise[a, b, 0] + noise[a, b, 1] * m2 for b in FOCUS) / m ** 2
            snr += ft['A'] / NF / 10
            inside &= (ft['z0'] >= POS[3]) & (ft['z0'] <= POS[29])
            good &= ft['r2'] > 0.8
    det = (snr > 10) & inside & good
    out['tiles'] = dict(candidates=int(len(cand)), snr_over_10=int((snr > 10).sum()), inside=int(inside.sum()),
                        r2_ok=int(good.sum()), detail=int(det.sum()))
    say('\nDETAIL TILES: %d candidates; S/N over 10 %d; peak inside positions 4..30 in all ten curves %d; '
        'fit R^2 > 0.8 in all %d; all three: %d' % (len(cand), (snr > 10).sum(), inside.sum(), good.sum(),
                                                   det.sum()))
    tsel = cand[det]
    blk = blocks(tsel)
    rsel = rad[tsel]
    say('  by radius (0 centre, 1 corner): under 0.3 %d, 0.3-0.6 %d, over 0.6 %d' % (
        (rsel < 0.3).sum(), ((rsel >= 0.3) & (rsel < 0.6)).sum(), (rsel >= 0.6).sum()))
    np.savez(RES / 'detail-tiles.npz', tiles=tsel.astype(np.int32), radius=rsel.astype(np.float32),
             snr=snr[det].astype(np.float32),
             **{'z0_r1_f%d' % f: fits[(f, 0)]['z0'][det].astype(np.float32) for f in FS},
             **{'h_r1_f%d' % f: fits[(f, 0)]['h'][det].astype(np.float32) for f in FS})

    def H(f, r):
        return fits[(f, r)]['h'][det]

    # ---------------- the ratios
    say('\nRATIOS: amplitude of detail at each tile\'s own best focus, sqrt(sum h_X / sum h_f8), by band '
        '(cycles/px). [5-95 %] block bootstrap')
    say('  bands      ' + ' '.join('%5.2f-%4.2f' % (G_EDGES[b], G_EDGES[b + 1]) for b in range(1, NB)))
    out['ratios'] = {}
    for label, r in (('A round 1', 0), ('A round 2', 1), ('B cross', 'x')):
        out['ratios'][label] = {}
        for f in FS:
            vals = [ratio(H(f, r)[:, b], H(800, r)[:, b], blk) for b in range(1, NB)]
            out['ratios'][label][f] = [dict(band=[G_EDGES[b], G_EDGES[b + 1]], r=v[0], ci=v[1], sd=v[2])
                                       for b, v in zip(range(1, NB), vals)]
            say('  %-9s f/%-4g ' % (label, f / 100) + ' '.join('%5.3f     ' % v[0] for v in vals))
            say('  %-9s %6s ' % ('', '') + ' '.join('[%.2f,%.2f]' % tuple(v[1]) for v in vals))
    # tiles that span little depth: the narrowest third of f/8's through-focus width (round 1, focus band). A
    # tile on a slope keeps more of itself in focus at once when the depth of field is deeper, which favours the
    # narrower aperture; nearly fronto-parallel tiles carry the least of that bias.
    w8 = fits[(800, 0)]['s'][det]
    thin = w8 <= np.percentile(w8, 100 / 3)
    out['thin'] = dict(n=int(thin.sum()), fwhm_f8_max=float(2.355 * w8[thin].max()),
                       fwhm_f8_median_all=float(np.median(2.355 * w8)))
    say('\nRATIOS ON THIN TILES (the third with the narrowest f/8 focus band width, FWHM up to %.0f units; all '
        'tiles median %.0f): A round 1, A round 2, B' % (2.355 * w8[thin].max(), np.median(2.355 * w8)))
    out['ratios_thin'] = {}
    for label, r in (('A round 1', 0), ('A round 2', 1), ('B cross', 'x')):
        out['ratios_thin'][label] = {}
        for f in FS:
            vals = [ratio(H(f, r)[thin, b], H(800, r)[thin, b], blk[thin]) for b in range(1, NB)]
            out['ratios_thin'][label][f] = [dict(r=v[0], ci=v[1]) for v in vals]
            say('  %-9s f/%-4g ' % (label, f / 100) + ' '.join('%5.3f     ' % v[0] for v in vals))
            say('  %-9s %6s ' % ('', '') + ' '.join('[%.2f,%.2f]' % tuple(v[1]) for v in vals))
    vals = {f: [ratio(H(f, 1)[thin, b], H(f, 0)[thin, b], blk[thin]) for b in range(1, NB)] for f in FS}
    out['null_thin'] = {f: [dict(r=v[0], ci=v[1]) for v in vals[f]] for f in FS}
    for f in FS:
        say('  null      f/%-4g ' % (f / 100) + ' '.join('%5.3f     ' % v[0] for v in vals[f]))

    say('\nNULL: round 2 over round 1 at the same aperture (A), same bands')
    out['null'] = {}
    for f in FS:
        vals = [ratio(H(f, 1)[:, b], H(f, 0)[:, b], blk) for b in range(1, NB)]
        out['null'][f] = [dict(r=v[0], ci=v[1], sd=v[2]) for v in vals]
        say('  f/%-4g ' % (f / 100) + ' '.join('%5.3f     ' % v[0] for v in vals))
        say('         ' + ' '.join('[%.2f,%.2f]' % tuple(v[1]) for v in vals))

    # ---------------- control: past the band end, S/N of the fitted peak height
    say('\nCONTROL 2: fitted height at best focus over the noise per frame there (sum h / sum N/m^2), round 1; a band'
        ' past an aperture\'s end must read about 0')
    out['control_band_end'] = {}
    for a, f in enumerate(FS):
        m = d['mG'][a, 0][:, tsel].mean(0)
        m2 = d['m2G'][a, 0][:, tsel].mean(0)
        row = []
        for b in range(1, NB):
            Nb = (noise[a, b, 0] + noise[a, b, 1] * m2) / m ** 2
            row.append(float(H(f, 0)[:, b].sum() / Nb.sum()))
        out['control_band_end'][f] = row
        say('  f/%-4g ' % (f / 100) + ' '.join('%+8.3f  ' % v for v in row))

    # ---------------- control: diffraction prediction
    say('\nCONTROL 3 and reference: amplitude ratio to f/8 from diffraction alone (circular pupil, N_w = N k, '
        'k 2.2 to 2.3, lambda 0.50 to 0.56 um, 1/f^2 scene), band by band')
    out['diffraction'] = {}
    for f in FS:
        lo = [min(expected_ratio(f, 800, b, k, lam) for k in (2.2, 2.3) for lam in (0.50, 0.56)) for b in range(1, NB)]
        hi = [max(expected_ratio(f, 800, b, k, lam) for k in (2.2, 2.3) for lam in (0.50, 0.56)) for b in range(1, NB)]
        mid = [expected_ratio(f, 800, b, 2.25, 0.53) for b in range(1, NB)]
        out['diffraction'][f] = dict(lo=lo, mid=mid, hi=hi)
        say('  f/%-4g ' % (f / 100) + ' '.join('%5.2f     ' % v for v in mid))
        say('         ' + ' '.join('[%.2f,%.2f]' % (a_, b_) for a_, b_ in zip(lo, hi)))

    # ---------------- by region
    say('\nBY REGION (A round 1; then round 2) band groups 0.10-0.20 | 0.20-0.30 | 0.30-0.40 | 0.40-0.50')
    groups = [(2, 3), (4, 5), (6, 7), (8, 9)]
    regions = [('centre <0.3', rsel < 0.3), ('middle 0.3-0.6', (rsel >= 0.3) & (rsel < 0.6)), ('outer >0.6', rsel >= 0.6)]
    out['regions'] = {}
    for rname, rm in regions:
        out['regions'][rname] = {'n': int(rm.sum())}
        if rm.sum() < 20:
            say('  %s: %d tiles, not read' % (rname, rm.sum()))
            continue
        for r in (0, 1):
            for f in FS:
                vals = [ratio(H(f, r)[rm][:, list(g)].sum(1), H(800, r)[rm][:, list(g)].sum(1), blk[rm]) for g in groups]
                out['regions'][rname]['r%d-f%d' % (r + 1, f)] = [dict(r=v[0], ci=v[1]) for v in vals]
                say('  %-15s n %4d r%d f/%-4g ' % (rname, rm.sum(), r + 1, f / 100) +
                    ' | '.join('%.3f [%.2f,%.2f]' % (v[0], *v[1]) for v in vals))
        nul = {f: [ratio(H(f, 1)[rm][:, list(g)].sum(1), H(f, 0)[rm][:, list(g)].sum(1), blk[rm]) for g in groups]
               for f in FS}
        out['regions'][rname]['null'] = {f: [dict(r=v[0], ci=v[1]) for v in nul[f]] for f in FS}
        say('  %-15s null r2/r1: ' % rname + '; '.join('f/%g %s' % (f / 100, ' '.join('%.3f' % v[0] for v in nul[f]))
                                                     for f in FS))

    # ---------------- focus shift and widths
    say('\nFOCUS: best focus (0.10-0.20 band) minus f/8\'s, median over tiles, lens units; and the null r2 - r1')
    out['focus'] = {}
    for f in FS:
        s = []
        for r in (0, 1):
            dz = fits[(f, r)]['z0'][det] - fits[(800, r)]['z0'][det]
            s.append(float(np.median(dz)))
        creep = float(np.median(fits[(f, 1)]['z0'][det] - fits[(f, 0)]['z0'][det]))
        byreg = {rn: float(np.median((fits[(f, 0)]['z0'] - fits[(800, 0)]['z0'])[det][rm])) if rm.sum() >= 20 else None
                 for rn, rm in regions}
        out['focus'][f] = dict(r1=s[0], r2=s[1], r2_minus_r1=creep, by_region_r1=byreg)
        say('  f/%-4g r1 %+6.1f  r2 %+6.1f  | r2 - r1 same aperture %+6.1f | r1 by region %s' % (
            f / 100, s[0], s[1], creep, {k: (round(v, 1) if v is not None else None) for k, v in byreg.items()}))
    say('\nFOCUS BY BAND: each band\'s own best focus (free fit) minus the focus band\'s, median, round 1')
    out['focus_by_band'] = {}
    for a, f in enumerate(FS):
        row = []
        for b in (1, 4, 5, 6, 7):
            Ab, z0b, sb_, imb, r2b = gauss_fit(A[a, 0][:, tsel, b], POS)
            ok = r2b > 0.6
            row.append((G_EDGES[b], float(np.median((z0b - fits[(f, 0)]['z0'][det])[ok])) if ok.sum() > 20 else None,
                        int(ok.sum())))
        out['focus_by_band'][f] = row
        say('  f/%-4g ' % (f / 100) + ' '.join('%.2f: %s (%d)' % (b, ('%+.1f' % v) if v is not None else '-', n)
                                              for b, v, n in row))
    say('\nWIDTHS: through-focus FWHM (2.355 s of the fitted Gaussian), median over tiles, lens units, round 1 | '
        'round 2; focus band, then bands 0.20-0.25, 0.25-0.30, 0.30-0.35')
    out['widths'] = {}
    for a, f in enumerate(FS):
        w = []
        for r in (0, 1):
            ft = fits[(f, r)]
            w.append([float(np.median(2.355 * ft['s'][det]))] +
                     [float(np.median(2.355 * ft['sb'][det][:, b][ft['h'][det][:, b] > 0])) for b in (4, 5, 6)])
        ft = fits[(f, 0)]
        wt = [float(np.median(2.355 * ft['s'][det][thin]))] + \
             [float(np.median(2.355 * ft['sb'][det][thin][:, b][ft['h'][det][thin][:, b] > 0])) for b in (4, 5, 6)]
        out['widths'][f] = dict(r1=w[0], r2=w[1], thin_r1=wt, exposure_s=SHUTTER[f])
        say('  f/%-4g %.1f s  r1 %s | r2 %s | thin r1 %s' % (
            f / 100, SHUTTER[f], ' '.join('%6.1f' % v for v in w[0]), ' '.join('%6.1f' % v for v in w[1]),
            ' '.join('%6.1f' % v for v in wt)))

    # ---------------- furnace: round 2 of f/8 and f/11 by where the tile focuses
    say('\nFURNACE: null r2/r1 at f/8 and f/11, tiles split by the run position of their best focus (r2 frames '
        'before index 16 at f/8 ran with the furnace on), bands 0.10-0.20 | 0.20-0.30 | 0.30-0.40')
    out['furnace'] = {}
    for f in (800, 1100, 560):
        a = FS.index(f)
        fur = d['furnace'][a, 1]
        zi = np.searchsorted(POS, fits[(f, 1)]['z0'][det])
        on = np.array([fur[max(0, min(NPOS - 1, i))] for i in zi])
        res = {}
        for nm, msk in (('furnace on at focus', on), ('furnace off at focus', ~on)):
            if msk.sum() < 20:
                res[nm] = dict(n=int(msk.sum()))
                continue
            vals = [ratio(H(f, 1)[msk][:, list(g)].sum(1), H(f, 0)[msk][:, list(g)].sum(1), blk[msk])
                    for g in groups[:3]]
            res[nm] = dict(n=int(msk.sum()), r=[v[0] for v in vals], ci=[v[1] for v in vals])
        out['furnace'][f] = res
        say('  f/%-4g frames with the furnace on in round 2: %d; %s' % (
            f / 100, fur.sum(), '; '.join('%s n %d %s' % (k, v['n'], ' '.join('%.3f' % x for x in v.get('r', [])))
                                          for k, v in res.items())))

    # ---------------- colour
    say('\nCOLOUR: red and blue on their own lattices (aliased past 0.25, indicative); ratio to f/8 at each '
        'channel\'s own best focus (bands 0.05-0.10 .. 0.20-0.25), round 1; focus (0.10-0.20) minus green\'s')
    out['colour'] = {}
    for ch in ('R', 'B'):
        nz = noise_fit_ch(d, fit_sel, ch, 4)
        fc = {}
        for a, f in enumerate(FS):
            for r in (0,):
                m = d['m' + ch][a, r]
                m2 = d['m2' + ch][a, r]
                N = nz[a][:, 0][None, None, :] + nz[a][:, 1][None, None, :] * m2[..., None]
                Ac = (d['P' + ch][a, r] - N) / np.maximum(m, 1)[..., None] ** 2
                c = Ac[:, tsel, :]
                Af, z0, s, im, r2 = gauss_fit(c[..., 1:3].sum(-1), POS)
                h = np.zeros((len(tsel), 4))
                for b in range(4):
                    h[:, b] = fixed_fit(c[..., b], z0)[0]
                fc[f] = dict(z0=z0, h=h, r2=r2)
        out['colour'][ch] = {}
        for f in FS:
            ok = (fc[f]['r2'] > 0.6) & (fc[800]['r2'] > 0.6)
            vals = [ratio(fc[f]['h'][ok, b], fc[800]['h'][ok, b], blk[ok]) for b in range(4)]
            dzg = float(np.median((fc[f]['z0'] - fits[(f, 0)]['z0'][det])[fc[f]['r2'] > 0.6]))
            out['colour'][ch][f] = dict(n=int(ok.sum()), r=[v[0] for v in vals], ci=[v[1] for v in vals],
                                        focus_minus_green=dzg)
            say('  %s f/%-4g n %4d  %s  | focus - green %+.1f' % (
                ch, f / 100, ok.sum(), ' '.join('%.3f [%.2f,%.2f]' % (v[0], *v[1]) for v in vals), dzg))

    (RES / 'an.json').write_text(json.dumps(out, indent=1, default=float) + '\n')
    (RES / 'an.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
