"""The lens as the stack itself shows it: how fast a surface blurs with its distance from focus.

    python -B lens.py SUBJECT          -> <subject>/lens.json: disc radius in half-size px a plane, and how well a disc explains the planes

A tile with one surface and clear texture is taken in its best plane s. For each distance d the tile of plane s + d is compared with
the best one blurred by discs of many radii; the radius that explains it best is R(d). A straight line R = r |d| is the law.
Control: the same with the tile of plane s + d taken from another place, which no disc may explain.
"""
import json
import sys

import cv2
import numpy as np

import ask
import weave as W
from unmix import disc


def main(subject, tiles=60, T=192, step=3, reach=36):
    st = W.Stack(subject)
    s1, c1, *_ = ask.surfaces(subject)
    n = st.n
    m = T // 4
    good = []
    for y in range(24, 792 - m - 24, m):
        for x in range(24, 1188 - m - 24, m):
            a, c = s1[y:y + m, x:x + m], c1[y:y + m, x:x + m]
            q = np.percentile(a, [10, 50, 90])
            if q[2] - q[0] < 8 and 12 < q[1] < n - 13:
                good.append((float(np.median(c)), 4 * y, 4 * x, float(q[1])))
    good = sorted(good, reverse=True)[:tiles]
    f = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None])
    win = np.outer(np.hanning(T), np.hanning(T))
    band = (f > .015) & (f < .25)
    RR = np.arange(0, 30, .25)
    DD = np.stack([disc(f, r)[band] for r in RR])
    out, ctl = [], []

    def ft(z, y, x):
        p = W.dec(st.vol.read(z, y, T, x, T)[..., 1])
        return np.fft.rfft2((p - p.mean()) * win)[band]

    for i, (_, y, x, s) in enumerate(good):
        k = int(round(s))
        ref = ft(k, y, x)
        _, y2, x2, _ = good[(i + len(good) // 2) % len(good)]
        for d in range(-reach, reach + 1, step):
            if abs(d) < 6 or not 0 <= k + d < n:
                continue
            for store, (a, b) in ((out, (y, x)), (ctl, (y2, x2))):
                t = ft(k + d, a, b)
                M = DD * ref
                g = (M.conj() * t).real.sum(1) / (np.abs(M) ** 2).sum(1)
                e = (np.abs(t - g[:, None] * M) ** 2).sum(1) / (np.abs(t) ** 2).sum()
                j = e.argmin()
                store.append((d + (k - s), RR[j], e[j], g[j]))
    o, c = np.array(out), np.array(ctl)
    ok = o[:, 2] < .3
    r = o[ok, 1] / np.abs(o[ok, 0])
    up, down = [float(np.median(r[np.sign(o[ok, 0]) == q])) for q in (1, -1)]
    res = dict(tiles=len(good), pairs=int(ok.sum()), of=len(o), radius_px_a_plane=float(np.median(r)), quartiles=np.percentile(r, [25, 75]).tolist(),
               planes_above=up, planes_below=down, unexplained=float(np.median(o[:, 2])), unexplained_control=float(np.median(c[:, 2])), gain=float(np.median(o[ok, 3])))
    med = [(d, np.median(o[np.abs(np.abs(o[:, 0]) - d) < 2, 1])) for d in range(6, reach + 1, 6)]
    res['slope_px_a_plane'], res['short_by_px'] = map(float, np.polyfit(*np.array(med).T, 1))      # the best tile is itself a little soft
    json.dump(res, open(W.ROOT / subject / 'lens.json', 'w'), indent=1)
    print(subject, json.dumps(res, indent=1))
    for d in range(6, reach + 1, 6):
        q = np.abs(np.abs(o[:, 0]) - d) < 2
        print('distance %2d: radius %.2f px (spread %.2f), unexplained %.3f' % (d, np.median(o[q, 1]), np.std(o[q, 1]), np.median(o[q, 2])))


if __name__ == '__main__':
    cv2.setNumThreads(1)
    main(sys.argv[1])
