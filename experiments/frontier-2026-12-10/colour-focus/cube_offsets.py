"""Colour-focus lane: the colour offsets of one registered crop, in planes of the cube.

  python cube_offsets.py <registered .npz> [--share-r 0.09 --share-b 0.09] [--block 256]

Adjacent registered planes' cross-power per channel and band (the pair estimator of measure_rgb.py, no
phase ramp needed after registration), per block of the crop, fitted with analyse_rgb.py's curve. Prints
per band the median over blocks of red's and blue's offset from green in cube planes and lens units,
for the whole channels and for the own bands (c - s G). fold_arms.py takes the plane figures.
"""
import argparse
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analyse_rgb as an  # noqa: E402

BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cube')
    ap.add_argument('--share-r', type=float, default=0.09)
    ap.add_argument('--share-b', type=float, default=0.09)
    ap.add_argument('--block', type=int, default=256)
    a = ap.parse_args()
    z = np.load(a.cube)
    cube, targets = z['cube'].astype(np.float64), z['targets'].astype(np.float64)
    P, _, S, _ = cube.shape
    T = a.block
    n = S // T
    win = np.outer(np.hanning(T), np.hanning(T))
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.rfftfreq(T)[None, :]
    fr = np.hypot(fy, fx)
    wg = np.where((fx == 0) | (fx == 0.5), 1.0, 2.0) * np.ones_like(fy)
    axis = (np.abs(fy) < 1.5 / T) | (fx < 1.5 / T)
    sel = [((fr >= lo) & (fr < hi) & ~axis) * wg for lo, hi in BANDS]
    G = 0.5 * (cube[:, 1] + cube[:, 2])
    chans = {'R': cube[:, 0], 'G': G, 'B': cube[:, 3], 'Ro': cube[:, 0] - a.share_r * G, 'Bo': cube[:, 3] - a.share_b * G}
    step = float(np.median(np.diff(targets)))
    zmid = 0.5 * (targets[1:] + targets[:-1])
    out = {c: {b: [] for b in range(3)} for c in ('R', 'B', 'Ro', 'Bo')}
    widths = {b: [] for b in range(3)}
    for j in range(n):
        for i in range(n):
            F = {}
            for c, v in chans.items():
                t = v[:, j * T:(j + 1) * T, i * T:(i + 1) * T]
                F[c] = np.fft.rfft2((t - t.mean((1, 2), keepdims=True)) * win)
            for b in range(3):
                curves = {c: ((F[c][1:] * np.conj(F[c][:-1])).real * sel[b]).sum((1, 2)) for c in chans}
                fg = an.fit_curve(zmid, curves['G'], abs(step))
                if not an.accept(fg, zmid, curves['G'], abs(step), 8.0):
                    continue
                widths[b].append(fg['W'])
                for c in out:
                    f = an.fit_curve(zmid, curves[c], abs(step))
                    if an.accept(f, zmid, curves[c], abs(step), 8.0):
                        out[c][b].append(f['z0'] - fg['z0'])
    print('planes', P, 'step', step, 'units; blocks', n * n, 'of', T, 'px; shares', a.share_r, a.share_b)
    for b, bn in enumerate(('B1', 'B2', 'B3')):
        line = ' %s W_G %s' % (bn, ('%.0f' % np.median(widths[b])) if widths[b] else 'n/a')
        for c in ('R', 'Ro', 'B', 'Bo'):
            v = np.array(out[c][b])
            if len(v):
                line += ' | %s %+.1f units = %+.2f planes (n %d, %+.1f..%+.1f)' % (c, np.median(v), np.median(v) / step, len(v), v.min(), v.max())
        print(line)


if __name__ == '__main__':
    main()
