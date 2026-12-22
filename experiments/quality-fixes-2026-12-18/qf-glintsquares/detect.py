"""Finds thin outlines drawn round bright glints in a linear master (float32 RGB TIFF, white = 1).

    python detect.py controls                          the planted checks (must all pass before a count is trusted)
    python detect.py count OUT.json MASTER.tiff        every outlined glint: place, box, side, score, levels

What counts as an outline. Values go through sqrt(v + 0.01) (negative samples at 0). A pixel's line height is what it
stands over the brighter of the pixels 2 above and 2 below (a horizontal line, up to 3 px thick), or 2 left and 2 right
(a vertical one), as a share of its own value; below 0 for a slope, a step or a plateau. Round each glint (a local
maximum of the largest channel, 9 x 9, at least GLINT times the local body level: the median of 32 px blocks, 3 x 3
maximum) every upright box of 6 to 14 px a side that holds the glint is tried. A side counts when at least FULL of its
length (one px short at each end) is a line and the mean height along it (heights cut to +-0.5) is at least HIGH; no
side may stray from its row or column. A glint is outlined when all four sides of a box count in one colour channel.
The score is the mean height of the box's weakest side. The controls also ask for the planted box itself, +-1 px.
"""
import json
import sys

import numpy as np
from scipy import ndimage as ndi

HIGH, FULL, GLINT = 0.10, 0.75, 8.0
SIDES = range(6, 15)
R = 18


def root(v):
    return np.sqrt(np.maximum(v, 0) + 0.01)


def heights(v):
    """Line heights of one channel: (horizontal lines, vertical lines)."""
    return [np.clip((v - np.maximum(np.roll(v, 2, ax), np.roll(v, -2, ax))) / v, -.5, .5) for ax in (0, 1)]


def body(img):
    g = img.max(2)
    h, w = g.shape
    bh, bw = h // 32, w // 32
    b = np.median(g[:bh * 32, :bw * 32].reshape(bh, 32, bw, 32).swapaxes(1, 2).reshape(bh, bw, -1), -1)
    b = ndi.maximum_filter(b, 3)
    b = np.repeat(np.repeat(b, 32, 0), 32, 1)
    return np.pad(b, ((0, h - bh * 32), (0, w - bw * 32)), mode='edge')


def best_box(hh, vh):
    """hh, vh: line heights of a (2R+1)^2 crop. Returns (score, y0, x0, y1, x1), score 0 when no box counts."""
    n = hh.shape[0]

    def sums(a, axis):
        z = np.zeros((n, n + 1) if axis else (n + 1, n), np.float32)
        z[(slice(None), slice(1, None)) if axis else (slice(1, None),)] = np.cumsum(a, axis)
        return z
    ch, fh, cv, fv = sums(hh, 1), sums(hh > .03, 1), sums(vh, 0), sums(vh > .03, 0)
    best = (0.0, 0, 0, 0, 0)
    for sw in SIDES:
        for sh in SIDES:
            y0 = np.arange(R - sh + 2, R)[:, None]          # the glint's peak strictly inside
            x0 = np.arange(R - sw + 2, R)[None]
            y1, x1 = y0 + sh - 1, x0 + sw - 1

            def least(h, v):
                return np.minimum.reduce([(h[y0, x1] - h[y0, x0 + 1]) / (sw - 2), (h[y1, x1] - h[y1, x0 + 1]) / (sw - 2),
                                          (v[y1, x0] - v[y0 + 1, x0]) / (sh - 2), (v[y1, x1] - v[y0 + 1, x1]) / (sh - 2)])
            s = np.where(least(fh, fv) >= FULL, least(ch, cv), 0)
            m = s.max()
            if m > best[0]:
                i, j = np.unravel_index(s.argmax(), s.shape)
                best = (float(m), int(y0[i, 0]), int(x0[0, j]), int(y1[i, 0]), int(x1[0, j]))
    return best


def detect(img, glint=GLINT):
    img = img[..., :3]
    peak = img.max(2)
    bod = np.maximum(body(img), 0.01)
    cand = (peak == ndi.maximum_filter(peak, 9)) & (peak >= glint * bod)
    cand[:R + 3] = cand[-R - 3:] = False
    cand[:, :R + 3] = cand[:, -R - 3:] = False
    ys, xs = np.nonzero(cand)
    found = []
    for y, x in zip(ys, xs):
        near = img[y - R - 2:y + R + 3, x - R - 2:x + R + 3]
        best = (0.0,)
        for c in range(3):
            b = best_box(*(a[2:-2, 2:-2] for a in heights(root(near[..., c]))))
            if b[0] >= HIGH and b[0] > best[0]:
                best = b + (c,)
        if best[0]:
            sc, y0, x0, y1, x1, c = best
            found.append(dict(x=int(x), y=int(y), box=[int(x - R + x0), int(y - R + y0), x1 - x0 + 1, y1 - y0 + 1],
                              score=round(sc, 3), channel='RGB'[c], peak=round(float(peak[y, x]), 3),
                              times_body=round(float(peak[y, x] / bod[y, x]), 1)))
    return found, len(ys)


def controls():
    rng = np.random.default_rng(1)

    def scene():
        im = np.full((160, 160, 3), 0.08, np.float32) * np.array([0.8, 1.0, 0.9], np.float32)
        return im * (1 + rng.normal(0, 0.03, im.shape)).astype(np.float32)

    yy, xx = np.mgrid[:160, :160]
    glint = 6 * np.exp(-((yy - 80) ** 2 + (xx - 80) ** 2) / (2 * 2.2 ** 2))
    ok = True

    def say(name, im, want):
        nonlocal ok
        f, n = detect(im)
        good = not f if not want else bool(f) and max(abs(a - b) for a, b in zip(f[0]['box'], want)) <= 1
        ok &= good
        print('%-58s candidates %2d outlined %d %s %s' % (name, n, len(f), 'ok' if good else 'WRONG', f[:1]))
    a = scene() + glint[..., None]
    say('round glint, no outline', a, None)
    for side in (7, 9, 12):
        b = a.copy()
        h = side // 2
        y0, x0 = 80 - h, 80 - h
        per = np.zeros((160, 160), bool)
        per[y0:y0 + side, x0:x0 + side] = True
        per[y0 + 1:y0 + side - 1, x0 + 1:x0 + side - 1] = False
        b[per] = np.maximum(b[per], 0.0)
        level = 0.5 * np.minimum(b.max(2), 1.0) + 0.45
        b[per, 0] = level[per] * 2
        inner = np.zeros_like(per)
        inner[y0 + 1:y0 + side - 1, x0 + 1:x0 + side - 1] = True
        b[inner, 0] *= 0.2
        say('the same glint with a %d px pale square outline (red)' % side, b, [x0, y0, side, side])
    e = scene()
    e[:, 80:] *= 12
    e[60:100, 78:80] *= 6
    say('a real straight edge with a bright rim on one side', e, None)
    p = scene()
    p[80, 80] = 5
    say('a hot pixel', p, None)
    p = scene()
    p[80:82, 80:82] = 5
    say('a hot quad', p, None)
    d = scene() + (3 / (1 + np.exp((np.hypot(yy - 80, xx - 80) - 5) / 0.6)))[..., None]
    say('a round flat disc of light, 10 px, no rim', d, None)
    s = scene()
    s[74:87, 74:87] += 3
    say('a filled square of light, no rim (a real facet)', s, None)
    print('controls', 'PASS' if ok else 'FAIL')
    return ok


if __name__ == '__main__':
    if sys.argv[1] == 'controls':
        sys.exit(0 if controls() else 1)
    import tifffile
    im = np.nan_to_num(tifffile.imread(sys.argv[3]), copy=False)
    f, n = detect(im)
    f.sort(key=lambda d: -d['peak'])
    json.dump(dict(master=sys.argv[3], glints=n, outlined=len(f), list=f), open(sys.argv[2], 'w'), indent=0)
    print(sys.argv[3], 'glints', n, 'outlined', len(f))
    for d in f[:8]:
        print('  ', d)
