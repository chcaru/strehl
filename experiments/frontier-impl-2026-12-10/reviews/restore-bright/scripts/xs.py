"""Reviewer of restore-bright: noise-free transfer of small windows about thin structures, against an independent capture.

  python -I xs.py <windows.json> <out.json> <ref tag> <A tag> <tag> [<tag> ...]

windows.json: {name: [y0, y1, x0, x1]} in B5's grid (square windows). For every render X the window is cut at X's
geometry shift (rounded) and divided per channel by its exposure scale; the reference render (an independent capture,
B5) likewise. X is registered to the reference by phase correlation of the green windows (upsample 20) and moved by the
sub-pixel remainder in the Fourier domain. Per ring (0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px):
C(X, ref) = sum over R, G, B and the ring of Re F_X conj(F_ref), F = FFT(Hann x (window - mean)). Noise is independent
between captures, so C keeps only what X and the reference share. Reported: T_X = sqrt(C(X, ref) / C(A, ref)), the
amplitude of X over A on what both share with the reference (the pair lane's capture-level transfer, on one window).
Uncertainty: the same ratio on the four half-overlapping sub-windows of half size (spread shown as min-max).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy.ndimage import fourier_shift
from skimage.registration import phase_cross_correlation

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]


def cut(m, g, roi, pad=8):
    y0, y1, x0, x1 = roi
    sy, sx = shift_at(g, (y0 + y1) / 2, (x0 + x1) / 2)
    dy, dx = int(round(sy)), int(round(sx))
    c = m[y0 + dy - pad:y1 + dy + pad, x0 + dx - pad:x1 + dx + pad, :3].astype(np.float64)
    return c / np.array(g['scale'])


def cross(a, b):
    n = a.shape[0]
    f1 = np.fft.fftfreq(n)
    fr = np.hypot(f1[:, None], f1[None, :])
    hann = np.hanning(n)[:, None] * np.hanning(n)[None, :]
    out = np.zeros(len(RINGS))
    for c in range(3):
        fa = np.fft.fft2((a[..., c] - a[..., c].mean()) * hann)
        fb = np.fft.fft2((b[..., c] - b[..., c].mean()) * hann)
        x = (fa * np.conj(fb)).real
        for k, (lo, hi) in enumerate(RINGS):
            out[k] += x[(fr >= lo) & (fr < hi)].sum()
    return out


def registered(x, ref, pad=8):
    s, _, _ = phase_cross_correlation(ref[..., 1], x[..., 1], upsample_factor=20, normalization=None)
    moved = np.stack([np.fft.ifft2(fourier_shift(np.fft.fft2(x[..., c]), s)).real for c in range(3)], -1)
    return moved[pad:-pad, pad:-pad], s


def main(spec_path, out_path, ref, a_tag, *tags):
    spec = json.loads(pathlib.Path(spec_path).read_text())
    load = lambda t: tifffile.imread(str(SCR / 'out' / t / 'master.tiff'), maxworkers=4)
    mref = load(ref)
    gref = geom(ref)
    refs = {n: cut(mref, gref, r)[8:-8, 8:-8] for n, r in spec.items()}
    del mref
    wins = {}
    shifts = {}
    for t in (a_tag,) + tags:
        m = load(t)
        g = geom(t)
        wins[t] = {}
        shifts[t] = {}
        for n, r in spec.items():
            full_ref = np.pad(refs[n], ((8, 8), (8, 8), (0, 0)), mode='edge')
            w, s = registered(cut(m, g, r), full_ref)
            wins[t][n] = w
            shifts[t][n] = [float(v) for v in s]
        del m
    out = {}
    for n in spec:
        size = refs[n].shape[0]
        h = size // 2
        subs = [(0, 0), (0, h), (h, 0), (h, h), (h // 2, h // 2)]
        ca = cross(wins[a_tag][n], refs[n])
        o = dict(window=spec[n], shifts=shifts, ratios={})
        print('== %s window %d px; C(A, ref) by ring %s' % (n, size, ' '.join('%.3g' % v for v in ca)))
        for t in tags:
            cx = cross(wins[t][n], refs[n])
            tr = np.sqrt(np.clip(cx / ca, 0, None))
            sub = []
            for y, x in subs:
                sa = cross(wins[a_tag][n][y:y + h, x:x + h], refs[n][y:y + h, x:x + h])
                sx = cross(wins[t][n][y:y + h, x:x + h], refs[n][y:y + h, x:x + h])
                sub.append(np.sqrt(np.clip(sx / sa, 0, None)))
            sub = np.array(sub)
            o['ratios'][t] = dict(T=tr.tolist(), sub_min=sub.min(0).tolist(), sub_max=sub.max(0).tolist())
            print('  %-10s T over %s: %s' % (t, a_tag, ' | '.join('%.3f [%.2f-%.2f]' % (tr[k], sub[:, k].min(),
                                                                                       sub[:, k].max())
                                                                  for k in range(len(RINGS)))))
        out[n] = o
    pathlib.Path(out_path).write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
