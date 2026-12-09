"""Slanted-edge MTF of the razor blade from assembled four-shot greens (no demosaic, no resampling).

  python edge.py selftest                      planted edges with known N_eff / blur must read back

edge_mtf(img): img is a 2-D crop holding one straight edge (dark/bright). The edge is located per row
(or per column if it runs nearer horizontal) as the sub-pixel crossing of the mid level of a lightly
smoothed profile, a line is fitted (iteratively, outliers out), every photosite is projected onto the
edge normal, the edge-spread function is binned at 1/4 px over +-24 px, differentiated, Hann-windowed
and Fourier transformed; the MTF is normalised at zero frequency. The finite difference is corrected
(divided by sinc(f / 4)).

fit_mtf(f, m): MTF = D(f / fc) x |sinc(f)| x exp(-2 pi^2 sigma^2 f^2) over 0.02-0.6 cy/px, D the
diffraction MTF of a circular pupil, fc = pitch / (lambda N_eff); pitch 3.756 um (A7CR, 35.7 mm / 9504),
lambda 0.55 um (green). Returns N_eff and sigma (px); with sigma held at 0, N_eff is an upper bound.

What fools it: an edge near 0 or 45 degrees samples phase poorly (angle reported); a curved or
defocus-varying edge broadens the ESF (crops short along the edge); clipping on the bright side
flattens the ESF (clip share reported); a bright glint line on the blade's bevel is not an edge.
"""
import sys

import numpy as np
from scipy import ndimage, optimize

PITCH_UM = 35.7e3 / 9504
LAMBDA_UM = 0.55
BIN = 0.25
HALF = 24.0


def diffraction(nu):
    nu = np.clip(np.abs(nu), 0, 1)
    return (2 / np.pi) * (np.arccos(nu) - nu * np.sqrt(1 - nu ** 2))


def model(f, neff, sigma):
    fc = PITCH_UM / (LAMBDA_UM * neff)
    return diffraction(f / fc) * np.abs(np.sinc(f)) * np.exp(-2 * np.pi ** 2 * sigma ** 2 * f ** 2)


def edge_mtf(img, clip=None, guess=None):
    """guess: (slope dx/dy, x at row 0) in crop coordinates; crossings are searched within 40 px of it."""
    img = np.asarray(img, np.float64)
    gy, gx = np.gradient(ndimage.gaussian_filter(img, 1.5))
    transposed = np.abs(gy).sum() > np.abs(gx).sum() if guess is None else False
    a = img.T if transposed else img
    lo, hi = np.percentile(a, 5), np.percentile(a, 95)
    if guess is not None:
        # levels from the two sides of the expected line (other texture in the crop does not count)
        Yg, Xg = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        dg = Xg - (guess[1] + guess[0] * Yg)
        lo, hi = np.median(a[(dg < -8) & (dg > -30)]), np.median(a[(dg > 8) & (dg < 30)])
    mid = 0.5 * (lo + hi)
    sm = ndimage.gaussian_filter1d(a, 1.0, axis=1)
    ys, xs = [], []
    for y in range(a.shape[0]):
        r = sm[y]
        s = np.sign(r - mid)
        idx = np.nonzero(np.diff(s) != 0)[0]
        if guess is not None and not transposed:
            idx = idx[np.abs(idx - (guess[1] + guess[0] * y)) < 40]
        if len(idx) == 0:
            continue
        # the crossing with the largest local gradient
        g = np.abs(r[np.minimum(idx + 2, len(r) - 1)] - r[np.maximum(idx - 1, 0)])
        i = idx[np.argmax(g)]
        x = i + (mid - r[i]) / (r[i + 1] - r[i])
        ys.append(y)
        xs.append(x)
    ys, xs = np.array(ys, float), np.array(xs, float)
    if len(ys) < 0.5 * a.shape[0]:
        return {'ok': False, 'why': 'edge found on %d of %d rows' % (len(ys), a.shape[0])}
    keep = np.ones(len(ys), bool)
    for _ in range(4):
        p = np.polyfit(ys[keep], xs[keep], 1)
        r = xs - np.polyval(p, ys)
        sd = 1.4826 * np.median(np.abs(r[keep] - np.median(r[keep])))
        keep = np.abs(r) < max(3 * sd, 0.3)
    b, c = p
    angle = float(np.degrees(np.arctan(b)))
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    d = (X - (c + b * Y)) / np.sqrt(1 + b * b)
    use = np.abs(d) <= HALF
    if clip is not None:
        cl = clip.T if transposed else clip
        clip_share = float(cl[use].mean())
    else:
        clip_share = None
    nb = int(2 * HALF / BIN)
    k = np.floor((d[use] + HALF) / BIN).astype(int)
    k = np.clip(k, 0, nb - 1)
    cnt = np.bincount(k, minlength=nb)
    esf = np.bincount(k, a[use], minlength=nb) / np.maximum(cnt, 1)
    empty = cnt == 0
    if empty.any():
        xi = np.arange(nb)
        esf[empty] = np.interp(xi[empty], xi[~empty], esf[~empty])
    if esf[-8:].mean() < esf[:8].mean():
        esf = esf[::-1]
    lsf = np.diff(esf)
    centre = np.argmax(ndimage.gaussian_filter1d(lsf, 2))
    n = len(lsf)
    w = np.hanning(n)
    w = np.roll(w, centre - n // 2)
    spec = np.abs(np.fft.rfft(lsf * w))
    f = np.fft.rfftfreq(n, BIN)
    mtf = spec / spec[0]
    mtf = mtf / np.maximum(np.abs(np.sinc(f * BIN)), 1e-3)
    contrast = float((esf[-8:].mean() - esf[:8].mean()) / max(esf[-8:].mean() + esf[:8].mean(), 1e-9))
    sel = f <= 1.0
    return {'ok': True, 'angle_deg': angle, 'transposed': bool(transposed), 'rows': int(keep.sum()),
            'line_resid_px': float(sd), 'f': f[sel], 'mtf': mtf[sel], 'esf': esf, 'contrast': contrast,
            'levels': (float(esf[:8].mean()), float(esf[-8:].mean())), 'clip_share': clip_share}


def fit_mtf(f, m, fmax=0.6, sigma_free=True):
    sel = (f >= 0.02) & (f <= fmax)
    if sigma_free:
        res = optimize.least_squares(lambda p: model(f[sel], p[0], p[1]) - m[sel], [10.0, 0.3],
                                     bounds=([2.0, 0.0], [60.0, 3.0]))
        return {'neff': float(res.x[0]), 'sigma_px': float(res.x[1]), 'rms': float(np.sqrt(np.mean(res.fun ** 2)))}
    res = optimize.least_squares(lambda p: model(f[sel], p[0], 0.0) - m[sel], [10.0], bounds=([2.0], [80.0]))
    return {'neff': float(res.x[0]), 'sigma_px': 0.0, 'rms': float(np.sqrt(np.mean(res.fun ** 2)))}


def fit_pair(f, m1, m2, ratio, fmax=0.6):
    """Two edges at the same exposure time (the same sway) and apertures N2 = ratio x N1: a shared sigma
    and N_eff2 = ratio x N_eff1 (the same pupil and bellows factor). One edge alone cannot tell
    diffraction from blur (selftest); the pair can, because only diffraction scales with N."""
    sel = (f >= 0.02) & (f <= fmax)

    def res(p):
        return np.concatenate([model(f[sel], p[0], p[1]) - m1[sel], model(f[sel], ratio * p[0], p[1]) - m2[sel]])
    r = optimize.least_squares(res, [10.0, 0.3], bounds=([2.0, 0.0], [60.0, 3.0]))
    return {'neff1': float(r.x[0]), 'neff2': float(ratio * r.x[0]), 'sigma_px': float(r.x[1]),
            'rms': float(np.sqrt(np.mean(r.fun ** 2)))}


def mtf_at(r, fs=(0.1, 0.2, 0.3, 0.4, 0.5)):
    return {('%.1f' % v): float(np.interp(v, r['f'], r['mtf'])) for v in fs}


def mtf50(r):
    f, m = r['f'], r['mtf']
    i = np.nonzero(m < 0.5)[0]
    if len(i) == 0 or i[0] == 0:
        return None
    j = i[0]
    return float(f[j - 1] + (0.5 - m[j - 1]) * (f[j] - f[j - 1]) / (m[j] - m[j - 1]))


def synth(neff, sigma, angle_deg, size=256, lo=200.0, hi=2000.0, noise=True, seed=0):
    """An edge image whose true MTF is model(f, neff, sigma) (pixel aperture included)."""
    fine = 1 / 64
    n = 8192
    f = np.fft.rfftfreq(n, fine)
    lsf = np.fft.irfft(model(f, neff, sigma), n)
    lsf = np.roll(lsf, n // 2) / fine
    esf = np.cumsum(lsf) * fine
    esf /= esf[-1]
    xs = (np.arange(n) - n // 2) * fine
    t = np.tan(np.radians(angle_deg))
    Y, X = np.mgrid[0:size, 0:size].astype(float)
    d = ((X - size / 2) - t * (Y - size / 2)) / np.sqrt(1 + t * t)
    img = lo + (hi - lo) * np.interp(d, xs, esf)
    if noise:
        rng = np.random.default_rng(seed)
        img = img + rng.normal(0, 1, img.shape) * np.sqrt(img / 0.404 * 0.404 ** 2 + 1.334 ** 2)
    return img


def selftest():
    ok = True
    for neff, sigma, ang in ((11.6, 0.0, 5.0), (11.6, 0.4, 7.0), (22.0, 0.3, 4.0), (16.0, 0.6, 30.0), (11.6, 0.3, 85.0)):
        img = synth(neff, sigma, ang)
        r = edge_mtf(img)
        fit = fit_mtf(r['f'], r['mtf'])
        f0 = fit_mtf(r['f'], r['mtf'], sigma_free=False)
        truth = model(np.array([0.1, 0.2, 0.3, 0.4, 0.5]), neff, sigma)
        got = np.array(list(mtf_at(r).values()))
        err = float(np.max(np.abs(got - truth)))
        good = err < 0.035 and (sigma > 0.3 or abs(f0['neff'] - neff) / neff < 0.15)
        ok &= good
        print('planted N_eff %.1f sigma %.2f angle %.0f -> angle %.2f, N_eff %.2f sigma %.2f (sigma=0: N_eff %.2f); '
              'MTF at .1-.5 %s truth %s; max err %.3f %s' % (neff, sigma, ang, r['angle_deg'], fit['neff'], fit['sigma_px'],
                                                             f0['neff'], np.round(got, 3), np.round(truth, 3), err,
                                                             'OK' if good else 'FAIL'))
    print('single-edge joint fit (N_eff, sigma) is shown, not tested: it trades diffraction for blur')
    for neff, sigma in ((11.6, 0.4), (11.6, 0.0), (13.0, 0.7)):
        ra = edge_mtf(synth(neff, sigma, 6.0, seed=1))
        rb = edge_mtf(synth(neff * 11 / 5.6, sigma, 6.0, seed=2))
        fp = fit_pair(ra['f'], ra['mtf'], rb['mtf'], 11 / 5.6)
        good = abs(fp['neff1'] - neff) / neff < 0.15 and abs(fp['sigma_px'] - sigma) < 0.2
        ok &= good
        print('pair f/5.6 + f/11, planted N_eff %.1f sigma %.2f -> N_eff %.2f sigma %.2f rms %.3f %s'
              % (neff, sigma, fp['neff1'], fp['sigma_px'], fp['rms'], 'OK' if good else 'FAIL'))
    print('selftest', 'PASSED' if ok else 'FAILED')
    return ok


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']:
        sys.exit(0 if selftest() else 1)
