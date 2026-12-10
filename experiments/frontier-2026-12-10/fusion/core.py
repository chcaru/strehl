"""Fusion lane core: one tile's planes -> depth, registration, coherent through-focus widths, estimators.

A tile is `planes` (sorted plane indices) and `rep[k]` = list of replicas of plane k (384 x 384 float64):
  raw route    : two replicas, the green from the G1-site members and from the G2-site members (independent
                 sensor noise, shared motion and optics);
  engine route : one replica, the green of the engine's single-plane render through the stack's own map.

Two ways to make the two independent estimates the scoring needs:
  split 'sites'  (raw route): every plane feeds both; estimate A from the first replicas, B from the second.
                 Noise = auto - cross is sensor noise only. Blind to anything the two replicas share: weight
                 noise (the weights are shared, as in the fold), motion, depth error, fixed pattern that
                 follows the scene. Fixed pattern of the photosites counts as noise.
  split 'planes' : A from even planes, B from odd planes. Sees weight noise and motion between planes as
                 noise; halves the plane density; fixed pattern common to both parities counts as signal.
"""
import numpy as np
from scipy import ndimage

import fz

K5 = np.array([1, 4, 6, 4, 1], float) / 16
GAIN_DN_PER_E, READ_DN = 0.4040, 1.334          # A7CR ISO 100 (audit capture reference)
RB = fz.BAND_OF_RING
MID = (RB == 0) | (RB == 1)
S_GRID = np.exp(np.linspace(np.log(0.6), np.log(160.0), 200))


# ---------------------------------------------------------------- pyramid
def blur5(a):
    return ndimage.convolve1d(ndimage.convolve1d(a, K5, axis=0, mode='reflect'), K5, axis=1, mode='reflect')


def reduce(a):
    return blur5(a)[::2, ::2]


def expand(a, shape):
    up = np.zeros(shape)
    up[::2, ::2] = a
    return 4 * blur5(up)


def lap(img, n):
    out, g = [], img
    for _ in range(n):
        r = reduce(g)
        out.append(g - expand(r, g.shape))
        g = r
    return out, g


def collapse(levels, base):
    g = base
    for L in reversed(levels):
        g = expand(g, L.shape) + L
    return g


_BETA = {}


def beta(n):
    """Variance of each Laplacian level's coefficients for unit white noise (measured once)."""
    if n not in _BETA:
        rng = np.random.default_rng(7)
        acc = np.zeros(n)
        for _ in range(4):
            lv, _b = lap(rng.standard_normal((512, 512)), n)
            acc += [np.var(L[8:-8, 8:-8]) for L in lv]
        _BETA[n] = acc / 4
    return _BETA[n]


# ---------------------------------------------------------------- tile preparation
class Tile:
    pass


def prepare(planes, rep, lag_max=10, depth_hint=None, do_register=True, log=None, chain=False):
    """-> Tile with depth D, registered replicas, spectra. None if the depth is not inside the planes."""
    tl = Tile()
    nrep = len(rep[planes[0]])
    mean = {k: sum(rep[k]) / nrep for k in planes}
    c = slice(fz.M, fz.M + fz.T)
    level = float(np.mean([mean[k][c, c].mean() for k in planes]))
    kz = np.array(planes, float)
    F0 = {k: [fz.spec(r, level) for r in rep[k]] for k in planes}
    if nrep == 2:
        e = np.array([fz.cross(F0[k][0], F0[k][1])[MID].sum() for k in planes])
        D, w, A = fz.gauss_peak(kz, np.maximum(e, 0))
    else:
        e = np.array([fz.cross(F0[planes[i]][0], F0[planes[i + 1]][0])[MID].sum() for i in range(len(planes) - 1)])
        D, w, A = fz.gauss_peak(0.5 * (kz[:-1] + kz[1:]), np.maximum(e, 0))
    if not np.isfinite(D):
        return None
    step = planes[1] - planes[0]
    if D < planes[0] + 4 * step or D > planes[-1] - 4 * step:
        return None
    kref = min(planes, key=lambda k: abs(k - D))
    near = [k for k in planes if abs(k - D) <= lag_max * step + 0.5 * step]
    sh = {kref: (0.0, 0.0)}
    if do_register and chain:
        # steep relief (a plane only holds an in-focus strip): planes far apart share no sharp detail, so each
        # plane is registered to its neighbour and the increments summed; a quadratic through the sums
        # replaces any sum more than 0.15 px off it (focus breathing and drift are smooth in the plane index)
        inc = {}
        for i in range(len(near) - 1):
            inc[i] = fz.register(mean[near[i]], mean[near[i + 1]])
        cum = np.zeros((len(near), 2))
        for i in range(len(near) - 1):
            cum[i + 1] = cum[i] + np.array(inc[i])
        i0 = near.index(kref)
        cum -= cum[i0]
        ks = np.array(near, float)
        for ax in (0, 1):
            cf = np.polyfit(ks, cum[:, ax], 2)
            fit = np.polyval(cf, ks)
            for _ in range(2):
                okp = np.abs(cum[:, ax] - fit) <= 0.3
                cf = np.polyfit(ks[okp], cum[okp, ax], 2)
                fit = np.polyval(cf, ks)
            bad = np.abs(cum[:, ax] - fit) > 0.15
            cum[bad, ax] = fit[bad]
        # register(ref, mov) returns the shift to apply to mov; summed along the chain it is the shift that
        # brings plane i onto kref
        for i, k in enumerate(near):
            sh[k] = (float(cum[i, 0]), float(cum[i, 1]))
    elif do_register:
        for k in near:
            if k != kref:
                sh[k] = fz.register(mean[kref], mean[k])
        # a robust line through the well-conditioned shifts; far planes that disagree take the line
        ks = np.array(near, float)
        for ax in (0, 1):
            v = np.array([sh[k][ax] for k in near])
            ok = np.abs(ks - D) <= 5 * step
            cf = np.polyfit(ks[ok], v[ok], 1)
            fit = np.polyval(cf, ks)
            bad = np.abs(v - fit) > 0.35
            v[bad] = fit[bad]
            for k, x in zip(near, v):
                s = list(sh[k])
                s[ax] = float(x)
                sh[k] = tuple(s)
    else:
        for k in near:
            sh[k] = (0.0, 0.0)
    tl.planes, tl.near, tl.D, tl.w, tl.level, tl.kref, tl.sh, tl.nrep, tl.step = planes, near, float(D), float(w), level, kref, sh, nrep, step
    tl.img = {k: [fz.shift_img(r, *sh[k]) if sh[k] != (0.0, 0.0) else r for r in rep[k]] for k in near}
    tl.F = {k: [fz.spec(r, level) for r in tl.img[k]] for k in near}
    tl.F0 = {k: F0[k] for k in near}
    tl.peak = float(max(r.max() for k in near for r in rep[k]))
    return tl


def cross_matrix(tl, key='F'):
    """X[i, j, ring]: noise-free cross power of planes near[i], near[j]. The diagonal is the cross of the two
    replicas of one plane (raw route) or NaN (engine route)."""
    F = getattr(tl, key)
    near = tl.near
    n = len(near)
    X = np.full((n, n, fz.NR), np.nan)
    Fm = {k: sum(F[k]) / tl.nrep for k in near}
    for i, a in enumerate(near):
        for j, b in enumerate(near):
            if j < i:
                X[i, j] = X[j, i]
            elif j == i:
                if tl.nrep == 2:
                    X[i, i] = fz.cross(F[a][0], F[a][1])
            else:
                X[i, j] = fz.cross(Fm[a], Fm[b])
    return X


def fit_lag_widths(tiles, key='X', m_window=2.0, bands=False):
    """Coherent amplitude width s per ring (or per band), in plane INDEX units, from the lag dependence alone:
    X(a, b) = A(tile, m) exp(-(b - a)^2 / 4 s^2), m = (a + b) / 2 free per tile and midpoint. Depth relief
    inside a tile changes A(m), not the lag dependence, so the width is the per-point one.
    Pairs with |m - D| <= m_window steps; a != b only unless the diagonal is noise-free (raw route)."""
    groups = []
    for tl in tiles:
        X = getattr(tl, key)
        if bands:
            X = np.stack([X[:, :, RB == b].sum(2) for b in range(3)], 2)
        near = np.array(tl.near, float)
        byM = {}
        for i in range(len(near)):
            for j in range(i, len(near)):
                if not np.isfinite(X[i, j, 0]):
                    continue
                m = 0.5 * (near[i] + near[j])
                if abs(m - tl.D) > m_window * tl.step:
                    continue
                byM.setdefault(m, []).append((near[j] - near[i], X[i, j]))
        for m, rows in byM.items():
            if len(rows) >= 4:
                groups.append((np.array([r[0] for r in rows]), np.stack([r[1] for r in rows])))
    nq = 3 if bands else fz.NR
    out = np.full(nq, np.nan)
    for q in range(nq):
        best = np.inf
        norm = sum((x[:, q] ** 2).sum() for _l, x in groups)
        for s in S_GRID:
            tot = 0.0
            for lagv, x in groups:
                g = np.exp(-lagv ** 2 / (4 * s * s))
                A = (x[:, q] * g).sum() / (g * g).sum()
                tot += ((x[:, q] - A * g) ** 2).sum()
            if tot < best:
                best, out[q] = tot, s
        if norm <= 0:
            out[q] = np.nan
    return out


def lag_table(tiles, key='X', max_lag=14):
    """Non-parametric pair coherence against lag at the midpoint nearest D: sum X(m, lag) / sum X(m, lag0) per
    band, lag0 the smallest lag of that parity (0 on the raw route's even lags, else 1 or 2)."""
    acc = {}
    for tl in tiles:
        X = np.stack([getattr(tl, key)[:, :, RB == b].sum(2) for b in range(3)], 2)
        near = tl.near
        for m2 in (int(round(2 * tl.D / tl.step)) * tl.step, ):
            for parity_m2 in (m2, m2 + tl.step):
                rows = {}
                for i, a in enumerate(near):
                    for j in range(i, len(near)):
                        b = near[j]
                        if a + b == parity_m2 and np.isfinite(X[i, j, 0]):
                            rows[(b - a) // tl.step] = X[i, j]
                if not rows:
                    continue
                l0 = min(rows)
                for lg, v in rows.items():
                    if lg <= max_lag:
                        acc.setdefault(lg, []).append((v, rows[l0], l0))
    out = {}
    for lg in sorted(acc):
        num = sum(v for v, _p, _l in acc[lg])
        den = sum(p for _v, p, _l in acc[lg])
        out[int(lg)] = dict(ratio=(num / den).tolist(), lag0=int(acc[lg][0][2]), n=len(acc[lg]))
    return out


# ---------------------------------------------------------------- frequency-domain estimators (tile-constant depth)
def ring_field(s_ring):
    fr = np.hypot(fz.FY, fz.FX)
    idx = np.clip(np.digitize(fr, fz.bands.PROFILE_EDGES) - 1, 0, fz.NR - 1)
    return s_ring[idx]


def band_to_ring(s_band):
    return np.array([s_band[max(RB[r], 0)] for r in range(fz.NR)])


def fft_estimates(tl, ks, D, s_ring, s_band, cap, rng=None, shuffle=False):
    """-> dict label -> list over replicas of the estimate's spectrum, from planes ks (plane indices) about D.
    s in plane-index units. `shuffle`: the placebo, plane order permuted against the weights."""
    lag = {k: (k - D) for k in ks}
    use = [k for k in ks if abs(lag[k]) <= cap * tl.step]
    src = list(use)
    if shuffle:
        src = list(rng.permutation(use))
    order = sorted(use, key=lambda k: abs(lag[k]))
    F = tl.F
    nrep = tl.nrep
    out = {}
    out['nearest plane'] = [F[order[0]][r] for r in range(nrep)]
    out['mean of 3 nearest'] = [sum(F[k][r] for k in order[:3]) / 3 for r in range(nrep)]
    out['mean of all'] = [sum(F[k][r] for k in use) / len(use) for r in range(nrep)]
    sf_ring, sf_band = ring_field(s_ring), ring_field(band_to_ring(s_band))
    for label, sf, power in (('matched, ring widths', sf_ring, 1), ('matched, band widths', sf_band, 1),
                             ('soft power 8, noise-free weights from B2', None, 16)):
        num = [0] * nrep
        den = 0
        for k, ksrc in zip(use, src):
            if power == 16:
                wf = np.exp(-lag[k] ** 2 / (2 * s_band[1] ** 2)) ** 16
                den = den + wf
            else:
                wf = np.exp(-lag[k] ** 2 / (2 * sf * sf))
                den = den + wf * wf
            for r in range(nrep):
                num[r] = num[r] + wf * F[ksrc][r]
        out[label] = [n / den for n in num]
    return out


# ---------------------------------------------------------------- spatial estimators (per-pixel depth, pyramid bands)
NLEV = 5


def noise_var_map(mean_img, nrep_in_luma):
    """Per-sample noise variance of the luma (mean of the replicas), DN^2, from the injected model."""
    v = GAIN_DN_PER_E * np.maximum(ndimage.gaussian_filter(mean_img, 3), 0) + READ_DN ** 2
    return v / nrep_in_luma


def depth_map(tl, ks, lum_pyr):
    """Per-pixel depth (plane index units) from the luma's level 1 + level 2 energy through focus, 8 px cells."""
    E = []
    for k in ks:
        e1 = lum_pyr[k][0][1] ** 2
        e2 = expand(lum_pyr[k][0][2] ** 2, e1.shape)
        e = ndimage.uniform_filter(e1 + e2, 4, mode='reflect')
        E.append(ndimage.gaussian_filter(e, 2.0))
    E = np.stack(E)                                # planes, h/2, w/2
    kz = np.array(ks, float)
    i0 = np.clip(np.argmax(E, 0), 1, len(ks) - 2)
    ii, jj = np.indices(i0.shape)
    lm, l0, lp = (np.log(np.maximum(E[i0 + d, ii, jj], 1e-30)) for d in (-1, 0, 1))
    den = lm - 2 * l0 + lp
    off = np.where(den < 0, 0.5 * (lm - lp) / np.where(den < 0, den, -1), 0.0)
    D = kz[i0] + np.clip(off, -1, 1) * (kz[1] - kz[0])
    wgt = E.max(0)
    Ds = ndimage.gaussian_filter(D * wgt, 3.0) / np.maximum(ndimage.gaussian_filter(wgt, 3.0), 1e-30)
    return Ds                                       # at level-1 resolution (half)


def level_depth(Dhalf, lev, shape):
    """The half-resolution depth map brought to a level's grid."""
    if lev == 0:
        return np.clip(expand(Dhalf, shape), Dhalf.min(), Dhalf.max())
    d = Dhalf
    for _ in range(lev - 1):
        d = reduce(d)
    return d


def spatial_estimates(tl, ks, s_level, gate=2.0, p=8.0, ratio=2.0, mf_levels=3, floor=0.3, vscale=1.0, want=None,
                      kappa_lo=1.3, kappa_hi=1.8, em_smooth=0.0, v0=None, kappa_ref=None):
    """Spatial estimators from planes ks. -> dict label -> list over replicas of 384 x 384 images.
       'election'            : the fold's rule on a Laplacian pyramid of the full-resolution green, with the
                               four-shot fold's weight geometry: weights from the luma (mean of the replicas)
                               at levels >= 1 (the engine's half-resolution band 0 and coarser), level 0 takes
                               level 1's weights. Pooled evidence, hard floor, exponent p. No ensemble gate.
       'matched'             : levels < mf_levels as sum t L / sum t^2, t = exp(-(k - D(x))^2 / 2 s_level^2),
                               zero under `floor`; coarser levels and the base from the election.
       'matched normalised'  : sum t L / sum t on the same levels (the gain-losing form).
    """
    nrep = tl.nrep
    lum = {k: sum(tl.img[k]) / nrep for k in ks}
    lum_pyr = {k: lap(lum[k], NLEV) for k in ks}
    rep_pyr = {k: [lap(r, NLEV) for r in tl.img[k]] for k in ks} if nrep > 1 else {k: [lum_pyr[k]] for k in ks}
    b = beta(NLEV)
    v0 = (noise_var_map(sum(lum.values()) / len(ks), nrep) * vscale) if v0 is None else v0
    vmaps = [v0]
    for _ in range(NLEV - 1):
        vmaps.append(reduce(vmaps[-1]))
    # election weights per plane and level >= 1
    W, XS, SG = {}, {}, {}
    for k in ks:
        ev_prev = None
        wk = [None] * NLEV
        xk = [None] * NLEV
        sk = [None] * NLEV
        for lev in range(1, NLEV):
            L = lum_pyr[k][0][lev]
            e = blur5(L * L)
            unit = np.maximum(b[lev] * vmaps[lev], 1e-12)
            ev = e / unit if ev_prev is None else ratio * reduce(ev_prev) + e / unit
            nlev = (ratio ** lev - 1) / (ratio - 1)          # pooled levels: 1, 3, 7, ...
            eff = unit * ev / nlev
            fl = gate * unit
            wk[lev] = (np.maximum(eff - fl, 0) / fl / 64.0) ** p
            xk[lev] = np.maximum(eff - fl, 0) / fl                        # the election's excess ratio
            sk[lev] = np.where(eff > fl, np.maximum(eff - unit, 0), 0.0) / unit   # admitted signal energy, noise units
            ev_prev = ev
        wk[0] = np.maximum(expand(wk[1], lum[k].shape), 0)
        xk[0] = np.maximum(expand(xk[1], lum[k].shape), 0)
        sk[0] = np.maximum(expand(sk[1], lum[k].shape), 0)
        W[k] = wk
        XS[k] = xk
        SG[k] = sk
    out = {}
    elect_lv = [[None] * NLEV for _ in range(nrep)]
    for lev in range(NLEV):
        den = sum(W[k][lev] for k in ks)
        for r in range(nrep):
            num = sum(W[k][lev] * rep_pyr[k][r][0][lev] for k in ks)
            mean = sum(rep_pyr[k][r][0][lev] for k in ks) / len(ks)
            elect_lv[r][lev] = np.where(den > 0, num / np.where(den > 0, den, 1), mean)
    # base: weights of the coarsest level, reduced
    wb = {k: reduce(W[k][NLEV - 1]) for k in ks}
    denb = sum(wb.values())
    base = []
    for r in range(nrep):
        numb = sum(wb[k] * rep_pyr[k][r][1] for k in ks)
        meanb = sum(rep_pyr[k][r][1] for k in ks) / len(ks)
        base.append(np.where(denb > 0, numb / np.where(denb > 0, denb, 1), meanb))
    out['election'] = [collapse(elect_lv[r], base[r]) for r in range(nrep)]
    dk = float(ks[1] - ks[0])
    # the election at lower exponents on the fine levels (coarser levels and the base as elected)
    for pl in (1.0, 2.0):
        lv = [list(elect_lv[r]) for r in range(nrep)]
        for lev in range(mf_levels):
            den = sum(XS[k][lev] ** pl for k in ks)
            for r in range(nrep):
                num = sum(XS[k][lev] ** pl * rep_pyr[k][r][0][lev] for k in ks)
                lv[r][lev] = np.where(den > 0, num / np.where(den > 0, den, 1), elect_lv[r][lev])
        out['election p=%g on fine levels' % pl] = [collapse(lv[r], base[r]) for r in range(nrep)]
    # one pass, no depth: w = (signal energy)^q, q = (s_weight / s_level)^2 / 2, so that w / w_peak is the
    # level's own transfer; estimate = sqrt(P) sum w L / sum w^2 with P = sqrt(2) sum w^4 / sum w^2.
    # kappa = sum w^2 / (P s sqrt(pi) / dk) is 1 for one surface with the band's width; it rises where the
    # through-focus energy is wider than one surface's (two layers, a glint off the surface, leak).
    lv = [list(elect_lv[r]) for r in range(nrep)]
    lvc = [list(elect_lv[r]) for r in range(nrep)]
    kappa = [None] * mf_levels
    kappa_med = [1.0] * mf_levels
    for lev in range(mf_levels):
        q = 0.5 * (s_level[1] / s_level[0]) ** 2 if lev == 0 else 0.5
        if em_smooth > 0:
            # the weights' energies pooled over a wider neighbourhood (sigma in the weight level's pixels)
            sg = {k: ndimage.gaussian_filter(SG[k][max(lev, 1)], em_smooth, mode='reflect') for k in ks}
            if lev == 0:
                sg = {k: np.maximum(expand(sg[k], lum[k].shape), 0) for k in ks}
        else:
            sg = {k: SG[k][lev] for k in ks}
        wq = {k: sg[k] ** q for k in ks}
        s2 = sum(wq[k] ** 2 for k in ks)
        s4 = sum(wq[k] ** 4 for k in ks)
        ok = s2 > 0
        P = np.sqrt(2.0) * s4 / np.where(ok, s2, 1)
        kap = np.where(ok, s2 * dk / np.maximum(P * s_level[lev] * np.sqrt(np.pi), 1e-30), 0.0)
        # the level's own typical width is the reference: kappa over the STACK's median on admitted
        # coefficients (kappa_ref; the tile's own median when none is given). The ring-derived s_level
        # understates a level's energy width, because a level's energy sits at the low end of its octave
        # where the transfer is wider. A tile's own median hides a tile that is all sloped hair.
        kmed = float(np.median(kap[ok])) if ok.any() else 1.0
        kappa_med[lev] = kmed
        kap = kap / max(kappa_ref[lev] if kappa_ref is not None else kmed, 1e-9)
        kappa[lev] = kap
        m = np.clip((blur5(kap) - kappa_lo) / (kappa_hi - kappa_lo), 0, 1)
        for r in range(nrep):
            num = sum(wq[k] * rep_pyr[k][r][0][lev] for k in ks)
            em = np.where(ok, np.sqrt(P) * num / np.where(ok, s2, 1), elect_lv[r][lev])
            lv[r][lev] = em
            lvc[r][lev] = (1 - m) * em + m * elect_lv[r][lev]
    out['energy-matched'] = [collapse(lv[r], base[r]) for r in range(nrep)]
    out['energy-matched, checked'] = [collapse(lvc[r], base[r]) for r in range(nrep)]
    out['_kappa'] = kappa
    out['_kappa_med'] = kappa_med
    if want is not None and 'matched' not in want:
        return out, None
    Dh = depth_map(tl, ks, lum_pyr)
    for label, squared in (('matched', True), ('matched normalised', False)):
        lv = [list(elect_lv[r]) for r in range(nrep)]
        for lev in range(mf_levels):
            Dl = level_depth(Dh, lev, lum_pyr[ks[0]][0][lev].shape)
            num = [0] * nrep
            den = 0
            for k in ks:
                t = np.exp(-(k - Dl) ** 2 / (2 * s_level[lev] ** 2))
                t = np.where(t >= floor, t, 0.0)
                den = den + (t * t if squared else t)
                for r in range(nrep):
                    num[r] = num[r] + t * rep_pyr[k][r][0][lev]
            for r in range(nrep):
                lv[r][lev] = np.where(den > 0, num[r] / np.where(den > 0, den, 1), elect_lv[r][lev])
        out[label] = [collapse(lv[r], base[r]) for r in range(nrep)]
    return out, Dh


def level_widths_from_rings(s_ring):
    """Ring widths (plane index units) -> one width per pyramid level: level 0 0.25-0.5, 1 0.125-0.25,
    2 0.0625-0.125 cy/px (geometric mean of the rings inside; coarser levels x 1.25 per octave)."""
    out = []
    for lo, hi in ((0.25, 0.5), (0.125, 0.25), (0.0625, 0.125)):
        sel = (fz.RING_F >= lo) & (fz.RING_F < hi) & np.isfinite(s_ring)
        out.append(float(np.exp(np.mean(np.log(s_ring[sel])))))
    while len(out) < NLEV:
        out.append(out[-1] * 1.25)
    return out


# ---------------------------------------------------------------- scoring
class Score:
    def __init__(self):
        self.acc = {}

    def add(self, label, FA, FB):
        sig, noi = fz.snr_from_pair(FA, FB)
        r = self.acc.setdefault(label, [np.zeros(fz.NR), np.zeros(fz.NR), 0])
        r[0] += sig
        r[1] += noi
        r[2] += 1

    def add_img(self, label, a, b, level):
        self.add(label, fz.spec(a, level), fz.spec(b, level))

    def table(self, ref):
        """-> rows: per band signal, noise, SNR, and the noise at the reference's delivered spectrum
        (each ring's noise scaled to the reference's signal in that ring) over the reference's noise."""
        rs, rn, _ = self.acc[ref]
        rows = {}
        for label, (s, n, cnt) in self.acc.items():
            sb, nb = fz.band_sum(s), fz.band_sum(n)
            good = (s > 0) & (rs > 0)
            n_matched = np.where(good, n * rs / np.where(good, s, 1), 0.0)
            # rings where either signal is not positive are left out of both sums
            nm = np.array([n_matched[(RB == b) & good].sum() for b in range(3)])
            rnb = np.array([rn[(RB == b) & good].sum() for b in range(3)])
            rows[label] = dict(n=cnt, signal=sb.tolist(), noise=nb.tolist(), snr=(sb / nb).tolist(),
                               signal_rel=(sb / fz.band_sum(rs)).tolist(), noise_rel=(nb / fz.band_sum(rn)).tolist(),
                               snr_rel=((sb / nb) / (fz.band_sum(rs) / fz.band_sum(rn))).tolist(),
                               noise_at_matched_mtf=(nm / rnb).tolist(),
                               ring_signal=s.tolist(), ring_noise=n.tolist())
        return rows


def print_table(rows, ref):
    print('  %-44s %3s  %-26s %-26s %-26s %-26s' % ('estimator (ref: ' + ref + ')', 'n', 'signal rel B1/B2/B3', 'noise rel', 'SNR rel', 'noise at matched MTF'))
    for label, r in rows.items():
        print('  %-44s %3d  %-26s %-26s %-26s %-26s' % (label, r['n'], fz.fmt(r['signal_rel']), fz.fmt(r['noise_rel']),
                                                         fz.fmt(r['snr_rel'], '%.2f'), fz.fmt(r['noise_at_matched_mtf'])), flush=True)


def empirical_var_map(tl, far_lag=5.0):
    """Engine route: the render's units are not DN, so the luma's noise variance is read from the tile itself:
    the level-0 energy of the planes at least far_lag steps from the depth (the finest band holds under 1 % of
    its in-focus signal there), over the white-noise level-0 gain, spread over the tile in proportion to the
    local level (shot-noise-like). Good to tens of percent; it only sets the gate and the energy's noise
    correction, both far below the energies of the tiles scored."""
    far = [k for k in tl.near if abs(k - tl.D) >= far_lag * tl.step]
    b0 = beta(NLEV)[0]
    e = []
    for k in far:
        lum = sum(tl.img[k]) / tl.nrep
        L0 = lap(lum, 1)[0][0]
        e.append(np.median(L0[16:-16, 16:-16] ** 2) / 0.4549)        # median of a chi-square(1) -> mean
    v = float(np.mean(e)) / b0
    m = sum(sum(tl.img[k]) / tl.nrep for k in tl.near) / len(tl.near)
    ms = np.maximum(ndimage.gaussian_filter(m, 3), 1e-9)
    return v * ms / ms.mean()
