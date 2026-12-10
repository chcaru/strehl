"""Resample lane E5: the multi-plane fold with a known truth (a plant built from real planes).

  python plant.py <folder of p*.npz> <planes lo:hi> <centre plane> <y0> <x0> [--size 2048] [--snr3 18]
                  [--cover 0.9932] [--seeds 2] [--out results/x.json]

Why a plant. On real planes the fold's election is driven by the same noise that is then scored, so
the two-green cross-spectrum is biased (selected noise is correlated between the greens) and "better
than the exact gather" readings appear (fold.py). Here the scene is known:

  * each real plane's mean green (2048 px crop) is low-passed by the ratio of two diffraction
    transfers (cutoff 0.52 -> 0.26 cycles per fine sample) and box-averaged over 2 x 2: a simulated
    sensor with photosites twice as large, whose frames are band-limited against their lattice as the
    real frames are against theirs, of real subject texture at real focus steps;
  * plane k's frame is that scene sampled on its own coarse lattice plus white noise of variance
    kappa (gain level + read^2), kappa set so that the centre plane's B3 signal-to-noise power is
    --snr3 (measured on the real groups: single.py);
  * the planes keep their real relative geometry (registered shift and scale, halved), and the output
    lattice is the centre plane's scaled by the coverage factor, so every plane is gathered at a
    drifting sub-pixel phase;
  * the truth of plane k at any output position is the noise-free fine scene evaluated there (a
    septic spline on data 2x oversampled: exact to 1e-4 below its 0.26 cutoff), no interpolation of
    coarse samples anywhere.

Fold: fold.py's emulation (soft-power election, gate floor from the injected model and the arm's own
measured band noise). T = the fold of the truth planes under the noise-free election. Per arm, per
0.02 cy/px ring: A = Re<M, T> / <T, T>, the residual power N = |M - A T|^2 (noise, election jitter and
everything incoherent), Q = A^2 <T, T> / N; reported per band against the exact-gather arm (signal
weighted). Q is unchanged by any later global linear filter, so it is what a restoration at matched
noise can deliver. Per 32 px block: the B3 amplitude a_b against T (uniformity of sharpness) and the
B3 residual power (uniformity of grain).

Extra arms: `X@cr` = kernel X with Catmull-Rom's measured floor (what the fix rounds ran: the
gate-floor probe kept Catmull-Rom); `cr+floor`, `cr+eq` = phase-aware floor / per-pixel band gains on
Catmull-Rom (candidate 2). Lock-in calibration for master_phase.py: beta of log(block B3 of M / T)
against the predicted Catmull-Rom transfer at (a) the elected mix of planes, (b) one plane per 16 px
cell chosen as a depth map would (largest energy), and (c) master_phase.py's own estimator.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kern  # noqa: E402
import fold as F  # noqa: E402
import glint as G  # noqa: E402
import master_phase as MP  # noqa: E402

LEVELS = F.LEVELS


def fine_scene(T, fc_in=0.52, fc_out=0.26):
    fy = np.fft.fftfreq(T.shape[0])[:, None]
    fx = np.fft.rfftfreq(T.shape[1])[None, :]
    fr = np.hypot(fy, fx)
    R = np.where(fr < fc_out, G.mtf(fr / fc_out) / np.maximum(G.mtf(fr / fc_in), 1e-6), 0.0)
    L = np.fft.irfft2(np.fft.rfft2(T) * R, T.shape)
    # the coarse photosite: mean of the 2 x 2 fine samples starting at each fine index
    Fb = 0.25 * (L + np.roll(L, -1, 0) + np.roll(L, -1, 1) + np.roll(np.roll(L, -1, 0), -1, 1))
    return Fb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('planes')
    ap.add_argument('centre', type=int)
    ap.add_argument('y0', type=int)
    ap.add_argument('x0', type=int)
    ap.add_argument('--size', type=int, default=2048)
    ap.add_argument('--cover', type=float, default=0.9932)
    ap.add_argument('--snr3', type=float, default=18.0)
    ap.add_argument('--seeds', type=int, default=2)
    ap.add_argument('--out', default='')
    ap.add_argument('--arms', default='catmull-rom,keys-1.0,bspline3,omoms3,bspline5')
    a = ap.parse_args()
    lo, hi = (int(v) for v in a.planes.split(':'))
    S = a.size
    fine = {}
    for k in range(lo, hi + 1):
        f = sorted(pathlib.Path(a.folder).glob('p%03d-base-*.npz' % k))
        if not f:
            continue
        z = np.load(f[0])
        fine[k] = 0.5 * (z['ga'][a.y0:a.y0 + S, a.x0:a.x0 + S].astype(np.float64) + z['gb'][a.y0:a.y0 + S, a.x0:a.x0 + S])
    ks = sorted(fine)
    geo = {k: (1.0, 0.0, 0.0, 0.0, 0) if k == a.centre else F.register(fine[a.centre], fine[k]) for k in ks}
    Fb = {k: fine_scene(fine[k]) for k in ks}
    del fine
    C = {k: Fb[k][::2, ::2] for k in ks}                  # noise-free coarse frames, coarse index m at fine index 2m
    Sc = S // 2
    cc = Sc / 2
    m = 64
    n = Sc - 2 * m
    out_i = np.arange(n, dtype=float) + m

    def positions(k):
        """Coarse-lattice positions of the output samples in plane k (y, x)."""
        s, ty, tx = geo[k][0], geo[k][1], geo[k][2]
        base = 2 * (cc + a.cover * (out_i - cc))          # fine index in the centre plane
        return (S / 2 + s * (base - S / 2) + ty) / 2, (S / 2 + s * (base - S / 2) + tx) / 2

    truth = {}
    for k in ks:
        yp, xp = positions(k)
        truth[k] = kern.gather(Fb[k], 2 * yp, 2 * xp, 'bspline7')
    del Fb
    var0 = {k: F.GAIN * np.clip(C[k], 0, None) + F.READ ** 2 for k in ks}

    # noise scale from the wanted B3 signal-to-noise power of the centre plane
    T_ = 256
    f1 = np.fft.fftfreq(T_)
    fr = np.hypot(f1[:, None], f1[None, :])
    axis = (np.abs(f1[:, None]) < 1.5 / T_) | (np.abs(f1[None, :]) < 1.5 / T_)
    edges = np.round(np.arange(0.06, 0.5001, 0.02), 4)
    ring = np.digitize(fr, edges) - 1
    ring[(fr < edges[0]) | (fr >= edges[-1]) | axis] = -1
    nr = len(edges) - 1
    mid = 0.5 * (edges[:-1] + edges[1:])
    band_of = {b: (mid >= lo_) & (mid < hi_) for b, (lo_, hi_) in kern.BANDS.items()}
    hann = np.outer(np.hanning(T_), np.hanning(T_))
    inner = (n - (n // T_) * T_) // 2

    def tiles(img, off=inner, nn=n):
        return [img[off + j * T_:off + (j + 1) * T_, off + i * T_:off + (i + 1) * T_] for j in range((nn - 2 * off) // T_) for i in range((nn - 2 * off) // T_)]

    def FT(img):
        return [np.fft.fft2((t - t.mean()) * hann) for t in tiles(img)]

    okr = ring.ravel() >= 0

    def rsum(vals):
        return sum(np.bincount(ring.ravel()[okr], v.ravel()[okr], minlength=nr)[:nr] for v in vals)

    rng0 = np.random.default_rng(99)
    sig3 = rsum([np.abs(x) ** 2 for x in FT(truth[a.centre])])[band_of['B3']].sum()
    unit = np.sqrt(var0[a.centre]) * rng0.standard_normal(C[a.centre].shape)
    yp, xp = positions(a.centre)
    noi3 = rsum([np.abs(x) ** 2 for x in FT(kern.gather_exact(unit, yp, xp))])[band_of['B3']].sum()
    kappa = sig3 / (a.snr3 * noi3)
    lvl = float(np.mean(C[a.centre]))
    print('planes %s, centre %d; coarse frames %d px, output %d px; level %.0f DN; noise scale kappa %.3f for a B3 signal-to-noise power of %.1f in one frame' % (
        ks, a.centre, Sc, n, lvl, kappa, a.snr3))
    for k in ks:
        print('  plane %d: scale-1 %+.2e, shift (%+.3f, %+.3f) fine px, fit rms %.3f' % (k, geo[k][0] - 1, geo[k][1], geo[k][2], geo[k][3]))

    arms = ['exact'] + a.arms.split(',')
    yp0, xp0 = positions(a.centre)
    rngb = np.random.default_rng(7)
    betas = {'exact': F.band_betas(rngb, (n, n), lambda z: z)}
    for arm in arms[1:]:
        betas[arm] = F.band_betas(rngb, (Sc, Sc), lambda z, arm=arm: kern.gather(z, yp0, xp0, arm))

    # Catmull-Rom band transfer by phase: signal amplitude (f^-2) and noise power (white), finest two bands
    phis, lut_sig = F.band_amp_lut('catmull-rom', slope=1.0)
    _, lut_noi = F.band_amp_lut('catmull-rom', slope=0.0)
    from scipy.interpolate import RegularGridInterpolator

    def phase_maps(luts, power):
        outp = {}
        for k in ks:
            yp_, xp_ = positions(k)
            py, px = yp_ - np.floor(yp_), xp_ - np.floor(xp_)
            per = []
            for lv in range(len(luts)):
                it = RegularGridInterpolator((phis, phis), luts[lv])
                amp = it(np.stack(np.meshgrid(py, px, indexing='ij'), -1))
                per.append(amp[::2 ** lv, ::2 ** lv] ** power)
            outp[k] = per
        return outp

    phis3, lut3 = MP.lut2d('catmull-rom', 'B3', 1.0)
    pred3 = {}
    for k in ks:
        yp_, xp_ = positions(k)
        pred3[k] = MP.interp_lut(phis3, lut3, (yp_ % 1.0)[:, None] * np.ones((1, n)), np.ones((n, 1)) * (xp_ % 1.0)[None, :])
    sig_amp = phase_maps(lut_sig, 1.0)
    noi_pow = phase_maps(lut_noi, 2.0)
    mean_np = [np.mean([noi_pow[k][lv].mean() for k in ks]) for lv in range(2)]
    floor_phase = {k: [noi_pow[k][lv] / mean_np[lv] for lv in range(2)] for k in ks}
    eq_gain = {k: [1.0 / np.clip(sig_amp[k][lv], 0.4, None) for lv in range(2)] for k in ks}

    def weights(planes, variances, beta, floor_scale=None):
        W = {}
        for k in ks:
            P = F.pyramid(planes[k])
            V = F.gauss_levels(variances[k])
            ws = []
            for lv in range(LEVELS):
                e = F.blur(P[lv] ** 2)
                fl = F.GATE * beta[lv] * np.clip(V[lv], 1e-9, None)
                if floor_scale is not None and lv < len(floor_scale[k]):
                    fl = fl * floor_scale[k][lv]
                ws.append((np.clip(e - fl, 0, None) / fl) ** F.EXPONENT[lv])
            W[k] = ws
        return W

    def fold(planes, W, eq=None):
        num = [0.0] * LEVELS
        den = [0.0] * LEVELS
        usum = [0.0] * LEVELS
        bnum = bden = bsum = 0.0
        for k in ks:
            P = F.pyramid(planes[k])
            for lv in range(LEVELS):
                L = P[lv]
                if eq is not None and lv < len(eq[k]):
                    L = L * eq[k][lv]
                num[lv] = num[lv] + W[k][lv] * L
                den[lv] = den[lv] + W[k][lv]
                usum[lv] = usum[lv] + L
            wb = F.reduce_(W[k][LEVELS - 1])
            bnum = bnum + wb * P[-1]
            bden = bden + wb
            bsum = bsum + P[-1]
        outl = [np.where(den[lv] > 0, num[lv] / np.where(den[lv] > 0, den[lv], 1), usum[lv] / len(ks)) for lv in range(LEVELS)]
        outl.append(np.where(bden > 0, bnum / np.where(bden > 0, bden, 1), bsum / len(ks)))
        return F.collapse(outl)

    # the truth: noise-free planes, noise-free election against the same floor the exact arm uses
    yv = {}
    for k in ks:
        yp_, xp_ = positions(k)
        yv[k] = kappa * kern.gather(var0[k], yp_, xp_, 'catmull-rom')       # variance map on the output lattice
    W_T = weights(truth, yv, betas['exact'])
    T = fold(truth, W_T)
    FTt = FT(T)
    tt = rsum([np.abs(x) ** 2 for x in FTt])

    bsz = 32
    hb = np.outer(np.hanning(bsz), np.hanning(bsz))
    fb = np.fft.fftfreq(bsz)
    frb = np.hypot(fb[:, None], fb[None, :])
    mk3 = (frb >= 0.30) & (frb < 0.50)
    mk1 = (frb >= 0.06) & (frb < 0.15)
    nb = n // bsz

    def blocks_fft(img):
        b = img[:nb * bsz, :nb * bsz].reshape(nb, bsz, nb, bsz).transpose(0, 2, 1, 3)
        return np.fft.fft2((b - b.mean((2, 3), keepdims=True)) * hb)

    BT = blocks_fft(T)
    bt3 = (np.abs(BT) ** 2)[..., mk3].sum(-1)
    strong = bt3 >= np.percentile(bt3, 50)

    def score(M):
        FM = FT(M)
        cross = rsum([(x * np.conj(y)).real for x, y in zip(FM, FTt)])
        A = cross / tt
        N = rsum([np.abs(x - A[np.clip(ring, 0, nr - 1)] * y) ** 2 for x, y in zip(FM, FTt)])
        BM = blocks_fft(M)
        ab = (BM * np.conj(BT)).real[..., mk3].sum(-1) / bt3
        resid = (np.abs(BM - ab[..., None, None] * BT) ** 2)[..., mk3].sum(-1)
        return dict(A=A, N=N, ab=ab, resid=resid, b3=(np.abs(BM) ** 2)[..., mk3].sum(-1), b1=(np.abs(BM) ** 2)[..., mk1].sum(-1))

    def summarise(sc, ref):
        outd = {}
        for b, m_ in band_of.items():
            w = tt[m_] / tt[m_].sum()
            q = (sc['A'][m_] ** 2 / sc['N'][m_]) / (ref['A'][m_] ** 2 / ref['N'][m_])
            outd[b] = dict(A=float((w * sc['A'][m_]).sum()), N=float(sc['N'][m_].sum() / ref['N'][m_].sum()), Q=float((w * q).sum()),
                           snr=float((sc['A'][m_] ** 2 * tt[m_]).sum() / sc['N'][m_].sum()))
        r = sc['ab'][strong]
        g = sc['resid'][strong]
        outd['block'] = dict(p10=float(np.percentile(r, 10)), median=float(np.median(r)), p90=float(np.percentile(r, 90)), cov=float(r.std() / r.mean()),
                             grain_cov=float(g.std() / g.mean()))
        return outd

    def lockin(M, W, sc):
        """beta of block log B3 against the predicted Catmull-Rom power transfer."""
        res = {}
        w0 = {k: W[k][0] for k in ks}
        den = sum(w0.values())
        mix = sum(w0[k] * pred3[k] for k in ks) / np.where(den > 0, den, 1)               # elected mix, per pixel
        mix = np.where(den > 0, mix, np.mean([pred3[k] for k in ks], 0))
        xa = np.log(mix[:nb * bsz, :nb * bsz].reshape(nb, bsz, nb, bsz).mean((1, 3)))
        # a depth map's plane: per 16 px cell the plane with the largest finest-two-band energy
        en = []
        for k in ks:
            P = F.pyramid(M_planes[k])
            e = F.blur(P[0] ** 2) + F.expand(F.blur(P[1] ** 2), P[0].shape)
            en.append(e[:nb * bsz, :nb * bsz].reshape(2 * nb, 16, 2 * nb, 16).mean((1, 3)))
        arg = np.argmax(np.array(en), 0)
        xb = np.full((nb, nb), np.nan)
        for j in range(nb):
            for i in range(nb):
                c = arg[2 * j:2 * j + 2, 2 * i:2 * i + 2]
                if np.ptp(c) > 1:
                    continue
                kk = ks[int(round(float(np.median(c))))]
                xb[j, i] = np.log(pred3[kk][j * bsz:(j + 1) * bsz, i * bsz:(i + 1) * bsz].mean())

        def slope(x, y, sel):
            sel = sel & np.isfinite(x) & np.isfinite(y)
            xx, yy = x[sel] - x[sel].mean(), y[sel] - y[sel].mean()
            return float((xx * yy).sum() / (xx * xx).sum()), int(sel.sum())
        y_ref = np.log(sc['b3'] / bt3)
        y_e3 = np.log(sc['b3'] / sc['b1'])
        keep1 = sc['b1'] >= np.percentile(sc['b1'], 50)
        res['a_mix'] = slope(xa, y_ref, strong)
        res['b_depth'] = slope(xb, y_ref, strong)
        res['c_e3'] = slope(xb, y_e3, keep1)
        res['depth_blocks'] = float(np.isfinite(xb).mean())
        return res

    acc = {}
    lock = {}
    for seed in range(a.seeds):
        rng = np.random.default_rng(1000 + seed)
        noisy = {k: C[k] + np.sqrt(kappa * var0[k]) * rng.standard_normal(C[k].shape) for k in ks}
        gathered = {}
        for arm in arms:
            gathered[arm] = {}
            for k in ks:
                yp_, xp_ = positions(k)
                gathered[arm][k] = kern.gather_exact(noisy[k], yp_, xp_) if arm == 'exact' else kern.gather(noisy[k], yp_, xp_, arm)
        runs = {}
        Wd = {}
        for arm in arms:
            Wd[arm] = weights(gathered[arm], yv, betas[arm])
            runs[arm] = fold(gathered[arm], Wd[arm])
        for arm in ('keys-1.0', 'omoms3'):
            if arm in arms and 'catmull-rom' in arms:
                runs[arm + '@cr'] = fold(gathered[arm], weights(gathered[arm], yv, betas['catmull-rom']))
        if 'catmull-rom' in arms:
            Wf = weights(gathered['catmull-rom'], yv, betas['catmull-rom'], floor_scale=floor_phase)
            runs['cr+floor'] = fold(gathered['catmull-rom'], Wf)
            runs['cr+eq'] = fold(gathered['catmull-rom'], Wf, eq=eq_gain)
            runs['cr+eq/own-floor'] = fold(gathered['catmull-rom'], Wd['catmull-rom'], eq=eq_gain)
        # the arm's election applied to the truth planes: what the election alone costs
        for arm in ('exact', 'catmull-rom', 'omoms3'):
            if arm in arms:
                runs['election:' + arm] = fold(truth, Wd[arm])
        sc = {nm: score(M) for nm, M in runs.items()}
        for nm in runs:
            acc.setdefault(nm, []).append(summarise(sc[nm], sc['exact']))
        if 'catmull-rom' in arms:
            M_planes = gathered['catmull-rom']
            lock.setdefault('catmull-rom', []).append(lockin(runs['catmull-rom'], Wd['catmull-rom'], sc['catmull-rom']))
        neff = {}
        for arm in arms:
            s1 = sum(Wd[arm][k][0] for k in ks)
            s2 = sum(Wd[arm][k][0] ** 2 for k in ks)
            okk = s1 > 0
            neff[arm] = (float(np.median(s1[okk] ** 2 / s2[okk])), float(okk.mean()))
        acc.setdefault('_neff', []).append(neff)
        print('seed %d done' % seed, flush=True)

    def avg(nm, *path):
        vals = []
        for d in acc[nm]:
            v = d
            for p_ in path:
                v = v[p_]
            vals.append(v)
        return float(np.mean(vals)), float(np.max(vals) - np.min(vals)) if len(vals) > 1 else 0.0

    e = acc['exact'][0]
    print('exact arm: signal-to-noise power of the fold against the truth  B1 %.0f  B2 %.1f  B3 %.2f; n_eff finest band %.2f (%.0f %% elected)' % (
        e['B1']['snr'], e['B2']['snr'], e['B3']['snr'], acc['_neff'][0]['exact'][0], 100 * acc['_neff'][0]['exact'][1]))
    print('band noise power per unit variance, finest band: ' + ', '.join('%s %.3f' % (k, v[0]) for k, v in betas.items()))
    print('A amplitude against the truth; N residual power and Q signal-to-noise, both relative to the exact arm; +- = range over %d noise seeds' % a.seeds)
    print('%-18s  B1 A     N     Q     | B2 A     N     Q     | B3 A     N     Q (+-)       | B3 block amplitude p10 / median / p90, cov | grain cov' % 'arm')
    table = {}
    for nm in acc:
        if nm.startswith('_'):
            continue
        row = {}
        for b in ('B1', 'B2', 'B3'):
            row[b] = dict(A=avg(nm, b, 'A')[0], N=avg(nm, b, 'N')[0], Q=avg(nm, b, 'Q')[0], Q_range=avg(nm, b, 'Q')[1])
        row['block'] = {k_: avg(nm, 'block', k_)[0] for k_ in ('p10', 'median', 'p90', 'cov', 'grain_cov')}
        table[nm] = row
        print('%-18s  %.3f %.3f %.3f | %.3f %.3f %.3f | %.3f %.3f %.3f (%.3f) | %.3f / %.3f / %.3f, %.3f | %.3f' % (
            nm, row['B1']['A'], row['B1']['N'], row['B1']['Q'], row['B2']['A'], row['B2']['N'], row['B2']['Q'],
            row['B3']['A'], row['B3']['N'], row['B3']['Q'], row['B3']['Q_range'],
            row['block']['p10'], row['block']['median'], row['block']['p90'], row['block']['cov'], row['block']['grain_cov']))
    if lock:
        for key in ('a_mix', 'b_depth', 'c_e3'):
            v = [d[key][0] for d in lock['catmull-rom']]
            print('lock-in on the Catmull-Rom fold, %s: beta %s (blocks %d)' % (key, ' '.join('%+.3f' % x for x in v), lock['catmull-rom'][0][key][1]))
        print('   blocks where the depth-like plane is defined: %.0f %%' % (100 * lock['catmull-rom'][0]['depth_blocks']))
    if a.out:
        json.dump(dict(args=vars(a), kappa=kappa, level=lvl, geometry={str(k): geo[k] for k in ks}, betas={k: v.tolist() for k, v in betas.items()},
                       table=table, neff=acc['_neff'], lockin=lock), open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
