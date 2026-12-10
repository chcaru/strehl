"""Colour-focus lane: lateral colour through focus, from analyse_rgb.py's JSON.

  python lateral.py <results json> [...]

Per stack: the displacement of red (and blue) against green INSIDE one plane (measure_rgb.py's ``lat``),
read per subject tile at the plane nearest green's focus and at the plane nearest the colour's own
focus, each fitted over the frame with translation + scale (robust, tiles with correlation peak over
0.5). If the scale or the translation differs between the two, a colour read at its own focus needs
its own lateral correction. In-plane only: at green's focus red is the defocused one, at red's focus
green is (a defocused image's centroid can walk), so this bounds the change; the fused-crop measure in
fold_arms.py is the direct one.
"""
import json
import sys

import numpy as np


def fit(pts, U, q):
    ok = q > 0.5
    if ok.sum() < 20:
        return None
    c = np.array([11.5, 18.0]) * 256 + 128      # frame centre in px (24 x 37 tiles)
    p = pts - c
    for _ in range(3):
        n = ok.sum()
        A = np.zeros((2 * n, 3))
        b = np.zeros(2 * n)
        A[:n, 0] = 1
        A[:n, 2] = p[ok, 0]
        b[:n] = U[ok, 0]
        A[n:, 1] = 1
        A[n:, 2] = p[ok, 1]
        b[n:] = U[ok, 1]
        sol, *_ = np.linalg.lstsq(A, b, rcond=None)
        model = np.stack([sol[0] + sol[2] * p[:, 0], sol[1] + sol[2] * p[:, 1]], 1)
        res = np.hypot(*(U - model).T)
        ok = (q > 0.5) & (res < max(3 * np.median(res[ok]), 0.2))
    return {'t': sol[:2], 'ppm': sol[2] * 1e6, 'rms': float(np.sqrt((res[ok] ** 2).mean())), 'n': int(ok.sum())}


for path in sys.argv[1:]:
    J = json.load(open(path))
    print('==', J['summary']['label'])
    for c in ('R', 'B'):
        rows = [t for t in J['tiles'] if ('lat_%s_at_green' % c) in t and ('lat_%s_at_own' % c) in t]
        if len(rows) < 20:
            print('  ', c, 'too few tiles', len(rows))
            continue
        pts = np.array([[t['j'] * 256 + 128, t['i'] * 256 + 128] for t in rows], float)
        for where in ('at_green', 'at_own'):
            v = np.array([t['lat_%s_%s' % (c, where)] for t in rows])
            f = fit(pts, v[:, :2], v[:, 2])
            if f:
                print('   %s %-8s: t (%.3f, %.3f) px, scale %.0f ppm, rms %.3f px, tiles %d' % (c, where, f['t'][0], f['t'][1], f['ppm'], f['rms'], f['n']))
        a = np.array([t['lat_%s_at_green' % c] for t in rows])
        b = np.array([t['lat_%s_at_own' % c] for t in rows])
        ok = (a[:, 2] > 0.5) & (b[:, 2] > 0.5)
        d = (b - a)[ok, :2]
        print('   %s own - green per tile: median (%.3f, %.3f) px, rms %.3f px, n %d' % (c, np.median(d[:, 0]), np.median(d[:, 1]), np.sqrt((d ** 2).sum(1).mean()), ok.sum()))
