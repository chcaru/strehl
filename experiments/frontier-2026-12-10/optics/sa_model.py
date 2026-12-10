"""Optics lane, part 5: the through-focus sweeps read as a wavefront measurement.

  python sa_model.py <r1-model.json> <out.json> --plant | --fit [--parts abcd] | --show

A scalar pupil model of the lens at closest focus: wavefront
W(rho) = W20 rho^2 + W40 rho^4 + W60 rho^6 + W80 rho^8, in waves at the edge of the wide-open
(f/5.66) pupil; the stop at aperture N is a disc of radius 5.66 / N; defocus W20 = kappa z with z in
lens focus units. Monochromatic, on axis, rotationally symmetric, no other aberration. For each
aperture the through-focus |OTF|^2 per 0.02 cycles/px ring is computed by FFT and four things are
read exactly as the measurement reads them:

  (a) each ring's best focus against the B2 (0.15-0.30) peak of the same aperture;
  (b) the B2 peak's shift against wide open as the lens is stopped down;
  (c) the transfer at each ring's own best focus over the diffraction-limited transfer (against
      f/11's own factor where f/11 has signal, since the measurement took f/11 as perfect);
  (d) the B2 through-focus full width at half maximum.

--fit adjusts (W40, W60, W80, kappa) to the measured values in r1-model.json and rig.md, over the
parts named by --parts (default abcd). --plant makes (a)-(d) from a known wavefront, adds noise and
fits: the reader must return what was planted.
"""
import json
import sys

import numpy as np
from scipy import optimize

FC56 = 0.540
TRUE_N = {'f56a': 5.657, 'f63': 6.35, 'f71': 7.127, 'f8': 8.0, 'f11': 11.314}
G = 128
R0 = 28.0             # wide-open pupil radius in grid samples (autocorrelation support 56 < 64)
CENT = np.round(np.arange(0.03, 0.50, 0.02), 4)
ZS = np.arange(-384, 385, 12.0)
# rig.md: B2 best focus against f/5.6, drift-corrected, units; B2 full width (r1_transfer.py)
SHIFT = {'f63': -28.0, 'f71': -42.0, 'f8': -48.0, 'f11': -63.5}
WIDTH = {'f56a': 92.0, 'f63': 99.0, 'f71': 93.0, 'f8': 104.0, 'f11': 195.0}

yy, xx = np.mgrid[-G // 2:G // 2, -G // 2:G // 2]
RR = np.hypot(yy, xx) / R0
SH = np.hypot(*np.meshgrid(np.fft.fftfreq(G) * G, np.fft.fftfreq(G) * G))  # shift in samples
_LBL = {}


def _labels():
    if FC56 not in _LBL:
        f = SH / (2 * R0) * FC56
        lbl = np.full(f.shape, len(CENT), int)
        for k, c in enumerate(CENT):
            lbl[(f >= c - 0.01) & (f < c + 0.01)] = k
        cnt = np.bincount(lbl.ravel(), minlength=len(CENT) + 1)[:len(CENT)]
        _LBL[FC56] = (lbl.ravel(), np.maximum(cnt, 1))
    return _LBL[FC56]


def otf2_rings(N, w20, coef):
    """|OTF|^2 averaged over each 0.02 ring, for stop N and the wavefront coefficients (waves)."""
    P = (RR <= 5.657 / N).astype(float)
    w = w20 * RR ** 2 + coef[0] * RR ** 4 + coef[1] * RR ** 6 + coef[2] * RR ** 8
    pupil = P * np.exp(2j * np.pi * w)
    psf = np.abs(np.fft.fft2(np.fft.ifftshift(pupil))) ** 2
    otf = np.fft.ifft2(psf)
    o2 = (np.abs(otf) / np.abs(otf[0, 0])) ** 2
    lbl, cnt = _labels()
    return np.bincount(lbl, o2.ravel(), minlength=len(CENT) + 1)[:len(CENT)] / cnt


def centroid(zs, y):
    """Centre as a symmetric fit sees a skewed profile: centroid of the part above half maximum."""
    m = y >= 0.5 * y.max()
    return float((zs[m] * y[m]).sum() / y[m].sum())


def fwhm(zs, y):
    h = 0.5 * y.max()
    idx = np.nonzero(y >= h)[0]
    l, r = idx[0], idx[-1]
    wl = zs[l] - (zs[1] - zs[0]) * (y[l] - h) / (y[l] - y[l - 1]) if l > 0 else zs[l]
    wr = zs[r] + (zs[1] - zs[0]) * (y[r] - h) / (y[r] - y[r + 1]) if r < len(y) - 1 else zs[r]
    return float(wr - wl)


def read_model(coef, kappa):
    wts = CENT ** (-0.2)          # object slope x ring area
    b2 = (CENT > 0.15) & (CENT < 0.30)
    out = {}
    for lab, N in TRUE_N.items():
        S = np.stack([otf2_rings(N, kappa * z, coef) for z in ZS])       # (z, ring)
        prof = (S[:, b2] * wts[b2]).sum(1)
        zb = centroid(ZS, prof)
        z0 = np.array([centroid(ZS, S[:, k]) for k in range(len(CENT))]) - zb
        dl = otf2_rings(N, 0.0, (0.0, 0.0, 0.0))
        out[lab] = dict(zb=zb, z0=z0, strehl=np.sqrt(S.max(0) / np.maximum(dl, 1e-12)),
                        width=fwhm(ZS, prof))
    return out


def model_ratio(M, lab, k):
    """Transfer over diffraction as the measurement defines it (f/11 taken as perfect where it has signal)."""
    if CENT[k] < 0.20:
        return M[lab]['strehl'][k] / max(M['f11']['strehl'][k], 1e-6)
    return M[lab]['strehl'][k]


def residuals(p, data, parts='abcd', split=False):
    M = read_model(p[:3], p[3])
    r = {'a': [], 'b': [], 'c': [], 'd': []}
    for lab in ('f56a', 'f63', 'f71', 'f8'):
        d, t, dl = data['z0'][lab], data['transfer'][lab], data['diffraction'][lab]
        for k, c in enumerate(CENT):
            if 0.10 < c < 0.42 and d[k] is not None:
                r['a'].append((M[lab]['z0'][k] - d[k]) / 4.0)
            if 0.10 < c < 0.42 and t[k] is not None and dl[k] > 0.03:
                r['c'].append((model_ratio(M, lab, k) - t[k] / dl[k]) / 0.08)
    for lab, s in SHIFT.items():
        r['b'].append(((M[lab]['zb'] - M['f56a']['zb']) - s) / 5.0)
    for lab, w in WIDTH.items():
        r['d'].append((M[lab]['width'] - w) / 12.0)
    if split:
        return {k: float((np.array(v) ** 2).sum()) for k, v in r.items()}
    return np.array([x for k in parts for x in r[k]])


def solve(data, parts, kappa0=0.0110):
    cells = []
    for w40 in np.arange(-6.0, 6.01, 1.5):
        for w60 in np.arange(-9.0, 9.01, 2.25):
            for w80 in np.arange(-6.0, 6.01, 1.5):
                r = residuals((w40, w60, w80, kappa0), data, parts)
                cells.append((float((r ** 2).sum()), float(w40), float(w60), float(w80)))
    cells.sort()
    print('coarse best cells (cost, W40, W60, W80):', [tuple(round(v, 2) for v in c) for c in cells[:6]], flush=True)
    best = None
    for c, w40, w60, w80 in cells[:3]:
        f = optimize.least_squares(residuals, [w40, w60, w80, kappa0], args=(data, parts), diff_step=0.03,
                                   bounds=([-9, -14, -9, 0.006], [9, 14, 9, 0.02]), max_nfev=25)
        print('refined', np.round(f.x, 4).tolist(), 'cost %.1f' % (2 * f.cost), flush=True)
        if best is None or f.cost < best.cost:
            best = f
    return best.x


def show(p, data):
    M = read_model(p[:3], p[3])
    print('W40 %+.3f  W60 %+.3f  W80 %+.3f waves at the f/5.66 edge; kappa %.5f waves/unit (%.1f units per wave)' % (*p[:3], p[3], 1 / p[3]))
    print('chi-square by part:', {k: round(v, 1) for k, v in residuals(p, data, split=True).items()})
    print('B2 best focus against f/5.6, model / measured; B2 width, model / measured:')
    print('   f56a    0.0 /    0.0    %5.0f / %5.0f' % (M['f56a']['width'], WIDTH['f56a']))
    for lab, s in SHIFT.items():
        print('   %-4s %+6.1f / %+6.1f    %5.0f / %5.0f' % (lab, M[lab]['zb'] - M['f56a']['zb'], s, M[lab]['width'], WIDTH[lab]))
    print('ring best focus against B2 (model / measured) and transfer over diffraction (model / measured):')
    print('   f     ' + '   '.join('%-27s' % l for l in ('f56a', 'f63', 'f71', 'f8')))
    for k, c in enumerate(CENT):
        if not 0.08 < c < 0.42:
            continue
        row = '  %.2f  ' % c
        for lab in ('f56a', 'f63', 'f71', 'f8'):
            d, t, dl = data['z0'][lab][k], data['transfer'][lab][k], data['diffraction'][lab][k]
            ds = ('%+6.1f' % d) if d is not None else '   -  '
            ts = ('%4.2f' % (t / dl)) if t is not None and dl > 0.03 else '  - '
            row += '%+6.1f/%s  %4.2f/%s   ' % (M[lab]['z0'][k], ds, model_ratio(M, lab, k), ts)
        print(row)
    return M


def plant(parts):
    rng = np.random.default_rng(7)
    truth = (-2.2, 1.3, 0.6, 0.0105)
    M = read_model(truth[:3], truth[3])
    data = {'z0': {}, 'transfer': {}, 'diffraction': {}}
    for lab in ('f56a', 'f63', 'f71', 'f8'):
        data['z0'][lab] = (M[lab]['z0'] + rng.normal(0, 1.5, len(CENT))).tolist()
        data['transfer'][lab] = [float(model_ratio(M, lab, k) * (1 + rng.normal(0, 0.03))) for k in range(len(CENT))]
        data['diffraction'][lab] = [1.0] * len(CENT)
    for lab in list(SHIFT):
        SHIFT[lab] = float(M[lab]['zb'] - M['f56a']['zb'] + rng.normal(0, 2))
    for lab in list(WIDTH):
        WIDTH[lab] = float(M[lab]['width'] + rng.normal(0, 4))
    p = solve(data, parts)
    print('plant truth', truth, '-> read', np.round(p, 4).tolist())
    rho = np.linspace(0, 1, 101)

    def wf(c):
        # the wavefront with piston and defocus removed by least squares over the full pupil
        w = c[0] * rho ** 4 + c[1] * rho ** 6 + c[2] * rho ** 8
        A = np.stack([np.ones_like(rho), rho ** 2], 1)
        co = np.linalg.lstsq(A * np.sqrt(rho)[:, None], w * np.sqrt(rho), rcond=None)[0]
        return w - A @ co

    print('wavefront difference truth - read, defocus removed: rms %.3f waves of rms %.3f' % (
        float(np.sqrt(np.average((wf(truth[:3]) - wf(p[:3])) ** 2, weights=rho))), float(np.sqrt(np.average(wf(truth[:3]) ** 2, weights=rho)))))


def main():
    global FC56
    src, out = sys.argv[1:3]
    D = json.load(open(src))
    FC56 = D['fc11'] * 11.314 / 5.657
    parts = sys.argv[sys.argv.index('--parts') + 1] if '--parts' in sys.argv else 'abcd'

    def clean(v):
        return [None if (x is None or not np.isfinite(x)) else float(x) for x in v]

    def md(s):
        s = np.clip(s, 0, 1)
        return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))

    c = np.array(D['centres'])
    data = {'z0': {k: clean(v) for k, v in D['z0'].items()}, 'transfer': {k: clean(v) for k, v in D['transfer'].items()},
            'diffraction': {lab: md(c / (FC56 * 5.657 / N)).tolist() for lab, N in TRUE_N.items()}}
    if '--plant' in sys.argv:
        plant(parts)
        return
    if '--fit' in sys.argv:
        p = solve(data, parts)
    else:
        p = json.load(open(out))['fit']
    M = show(p, data)
    json.dump({'fit': [float(v) for v in p], 'parts': parts, 'fc56': FC56, 'chi2': residuals(p, data, split=True),
               'model': {l: {k: (v.tolist() if hasattr(v, 'tolist') else float(v)) for k, v in M[l].items()} for l in M}},
              open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
