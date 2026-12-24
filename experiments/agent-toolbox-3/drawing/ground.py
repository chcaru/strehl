"""Composition 'set on paper': the weevil, cut from its black ground, on a drawn sheet with the shadow its own depth casts. python ground.py

    a     = matte(M)                         what is animal
    h     = height(depth map, inside a)      planes above the lowest foot
    lamp  = many directions over a disc      a soft box
    shade = mean over the lamp of a splatted at x + h * direction
    out   = M + (1 - a) * paper * (1 - shade * depth of shadow)
Drawn: the sheet and the shadow. Captured: every pixel of the animal; its light still comes from the capture's own lamps."""
import json

import cv2
import numpy as np
import tifffile

from common import W, fit, label, marked, master, save, show, small

G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)                                                     # noqa: E731
K = 4
S = np.array(small('weevil', K), np.float32)
H, WD = S.shape[:2]
raw = tifffile.imread(W / 'small/result.partial.depth.tif')
print(raw.shape, {k: v for k, v in json.load(open(W / 'small/result.partial.depth.json')).items() if not isinstance(v, (list, dict))})
mx = G(S.max(2), .8)
a = (mx > .0011).astype(np.uint8)
a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
n, lab, st, _ = cv2.connectedComponentsWithStats(a)
a = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 3000]).astype(np.uint8)
for ox, oy, pts in ((1000, 4150, [(120, 180), (370, 180), (400, 300), (480, 320), (440, 350), (405, 400), (425, 440), (420, 600), (250, 600), (170, 540), (200, 490), (285, 480), (300, 395), (240, 400)]),
                    (3650, 1480, [(305, 215), (345, 158), (425, 118), (520, 110), (560, 400), (300, 330)]),
                    (6500, 4000, [(250, 180), (500, 160), (505, 215), (420, 290), (340, 325), (270, 320), (235, 270)])):
    cv2.fillPoly(a, [np.round((np.array(pts) + (ox, oy)) / K).astype(np.int32)], 1)      # black joints on a black ground: named by an outline
n, lab, st, _ = cv2.connectedComponentsWithStats(1 - a)
pk = cv2.resize(raw[1], (WD, H), interpolation=cv2.INTER_LINEAR)
for i in range(1, n):                                         # small holes are black parts of the animal, large ones are ground
    if st[i, 4] < 9000:
        a[lab == i] = 1
np.save(W / 'weevil-matte.npy', a)
d = cv2.resize(raw[0], (WD, H), interpolation=cv2.INTER_NEAREST)
w = (a > 0) & (pk > np.percentile(pk[a > 0], 20))
print('planes on the animal, 1 5 50 95 99 %', np.percentile(d[w], [1, 5, 50, 95, 99]), 'peak', np.percentile(pk[a > 0], [5, 20, 50]))
save(W / 'look/weevil-depth.png', np.dstack([np.clip(d * a / max(d[w].max(), 1) * 255, 0, 255)] * 3).astype(np.uint8))
save(W / 'look/weevil-matte.png', np.dstack([a * 255] * 3))

# heights: the map smoothed inside the matte, over the sheet that the lowest foot stands on
k = np.ones((9, 9), np.uint8)
dm = cv2.medianBlur(np.where(w, d, 0).astype(np.float32), 5)
ww = (w & (dm > 0)).astype(np.float32)
h = G(dm * ww, 3) / np.maximum(G(ww, 3), 1e-3)
low = np.percentile(d[w], 2)
PX = 4.0                                                     # quarter px a plane; CHOSEN, the depth step in px is not in the depth file
h = np.maximum(h - low, 0) * PX * (a > 0)
q = 2                                                        # the shadow at one eighth
A8, H8 = cv2.resize(a, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA), cv2.resize(h.astype(np.float32), None, fx=1 / q, fy=1 / q) / q
pad = 260
A8, H8 = [np.pad(v, pad) for v in (A8, H8)]
edge = np.linspace(0, H8.max() + 1e-3, 40)
bands = [(((H8 >= lo - (hi - lo) * .5) & (H8 < hi + (hi - lo) * .5) & (A8 > 0)).astype(np.float32), (lo + hi) / 2) for lo, hi in zip(edge[:-1], edge[1:])]


def shadow(cx, cy, r, n=90):
    tot = 0
    for i in range(n):
        rr, th = r * np.sqrt((i + .5) / n), i * 2.39996
        dx, dy = cx + rr * np.cos(th), cy + rr * np.sin(th)
        one = np.zeros_like(bands[0][0])
        for m, z in bands:
            one = np.maximum(one, cv2.warpAffine(m, np.float32([[1, 0, z * dx], [0, 1, z * dy]]), one.shape[::-1]))
        tot = tot + one
    return tot / n


sh = .62 * shadow(.55, .75, .38) + .38 * shadow(0, 0, 1.3)   # a soft box up left, and the room
sh = G(sh.astype(np.float32), 2.5)[pad:-pad, pad:-pad]
np.save(W / 'weevil-shadow.npy', sh.astype(np.float32))


def compose(M, step, paper, deep, x0=0, y0=0, full=(6336, 9504)):
    """M at `step` native px a pixel, its corner at native (x0, y0)."""
    hh, wd = M.shape[:2]
    to = lambda v, i: cv2.warpAffine(v, np.float32([[step / K / i, 0, x0 / K / i], [0, step / K / i, y0 / K / i]]), (wd, hh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)      # noqa: E731
    sha = to(sh.astype(np.float32), q)
    core = np.clip((to(G(cv2.erode(a, k).astype(np.float32), 1.5), 1) - .3) * 2.5, 0, 1)
    hull = np.clip(to(G(cv2.dilate(a, np.ones((7, 7), np.uint8)).astype(np.float32), 1.5), 1) * 2 - .5, 0, 1)
    lv = G(M.max(2), max(.6, 2 / step))
    inner = cv2.erode(a, np.ones((3, 3), np.uint8)).astype(np.float32)
    lev = to(np.clip(G(S.max(2) * inner, 8) / np.maximum(G(inner, 8), 1e-3), .003, .05).astype(np.float32), 1)
    al = np.clip(np.maximum(core, np.clip(lv / (.45 * lev), 0, 1) * hull), 0, 1)[..., None]
    yy, xx = np.mgrid[0:hh, 0:wd].astype(np.float32)
    u, t = (xx * step + x0) / full[1], (yy * step + y0) / full[0]
    fall = np.exp(-((u - .40) ** 2 / .55 + (t - .36) ** 2 / .5))[..., None]
    tooth = np.random.default_rng(1).normal(0, 1, (hh, wd)).astype(np.float32)
    tooth = 1 + .012 * G(tooth, max(.6, 6 / step))[..., None] / max(1e-6, float(G(tooth, max(.6, 6 / step)).std()))
    sheet = np.array(paper, np.float32) * (.35 + .65 * fall) * tooth * (1 - deep * sha[..., None])
    return np.maximum(M, 0) * (al + (1 - al) * .0) + (1 - al) * sheet + np.maximum(M, 0) * (1 - al) * .5, 1 - al[..., 0], sheet


if __name__ == '__main__':
    wh, E = .30, 'pictures/'
    paper, slate = ((.235, .222, .198), .86), ((.030, .036, .045), .93)
    save(E + 'weevil-as-captured.jpg', show(S, wh), 92)
    o, s1, _ = compose(S, K, *paper)
    save(E + 'weevil-on-paper.jpg', show(o, wh), 94)
    save(E + 'weevil-marked.jpg', fit(marked(show(o, wh), s1), 1600), 90)
    save(E + 'weevil-on-slate.jpg', fit(show(compose(S, K, *slate)[0], wh), 1600), 92)
    M = master('weevil')
    row = []
    for x, y in ((7300, 760), (1080, 4300), (7600, 1760), (2800, 1900)):
        c = np.array(M[y:y + 400, x:x + 400], np.float32)
        o, s1, _ = compose(c, 1, *paper, x0=x, y0=y)
        row.append(np.vstack([label(show(c, wh), 'captured (%d,%d)' % (x, y)), label(show(o, wh), 'on paper'), label(marked(show(o, wh), s1), 'amber = drawn')]))
    save(E + 'weevil-native.png', np.hstack(row))
