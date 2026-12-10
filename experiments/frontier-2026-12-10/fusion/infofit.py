"""Fusion lane: the measured stack information function against the defocus law.

  python infofit.py <run.json> [<run.json> ...]

Per ring the stack holds EW(f) = s(f) sqrt(pi) planes (s the coherent amplitude width, plane index units).
A diffraction-limited lens predicts EW(f) = C / (nu (1 - nu)), nu = f / f_c (fusion.md 1.2), with
C = 1.08 lambda N^2 / dz_image. Fit C and f_c on the rings from 0.06 cy/px; report the residuals, and the
effective f-number f_c implies at 0.53 um on 3.76 um photosites.
"""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    R = json.load(open(path))
    f = np.array(R['ring_f'])
    s = np.array(R['s_ring'], float)
    ok = (f >= 0.06) & np.isfinite(s)
    ew = s * np.sqrt(np.pi)
    best = None
    for fc in np.arange(0.50, 1.50, 0.005):
        nu = f[ok] / fc
        if nu.max() >= 0.98:
            continue
        g = 1 / (nu * (1 - nu))
        C = np.exp(np.mean(np.log(ew[ok] / g)))
        r = np.log(ew[ok] / (C * g))
        e = float(np.sqrt(np.mean(r ** 2)))
        if best is None or e < best[0]:
            best = (e, fc, C, r)
    e, fc, C, r = best
    print('%s: route %s, step %d' % (path, R['route'], R['step']))
    print('  EW(f) = %.3f / (nu (1 - nu)) planes, f_c = %.3f cy/px (N_eff %.1f at 0.53 um); log residual rms %.3f, worst %.3f' % (
        C, fc, 3.76 / (0.53 * fc), e, np.abs(r).max()))
    print('  ring f   :', ' '.join('%5.2f' % v for v in f[ok]))
    print('  EW meas  :', ' '.join('%5.2f' % v for v in ew[ok]))
    print('  EW law   :', ' '.join('%5.2f' % v for v in C / ((f[ok] / fc) * (1 - f[ok] / fc))))
    # geometric regime alone: EW = a / f
    a = np.exp(np.mean(np.log(ew[ok] * f[ok])))
    rg = np.log(ew[ok] * f[ok] / a)
    print('  geometric law EW = %.3f / f: log residual rms %.3f' % (a, float(np.sqrt(np.mean(rg ** 2)))))
