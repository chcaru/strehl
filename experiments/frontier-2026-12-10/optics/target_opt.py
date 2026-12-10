"""Optics lane, part 4: the least-noise delivered response for a stated sharpness and ringing bound.

  python target_opt.py <e1 dump.json> <r1-model.json>

Instead of choosing a target curve and dividing by the system, choose the delivered radial response
D(f) = G(f) H(f) directly:

  minimise    the restored noise power  sum (D / H)^2 N   (the stack's measured noise spectrum)
  subject to  D(0) = 1,  0 <= D <= 1,  D not rising with f,  D = 0 from the physical cutoff,
              mean of D over 0.05-0.35 cycles/px >= A (the sharpness asked for: an acutance),
              point spread >= -eps x its peak at every offset within 24 px (the ringing bound),
              gain D / H <= 8.

D is piecewise linear on knots every 0.01 cycles/px, so the noise is a quadratic form and every
constraint is linear: a small quadratic programme. Scored exactly like target_e1.py, on the true
system (R1's f/8 transfer). A is set to the acutance of a reference design (today's default, or
the aperture family at some g), so each row reads "that design's acutance, the least noise that
buys it, for this ringing bound".
"""
import json
import sys

import numpy as np
from scipy import optimize

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import target_e1 as t  # noqa: E402

N = t.N
FR = t.FR


def main():
    D = json.load(open(sys.argv[1]))
    MD = json.load(open(sys.argv[2]))
    c = np.array(D['centres'])
    g = D['channels'][1]
    noise = np.array(g['out_noise']) / 2.0
    noise2d = t.radial(c, noise, FR)
    rc = np.array(MD['centres'])
    tq = [(0.0, 1.0)] + [(float(f), float(v)) for f, v in zip(rc, MD['transfer']['f8']) if v is not None and np.isfinite(v)] + [(0.39, 0.0)]
    tf, tv = np.array([x[0] for x in tq]), np.array([x[1] for x in tq])
    B2 = 1 - 0.11 * np.clip(FR / 0.06, 0, 1)
    Ht = np.interp(FR, tf, tv, right=0.0) * t.SINC2 * B2
    knots = np.arange(0.0, 0.3901, 0.01)
    K = len(knots)
    # hat basis on the grid
    phi = np.zeros((K, N, N))
    for k in range(K):
        phi[k] = np.clip(1 - np.abs(FR - knots[k]) / 0.01, 0, 1)
    live = Ht > 1e-3
    w = np.where(live, noise2d / np.maximum(Ht, 1e-3) ** 2, 0.0)
    Qm = np.array([[(phi[i] * phi[j] * w).sum() if abs(i - j) <= 1 else 0.0 for j in range(K)] for i in range(K)]) / noise2d.sum()
    out_of_band = noise2d[~live].sum() / noise2d.sum()      # the unrestored noise that the cut removes
    # point spread of each basis function, sampled at the distinct offsets within 12 px
    psf_b = np.real(np.fft.ifft2(phi, axes=(1, 2)))
    offs = [(dy, dx) for dy in range(0, 25) for dx in range(dy, 25) if 0 < dy * dy + dx * dx <= 576]
    P = np.array([[psf_b[k, dy, dx] for k in range(K)] for dy, dx in offs])     # (offsets, K)
    P0 = psf_b[:, 0, 0]
    hk = np.array([float(np.interp(f, tf, tv, right=0.0) * np.sinc(f) * (1 - 0.11 * min(f / 0.06, 1))) for f in knots])
    band = (FR >= 0.30) & (FR < 0.50)

    scale = 1.0 / float(P0 @ np.clip(t.mtf_diff(knots / 0.39), 0, 1))

    acw = ((knots >= 0.05) & (knots <= 0.35)).astype(float)
    acw /= acw.sum()

    def solve(acutance, eps):
        A = [(P + eps * P0[None, :]) * scale, acw[None, :]]
        lo = [np.zeros(len(P)), np.array([acutance])]
        mono = np.zeros((K - 1, K))
        for k in range(K - 1):
            mono[k, k], mono[k, k + 1] = 1.0, -1.0
        A.append(mono)
        lo.append(np.zeros(K - 1))
        A, lo = np.vstack(A), np.concatenate(lo)
        ub = np.array([min(1.0, 8.0 * h) for h in hk])
        lb = np.zeros(K)
        lb[0] = ub[0] = 1.0
        ub[-1] = 0.0
        d0 = np.clip(t.mtf_diff(knots / 0.39), lb, ub)
        qs = 1.0 / float(d0 @ Qm @ d0)
        r = optimize.minimize(lambda d: qs * (d @ Qm @ d), d0, jac=lambda d: 2 * qs * (Qm @ d), hess=lambda d: 2 * qs * Qm,
                              bounds=optimize.Bounds(lb, ub), constraints=[optimize.LinearConstraint(A, lo, np.inf)],
                              method='trust-constr', options={'maxiter': 4000, 'gtol': 1e-9, 'xtol': 1e-10})
        r.success = bool((A @ r.x - lo).min() > -2e-3)
        return r

    def report(name, d):
        Dg = np.interp(FR, knots, d, right=0.0)
        G = np.where(live, Dg / np.maximum(Ht, 1e-3), 0.0)
        G[0, 0] = 1.0
        m, rise, allp, over, lobe, fw = t.score(G, Ht, noise2d)
        print('%-44s  %.3f %.3f %.3f     %6.2f / %5.2f          %5.2f       %5.2f       %5.2f' % (name, *m, rise, allp, over, lobe, fw))
        return G

    print('%-44s  MTF 0.1/0.2/0.3      noise x 0.30-0.50 / all   overshoot %%  psf lobe %%  LSF fwhm px' % 'delivered response (scored on the true system)')
    # reference designs, as target_e1.py makes them
    sig = np.array(g['out_signal'])
    He = t.mtf_diff(FR / 0.428) * t.SINC2 * B2
    b1 = 1 - 0.11 * np.clip(c / 0.06, 0, 1)
    la_e, al_e = t.object_fit(c, sig, t.mtf_diff(c / 0.428) * np.sinc(c) * b1)
    la_t, al_t = t.object_fit(c, sig, np.interp(c, tf, tv, right=0.0) * np.sinc(c) * b1)
    refs = {'today (engine model, Gaussian 0.70)': t.design(He, 0.428, la_e, al_e, noise2d, np.exp(-2 * np.pi ** 2 * 0.49 * FR ** 2)),
            'true model, g 0.72': t.design(Ht, 0.39, la_t, al_t, noise2d, t.mtf_diff(FR / 0.39) ** 0.72)}
    acut = {}
    for name, G in refs.items():
        m, rise, allp, over, lobe, fw = t.score(G, Ht, noise2d)
        d1 = np.array([float((G * Ht)[0, int(round(f * N))]) for f in knots])
        acut[name] = float(acw @ d1)
        print('%-44s  %.3f %.3f %.3f     %6.2f / %5.2f          %5.2f       %5.2f       %5.2f   acutance %.3f' % (name, *m, rise, allp, over, lobe, fw, acut[name]))
    A0 = acut['today (engine model, Gaussian 0.70)']
    for eps in (0.002, 0.0064, 0.015, 0.03):
        r = solve(A0, eps)
        report("today's acutance, ring <= %.2f %%%s" % (100 * eps, '' if r.success else ' (constraints not met)'), r.x)
    for mult in (0.9, 1.1, 1.2):
        r = solve(A0 * mult, 0.0064)
        report("%.1f x today's acutance, ring <= 0.64 %%%s" % (mult, '' if r.success else ' (constraints not met)'), r.x)
    r = solve(A0, 0.0064)
    print("least-noise response at today's acutance, ring <= 0.64 %% (knots 0.00, 0.02, ...): " + ' '.join('%.3f' % v for v in r.x[::2]))
    print("noise beyond the cut (unrestored share of the plane's noise power): %.2f" % out_of_band)


if __name__ == '__main__':
    main()
