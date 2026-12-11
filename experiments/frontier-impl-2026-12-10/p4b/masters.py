"""Lane p4b: two linear masters of one stack compared by ring power per channel, flat tiles first.

  python masters.py <reference master.tiff> <arm master.tiff> <out.json>

Tiles of 256 px on a grid every 384 px. Flat tiles (the control, read first): the 40 with the least fine-detail power
over their level among tiles at 5 to 60 % of the reference's 99.9th percentile, by the reference. Textured tiles: the
40 with the most. For each tile and channel (R, G, B) the power of the mean-removed, Hann-windowed tile in rings of
0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px; reported as the arm over the reference, median over tiles.
A rigid shift between the masters does not change a ring's power. How it can be fooled: on textured tiles an arm
with more noise reads more power; the flat tiles say how much of a rise is noise.
"""
import json
import sys

import numpy as np
import tifffile

RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
T, STEP = 256, 384


def load(p):
    a = tifffile.imread(p).astype(np.float32)
    return a[..., :3]


def main(ref, arm, out):
    a, b = load(ref), load(arm)
    h, w, _ = a.shape
    f = np.fft.fftfreq(T)
    fr = np.hypot(f[:, None], f[None, :])
    hann = np.hanning(T)[:, None] * np.hanning(T)[None, :]
    masks = [(fr >= lo) & (fr < hi) for lo, hi in RINGS]
    lum = a.mean(2)
    top = np.percentile(lum, 99.9)
    cand = []
    for y in range(64, h - T - 64, STEP):
        for x in range(64, w - T - 64, STEP):
            t = lum[y:y + T, x:x + T]
            lvl = t.mean()
            if not (0.05 * top <= lvl <= 0.6 * top):
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort()
    sets = {'flat': cand[:40], 'textured': cand[-40:]}
    res = {}
    for name, tiles in sets.items():
        r = np.zeros((len(tiles), 3, len(RINGS)))
        for i, (_, y, x) in enumerate(tiles):
            for c in range(3):
                pw = []
                for img in (a, b):
                    t = img[y:y + T, x:x + T, c]
                    F = np.abs(np.fft.fft2((t - t.mean()) * hann)) ** 2
                    pw.append([F[m].sum() for m in masks])
                r[i, c] = np.array(pw[1]) / np.maximum(np.array(pw[0]), 1e-30)
        res[name] = {ch: np.median(r[:, c], 0).tolist() for c, ch in enumerate('RGB')}
        print('%-8s (%d tiles) arm over reference, median, rings %s' % (name, len(tiles), RINGS))
        for c, ch in enumerate('RGB'):
            print('   %s  %s' % (ch, ' / '.join('%.3f' % v for v in res[name][ch])))
    res['rings'] = RINGS
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:4])
