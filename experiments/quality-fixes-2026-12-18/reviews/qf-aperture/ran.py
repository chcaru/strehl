"""Review qf-review-aperture, step 2: coherent transfer ratios between apertures, from rscan.py's spectra.

    python -I ran.py all        every table: results/ran.json and results/ran.log

Definitions (fixed in this header before any aperture ratio was computed):

- THE ESTIMATOR (different in kind from the lane's band POWERS): a coherent transfer ratio through a probe.
  For a tile, an aperture run X (one round) and a probe frame P of another run (the other round), per lens position
  i of X:  c_X(i, b) = Re sum_{bins of band b} F_X(i) conj(F_P) exp(+2 pi i f.d) / (m_X(i) m_P),
  with d the sub-pixel displacement of X(i) against P from the cross-spectrum's phase in 0.02 to 0.09 cycles/px
  (weighted least squares on the phase slope), m the tile's Hann-weighted level (so the exposure leaves the ratio).
  Its expected value is sum |S|^2 H_X H_P over the band: LINEAR in X's transfer. The ratio of X to f/8 of the same
  round through the same probe, R = sum_tiles c_X / sum_tiles c_8 (each at its own best focus), is therefore an
  AMPLITUDE ratio of transfers (scene- and probe-weighted), with no noise bias and no noise model: noise of X, of
  f/8 and of the probe are independent. A detail that X carries with a reversed sign (contrast reversal) counts
  negative here, positive in a power.
  Fooled DOWN by misregistration left after d (cos 2 pi f e), by focus that differs between X and P only through
  H_P's weighting (common to numerator and denominator), and by a probe that carries nothing in the band (noise
  only, not bias). Fooled UP by nothing independent between X and P; pixel-tied pattern is common to all frames
  (it would favour no aperture at equal level).
- PROBES: the f/6.3 run of the other round for f/5.6, f/7.1 and f/8, the f/7.1 run of the other round for f/6.3
  (a probe of X's own aperture might register better with X), and as a check the f/8 run of the other round for
  every aperture (which, if registration favours like with like, favours f/8). The probe frame for a tile is the
  probe run's own best focus there (focus-band power, below).
- BEST FOCUS of a run at a tile: the focus-band (0.10 to 0.20 cycles/px) contrast power of every frame (all tiles'
  stats; its signal is 30 times the noise or more on every candidate), smoothed [1 2 1], its maximum, then a
  parabola through the three raw values there: z_f (in lens positions, sub-frame).
- PEAK ESTIMATORS for c_X(., b) over the 9 positions around z_f:
  (a) `at_focus`: the parabola through the three values about round(z_f), read at z_f;
  (b) `own_max`: the band's own largest sample;
  (c) `own_parab`: a parabola through the band's own largest sample and its neighbours, at its vertex (clamped to
      +-1 position, never above 1.5 times the largest sample);
  (d) `lane_fit`: the lane's fixed-z0 Gaussian fit (z0 = z_f, width free from s = 6 units, its S_GRID), copied
      from an.py's `fixed_fit` unchanged in effect.
- AGGREGATE: ratio of sums over tiles (amplitude); 5 to 95 % from a block bootstrap (512 px blocks, 400 draws).
  Also the median of per-tile ratios where the band is strong (to 0.25).
- TILES: rscan.py's candidates (from f/8 round 1 alone), then kept only if never near clipping (raw under 15000) in
  any frame of any run, and z_f inside positions 2..30 for every run read.

Noise and level (part 1.2): the per-frame power P_b of each tile at its peak, the white-noise floor of the review's
per-site model through this pipeline, N_b = U_b (0.404 m2 + 1.78) (qh-compute review; the lane measured the same
slope), and the lane's kind of ratio sqrt(sum (P - k N) / sum (P_8 - k N_8)) for k = 0, 0.8, 1, 1.2, beside the
coherent one. Level: each tile's mean over all 33 positions against f/8 of the same round, by radius.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rscan as R  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
OUT = R.OUT
NPOS = 33
FS = [560, 630, 710, 800, 1100]
SHUTTER = {560: 0.5, 630: 0.6, 710: 0.8, 800: 1.0, 1100: 2.0}
E = R.G_EDGES
NB = len(E) - 1
BANDS = list(range(1, NB))          # 0.05-0.10 .. 0.45-0.50
GFR = np.hypot(R.GFY, R.GFX)
BAND_OF = np.full(len(GFR), -1)
for _b in range(NB):
    BAND_OF[(GFR >= E[_b]) & (GFR < E[_b + 1])] = _b
REGB = (GFR >= 0.02) & (GFR < 0.09)
REG2 = (GFR >= 0.10) & (GFR < 0.20)
# `python -I ran.py all refine`: after the low-band displacement, a second one from the phase in 0.10-0.20 (the
# in-focus detail's own place), applied on top; the residual is then read in 0.20-0.30. Without `refine` (the first
# run, kept as results/ran-lowreg.*) the low band alone places the frames.
REFINE = 'refine' in sys.argv
CREG2 = None
CFR = np.hypot(R.CFY, R.CFX)
C_EDGES = [0.05, 0.10, 0.15, 0.20, 0.25]
CBAND_OF = np.full(len(CFR), -1)
for _b in range(4):
    CBAND_OF[(CFR >= C_EDGES[_b]) & (CFR < C_EDGES[_b + 1])] = _b
CREG = (CFR >= 0.02) & (CFR < 0.05)
POSU = None
S_GRID = np.concatenate([np.arange(6, 40, 2), np.arange(40, 120, 5), np.arange(120, 400, 20)]).astype(float)
_cache = {}


def run_key(r, f):
    return 'r%d-f%d' % (r, f)


def stats(key):
    if ('s', key) not in _cache:
        _cache[('s', key)] = dict(np.load(OUT / ('stats-%s.npz' % key)))
    return _cache[('s', key)]


def spec(key, ch='G'):
    return np.load(OUT / ('%s-%s.npy' % (key, ch)), mmap_mode='r')


def focus(key, cand):
    """z_f (fractional position index) and the rounded index, per candidate, from the focus-band contrast power."""
    st = stats(key)
    m = st['m'][:, cand]
    p = (st['P'][:, cand, 2] + st['P'][:, cand, 3]) / np.maximum(m, 1) ** 2
    ps = p.copy()
    ps[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    i = np.clip(np.argmax(ps, 0), 1, NPOS - 2)
    c = np.arange(len(cand))
    y0, y1, y2 = p[i - 1, c], p[i, c], p[i + 1, c]
    den = y0 - 2 * y1 + y2
    off = np.where(den < 0, 0.5 * (y0 - y2) / np.where(den < 0, den, -1), 0)
    return i + np.clip(off, -1, 1), np.argmax(ps, 0)


def phase_shift(X, fy, fx, sel):
    """Weighted LS of the phase slope: X ~ |X| exp(-2 pi i f.d). Returns d (n, 2)."""
    Xr = X[:, sel]
    w = np.abs(Xr)
    ph = np.angle(Xr)
    fyy, fxx = fy[sel], fx[sel]
    a11 = (w * fyy * fyy).sum(1)
    a12 = (w * fyy * fxx).sum(1)
    a22 = (w * fxx * fxx).sum(1)
    b1 = (w * fyy * ph).sum(1)
    b2 = (w * fxx * ph).sum(1)
    det = a11 * a22 - a12 * a12
    det = np.where(det == 0, np.inf, det)
    dy = -(a22 * b1 - a12 * b2) / det / (2 * np.pi)
    dx = -(a11 * b2 - a12 * b1) / det / (2 * np.pi)
    return np.stack([dy, dx], 1)


def coherent(keyX, keyP, cand, sel, ch='G', plant=None, shuffle=False, resid=False, post=None, half=4,
             absolute=False):
    """c_X(k, tile, band) for k = -4..4 about X's own focus; the probe at its own focus. Returns c, z_f(X), valid,
    and (optionally) the residual displacement left after registration, measured in 0.10-0.20."""
    zX, _ = focus(keyX, cand)
    zP, _ = focus(keyP, cand)
    jP = np.clip(np.round(zP).astype(int), 0, NPOS - 1)
    tid = np.arange(len(cand))
    GX, GP = spec(keyX, ch), spec(keyP, ch)
    FP = np.asarray(GP[jP, tid])
    if shuffle:
        FP = FP[np.random.default_rng(5).permutation(len(FP))]
    mX = stats(keyX)['m'][:, cand] if ch == 'G' else stats(keyX)['m' + ch][:, cand]
    mP = (stats(keyP)['m'] if ch == 'G' else stats(keyP)['m' + ch])[jP, cand]
    if ch == 'G':
        fy, fx, bof, nb, regsel = R.GFY, R.GFX, BAND_OF, NB, REGB
    else:
        fy, fx, bof, nb, regsel = R.CFY, R.CFX, CBAND_OF, 4, CREG
    iz = np.round(zX).astype(int) if not absolute else np.zeros(len(cand), int)
    ks = range(-half, half + 1) if not absolute else range(NPOS)
    c = np.full((len(ks), len(cand), nb), np.nan)
    res = np.full((len(ks), len(cand), 2), np.nan)
    for kk, k in enumerate(ks):
        i = iz + k
        ok = (i >= 0) & (i < NPOS)
        ii = np.clip(i, 0, NPOS - 1)
        FX = np.asarray(GX[ii, tid])
        if plant is not None:
            FX = plant(FX, fy, fx)
        X = FX * np.conj(FP)
        d = phase_shift(X, fy, fx, regsel)
        X = X * np.exp(2j * np.pi * (fy[None] * d[:, :1] + fx[None] * d[:, 1:]))
        if REFINE:
            sel2 = REG2 if ch == 'G' else (CFR >= 0.05) & (CFR < 0.15)
            d2 = phase_shift(X, fy, fx, sel2)
            X = X * np.exp(2j * np.pi * (fy[None] * d2[:, :1] + fx[None] * d2[:, 1:]))
        if post is not None:
            X = post(X, fy, fx)
        if resid:
            rsel = ((GFR >= 0.20) & (GFR < 0.30)) if REFINE else REG2
            res[kk] = phase_shift(X, fy, fx, rsel if ch == 'G' else CREG)
        Xr = X.real
        for b in range(nb):
            c[kk, :, b] = Xr[:, bof == b].sum(1) / (np.maximum(mX[ii, tid], 1) * np.maximum(mP, 1))
        c[kk, ~ok] = np.nan
    return c, zX, res


def peaks(c, zX, how):
    """c (9, n, nb) about round(zX): the peak per tile and band by estimator `how`."""
    n, nb = c.shape[1], c.shape[2]
    tid = np.arange(n)
    frac = zX - np.round(zX)
    out = np.full((n, nb), np.nan)
    for b in range(nb):
        cb = c[:, :, b]
        if how == 'at_focus':
            y0, y1, y2 = cb[3], cb[4], cb[5]
            out[:, b] = y1 + 0.5 * frac * (y2 - y0) + 0.5 * frac ** 2 * (y2 - 2 * y1 + y0)
        elif how == 'own_max':
            out[:, b] = np.nanmax(cb, 0)
        elif how == 'own_parab':
            j = np.clip(np.nanargmax(np.where(np.isnan(cb), -np.inf, cb), 0), 1, 7)
            y0, y1, y2 = cb[j - 1, tid], cb[j, tid], cb[j + 1, tid]
            den = y0 - 2 * y1 + y2
            off = np.where(den < 0, np.clip(0.5 * (y0 - y2) / np.where(den < 0, den, -1), -1, 1), 0)
            v = y1 - 0.25 * (y0 - y2) * off
            out[:, b] = np.minimum(v, 1.5 * np.nanmax(cb, 0))
        elif how == 'lane_fit':
            z = np.arange(-4, 5, dtype=float)[:, None] * 15.0      # lens units about round(zX)
            z0 = frac * 15.0
            best = np.full(n, np.inf)
            A = np.zeros(n)
            cw = np.nan_to_num(cb)
            cc = (cw ** 2).sum(0)
            for s in S_GRID:
                g = np.exp(-(z - z0[None]) ** 2 / (2 * s * s))
                gg = (g * g).sum(0)
                cg = (cw * g).sum(0)
                a = cg / gg
                r = cc - a * cg
                bt = r < best
                best = np.where(bt, r, best)
                A = np.where(bt, a, A)
            out[:, b] = A
    return out


def blocks(cand):
    ty, tx = np.divmod(cand, R.NX)
    return ((ty * R.T) // 512) * 100 + (tx * R.T) // 512


def ratio(hx, hy, blk, boots=400, seed=3):
    def r(ix):
        return hx[ix].sum() / hy[ix].sum()
    val = r(np.arange(len(hx)))
    ub = np.unique(blk)
    mem = {k: np.nonzero(blk == k)[0] for k in ub}
    rng = np.random.default_rng(seed)
    bs = np.array([r(np.concatenate([mem[k] for k in rng.choice(ub, len(ub))])) for _ in range(boots)])
    return float(val), [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))]


def diffraction(nu, N, lam=0.53, pitch=3.76):
    nc = pitch / (lam * N)
    x = np.clip(np.asarray(nu, float) / nc, 0, 1)
    return (2 / np.pi) * (np.arccos(x) - x * np.sqrt(1 - x * x))


def band_ratio_diff(Nx, N8, b, Np, lam=0.53):
    """Expected coherent ratio by diffraction: sum w H_x H_p / sum w H_8 H_p over the band, w = 1/f^2 scene power x
    annulus f (the probe's transfer H_p weights both)."""
    nus = np.linspace(E[b], E[b + 1], 41)[:-1] + (E[b + 1] - E[b]) / 80
    w = 1 / nus
    hp = diffraction(nus, Np, lam)
    return float((w * diffraction(nus, Nx, lam) * hp).sum() / max((w * diffraction(nus, N8, lam) * hp).sum(), 1e-30))


def main():
    lines = []
    out = {}

    def say(s=''):
        print(s, flush=True)
        lines.append(s)

    cand = np.load(OUT / 'candidates.npy')
    U = np.array(json.loads((RES / 'r-units.json').read_text())['UG'])
    keys = [run_key(r, f) for r in (1, 2) for f in FS]
    # ------------------------------------------------ tiles
    clip = np.zeros(len(cand), bool)
    inside = np.ones(len(cand), bool)
    for k in keys:
        clip |= stats(k)['max'][:, cand].max(0) >= 15000
        z, _ = focus(k, cand)
        inside &= (z >= 2) & (z <= 30)
    keep = ~clip & inside
    sel = cand[keep]
    ty, tx = np.divmod(sel, R.NX)
    rad = np.hypot(ty * R.T + 32 - R.H / 2, tx * R.T + 32 - R.W / 2) / np.hypot(R.H / 2, R.W / 2)
    blk = blocks(sel)
    say('TILES: candidates %d (f/8 round 1 rule), clipped somewhere %d, peak outside positions 3..31 in some run %d, '
        'kept %d; radius p10/p50/p90 %.2f %.2f %.2f' % (len(cand), clip.sum(), (~inside).sum(), keep.sum(),
                                                       *np.percentile(rad, [10, 50, 90])))
    out['tiles'] = dict(candidates=int(len(cand)), clipped=int(clip.sum()), outside=int((~inside).sum()),
                        kept=int(keep.sum()), radius_p10_p50_p90=[float(v) for v in np.percentile(rad, [10, 50, 90])])
    shifts = {k: stats(k)['shifts'].tolist() for k in keys}
    spreads = {k: np.median(stats(k)['spreads'], 0).tolist() for k in keys}
    out['shifts'] = shifts
    say('REGISTRATION (even whole-px shift to f/8 r1, first/last frame; median per-tile spread): ' + '; '.join(
        '%s %s..%s %s' % (k, shifts[k][0], shifts[k][-1], spreads[k]) for k in keys))

    cache = {}

    def get(kx, kp, plant=None, shuffle=False, resid=False, tag=None, post=None):
        key = (kx, kp, tag, shuffle, resid)
        if key not in cache:
            cache[key] = coherent(kx, kp, cand, None, plant=plant, shuffle=shuffle, resid=resid, post=post)
        c, z, res = cache[key]
        return c[:, keep], z[keep], res[:, keep]

    hows = ['at_focus', 'own_max', 'own_parab', 'lane_fit']

    def table(label, kx, k8, kp, how='at_focus', **kw):
        cx, zx, _ = get(kx, kp, **kw)
        c8, z8, _ = get(k8, kp)
        hx, h8 = peaks(cx, zx, how), peaks(c8, z8, how)
        vals = [ratio(hx[:, b], h8[:, b], blk) for b in BANDS]
        say('  %-34s ' % label + ' '.join('%6.3f' % v[0] for v in vals))
        say('  %-34s ' % '' + ' '.join('%6s' % ('%.2f' % (v[1][1] - v[1][0])) for v in vals))
        return dict(r=[v[0] for v in vals], ci=[v[1] for v in vals])

    hdr = '  %-34s ' % 'bands (start, cycles/px)' + ' '.join('%6.2f' % E[b] for b in BANDS)
    # ------------------------------------------------ controls
    say('\nCONTROLS (coherent ratio, at_focus; second line: width of the 5-95 % interval)')
    say(hdr)
    out['controls'] = {}
    out['controls']['shuffled_probe'] = table('f/8 r1, probe tiles shuffled / true', 'r1-f800', 'r1-f800', 'r2-f630',
                                              shuffle=True, tag='shuf')

    def blur(sig):
        return lambda F, fy, fx: F * np.exp(-2 * np.pi ** 2 * sig ** 2 * (fy ** 2 + fx ** 2))[None]

    def mis(e):
        return lambda X, fy, fx: X * np.exp(-2j * np.pi * fx * e)[None]   # applied after the registration

    out['controls']['blur0p5'] = table('f/8 r1 blurred 0.5 px / f/8 r1', 'r1-f800', 'r1-f800', 'r2-f630',
                                       plant=blur(0.5), tag='blur')
    exp_blur = []
    for b in BANDS:
        nus = np.linspace(E[b], E[b + 1], 41)
        exp_blur.append(float(np.mean(np.exp(-2 * np.pi ** 2 * 0.25 * nus ** 2))))
    say('  %-34s ' % 'expected (Gaussian 0.5 px, band mean)' + ' '.join('%6.3f' % v for v in exp_blur))
    out['controls']['blur0p5_expected'] = exp_blur
    out['controls']['mis0p25'] = table('f/8 r1 misplaced 0.25 px / f/8 r1', 'r1-f800', 'r1-f800', 'r2-f630',
                                       post=mis(0.25), tag='mis')
    exp_mis = []
    for b in BANDS:
        nus = np.linspace(E[b], E[b + 1], 41)
        th = np.linspace(0, np.pi / 2, 91)
        exp_mis.append(float(np.mean(np.cos(2 * np.pi * 0.25 * nus[:, None] * np.cos(th)[None]))))
    say('  %-34s ' % 'expected (cos 2 pi f e, ring mean)' + ' '.join('%6.3f' % v for v in exp_mis))
    out['controls']['mis0p25_expected'] = exp_mis
    out['controls']['f11'] = table('f/11 r1 / f/8 r1 (known loss)', 'r1-f1100', 'r1-f800', 'r2-f630')
    # residual misregistration after the registration, 0.10-0.20 band, rms per component (px)
    say('\nRESIDUAL DISPLACEMENT after registration, read in %s (median |d| per component, px), at focus:' % ('0.20-0.30' if REFINE else '0.10-0.20'))
    out['residual'] = {}
    for kx, kp in (('r1-f800', 'r2-f630'), ('r1-f710', 'r2-f630'), ('r1-f560', 'r2-f630'), ('r1-f630', 'r2-f710'),
                   ('r1-f800', 'r2-f800'), ('r1-f710', 'r2-f800')):
        _, _, res = get(kx, kp, resid=True, tag='res')
        rr = np.nanmedian(np.abs(res[4]), 0)
        out['residual']['%s|%s' % (kx, kp)] = rr.tolist()
        say('  %s through %s: dy %.3f dx %.3f' % (kx, kp, rr[0], rr[1]))
    # ------------------------------------------------ the ratios
    say('\nRATIOS: coherent amplitude ratio to f/8 of the same round, at each run\'s own best focus (at_focus)')
    say(hdr)
    out['ratios'] = {}
    for r, o in ((1, 2), (2, 1)):
        for f in (560, 630, 710, 1100):
            pr = 'r%d-f%d' % (o, 710 if f == 630 else 630)
            lab = 'r%d f/%g / f/8, probe %s' % (r, f / 100, pr)
            out['ratios'][lab] = table(lab, run_key(r, f), run_key(r, 800), pr)
            pr8 = 'r%d-f800' % o
            lab = 'r%d f/%g / f/8, probe %s' % (r, f / 100, pr8)
            out['ratios'][lab] = table(lab, run_key(r, f), run_key(r, 800), pr8)
    say('\nNULL: f/8 round 2 / f/8 round 1 (and f/7.1), probes of round 1 and 2')
    say(hdr)
    out['null'] = {}
    for f, pr in ((800, 'r1-f630'), (800, 'r2-f630'), (710, 'r1-f630'), (710, 'r2-f630')):
        lab = 'f/%g r2 / r1, probe %s' % (f / 100, pr)
        out['null'][lab] = table(lab, run_key(2, f), run_key(1, f), pr)
    # ------------------------------------------------ the peak estimators
    say('\nPEAK ESTIMATORS: round 1, probe r2-f630 (r2-f710 for f/6.3)')
    say(hdr)
    out['peaks'] = {}
    for how in hows:
        for f in (560, 630, 710, 1100):
            pr = 'r2-f710' if f == 630 else 'r2-f630'
            lab = '%s f/%g' % (how, f / 100)
            out['peaks'][lab] = table(lab, run_key(1, f), 'r1-f800', pr, how=how)
    # ------------------------------------------------ per-tile medians in strong bands
    say('\nMEDIAN OF PER-TILE RATIOS (at_focus), bands 0.05 to 0.30, round 1, probe r2-f630 (r2-f710 for f/6.3)')
    out['median_tile'] = {}
    for f in (560, 630, 710):
        pr = 'r2-f710' if f == 630 else 'r2-f630'
        cx, zx, _ = get(run_key(1, f), pr)
        c8, z8, _ = get('r1-f800', pr)
        hx, h8 = peaks(cx, zx, 'at_focus'), peaks(c8, z8, 'at_focus')
        med = [float(np.median(hx[:, b] / h8[:, b])) for b in range(1, 6)]
        out['median_tile'][f] = med
        say('  f/%g ' % (f / 100) + ' '.join('%.3f' % v for v in med))
    # ------------------------------------------------ by radius
    say('\nBY RADIUS (round 1, at_focus, probe r2-f630 / r2-f710), bands 0.10-0.20 | 0.20-0.30 | 0.30-0.40')
    out['radius'] = {}
    groups = [(2, 3), (4, 5), (6, 7)]
    for nm, rm in (('under 0.45', rad < 0.45), ('0.45 and over', rad >= 0.45)):
        row = {}
        for f in (560, 630, 710, 1100):
            pr = 'r2-f710' if f == 630 else 'r2-f630'
            cx, zx, _ = get(run_key(1, f), pr)
            c8, z8, _ = get('r1-f800', pr)
            hx, h8 = peaks(cx, zx, 'at_focus'), peaks(c8, z8, 'at_focus')
            row[f] = [ratio(hx[rm][:, list(g)].sum(1), h8[rm][:, list(g)].sum(1), blk[rm])[0] for g in groups]
        out['radius'][nm] = dict(n=int(rm.sum()), **{str(k): v for k, v in row.items()})
        say('  %-14s n %3d  ' % (nm, rm.sum()) + '  '.join('f/%g %s' % (f / 100, ' '.join('%.3f' % v for v in row[f]))
                                                           for f in row))
    # ------------------------------------------------ furnace: f/8 round 2 split by whether its focus frame ran with it
    man = R.manifest()
    fur = np.zeros(NPOS, bool)
    for row in man['raws']:
        if row['round'] == 2 and row['f_set'] == 800:
            fur[man['positions'].index(row['position_commanded'])] = row['thermostat']['state'] == 1
    z82, _ = focus('r2-f800', cand)
    on = fur[np.clip(np.round(z82[keep]).astype(int), 0, NPOS - 1)]
    say('\nFURNACE: null f/8 r2 / r1 (probe r1-f630) for tiles whose round-2 focus frame ran with the furnace on '
        '(%d) and off (%d); bands 0.10-0.20 | 0.20-0.30 | 0.30-0.40' % (on.sum(), (~on).sum()))
    cx, zx, _ = get('r2-f800', 'r1-f630')
    c8, z8, _ = get('r1-f800', 'r1-f630')
    hx, h8 = peaks(cx, zx, 'at_focus'), peaks(c8, z8, 'at_focus')
    out['furnace'] = {}
    for nm, msk in (('on', on), ('off', ~on)):
        v = [ratio(hx[msk][:, list(g)].sum(1), h8[msk][:, list(g)].sum(1), blk[msk])[0] for g in groups] \
            if msk.sum() >= 15 else []
        out['furnace'][nm] = dict(n=int(msk.sum()), r=v)
        say('  furnace %-3s n %3d  %s' % (nm, msk.sum(), ' '.join('%.3f' % x for x in v)))
    # ------------------------------------------------ colour
    say('\nCOLOUR (coherent, own lattice, bands 0.05-0.10 .. 0.20-0.25 sensor cycles/px; focus from green; read at '
        'the channel\'s own largest of the 9 samples (own_max), round 1, probe r2-f630)')
    out['colour'] = {}
    for ch in ('R', 'B'):
        c8, z8, _ = coherent('r1-f800', 'r2-f630', cand, None, ch=ch)
        h8 = peaks(c8[:, keep], z8[keep], 'own_max')
        out['colour'][ch] = {}
        for f in (560, 630, 710, 1100):
            cx, zx, _ = coherent(run_key(1, f), 'r2-f630', cand, None, ch=ch)
            hx = peaks(cx[:, keep], zx[keep], 'own_max')
            v = [ratio(hx[:, b], h8[:, b], blk) for b in range(4)]
            out['colour'][ch][f] = dict(r=[x[0] for x in v], ci=[x[1] for x in v])
            say('  %s f/%-4g %s' % (ch, f / 100, ' '.join('%.3f [%.2f,%.2f]' % (x[0], *x[1]) for x in v)))
    # ------------------------------------------------ noise floor and the lane-like power ratio (part 1.2)
    say('\nSIGNAL AND NOISE at each run\'s peak frame (round 1): sum over tiles of P_b / N_b - 1 (signal power over one '
        'frame\'s noise power) by band')
    say(hdr)
    out['snr'] = {}
    PN = {}
    for f in FS:
        k = run_key(1, f)
        st = stats(k)
        _, ip = focus(k, cand)
        ip = ip[keep]
        P = st['P'][ip, sel]
        m = st['m'][ip, sel]
        m2 = st['m2'][ip, sel]
        N = U[None, :] * (0.404 * m2 + 1.78)[:, None]
        PN[f] = (P / m[:, None] ** 2, N / m[:, None] ** 2)
        v = [float(P[:, b].sum() / N[:, b].sum() - 1) for b in BANDS]
        out['snr'][f] = v
        say('  f/%-31g ' % (f / 100) + ' '.join('%6.2f' % x for x in v))
    say('\nTHE LANE\'S KIND OF RATIO (power, then square root: amplitude) at the peak frame of the focus band, round 1, '
        'with the noise taken off k times: k = 0, 0.8, 1, 1.2; and the coherent ratio (at_focus)')
    say(hdr)
    out['debias'] = {}
    for f in (560, 630, 710):
        out['debias'][f] = {}
        for kk in (0.0, 0.8, 1.0, 1.2):
            (Px, Nx), (P8, N8) = PN[f], PN[800]
            v = [float(np.sqrt(max((Px[:, b] - kk * Nx[:, b]).sum(), 0) / (P8[:, b] - kk * N8[:, b]).sum()))
                 for b in BANDS]
            out['debias'][f][str(kk)] = v
            say('  %-34s ' % ('f/%g power, k %.1f' % (f / 100, kk)) + ' '.join('%6.3f' % x for x in v))
    # ------------------------------------------------ levels
    say('\nLEVELS: tile mean over the 33 positions against f/8 of the same round, median over lit unclipped tiles, '
        'by radius (0 centre, 1 corner); expected (8/N)^2 t')
    out['levels'] = {}
    st8 = {r: stats(run_key(r, 800)) for r in (1, 2)}
    tyA, txA = np.divmod(np.arange(R.NY * R.NX), R.NX)
    radA = np.hypot(tyA * R.T + 32 - R.H / 2, txA * R.T + 32 - R.W / 2) / np.hypot(R.H / 2, R.W / 2)
    lit = np.ones(R.NY * R.NX, bool)
    for k in keys:
        lit &= (stats(k)['m'].max(0) > 150) & (stats(k)['max'].max(0) < 15000)
    rbins = [(0, 0.3), (0.3, 0.45), (0.45, 0.6), (0.6, 0.8), (0.8, 1.01)]
    for f in FS:
        row = {}
        for r in (1, 2):
            lv = stats(run_key(r, f))['m'].mean(0) / np.maximum(st8[r]['m'].mean(0), 1)
            row[r] = [float(np.median(lv[lit & (radA >= a) & (radA < b)])) if (lit & (radA >= a) & (radA < b)).sum() > 20
                      else None for a, b in rbins] + [float(np.median(lv[lit]))]
        expd = (8 / (f / 100)) ** 2 * SHUTTER[f]
        neff = [8 * np.sqrt(SHUTTER[f] / row[r][-1]) for r in (1, 2)]
        out['levels'][f] = dict(expected=expd, r1=row[1], r2=row[2], n_from_light=neff,
                                radius_bins=rbins, n_lit=int(lit.sum()))
        say('  f/%-4g expected %.3f  r1 %s | r2 %s | N from light (f/8 as 8) %.2f %.2f' % (
            f / 100, expd, ' '.join('-' if v is None else '%.3f' % v for v in row[1]),
            ' '.join('-' if v is None else '%.3f' % v for v in row[2]), *neff))
    # ------------------------------------------------ physics: diffraction at fitted k
    say('\nPHYSICS: coherent ratio by diffraction alone (circular pupil, N_w = k N, lambda 0.53 um, pitch 3.76 um, '
        'scene 1/f^2, probe f/6.3 weighting); k fitted on f/11 / f/8 (round 1, bands to 0.30)')
    meas11 = np.array(out['ratios']['r1 f/11 / f/8, probe r2-f630']['r'])
    best = None
    for k in np.arange(1.6, 3.01, 0.01):
        pred = np.array([band_ratio_diff(11 * k, 8 * k, b, 6.3 * k) for b in BANDS])
        err = ((pred[:5] - meas11[:5]) ** 2).sum()
        if best is None or err < best[0]:
            best = (err, k, pred)
    kfit = float(best[1])
    out['physics'] = dict(k_fit_on_f11=kfit)
    say('  k fitted on f/11: %.2f (f/8 N_w %.1f, band end %.3f cycles/px)' % (kfit, 8 * kfit, 3.76 / (0.53 * 8 * kfit)))
    for kk in (kfit, 2.25):
        say('  k %.2f' % kk)
        say(hdr)
        out['physics']['k%.2f' % kk] = {}
        for f in (560, 630, 710, 1100):
            pred = [band_ratio_diff(f / 100 * kk, 8 * kk, b, 6.3 * kk) for b in BANDS]
            meas = out['ratios']['r1 f/%g / f/8, probe r2-f%s' % (f / 100, '710' if f == 630 else '630')]['r']
            share = [m_ / p_ if p_ > 0.05 else float('nan') for m_, p_ in zip(meas, pred)]
            out['physics']['k%.2f' % kk][f] = dict(pred=pred, meas=meas, meas_over_pred=share)
            say('  %-34s ' % ('f/%g diffraction' % (f / 100)) + ' '.join('%6.3f' % v for v in pred))
            say('  %-34s ' % ('f/%g measured / diffraction' % (f / 100)) + ' '.join('%6.3f' % v for v in share))
    # light-derived f-numbers
    say('  with each run\'s f-number from its light (f/8 taken as f/8): k %.2f' % kfit)
    out['physics']['from_light'] = {}
    for f in (560, 630, 710):
        nl = out['levels'][f]['n_from_light'][0]
        pred = [band_ratio_diff(nl * kfit, 8 * kfit, b, 6.3 * kfit) for b in BANDS]
        meas = out['ratios']['r1 f/%g / f/8, probe r2-f%s' % (f / 100, '710' if f == 630 else '630')]['r']
        out['physics']['from_light'][f] = dict(N=nl, pred=pred, meas_over_pred=[m_ / p_ if p_ > 0.05 else float('nan')
                                                                                for m_, p_ in zip(meas, pred)])
        say('  %-34s ' % ('f/%g as f/%.2f diffraction' % (f / 100, nl)) + ' '.join('%6.3f' % v for v in pred))
    RES.mkdir(exist_ok=True)
    tag = 'ran-refine' if REFINE else 'ran-lowreg'
    (RES / (tag + '.json')).write_text(json.dumps(out, indent=1, default=float) + '\n')
    (RES / (tag + '.log')).write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
