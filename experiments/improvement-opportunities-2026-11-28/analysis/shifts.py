"""Measure the sensor offsets between the members of a pixel-shift group from its RAWs.

  python shifts.py <out.json> <first.ARW> <second.ARW> ...

Each frame's mosaic is turned into a luminance whose colour weights are the same at every
site (the mosaic filtered with [1 2 1] x [1 2 1] / 16: red, green and blue in 1:2:1 at every
phase), so frames whose colour lattice is shifted by one photosite can be compared directly.
Offsets against the first frame come from the cross-power spectrum's phase, fitted as a plane
over low and middle frequencies (0.02 to 0.20 cycles/px) of the sixteen 512 px tiles with the
most detail; the median over tiles and its scatter are reported. Control: a planted shift
of (0.50, -0.25) px applied to the first frame's luminance must read back within 0.03 px.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

import raws

T = 512


def luma(path):
    d = raws.load(path)
    k = np.array([1, 2, 1], np.float32) / 4
    a = ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest')
    return ndimage.convolve1d(a, k, axis=1, mode='nearest')


def tile_shift(a, b):
    """Shift of b against a (dy, dx) in px from the phase of the cross-power spectrum."""
    win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
    fa = np.fft.fft2((a - a.mean()) * win)
    fb = np.fft.fft2((b - b.mean()) * win)
    c = fa * np.conj(fb)
    fy = np.fft.fftfreq(T)[:, None] * np.ones((1, T))
    fx = np.fft.fftfreq(T)[None, :] * np.ones((T, 1))
    r = np.hypot(fy, fx)
    m = (r > 0.02) & (r < 0.20)
    w = np.abs(c)[m]
    ph = np.angle(c)[m]
    # Whole-pixel part from the correlation peak, then the residual phase plane.
    corr = np.fft.ifft2(c / (np.abs(c) + 1e-6)).real
    py, px = np.unravel_index(np.argmax(corr), corr.shape)
    py = py - T if py > T // 2 else py
    px = px - T if px > T // 2 else px
    resid = np.angle(np.exp(1j * (ph - 2 * np.pi * (fy[m] * py + fx[m] * px))))
    A = np.stack([fy[m], fx[m]], 1) * 2 * np.pi
    sol, *_ = np.linalg.lstsq(A * w[:, None], resid * w, rcond=None)
    return py + sol[0], px + sol[1]


def main():
    out = pathlib.Path(sys.argv[1])
    paths = sys.argv[2:]
    ref = luma(paths[0])
    h, w = ref.shape
    # Tiles ranked by mid-band detail in the reference.
    hp = np.abs(ndimage.gaussian_filter(ref, 1.5) - ndimage.gaussian_filter(ref, 4))
    cand = []
    for y in range(T, h - 2 * T, T):
        for x in range(T, w - 2 * T, T):
            cand.append((float(hp[y:y + T, x:x + T].mean()), y, x))
    cand.sort(reverse=True)
    tiles = [(y, x) for _, y, x in cand[:16]]
    # Control: planted sub-pixel shift on the reference itself.
    planted = ndimage.shift(ref, (0.5, -0.25), order=3, mode='nearest')
    ctl = np.array([tile_shift(planted[y:y + T, x:x + T], ref[y:y + T, x:x + T]) for y, x in tiles])
    control = {'planted': [0.5, -0.25], 'read_median': np.median(ctl, 0).tolist(),
               'read_scatter': (np.percentile(ctl, 84, 0) - np.percentile(ctl, 16, 0)).tolist()}
    del planted
    rows = []
    for i, p in enumerate(paths):
        if i == 0:
            rows.append({'frame': pathlib.Path(p).name, 'dy': 0.0, 'dx': 0.0, 'scatter': [0.0, 0.0]})
            continue
        b = luma(p)
        s = np.array([tile_shift(b[y:y + T, x:x + T], ref[y:y + T, x:x + T]) for y, x in tiles])
        med = np.median(s, 0)
        sc = (np.percentile(s, 84, 0) - np.percentile(s, 16, 0)) / 2
        rows.append({'frame': pathlib.Path(p).name, 'dy': float(med[0]), 'dx': float(med[1]), 'scatter': sc.tolist()})
        print('%-12s dy %+7.3f dx %+7.3f  (tile scatter %.3f %.3f)' % (rows[-1]['frame'], med[0], med[1], sc[0], sc[1]), flush=True)
    out.write_text(json.dumps({'control': control, 'tiles': tiles, 'offsets_px': rows}, indent=1))
    print(json.dumps(control))


main()
