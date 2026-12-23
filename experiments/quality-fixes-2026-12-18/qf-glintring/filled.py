"""Question 4: squares round glints, filled ones too.   python filled.py controls | python filled.py OUT.json CLEAN.tiff NAME=MASTER.tiff ...

The author's detector looks for a thin line and by its own words does not count a filled square. Here a glint is square when an upright box of 8 to 26 px a side (none more than
twice the other) round it has a hard step on its edges: going out over the edge the value falls by a quarter or more within one px and by less than 0.35 of that step in the next, on at least 80 % of the four edges' length together and
at least 55 % of each. A round patch steps like that on about half of its box at most. Any channel. (A first form asked that the patch above one level fill its box; it missed the three
glints of the author's own sheet, whose squares hold a slope from the glint outwards, and was dropped.)
Glints: the local maxima (9 px) of the brightest channel over 8 times the body level, found once on CLEAN and looked up in every arm within 4 px, so the arms share their places."""
import json
import sys

import numba as nb
import numpy as np
import tifffile
from scipy import ndimage as ndi

R = 20


@nb.njit(cache=True)
def box(v, py, px):
    n = v.shape[0]
    L, U = np.zeros((2, n + 1, n + 1), np.int32), np.zeros((2, n + 1, n + 1), np.int32)      # running counts of steps: left, right along y; top, bottom along x
    for y in range(2, n - 2):
        for x in range(2, n - 2):
            t = .75 * v[y, x]
            L[0, y + 1, x] = L[0, y, x] + (v[y, x - 1] < t and v[y, x - 1] - v[y, x - 2] < .35 * (v[y, x] - v[y, x - 1]))
            L[1, y + 1, x] = L[1, y, x] + (v[y, x + 1] < t and v[y, x + 1] - v[y, x + 2] < .35 * (v[y, x] - v[y, x + 1]))
            U[0, y, x + 1] = U[0, y, x] + (v[y - 1, x] < t and v[y - 1, x] - v[y - 2, x] < .35 * (v[y, x] - v[y - 1, x]))
            U[1, y, x + 1] = U[1, y, x] + (v[y + 1, x] < t and v[y + 1, x] - v[y + 2, x] < .35 * (v[y, x] - v[y + 1, x]))
    best, side = 0.0, 0
    for h in range(8, 27):
        for w in range(max(8, (h + 1) // 2), min(26, 2 * h) + 1):
            for y0 in range(max(2, py - h + 3), min(py - 1, n - 2 - h)):
                for x0 in range(max(2, px - w + 3), min(px - 1, n - 2 - w)):
                    y1, x1 = y0 + h, x0 + w
                    a, b = L[0, y1, x0] - L[0, y0, x0], L[1, y1, x1 - 1] - L[1, y0, x1 - 1]
                    if a < .55 * h or b < .55 * h:
                        continue
                    c, d = U[0, y0, x1] - U[0, y0, x0], U[1, y1 - 1, x1] - U[1, y1 - 1, x0]
                    if c < .55 * w or d < .55 * w:
                        continue
                    s = (a + b + c + d) / (2 * (h + w))
                    if s > best:
                        best, side = s, max(h, w)
    return best, side


def square(c):
    """c: a crop of one channel, the glint in the middle. Returns the share of the edge that steps, and the side; or 0."""
    v = np.maximum(c, 0).astype(np.float64) + 2e-3
    m = v[R - 3:R + 4, R - 3:R + 4]
    py, px = (int(a) + R - 3 for a in np.unravel_index(m.argmax(), m.shape))
    s, k = box(v, py, px)
    return (round(float(s), 3), int(k)) if s >= .8 else (0, 0)


def controls():
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    rng = np.random.default_rng(2)
    n = lambda a: np.maximum(a, 0) * (1 + .03 * rng.standard_normal(a.shape))      # noqa: E731
    g = np.exp(-(yy ** 2 + xx ** 2) / 8)
    cases = {'filled square of 15 px under a round glint': (.05 + .3 * ((abs(yy) <= 7) & (abs(xx) <= 7)) + 5 * g, True), 'filled rectangle 10 x 17': (.05 + .2 * ((abs(yy) <= 8) & (xx >= -4) & (xx <= 5)) + 3 * g, True),
             'round glint': (.05 + 5 * g, False), 'a square of 14 px holding a slope': (.05 + ((abs(yy) <= 7) & (abs(xx) <= 6)) * (.2 + 5 * np.exp(-np.hypot(yy, xx) / 3)), True), 'glint on a disc of 15 px': (.05 + .3 * (yy ** 2 + xx ** 2 < 56) + 5 * g, False), 'oblique bar': (.05 + .3 * ((abs(yy - xx) < 6) & (abs(yy + xx) < 16)) + 3 * g, False),
             'a soft disc': (.05 + .3 / (1 + np.exp((np.hypot(yy, xx) - 8) / 1.5)) + 3 * g, False)}
    for k, (a, w) in cases.items():
        r = square(n(a))
        print('%-46s %s  %s' % (k, r, 'as it should' if bool(r[0]) == w else 'WRONG'))


def main(out, clean, *arms):
    c = np.array(tifffile.memmap(clean))
    p = c.max(-1)
    H, W = p.shape[0] // 32, p.shape[1] // 32
    b = np.median(p[:H * 32, :W * 32].reshape(H, 32, W, 32).swapaxes(1, 2).reshape(H, W, -1), -1)
    b = np.kron(ndi.maximum_filter(b, 3), np.ones((32, 32), np.float32))
    p = p[:H * 32, :W * 32]
    k = (p == ndi.maximum_filter(p, 9)) & (p > 8 * np.maximum(b, 1e-3)) & (p > .02)
    k[:R + 5] = k[-R - 5:] = False
    k[:, :R + 5] = k[:, -R - 5:] = False
    y, x = np.nonzero(k)
    res = {'glints': len(y)}
    del c
    for a in arms:
        n, f = a.split('=')
        m = np.array(tifffile.memmap(f))
        hit = []
        for i, j in zip(y, x):
            q = [square(m[i - R:i + R + 1, j - R:j + R + 1, ch]) for ch in range(3)]
            if max(v[0] for v in q):
                ch = int(np.argmax([v[0] for v in q]))
                hit.append([int(j), int(i), 'RGB'[ch], *q[ch], round(float(p[i, j]), 3)])
        res[n] = {'squares': len(hit), 'share': round(len(hit) / len(y), 4), 'sides, 10 50 90 %': np.percentile([h[4] for h in hit], [10, 50, 90]).tolist() if hit else None, 'list': hit}
        print(n, 'squares', len(hit), 'of', len(y), res[n]['sides, 10 50 90 %'], flush=True)
    json.dump(res, open(out, 'w'))


if __name__ == '__main__':
    controls() if sys.argv[1] == 'controls' else main(*sys.argv[1:])
