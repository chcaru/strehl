"""One group, N11 against the default assembly: power per band on the detailed tiles.

  python group-spectra.py PROBE_OUT CROP_INDEX [--arms n11,negate,default,member1]

Reads the probe's crop CROP_INDEX of each arm (white-balanced linear RGB). Tiles of
256 px; "detailed" tiles are the fifth with the most default-arm green power at
0.24-0.45 cycles/px. Per band (the harness's five), the median over detailed tiles of
each arm's green power over the default's, and the same on the darkest fifth of tiles
(noise there). What fools it: blur lowers the ratio, while zipper, colour moire and
misregistration artefacts raise it, and noise adds to both arms; a clean group's noise
is the same in both (variance scale about 1), so on detail a ratio under 1 there is
detail lost or artefact removed, and the placebo shows which way misplacement goes.
"""
import argparse
import json
import pathlib

import numpy as np

T = 256
BANDS = [(0.03, 0.08), (0.08, 0.16), (0.16, 0.24), (0.24, 0.32), (0.32, 0.45)]
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
radius = np.hypot(fy, fx)
masks = [(radius >= lo) & (radius < hi) for lo, hi in BANDS]
win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)


def power(t):
    f = np.fft.fft2((t - t.mean()) * win)
    p = f.real ** 2 + f.imag ** 2
    return np.array([p[m].mean() for m in masks])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('probe', type=pathlib.Path)
    ap.add_argument('crop', type=int)
    ap.add_argument('--arms', default='n11,negate,default,member1')
    a = ap.parse_args()
    meta = json.loads((a.probe / 'crops.json').read_text())
    x, y, w, h = meta['crops'][a.crop]['crop']
    arms = [s for s in a.arms.split(',') if s in meta['arms']]
    rgb = {s: np.fromfile(a.probe / f'{s}-{a.crop}.f32', dtype='<f4').reshape(h, w, 3) for s in arms}
    g = {s: v[..., 1] for s, v in rgb.items()}
    # Tiles with any sample over 13,000 DN above black (white-balanced) in any
    # arm are left out: highlights, pinned or not, are not the detail in question.
    wb = np.array(meta['wb'], dtype=np.float32)
    tiles = [(ty, tx) for ty in range(0, h - T + 1, T) for tx in range(0, w - T + 1, T)
             if all(float((v[ty:ty + T, tx:tx + T] / wb).max()) < 13000 for v in rgb.values())]
    del rgb
    pw = {s: np.array([power(g[s][ty:ty + T, tx:tx + T]) for ty, tx in tiles]) for s in arms}
    mean = np.array([g['default'][ty:ty + T, tx:tx + T].mean() for ty, tx in tiles])
    hf = pw['default'][:, 3] + pw['default'][:, 4]
    detail = hf >= np.percentile(hf, 80)
    dark = mean <= np.percentile(mean, 20)
    out = {'probe': str(a.probe), 'crop': [x, y, w, h], 'tiles': len(tiles), 'bands': BANDS}
    for s in arms:
        out[s] = {
            'detail_power_over_default': [round(float(np.median(pw[s][detail, b] / pw['default'][detail, b])), 4)
                                          for b in range(5)],
            'dark_power_over_default': [round(float(np.median(pw[s][dark, b] / pw['default'][dark, b])), 4)
                                        for b in range(5)],
        }
    print(json.dumps(out))


if __name__ == '__main__':
    main()
