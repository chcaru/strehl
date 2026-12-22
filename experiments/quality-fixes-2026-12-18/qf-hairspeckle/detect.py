"""Lone coloured pixels on hairs.

    python detect.py controls
    python detect.py FILE.tiff x,y,w,h [...]          counts per place

Unit: OKLab a and b x 100, of the linear picture over its own display white, clipped at 0 and 1; about 2 is one just
noticeable difference. `fine`: the pixel's colour is T = 4 or more from the median of its 3 x 3 (the measure of
qf-chroma.md). `lone`: fine, and at most one of its eight neighbours departs from the 5 x 5 median by a quarter as much
in the same direction. The lens spreads a point of light over about two pixels, and the restoration brings it back to a
Gaussian of sigma 0.68 px, whose nearest neighbours still hold a third of its peak. So a real point of colour carries
neighbours with it, and a lone pixel is one that neither the lens nor the restoration's target can draw.
Hair pixels: lit (green over 1/64 of white), one clear direction (structure tensor, sigma 2 px, coherence over 0.5) and
brighter than their 7 x 7 mean.
"""
import json
import re
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

T, SHARE = 4.0, .25
L1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
               [.0883024619, .2817188376, .6299787005]], np.float32)
L2 = np.array([[1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32)


def lab(rgb):
    """a and b x 100."""
    return np.cbrt(np.clip(rgb, 0, 1).astype(np.float32) @ L1.T) @ L2.T * 100


def white(path):
    with tifffile.TiffFile(path) as t:
        return float(json.loads(re.search(r'DisplayBaseline: (\{.*\})', t.pages[0].tags[270].value)[1])['white'])


def med(q, n):
    return np.stack([ndi.median_filter(q[..., c], n) for c in (0, 1)], -1)


def hair(rgb):
    g = np.clip(rgb[..., 1], 0, 1)
    s = np.sqrt(g)
    gy, gx = ndi.gaussian_filter(s, 1, (1, 0)), ndi.gaussian_filter(s, 1, (0, 1))
    a, b, c = (ndi.gaussian_filter(v, 2) for v in (gx * gx, gy * gy, gx * gy))
    coh = np.sqrt((a - b) ** 2 + 4 * c * c) / (a + b + 1e-9)
    return (g > 1 / 64) & (coh > .5) & (g > ndi.uniform_filter(g, 7))


def detect(rgb):
    """-> departure from the 3 x 3 median, fine, lone. rgb over display white."""
    q = lab(rgb)
    d = np.linalg.norm(q - med(q, 3), axis=-1)
    e = q - med(q, 5)
    p = np.pad(e, ((1, 1), (1, 1), (0, 0)))
    h, w = d.shape
    n = np.zeros((h, w), np.int8)
    ee = (e * e).sum(-1)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                n += (p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] * e).sum(-1) >= SHARE * ee
    fine = d >= T
    return d, fine, fine & (n <= 1)


def count(rgb, mask=None):
    m = hair(rgb) if mask is None else mask
    d, f, l = detect(rgb)
    k = max(int(m.sum()), 1)
    s = d[f & m]
    return dict(px=int(m.sum()), fine=1000 * (f & m).sum() / k, lone=1000 * (l & m).sum() / k,
                strength=float(np.median(s)) if len(s) else 0, p99=float(np.percentile(d[m], 99)) if m.any() else 0)


def line(name, c):
    return '%-44s px %7d  fine %6.1f  lone %6.2f per 1000; median strength %4.1f, 99th percentile %5.2f' % (
        name, c['px'], c['fine'], c['lone'], c['strength'], c['p99'])


def synthetic(seed=0, n=400, noise=True, frames=1):
    """Hairs of fixed colour (camera values, sensor white 1) blurred by the lens, with the injected model's noise."""
    from rawplane import A7CR, WB
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    v = np.full((n, n, 3), (.010, .010, .010), np.float32)
    for i in range(18):
        t, c, col = rng.uniform(.3, .6), rng.uniform(-150, 450), np.array([.075, .06, .05]) * rng.uniform(.5, 2)
        r = np.abs((yy - c) * np.cos(t) - (xx - n / 2) * np.sin(t))
        v += np.exp(-r ** 2 / 2 / 1.1 ** 2)[..., None] * col.astype(np.float32)
    if noise:
        shots = np.array([1, 2, 1]) * frames
        dn = v * 14848 / np.array(WB)
        v = v + rng.normal(size=v.shape) * np.sqrt((.4040 * dn + 1.334 ** 2) / shots) / 14848 * np.array(WB)
    for c in (0, 2):
        v[..., c] = v[..., 1] + ndi.gaussian_filter(v[..., c] - v[..., 1], 1.0)
    return (v @ np.linalg.inv(A7CR).T).astype(np.float32)


def controls():
    w = .5
    clean, noisy = synthetic(noise=False) / w, synthetic() / w
    print(line('synthetic hairs, no noise', count(clean)))
    for f in (1, 2, 4):
        print(line('synthetic hairs, model noise of %d plane(s)' % f, count(synthetic(frames=f) / w)))
    flat = np.random.default_rng(1).normal(size=(400, 400, 3)) * .0
    m = hair(clean)
    rng = np.random.default_rng(2)
    yy, xx = np.nonzero(ndi.binary_erosion(m))
    i = rng.choice(len(yy), 400, replace=False)
    for amp in (.25, .5, 1.):
        p, hit = noisy.copy(), []
        for j, k in enumerate(i):
            p[yy[k], xx[k], j % 3] += amp * p[yy[k], xx[k]].mean() * 2
        lone = detect(p)[2]
        print('planted: one channel raised by %.1f x the hair at one pixel, 400 places: found %.0f %%' % (
            2 * amp, 100 * lone[yy[i], xx[i]].mean()))
    # the same light spread as the lens spreads it: a real point of colour
    for sig in (.68, .85, 1.1):
        p = noisy.copy()
        for c in range(3):
            z = np.zeros(p.shape[:2], np.float32)
            z[yy[i][c::3], xx[i][c::3]] = 2 * noisy[yy[i][c::3], xx[i][c::3]].mean(-1)
            p[..., c] += ndi.gaussian_filter(z, sig) * 2 * np.pi * sig ** 2
        d, f, l = detect(p)
        print('real points of colour (Gaussian, FWHM %.1f px), 400 places: fine %.0f %%, lone %.0f %%' % (
            2.355 * sig, 100 * f[yy[i], xx[i]].mean(), 100 * l[yy[i], xx[i]].mean()))


if __name__ == '__main__':
    if sys.argv[1] == 'controls':
        controls()
    else:
        im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])
        for a in sys.argv[2:]:
            x, y, ww, hh = (int(v) for v in a.split(','))
            print(line(a, count(np.nan_to_num(np.asarray(im[y:y + hh, x:x + ww, :3], np.float32)) / w)))
