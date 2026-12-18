"""Review of qh-code-02 on a second subject: the default arm, the raw arm, and the lane's guided prototype.

    python -I chroma_review.py <lane chroma.py dir> <default master> <raw master> <raw render log> <out dir>
                               <prefix> <x,y,s> [<x,y,s> ...]

The lane's own functions are imported (its mirror `smooth_chroma` and its prototype `guided`), so the
prototype under review is the lane's exactly. The classes are the reviewer's own, defined on the raw
arm's green (the measured, unsmoothed channel; shading moves the three channels together):
- bright side: green at least 3 x its 3 x 3 minimum, under display white;
- dark side: green at most 1/3 of its 3 x 3 maximum, over 1/64 of display white;
- glint core: luminance over 2 x display white, and its 2 px ring;
- ground: luminance under 2 x the baseline black;
- flat: 7 x 7 max / min of green under 1.25, between 1/32 and 1/2 of display white.
Per class: signed mean OKLab difference against the raw arm (x100), the chroma ratio, and the rms of the
OKLab a, b high-pass (colour noise). Ground: share of pixels with a channel over 1/1000 of display white
above black (what the black placement could leave visible). Crops at native scale, one transform:
linear / display white, clipped, sRGB-coded; `-sat3`: OKLab a, b tripled first.
"""
import json
import sys
import time

import imagecodecs
import numpy as np
import tifffile

sys.path.insert(0, sys.argv[1])
import chroma as lane  # noqa: E402

dflt, rawp, logp, out, prefix = sys.argv[2:7]
wins = [tuple(map(int, w.split(','))) for w in sys.argv[7:]]
desc = tifffile.TiffFile(rawp).pages[0].description
base = json.loads(desc.split('DisplayBaseline:')[1].strip().splitlines()[0])
white, black = base['white'], base['black']
c = lane.cam_from_srgb(logp)
ci = np.linalg.inv(c)
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])
M2i = np.linalg.inv(M2)
M1i = np.linalg.inv(M1)


def oklab(v):
    return np.cbrt(v @ M1.T) @ M2.T


def from_oklab(l):
    return (l @ M2i.T) ** 3 @ M1i.T


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def hp(a):
    return a - lane.box(a, 2)


print(f'baseline white {white}, black {black}; camera matrix from {logp}')
for (x, y, s) in wins:
    d = lane.read_crop(dflt, x, y, s).astype(np.float64)
    r = lane.read_crop(rawp, x, y, s).astype(np.float64)
    cam = (r @ c.T).astype(np.float32)
    mirror = lane.smooth_chroma(cam).astype(np.float64) @ ci.T
    t0 = time.perf_counter()
    gcam = lane.guided(cam)
    tg = time.perf_counter() - t0
    g = gcam.astype(np.float64) @ ci.T
    err = np.abs(mirror - d) / np.maximum(np.abs(d), 1e-3)
    print(f'\ncrop ({x}, {y}) {s} px: mirror on the raw arm against the default arm: median relative difference '
          f'{np.median(err):.2e}, share under 1e-3 {np.mean(err < 1e-3):.4f}; guided prototype {tg:.1f} s in numpy')
    G = cam[..., 1].astype(np.float64)
    lum = r @ np.array([0.2126, 0.7152, 0.0722])
    lo1, hi1 = lane.minmax(G, 1)
    lo3, hi3 = lane.minmax(G, 3)
    core = lum > 2 * white
    from scipy.ndimage import binary_dilation
    ring = binary_dilation(core, np.ones((5, 5), bool)) & ~core
    classes = {
        'bright side (G >= 3 x 3x3 min)': (G >= 3 * np.maximum(lo1, 1e-9)) & (lum < white) & ~ring & ~core,
        'dark side (G <= 3x3 max / 3)': (G <= hi1 / 3) & (lum > white / 64) & ~ring & ~core,
        'glint core (> 2 x white)': core,
        'glint ring (2 px)': ring & (lum < 2 * white),
        'flat control': (hi3 < 1.25 * lo3) & (lum > white / 32) & (lum < white / 2),
    }
    arms = {'default': d, 'guided': g}
    lab_r = oklab(np.maximum(r, 0))
    labs = {k: oklab(np.maximum(v, 0)) for k, v in arms.items()}
    for name, m in classes.items():
        n = int(m.sum())
        if n < 20:
            print(f'  {name}: {n} px, skipped')
            continue
        ch_r = np.hypot(lab_r[m][:, 1], lab_r[m][:, 2]).mean()
        line = f'  {name:32} {n:7d} px | raw chroma x100 {100 * ch_r:.2f}, noise a/b ' \
               f'{100 * hp(lab_r[..., 1])[m].std():.2f}/{100 * hp(lab_r[..., 2])[m].std():.2f}'
        print(line)
        for arm, l in labs.items():
            diff = (l[m] - lab_r[m]) * 100
            mu, se = diff.mean(0), diff.std(0) / np.sqrt(n)
            ch = np.hypot(l[m][:, 1], l[m][:, 2]).mean() / ch_r
            neg = ((arms[arm][m] @ c.T) < -0.01).any(axis=1).mean()
            print(f'      {arm:8} dL {mu[0]:+.3f} da {mu[1]:+.3f} db {mu[2]:+.3f} (se {se[1]:.3f} {se[2]:.3f}); '
                  f'chroma ratio {ch:.3f}; noise a/b {100 * hp(l[..., 1])[m].std():.2f}/{100 * hp(l[..., 2])[m].std():.2f}; '
                  f'camera R or B < -0.01: {100 * neg:.2f} %')
    gm = lum < 2 * black
    for arm, v in (('raw', r), ('default', d), ('guided', g)):
        lit = (v[gm] - black > white / 1000).any(axis=1).mean()
        print(f'  ground ({gm.sum()} px): {arm:8} share with a channel over black + white/1000: {100 * lit:.3f} %; '
              f'mean channel {v[gm].mean(0)}')
    for arm, v in (('carryraw', r), ('default', d), ('guided', g)):
        img = (enc(v / white) * 255 + 0.5).astype(np.uint8)
        imagecodecs.imwrite(f'{out}/{prefix}-x{x}-y{y}-s{s}-{arm}.png', img)
        l = oklab(np.maximum(v, 0))
        l[..., 1:] *= 3
        imagecodecs.imwrite(f'{out}/{prefix}-x{x}-y{y}-s{s}-{arm}-sat3.png',
                            (enc(np.maximum(from_oklab(l), 0) / white) * 255 + 0.5).astype(np.uint8))
