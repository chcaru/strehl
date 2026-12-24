"""A made stack: a dark dish with fine grain, beside a bright ridge that is in focus at another plane.    python -B made.py [arms set of stage.py]    on the card

What the plant assumes: light only adds (nothing hides anything); a point out of focus by d planes is an even disc of radius BETA d level-0 px whose edge is softened by SOFT times
that radius (0.7 px at least); the dish is flat and lies at one plane; grain is a Gaussian field of 15 % contrast blurred by 0.7 px; noise is independent from px to px, variance =
A light + B; all twelve site planes show the same scene. A, B and the beta of the scales are read off the captured stacks (tables/made-inputs.txt). BETA and SOFT were set after a
look at how captured glints spread (tables/spread.txt), so the plant shows that the cause CAN make the fault. It cannot show how often it does, nor confirm its own shape.

  ridge     a bright ridge, broken along its length, 20 planes in front of the dish. Should lose grain and make edges if the cause is spread light
  no ridge  control: the same without the ridge
  short     the brief's stack: ridge as above, planes end 12 short of the dish, so nobody holds the dish; the honest answer is blur
  dim       the ridge at 1/100 of its light
  hard      the ridge, with discs of hard edges (SOFT 0): the shape matters
"""
import sys

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter

import fold
from stage import SETS, band

N = 384
BETA, SOFT, A, B = .27, .35, .202, .89
DISH, GLINT, LIGHT, BRIGHT = 40, 20, 200., 20000.
SCALES = [1.07, .051, .0104, .0025, .00058, .000144, 3.58e-5]


def disc(r, soft):
    s = max(.7, soft * r)
    n = int(np.ceil(r + 3 * s)) + 2
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.clip(r + .5 - np.hypot(y, x), 0, 1) if r > .5 else (np.hypot(y, x) < .5).astype(float)
    k = gaussian_filter(k, s)
    return (k / k.sum()).astype(np.float32)


def scene(kind):
    rng = np.random.default_rng(3)
    g = gaussian_filter(rng.standard_normal((N, N)), .7)
    skin = (LIGHT * (1 + .15 * g / g.std())).clip(0).astype(np.float32)
    glint = np.zeros((N, N), np.float32)
    if kind != 'no ridge':
        glint[80:-80, 175:178] = BRIGHT * (.01 if kind == 'dim' else 1) * (np.convolve(rng.random(N), np.ones(9) / 9, 'same')[80:-80, None] > .5)
    soft = 0 if kind == 'hard' else SOFT
    n = DISH - 12 if kind == 'short' else 61

    def clean(j):
        return cv2.filter2D(skin, -1, disc(BETA * abs(j - DISH), soft), borderType=cv2.BORDER_REFLECT) + cv2.filter2D(glint, -1, disc(BETA * abs(j - GLINT), soft))

    def make(j):
        v = clean(j)
        var = A * v + B
        r = np.random.default_rng(1000 + j)
        return np.concatenate([v + r.standard_normal((12, N, N), np.float32) * np.sqrt(var), var[None]]).astype(np.float32)
    return make, clean, n


def main(name):
    m = np.zeros((N, N), bool)
    m[64:-64, 64:-64] = True
    y, x = np.mgrid[0:N, 0:N]
    r = np.abs(x - 176)                 # the ridge itself is not judged
    m &= r > 8
    near = r < 20
    out = {}
    print('%-10s %-20s kept/alike near the ridge (8 to 20 px), kept/alike elsewhere, light near over the dish\'s own, share of px near set to the least by the last clamp' % ('scene', 'arm'))
    for kind in ('no ridge', 'dim', 'ridge', 'hard', 'short'):
        make, clean, n = scene(kind)
        S = fold.Made(make, n, N, N, SCALES)
        arms, clip = {a: v for a, v in SETS[name].items() if 'only' not in v}, {}
        maps = {'dish': fold.torch.full((N, N), float(DISH), device=fold.DEV)}
        arms |= {'dish 01': dict(rule='cf', only={k: ('dish', 0, 2) for k in (0, 1)}), 'dish all': dict(only={k: ('dish', 0, 2) for k in range(8)})}
        got, _ = fold.fold(S, arms, maps, clip=clip)
        ref = clean(DISH)
        for a, v in got.items():
            g = v[[4, 1, 2, 11]].mean(0)
            k = [float(np.cov(band(g)[z], band(ref)[z])[0, 1] / band(ref)[z].var()) for z in (m & near, m & ~near)]
            r = [float(np.corrcoef(band(g)[z], band(ref)[z])[0, 1]) for z in (m & near, m & ~near)]
            print('%-10s %-20s %.2f/%.2f  %.2f/%.2f  %.2f  %.2f' % (kind, a, k[0], r[0], k[1], r[1], float(np.median(g[m & near] / LIGHT)), (clip[a][m & near] < 0).mean()))
            out[kind + '|' + a] = g
        out[kind + '|dish plane'] = make(min(DISH, n - 1))[[4, 1, 2, 11]].mean(0)
    np.savez('G:/strehl-work/qf-pitfloor/stage/made-%s.npz' % name, **out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'floors')
