"""Reviewer of restore-bright: two renders of ONE capture, compared per ring on the pair's tiles.

  python -I same.py <ref tag> <tag> [<tag> ...]

Tiles: the pair lane's (pair/results/tiles.json, 256 px on B5's grid). For a render of capture X its tiles are cut at
X's geometry shift (rounded), the same for every render of X, so the renders of one capture share pixels exactly.
Per tile and ring (0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px), R, G and B powers of FFT(Hann x (tile -
mean)) summed. Reported: median over tiles of sqrt(P_tag / P_ref) (the amplitude ratio, signal and noise together),
with a 95 % bootstrap over tiles, for the textured ('lit_texture'), dark and smooth classes. Same capture, so this is
the difference between the two renders' filters, not a measurement of signal against noise.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, 'C:/strehl-scratch/impl/review-restore/scripts')
from thin import geom, shift_at  # noqa: E402

SCR = pathlib.Path('C:/strehl-scratch/impl/review-restore')
TILES = pathlib.Path('C:/strehl-scratch/impl/wt/review-restore/experiments/frontier-impl-2026-12-10/pair/results/tiles.json')
T = 256
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
HANN = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)


def powers(tag, geom_tag, tiles):
    m = tifffile.imread(str(SCR / 'out' / tag / 'master.tiff'), maxworkers=4)
    g = geom(geom_tag)
    out = np.zeros((len(tiles), len(RINGS)))
    for i, t in enumerate(tiles):
        sy, sx = shift_at(g, t['y'] + T / 2, t['x'] + T / 2)
        y, x = t['y'] + int(round(sy)), t['x'] + int(round(sx))
        a = m[y:y + T, x:x + T, :3].astype(np.float32)
        for c in range(3):
            f = np.fft.fft2((a[..., c] - a[..., c].mean()) * HANN)
            p = np.abs(f) ** 2
            for k, mk in enumerate(MASKS):
                out[i, k] += p[mk].sum()
    return out


def main(ref, *tags):
    tiles = json.loads(TILES.read_text())['tiles']
    cap = ref.split('-')[0]
    p0 = powers(ref, cap, tiles)
    rng = np.random.default_rng(1)
    for t in tags:
        p = powers(t, cap, tiles)
        r = np.sqrt(p / p0)
        print('== %s over %s (geometry of %s)' % (t, ref, cap))
        for cname in ('lit_texture', 'dark', 'smooth'):
            sel = np.array([bool(x[cname]) for x in tiles])
            rows = []
            for k in range(len(RINGS)):
                v = r[sel, k]
                boot = [np.median(v[rng.integers(0, len(v), len(v))]) for _ in range(2000)]
                rows.append('%.3f [%.3f, %.3f]' % (np.median(v), np.percentile(boot, 2.5), np.percentile(boot, 97.5)))
            print('  %-11s n %3d  %s' % (cname, sel.sum(), ' | '.join(rows)))


if __name__ == '__main__':
    main(*sys.argv[1:])
