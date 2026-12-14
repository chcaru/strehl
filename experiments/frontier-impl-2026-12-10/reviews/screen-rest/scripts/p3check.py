"""Review of lane screen-rest, P3: is the planted pattern the claimed size, and an eye control with the
pattern's own structure.

The lane's plant (plant.py p3): fine = lin - gauss(0.9 px); out = lin - depth * m * fine, m = (1 - 2|px|)(1 - 2|py|)
with px, py the distance of the 150 px phase from a half. Here the same plant is measured the way the
specification measured the defect: B3 (0.25 to 0.5 cycles/px, an FFT ring) power of 32 px blocks whose centre
lies in the half-phase bin (1/3 to 1/2 from zero on both axes, m over 0.44) against blocks in the zero-phase bin
(m under 0.11), luminance in display-linear light, median of block ratios to today's same blocks.

  python p3check.py <tag> <x> <y> <s>
"""
import json
import sys

import numpy as np
import scipy.ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec  # noqa: E402


def dec(u16):
    v = u16.astype(np.float64) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def enc(lin):
    lin = np.clip(lin, 0, 1)
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(v * 65535).astype(np.uint16)


def plant(a, x, y, depth, mode='lane'):
    lin = dec(a)
    fine = lin - ndi.gaussian_filter(lin, (0.9, 0.9, 0))
    s0, s1 = a.shape[:2]
    yy, xx = np.mgrid[0:s0, 0:s1] + np.array([y, x])[:, None, None]
    px = np.abs(((xx / 150.0) % 1.0) - 0.5)
    py = np.abs(((yy / 150.0) % 1.0) - 0.5)
    m = (1 - 2 * px) * (1 - 2 * py)
    if mode == 'patch':   # the eye control: the band removed inside the half-phase patches, untouched elsewhere
        m = (m > 0.44).astype(float)
        m = ndi.gaussian_filter(m, 6)
    return enc(lin - depth * m[..., None] * fine), m


def b3(lum):
    f = np.fft.fftfreq(32)
    r = np.hypot(*np.meshgrid(f, f))
    ring = (r >= 0.25) & (r <= 0.5)
    win = np.outer(np.hanning(32), np.hanning(32))
    out = {}
    for by in range(0, lum.shape[0] - 31, 16):
        for bx in range(0, lum.shape[1] - 31, 16):
            blk = lum[by:by + 32, bx:bx + 32]
            out[(by, bx)] = float((np.abs(np.fft.fft2((blk - blk.mean()) * win)) ** 2)[ring].sum())
    return out


def run(tag, x, y, s):
    a = np.asarray(d3spec.load(tag)[y:y + s, x:x + s])
    W = np.array([0.2126, 0.7152, 0.0722])
    base = b3(dec(a) @ W)
    res = {'tag': tag, 'x': x, 'y': y, 's': s}
    parts = [a]
    for depth, mode in ((0.07, 'lane'), (0.21, 'lane'), (0.5, 'lane'), (1.0, 'patch')):
        p, m = plant(a, x, y, depth, mode)
        if depth != 0.21:
            parts.append(p)
        pb = b3(dec(p) @ W)
        half = [pb[k] / base[k] for k in base if m[k[0] + 16, k[1] + 16] > 0.44 and base[k] > 0]
        zero = [pb[k] / base[k] for k in base if m[k[0] + 16, k[1] + 16] < 0.11 and base[k] > 0]
        res[f'{mode}{depth}'] = {'B3_power_half_phase_over_today': float(np.median(half)) if half else None,
                                 'B3_power_zero_phase_over_today': float(np.median(zero)) if zero else None,
                                 'blocks': [len(half), len(zero)]}
    print(json.dumps(res))
    print(d3spec.panel(f'p3-{tag}-full-x{x}-y{y}-s{s}-today-plant7-plant50-patchremoved', parts,
                       ['today', 'lane plant 7 %', 'lane plant 50 %', 'band removed in the half-phase patches']))


if __name__ == '__main__':
    run(sys.argv[1], *map(int, sys.argv[2:5]))
