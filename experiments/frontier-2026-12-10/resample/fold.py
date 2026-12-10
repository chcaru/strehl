"""Resample lane E4/E5: several real planes of one tile, placed at their real relative geometry on a
common output lattice with each gather, folded by an emulation of the pyramid fold, and scored against
the same fold of exactly gathered planes.

  python fold.py <folder of p*.npz> <planes lo:hi> <centre plane> <y0> <x0> [--size 1024] [--cover 0.9932]
                 [--out results/x.json] [--arms catmull-rom,omoms3,...]

Geometry. Each plane is registered to the centre plane on the crop (shift + scale, fitted to phase
correlations of 256 px tiles of the band-passed mean green); the output lattice is the centre plane's
scaled by the coverage factor (the butterfly's 0.9932), so every plane, the centre one included, is
gathered at a sub-pixel phase that drifts across the crop with a period of 1 / (1 - cover) px.

Fold (an emulation, stated limits below). Laplacian pyramid of each gathered plane (Burt-Adelson
kernel, 6 levels at full resolution); per band the energy e = smooth5(L^2) of the mean of the two
greens, the floor gate x beta x var with the injected noise model (0.404 DN/e, 1.334 DN read), weight
w = (max(e - floor, 0) / floor)^p with p = 8 in the four finest bands, 7.84 and 5.6 in the two
coarsest; a band coefficient is sum w L / sum w, the plain mean where no plane clears its floor; the
base is weighted by the coarsest band's weights. The same weights fold green a and green b, whose
noise is independent. It has no pooled evidence, ensemble gate, site lift or hull clamp: it is the
soft-power election with a noise gate, which is what decides how planes at different gather phases
are mixed.

Arms: every kernel twice, with its OWN election (weights from its own gathered planes, beta measured
through its own gather as the engine's gate-floor probe does) and with the ORACLE election (the exact
arm's weights, which isolates the linear effect of the gather). Phase-aware arms on Catmull-Rom:
`cr+floor` (the noise floor follows the local noise transfer of the gather), `cr+eq` (also each
plane's two finest bands divided by the gather's band amplitude at the pixel's phase before folding).

Score per band (bands.py's B1-B3 on the inner 256 px tiles), R = the exact arm:
  A = Re<M(a), R(b)> / Re<R(a), R(b)>            signal amplitude kept
  N = (<M(a), M(a)> - A^2 Re<R(a), R(b)>) / (<R(a), R(a)> - Re<R(a), R(b)>)   error power in units of
                                                 the exact fold's noise (noise + anything incoherent)
  Q = A^2 / N                                    signal-to-noise power against the exact fold's (what a
                                                 global restoration at matched noise delivers)
and per 32 px block of the inner region the B3 amplitude ratio against the exact arm, for uniformity.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage
from skimage.registration import phase_cross_correlation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kern  # noqa: E402

GAIN, READ = 0.4040, 1.334
K5 = np.array([1, 4, 6, 4, 1], float) / 16
LEVELS = 6
EXPONENT = [8.0, 8.0, 8.0, 8.0, 7.84, 5.6]
GATE = 2.0


def blur(a):
    return ndimage.convolve1d(ndimage.convolve1d(a, K5, axis=0, mode='nearest'), K5, axis=1, mode='nearest')


def reduce_(a):
    return blur(a)[::2, ::2]


def expand(a, shape):
    up = np.zeros(shape, a.dtype)
    up[::2, ::2] = a
    return 4 * blur(up)


def pyramid(a):
    out = []
    g = a
    for _ in range(LEVELS):
        r = reduce_(g)
        out.append(g - expand(r, g.shape))
        g = r
    out.append(g)
    return out


def gauss_levels(a):
    out = [a]
    for _ in range(LEVELS):
        out.append(reduce_(out[-1]))
    return out


def collapse(p):
    g = p[-1]
    for k in range(LEVELS - 1, -1, -1):
        g = expand(g, p[k].shape) + p[k]
    return g


def band_betas(rng, shape, transform):
    """Noise power of each band per unit input variance, after `transform` (a gather) of white noise."""
    acc = np.zeros(LEVELS)
    for _ in range(3):
        n = transform(rng.standard_normal(shape))
        p = pyramid(n)
        m = 24
        for k in range(LEVELS):
            c = p[k][(m >> k) + 2:-(m >> k) - 2, (m >> k) + 2:-(m >> k) - 2]
            acc[k] += (c ** 2).mean()
    return acc / 3


def register(ref, mov):
    """mov against ref on the crop: ref(p) ~ mov(q), q = c + s (p - c) + t. Returns (s, ty, tx, rms)."""
    n = ref.shape[0]
    bp = lambda a: ndimage.gaussian_filter(a, 1.5) - ndimage.gaussian_filter(a, 6.0)
    r, m = bp(ref), bp(mov)
    T = 256
    hann = np.outer(np.hanning(T), np.hanning(T))
    P, D = [], []
    for j in range(n // T):
        for i in range(n // T):
            a = r[j * T:(j + 1) * T, i * T:(i + 1) * T]
            b = m[j * T:(j + 1) * T, i * T:(i + 1) * T]
            sh, _, _ = phase_cross_correlation(a * hann, b * hann, upsample_factor=50, normalization=None)
            P.append((j * T + T / 2 - n / 2, i * T + T / 2 - n / 2))
            D.append((-sh[0], -sh[1]))            # ref(p) ~ mov(p - sh): q - p = -sh
    P, D = np.array(P), np.array(D)
    keep = np.ones(len(P), bool)
    for _ in range(3):
        # unknowns: s - 1, ty, tx
        A = np.zeros((2 * keep.sum(), 3))
        A[0::2, 0], A[0::2, 1] = P[keep, 0], 1
        A[1::2, 0], A[1::2, 2] = P[keep, 1], 1
        y = D[keep].ravel()
        sol = np.linalg.lstsq(A, y, rcond=None)[0]
        res = D - (sol[0] * P + sol[1:][None, :])
        e = np.hypot(res[:, 0], res[:, 1])
        keep = e <= max(0.05, 2.5 * np.median(e))
    return 1 + sol[0], sol[1], sol[2], float(np.sqrt((res[keep] ** 2).sum(1).mean())), int(keep.sum())


def band_amp_lut(name, levels=2, nphi=17, slope=0.0):
    """Band amplitude of a gather by phase for the pyramid's finest `levels` bands: rms of |H_py H_px|
    over the band's pass region, power weight ~ f^(-2 slope) (0 = white noise, 1 = a falling signal
    spectrum), lut[level][iy, ix], phases 0..1."""
    n = 128
    f1 = np.fft.fftfreq(n)
    fy, fx = f1[:, None], f1[None, :]
    k1 = lambda f: (K5[2] + 2 * K5[1] * np.cos(2 * np.pi * f) + 2 * K5[0] * np.cos(4 * np.pi * f))
    lows = [np.ones((n, n))]
    for k in range(levels):
        s = 2 ** k
        lows.append(lows[-1] * k1(fy * s) * k1(fx * s))
    phis = np.linspace(0, 1, nphi)
    H = np.abs(kern.response(name, phis, f1)) ** 2
    luts = []
    for k in range(levels):
        # band k = G_k - expand(reduce(G_k)): transfer lows[k] (1 - B^2), B the 5-tap blur at that level
        w = (lows[k] * (1 - (k1(fy * 2 ** k) * k1(fx * 2 ** k)) ** 2)) ** 2
        fr = np.maximum(np.hypot(fy, fx), 1.0 / n)
        w = w * fr ** (-2.0 * slope)
        w[0, 0] = 0.0
        w = w / w.sum()
        luts.append(np.sqrt(np.einsum('yx,py,qx->pq', w, H, H)))
    return phis, luts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('planes')
    ap.add_argument('centre', type=int)
    ap.add_argument('y0', type=int)
    ap.add_argument('x0', type=int)
    ap.add_argument('--size', type=int, default=1024)
    ap.add_argument('--cover', type=float, default=0.9932)
    ap.add_argument('--out', default='')
    ap.add_argument('--arms', default='catmull-rom,keys-1.0,bspline3,omoms3,bspline5')
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--cache', default=r'C:\strehl-scratch\frontier\resample\cache')
    ap.add_argument('--save', default='', help='folder for the folded pictures (npz) of selected arms')
    ap.add_argument('--pick-gamma', type=float, default=16.0)
    ap.add_argument('--eq-slope', type=float, default=1.0)
    a = ap.parse_args()
    lo, hi = (int(v) for v in a.planes.split(':'))
    S = a.size
    planes = {}
    for k in range(lo, hi + 1):
        f = sorted(pathlib.Path(a.folder).glob('p%03d-base-*.npz' % k))
        if not f:
            continue
        z = np.load(f[0])
        planes[k] = (z['ga'][a.y0:a.y0 + S, a.x0:a.x0 + S].astype(np.float64), z['gb'][a.y0:a.y0 + S, a.x0:a.x0 + S].astype(np.float64))
    ks = sorted(planes)
    ref = planes[a.centre][0] + planes[a.centre][1]
    geo = {}
    for k in ks:
        geo[k] = (1.0, 0.0, 0.0, 0.0, 0) if k == a.centre else register(ref, planes[k][0] + planes[k][1])
        print('plane %d: scale-1 %+.2e, shift (%+.3f, %+.3f) px, fit rms %.3f px over %d tiles' % (k, geo[k][0] - 1, geo[k][1], geo[k][2], geo[k][3], geo[k][4]), flush=True)
    c = S / 2
    m = 64                                           # output margin
    n = S - 2 * m
    out_i = np.arange(n, dtype=float) + m            # output lattice index in crop coordinates before the coverage scale

    def positions(k):
        s, ty, tx = geo[k][0], geo[k][1], geo[k][2]
        base = c + a.cover * (out_i - c)             # position in the centre plane
        return c + s * (base - c) + ty, c + s * (base - c) + tx

    arms = ['exact'] + a.arms.split(',')
    G = {}                                           # arm -> plane -> (ga, gb) gathered
    cache = pathlib.Path(a.cache) if a.cache else None
    for arm in arms:
        G[arm] = {}
        cf = cache / ('%s-%d-%d-%d-%d-%g-%s.npz' % (pathlib.Path(a.folder).name, a.centre, a.y0, a.x0, S, a.cover, arm)) if cache else None
        if cf is not None and cf.exists():
            z = np.load(cf)
            G[arm] = {k: (z['a%d' % k], z['b%d' % k]) for k in ks}
            continue
        for k in ks:
            yp, xp = positions(k)
            if arm == 'exact':
                G[arm][k] = tuple(kern.gather_exact(g, yp, xp) for g in planes[k])
            else:
                G[arm][k] = tuple(kern.gather(g, yp, xp, arm) for g in planes[k])
        if cf is not None:
            cache.mkdir(parents=True, exist_ok=True)
            np.savez(cf, **{'a%d' % k: G[arm][k][0] for k in ks}, **{'b%d' % k: G[arm][k][1] for k in ks})
        print('gathered', arm, flush=True)

    rng = np.random.default_rng(a.seed)
    yp0, xp0 = positions(a.centre)

    def beta_for(arm):
        if arm == 'exact':
            return band_betas(rng, (n, n), lambda z: z)
        return band_betas(rng, (S, S), lambda z: kern.gather(z, yp0, xp0, arm))

    betas = {arm: beta_for(arm) for arm in arms}
    print('band noise power per unit variance (finest first):')
    for arm in arms:
        print('  %-12s %s' % (arm, ' '.join('%.4f' % b for b in betas[arm])))

    def weights(arm, floor_scale=None):
        """Per plane, per band weight maps from the arm's own gathered planes."""
        W = {}
        for k in ks:
            ga, gb = G[arm][k]
            lum = 0.5 * (ga + gb)
            var = 0.5 * (GAIN * np.clip(lum, 0, None) + READ ** 2)       # variance of the mean of two greens
            P = pyramid(lum)
            V = gauss_levels(var)
            ws = []
            for lv in range(LEVELS):
                e = blur(P[lv] ** 2)
                fl = GATE * betas[arm][lv] * np.clip(V[lv], 1e-6, None)
                if floor_scale is not None and lv < len(floor_scale[k]):
                    fl = fl * floor_scale[k][lv]
                ex = np.clip(e - fl, 0, None) / fl
                ws.append(ex ** EXPONENT[lv])
            W[k] = ws
        return W

    def fold(arm, W, eq=None):
        res = []
        for ch in (0, 1):
            num = [0.0] * LEVELS
            den = [0.0] * LEVELS
            usum = [0.0] * LEVELS
            bnum = 0.0
            bden = 0.0
            bsum = 0.0
            for k in ks:
                P = pyramid(G[arm][k][ch])
                for lv in range(LEVELS):
                    L = P[lv]
                    if eq is not None and lv < len(eq[k]):
                        L = L * eq[k][lv]
                    num[lv] = num[lv] + W[k][lv] * L
                    den[lv] = den[lv] + W[k][lv]
                    usum[lv] = usum[lv] + L
                wb = reduce_(W[k][LEVELS - 1])
                bnum = bnum + wb * P[-1]
                bden = bden + wb
                bsum = bsum + P[-1]
            out = [np.where(den[lv] > 0, num[lv] / np.where(den[lv] > 0, den[lv], 1), usum[lv] / len(ks)) for lv in range(LEVELS)]
            out.append(np.where(bden > 0, bnum / np.where(bden > 0, bden, 1), bsum / len(ks)))
            res.append(collapse(out))
        return res

    def neff(W, lv=0):
        s = sum(W[k][lv] for k in ks)
        s2 = sum(W[k][lv] ** 2 for k in ks)
        ok = s > 0
        return float(np.median((s[ok] ** 2 / s2[ok]))), float(ok.mean())

    # phase maps of every plane on the output lattice, and the gather's band amplitude there
    def phase_scale(arm_kernel, power, slope=0.0):
        phis, luts = band_amp_lut(arm_kernel, slope=slope)
        from scipy.interpolate import RegularGridInterpolator
        out = {}
        for k in ks:
            yp, xp = positions(k)
            py, px = yp - np.floor(yp), xp - np.floor(xp)
            per = []
            for lv in range(len(luts)):
                it = RegularGridInterpolator((phis, phis), luts[lv])
                amp = it(np.stack(np.meshgrid(py, px, indexing='ij'), -1))
                amp = amp[::2 ** lv, ::2 ** lv]
                per.append(amp ** power)
            out[k] = per
        return out

    results = {}
    W_exact = weights('exact')
    R = fold('exact', W_exact)
    masks = None
    T = 256
    inner = (n - (n // T) * T) // 2

    def tiles(img):
        return [img[inner + j * T:inner + (j + 1) * T, inner + i * T:inner + (i + 1) * T] for j in range(n // T) for i in range(n // T)]

    f1 = np.fft.fftfreq(T)
    fr = np.hypot(f1[:, None], f1[None, :])
    axis = (np.abs(f1[:, None]) < 1.5 / T) | (np.abs(f1[None, :]) < 1.5 / T)
    edges = np.round(np.arange(0.06, 0.5001, 0.02), 4)
    ring = np.digitize(fr, edges) - 1
    ring[(fr < edges[0]) | (fr >= edges[-1]) | axis] = -1
    nr = len(edges) - 1
    mid = 0.5 * (edges[:-1] + edges[1:])
    band_of = {b: (mid >= lo_) & (mid < hi_) for b, (lo_, hi_) in kern.BANDS.items()}
    hann = np.outer(np.hanning(T), np.hanning(T))
    FT = lambda img: [np.fft.fft2((t - t.mean()) * hann) for t in tiles(img)]
    ok = ring.ravel() >= 0

    def rsum(vals):
        return sum(np.bincount(ring.ravel()[ok], v.ravel()[ok], minlength=nr)[:nr] for v in vals)

    FRa, FRb = FT(R[0]), FT(R[1])
    sigR = rsum([(x * np.conj(y)).real for x, y in zip(FRa, FRb)])
    autR = rsum([0.5 * (np.abs(x) ** 2 + np.abs(y) ** 2) for x, y in zip(FRa, FRb)])
    noiR = autR - sigR

    def score(M):
        """Per 0.02 cy/px ring, then per band weighted by the reference's signal power in each ring.
        lin: against the reference (valid when M is a linear function of the same election).
        self: the arm's own two greens (its own signal and noise, whatever it elected)."""
        FMa, FMb = FT(M[0]), FT(M[1])
        cross = rsum([(x * np.conj(y)).real for x, y in zip(FMa, FRb)])
        pm = rsum([np.abs(x) ** 2 for x in FMa])
        A = cross / sigR
        N = (pm - A * A * sigR) / noiR
        sigM = rsum([(x * np.conj(y)).real for x, y in zip(FMa, FMb)])
        autM = rsum([0.5 * (np.abs(x) ** 2 + np.abs(y) ** 2) for x, y in zip(FMa, FMb)])
        noiM = autM - sigM
        out = {'rings': dict(f=mid.tolist(), A=A.tolist(), N=N.tolist(), sig_self=(sigM / sigR).tolist(), noise_self=(noiM / noiR).tolist())}
        for b, m_ in band_of.items():
            w = np.clip(sigR[m_], 0, None)
            w = w / w.sum()
            q_lin = (w * (A[m_] ** 2 / N[m_])).sum()
            q_self = (w * ((sigM[m_] / noiM[m_]) / (sigR[m_] / noiR[m_]))).sum()
            out[b] = dict(A=float((w * A[m_]).sum()), N=float(noiR[m_] @ N[m_] / noiR[m_].sum()), Q=float(q_lin),
                          A_self=float(np.sqrt((w * sigM[m_] / sigR[m_]).sum())), N_self=float(noiM[m_].sum() / noiR[m_].sum()),
                          Q_self=float(q_self), ref_snr=float(sigR[m_].sum() / noiR[m_].sum()))
        return out

    def block_ratio(M, bsz=32):
        """B3 amplitude of M(a) coherent with R(b), per block, against R's own."""
        hb = np.outer(np.hanning(bsz), np.hanning(bsz))
        fb = np.fft.fftfreq(bsz)
        frb = np.hypot(fb[:, None], fb[None, :])
        mk = (frb >= 0.30) & (frb < 0.50)
        vals = []
        for j in range(n // bsz):
            for i in range(n // bsz):
                sl = (slice(j * bsz, (j + 1) * bsz), slice(i * bsz, (i + 1) * bsz))
                fm = np.fft.fft2((M[0][sl] - M[0][sl].mean()) * hb)
                fa = np.fft.fft2((R[0][sl] - R[0][sl].mean()) * hb)
                fbb = np.fft.fft2((R[1][sl] - R[1][sl].mean()) * hb)
                vals.append(((fm * np.conj(fbb)).real[mk].sum(), (fa * np.conj(fbb)).real[mk].sum()))
        v = np.array(vals)
        strong = v[:, 1] >= np.percentile(v[:, 1], 50)        # blocks with B3 signal
        r = v[strong, 0] / v[strong, 1]
        return dict(median=float(np.median(r)), p10=float(np.percentile(r, 10)), p90=float(np.percentile(r, 90)),
                    cov=float(np.std(r) / np.mean(r)), blocks=int(strong.sum()))

    results['exact'] = dict(own=score(R), neff=neff(W_exact), block=block_ratio(R))
    pictures = {'exact': R}
    W_cr = None
    for arm in arms[1:]:
        Wo = weights(arm)
        if arm == 'catmull-rom':
            W_cr = Wo
        Mo = fold(arm, Wo)
        pictures[arm] = Mo
        results[arm] = dict(own=score(Mo), oracle=score(fold(arm, W_exact)), neff=neff(Wo),
                            block=block_ratio(Mo), block_oracle=block_ratio(fold(arm, W_exact)))
    if 'catmull-rom' in arms:
        fs = phase_scale('catmull-rom', 2.0)             # local noise power transfer of the gather, band by band
        mean_fs = {lv: np.mean([fs[k][lv].mean() for k in ks]) for lv in range(2)}
        fl = {k: [fs[k][lv] / mean_fs[lv] for lv in range(2)] for k in ks}
        Wf = weights('catmull-rom', floor_scale=fl)
        results['cr+floor'] = dict(own=score(fold('catmull-rom', Wf)), neff=neff(Wf), block=block_ratio(fold('catmull-rom', Wf)))
        eq = {k: [1.0 / np.clip(v, 0.4, None) for v in phase_scale('catmull-rom', 1.0, slope=a.eq_slope)[k]] for k in ks}
        # equalised planes: the election sees equalised energy against an equalised floor, i.e. the
        # same weights as cr+floor would give on unequalised data with a locally scaled floor
        results['cr+eq'] = dict(own=score(fold('catmull-rom', Wf, eq=eq)), oracle=score(fold('catmull-rom', W_exact, eq=eq)),
                                neff=neff(Wf), block=block_ratio(fold('catmull-rom', Wf, eq=eq)),
                                block_oracle=block_ratio(fold('catmull-rom', W_exact, eq=eq)))
    if 'catmull-rom' in arms:
        amp = phase_scale('catmull-rom', 1.0, slope=a.eq_slope)
        Wp = {k: [Wo_ * (amp[k][lv] ** a.pick_gamma if lv == 0 else 1.0) for lv, Wo_ in enumerate(W_cr[k])] for k in ks}
        Mp = fold('catmull-rom', Wp)
        results['cr+pick'] = dict(own=score(Mp), neff=neff(Wp), block=block_ratio(Mp))
        # how far the election follows the gather's phase: the finest band's weight-averaged band
        # amplitude of the gather against the plain average over planes
        def luck(W):
            num = sum(W[k][0] * amp[k][0] for k in ks)
            den = sum(W[k][0] for k in ks)
            okk = den > 0
            return float((num[okk] / den[okk]).mean()), float(np.mean([amp[k][0].mean() for k in ks]))
        results['phase_luck'] = dict(exact=luck(W_exact), cr=luck(W_cr), pick=luck(Wp))
        print('gather band amplitude at the elected planes (finest band): exact election %.3f, Catmull-Rom own %.3f, cr+pick %.3f; all planes %.3f' % (
            results['phase_luck']['exact'][0], results['phase_luck']['cr'][0], results['phase_luck']['pick'][0], results['phase_luck']['cr'][1]))
    if a.save:
        sv = pathlib.Path(a.save)
        sv.mkdir(parents=True, exist_ok=True)
        np.savez(sv / 'folded.npz', **{nm.replace('+', '_').replace('-', '_').replace('.', '_'): np.stack(im).astype(np.float32) for nm, im in pictures.items()})
    print('exact arm: SNR of one green of the fold  B1 %.0f  B2 %.1f  B3 %.2f; n_eff finest band median %.2f (%.0f %% of coefficients elected)' % (
        results['exact']['own']['B1']['ref_snr'], results['exact']['own']['B2']['ref_snr'], results['exact']['own']['B3']['ref_snr'],
        results['exact']['neff'][0], 100 * results['exact']['neff'][1]))
    print('oracle rows: the exact arm\'s election, scored against the exact arm (A amplitude, N error power in exact-noise units, Q = per-ring A^2/N, signal-weighted)')
    print('own rows   : the arm\'s own election, scored on its own two greens against the exact arm\'s (A_self, N_self, Q_self)')
    print('%-13s %-7s  B1 A / N / Q        B2 A / N / Q        B3 A / N / Q        n_eff  B3 block ratio median [p10, p90] cov' % ('arm', 'weights'))
    for arm, r in results.items():
        for kind in ('oracle', 'own'):
            if not isinstance(r, dict) or kind not in r:
                continue
            s_ = r[kind]
            sfx = '' if kind == 'oracle' else '_self'
            bl = r['block'] if kind == 'own' else r.get('block_oracle', r['block'])
            print('%-13s %-7s  %.3f %.3f %.3f   %.3f %.3f %.3f   %.3f %.3f %.3f   %.2f   %.3f [%.3f, %.3f] %.3f' % (
                arm, kind, s_['B1']['A' + sfx], s_['B1']['N' + sfx], s_['B1']['Q' + sfx], s_['B2']['A' + sfx], s_['B2']['N' + sfx], s_['B2']['Q' + sfx],
                s_['B3']['A' + sfx], s_['B3']['N' + sfx], s_['B3']['Q' + sfx], r['neff'][0], bl['median'], bl['p10'], bl['p90'], bl['cov']))
    if a.out:
        json.dump(dict(args=vars(a), geometry={str(k): geo[k] for k in ks}, betas={k: v.tolist() for k, v in betas.items()},
                       results=results), open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
