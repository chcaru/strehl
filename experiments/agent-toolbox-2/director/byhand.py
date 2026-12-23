"""Can the pictures alone say where a plane stands, for a rig with no driver? The lens's own numbers are used only to mark the answer.

    python -B byhand.py RAWS_DIR OUT_DIR SURVEY FULL TAG STEP

The peek is a few frames in rising order at places nobody knows (here: every survey frame at the long shutter thinned to
about N). A later frame is placed among them by its pattern of sharp parts: the peek's detail maps are interpolated between
neighbours and the best correlation names the place, in peek frames. The lens's numbers then turn that into focus units.

Then the use of it: a pass in which a hand skipped planes and turned back once. Which gaps does the program see?
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as nd

import verdict as v


def maps(c, m):
    """The pattern of sharp parts: tiles of 4 cells, log, each frame less its own mean."""
    d = c[:, 3]
    n = 4
    h, w = d.shape[1] // n, d.shape[2] // n
    t = d[:, :h * n, :w * n].reshape(len(d), h, n, w, n).mean((2, 4))
    k = nd.zoom(m[:h * n, :w * n].astype(float), 1 / n, order=1) > .5
    t = np.log(t + .1)[:, k]
    return t


def place(peek, x, fine=20):
    """Place in peek frames, by the least difference against the interpolated peek; the frames' common level is taken out."""
    best = (9e9, 0)
    f = np.arange(0, len(peek) - 1 + 1e-9, 1 / fine)
    a = np.minimum(f.astype(int), len(peek) - 2)
    u = (f - a)[:, None]
    p = np.log((1 - u) * np.exp(peek[a]) + u * np.exp(peek[a + 1]))
    r = p - x
    r -= r.mean(1, keepdims=True)
    e = (np.abs(r)).mean(1)
    i = int(e.argmin())
    if 0 < i < len(f) - 1:
        y0, y1, y2 = e[i - 1:i + 2]
        q = y0 - 2 * y1 + y2
        return f[i] + (0.5 * (y0 - y2) / q if q > 0 else 0) / fine
    return f[i]


def main(raws, out, survey, full, tag, step):
    raws, out, step = pathlib.Path(raws), pathlib.Path(out), float(step)
    fs, ss, cs = v.load(raws / (survey + '.npz'))
    ff, sf, cf = v.load(raws / (full + '.npz'))
    m, _ = v.outline(cs[:, 3].max(0))
    res = {'subject': tag, 'step': step}
    for n in (9, 17, 31):
        i = v.spread(fs, n)
        peek = maps(cs[i], m)
        at = fs[i].astype(float)
        inside = (ff > at[0] + 1) & (ff < at[-1] - 1)
        x = maps(cf[inside], m)
        got = np.array([np.interp(place(peek, q), np.arange(len(at)), at) for q in x])
        true = ff[inside].astype(float)
        e = got - true
        sh = np.random.default_rng(2).permutation(true)
        dg = np.diff(got) / np.diff(true)
        # a hand's pass: planes left out at random, one turn back
        rng = np.random.default_rng(3)
        keep = np.sort(rng.choice(len(true), int(len(true) * .85), replace=False))
        g = np.sort(got[keep])
        gaps = np.nonzero(np.diff(g) > 1.5 * step)[0]
        real = np.nonzero(np.diff(true[keep]) > 1.5 * step)[0]
        mid_g = (g[gaps] + g[gaps + 1]) / 2
        mid_r = (true[keep][real] + true[keep][real + 1]) / 2
        found = sum(np.any(np.abs(mid_g - q) < step) for q in mid_r)
        false = sum(not np.any(np.abs(mid_r - q) < step) for q in mid_g) if len(mid_r) else len(mid_g)
        res['peek of %d frames' % len(i)] = {
            'planes_placed': int(inside.sum()), 'error_median_abs_units': round(float(np.median(np.abs(e))), 1), 'error_p90_units': round(float(np.percentile(np.abs(e), 90)), 1),
            'error_p90_steps': round(float(np.percentile(np.abs(e), 90) / step), 2), 'control_shuffled_median_abs': round(float(np.median(np.abs(got - sh))), 1),
            'order_kept': round(float((dg > 0).mean()), 3), 'gaps_real': len(real), 'gaps_found': int(found), 'gaps_false': int(false)}
    print(json.dumps(res, indent=1))
    (out / ('byhand-%s.json' % full)).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
