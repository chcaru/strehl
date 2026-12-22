"""qf-closeupp0: the planted track.

    python -I mktarget.py <arm dir> <scale factor> <out target.json> <out frames.csv>

Curvature: the slope d ln(scale) / d focus is measured pair by pair, without the engine (pairscale.py), on the
dragonfly wing, the close tile and a survey of another day. Night 11's survey, whose frames carry the plant, is NOT in
the fit; its own slopes are printed beside it as the held-out part. A quadratic in focus is fitted (soft L1); the planted ln(scale)
is its integral times <scale factor>. Factor 1 is the lens as measured.
Shift: the wing's and the close tile's own measured plane-to-plane shifts, laid end to end (then again, reversed),
summed: a measured walk, not a smooth one. Rotation zero, as the in-focus solve assumes.
The planted track is written with the reference plane (the middle frame) as the identity.
"""
import json
import pathlib
import sys

import numpy as np
from scipy.optimize import least_squares

S = pathlib.Path(__file__).resolve().parent.parent / 'tables' / 'scale'


def table(name):
    a = np.genfromtxt(S / name, delimiter=',', names=True)
    d = a['next'] - a['focus']
    q = np.isfinite(a['g']) & (d >= 30)
    return (0.5 * (a['focus'] + a['next']))[q], (np.log1p(a['g']) / d)[q], a[np.isfinite(a['g']) & (a['resid'] < 1)]


def main(arm, factor, out, frames):
    f = np.array(json.loads((pathlib.Path(arm) / 'manifest.json').read_text())['focus_positions'], float)
    src = [table(n) for n in ('wing.csv', 'close-tile.csv', 'survey-day12.csv')]
    m, s = np.concatenate([a[0] for a in src]), np.concatenate([a[1] for a in src])
    u = (m - 59000) / 1000
    c = least_squares(lambda p: (p[0] + p[1] * u + p[2] * u * u) * 1e5 - s * 1e5, [1.8e-5, 0, 0], loss='soft_l1',
                      f_scale=0.2, x_scale=1e-6).x
    print('held-in fit: slope %.3e + %.2e x + %.2e x^2 a unit, x in 1000 units from 59,000, %d pairs' % (*c, len(m)))
    hm, hs, _ = table('survey-night11.csv')
    hu = (hm - 59000) / 1000
    print('held out (night 11 survey, %d pairs): median measured / fitted slope %s, by quarter of the range' % (
        len(hm), ' '.join('%.3f' % np.median(q) for q in np.array_split(hs / (c[0] + c[1] * hu + c[2] * hu ** 2), 4))))
    v = (f - 59000) / 1000
    ln = 1000 * (c[0] * v + c[1] * v ** 2 / 2 + c[2] * v ** 3 / 3) * float(factor)
    r = len(f) // 2
    g = np.expm1(ln - ln[r])
    inc = np.concatenate([np.c_[a[2]['tx'], a[2]['ty']] for a in src[:2]])
    inc = np.concatenate([inc, inc[::-1], inc, inc[::-1]])[:len(f)]
    w = np.cumsum(inc, 0)
    w -= w[r]
    t = dict(reference=r, g=g.tolist(), rot=[0.0] * len(f), tx=w[:, 0].tolist(), ty=w[:, 1].tolist(), factor=float(factor),
             slope_fit=c.tolist())
    pathlib.Path(out).write_text(json.dumps(t))
    with open(frames, 'w', newline='\n') as fh:
        fh.write('frame,focus,g,rot,tx,ty\n')
        for k in range(len(f)):
            fh.write('%d,%.0f,%.9e,0,%.6f,%.6f\n' % (k, f[k], g[k], *w[k]))
    line = np.polyval(np.polyfit(v, ln, 1), v)
    print('planted: %d planes, focus %.0f to %.0f, whole scale change %.2f %%, largest departure from a straight line %.1f px '
          'at the corner; shift range %.1f x %.1f px' % (len(f), f[0], f[-1], 100 * np.expm1(ln[-1] - ln[0]),
                                                        2856 * np.abs(ln - line).max(), np.ptp(w[:, 0]), np.ptp(w[:, 1])))


if __name__ == '__main__':
    main(*sys.argv[1:])
