"""Optics lane: does the R1 target fill the pupil? A control on the aperture-ratio method.

  python glint_fill.py <reduced root> <out.json>

The aperture-ratio method (r1_transfer.py) assumes the object sends the same light to every part of
the pupil, so that stopping down (with the exposure raised to the same DN) changes the image only
through the lens transfer. A mirror-like facet does not: it sends the lamp's image into a cone, and
if the cone is narrower than the pupil, a wider stop adds nothing to that glint while it adds to the
diffuse body. At equal body DN such glints are then FAINTER at the wider aperture by up to the
ratio of pupil areas, and every contrast spectrum the glints dominate falls with them: a loss that
is the object's, not the lens's.

Two readings on the three 512-px PLA crops (each arm's best-B2 group, the mean of the two greens):

1. Glint photometry. Glints found on the f/8 crop (local maxima above 8x the crop median, the
   brightest in a 15-px neighbourhood); for each, the flux above the local median in an 11 x 11 box,
   re-centred within +-6 px in every arm. Flux ratio to the f/8 arm per glint: 1 if the glint fills
   every pupil alike; the ratio of pupil areas x the ratio of exposures = N^2-compensated value 1
   is the diffuse expectation, so a narrow-cone glint reads (N / 8)^2.
2. Body texture. 32-px blocks with no sample above 3x the crop median in any arm: their contrast
   power in 0.06-0.25 cycles/px (cross-spectrum of the two greens), ratio to f/8. The diffuse body
   fills the pupil, so this ratio is the lens's.

Controls: the f/5.6 repeat against the first f/5.6 must read 1 in both.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage

ARMS = ['f56a', 'f56b', 'f63', 'f71', 'f8', 'f11']
NUM = {'f56a': 5.657, 'f56b': 5.657, 'f63': 6.35, 'f71': 7.127, 'f8': 8.0, 'f11': 11.314}
CROPS = ('pla1', 'pla2', 'pla3')
B = 32
fy = np.fft.fftfreq(B)[:, None]
fx = np.fft.fftfreq(B)[None, :]
FR = np.hypot(fy, fx)
WIN = np.outer(np.hanning(B), np.hanning(B))
BANDS = ((0.06, 0.15), (0.15, 0.25))


def best_groups(root, lab):
    d = pathlib.Path(root) / lab
    best = {}
    for f in sorted(d.glob('[0-9]*.npz')):
        z = np.load(f)
        for c in CROPS:
            a, b = z['crop_%s_a' % c].astype(float), z['crop_%s_b' % c].astype(float)
            g = 0.5 * (a + b)
            # focus measure robust to glints: Laplacian energy of the clipped image
            cl = np.minimum(g, 3 * np.median(g))
            e = float((ndimage.laplace(cl) ** 2).mean() / np.median(g) ** 2)
            if c not in best or e > best[c][0]:
                best[c] = (e, f.name, a, b)
    return best


def block_power(a, b):
    A = np.fft.fft2((a / a.mean() - 1) * WIN)
    Bf = np.fft.fft2((b / b.mean() - 1) * WIN)
    cr = (A * np.conj(Bf)).real / (WIN ** 2).sum()
    return [float(cr[(FR >= lo) & (FR < hi)].sum()) for lo, hi in BANDS]


def main():
    root, out = sys.argv[1:3]
    arms = {lab: best_groups(root, lab) for lab in ARMS}
    for lab in ARMS:
        print(lab, {c: arms[lab][c][1] for c in CROPS})
    res = {}
    # 1. glints
    ratios = {lab: [] for lab in ARMS}
    sizes = {lab: [] for lab in ARMS}
    for c in CROPS:
        g8 = 0.5 * (arms['f8'][c][2] + arms['f8'][c][3])
        med = np.median(g8)
        mx = ndimage.maximum_filter(g8, 15)
        ys, xs = np.nonzero((g8 == mx) & (g8 > 8 * med))
        for y, x in zip(ys, xs):
            if not (12 <= y < 500 and 12 <= x < 500):
                continue
            fl = {}
            for lab in ARMS:
                g = 0.5 * (arms[lab][c][2] + arms[lab][c][3])
                win = g[y - 6:y + 7, x - 6:x + 7]
                dy, dx = np.unravel_index(np.argmax(win), win.shape)
                yy, xx = y - 6 + dy, x - 6 + dx
                if not (6 <= yy < 506 and 6 <= xx < 506):
                    fl = None
                    break
                box = g[yy - 5:yy + 6, xx - 5:xx + 6]
                bg = np.median(g[max(yy - 12, 0):yy + 13, max(xx - 12, 0):xx + 13])
                fl[lab] = (float((box - bg).sum()), float(box.max() - bg), float(((box - bg) > 0.5 * (box.max() - bg)).sum()), float(np.median(g)))
            if fl is None or fl['f8'][0] <= 0:
                continue
            for lab in ARMS:
                # flux relative to the arm's body level (the exposure compensation), against f/8
                ratios[lab].append((fl[lab][0] / fl[lab][3]) / (fl['f8'][0] / fl['f8'][3]))
                sizes[lab].append(fl[lab][2])
    print('--- glints: %d found on f/8; flux over body level, ratio to f/8 (median, quartiles); samples above half the glint peak (median)' % len(ratios['f8']))
    print('    a glint that fills the pupil like the body reads 1.00; one whose cone is narrower than every pupil reads (N/8)^2')
    for lab in ARMS:
        r = np.array(ratios[lab])
        q = np.quantile(r, [0.25, 0.5, 0.75])
        print('  %-5s  %.2f (%.2f-%.2f)   narrow-cone value %.2f   size %.0f px' % (lab, q[1], q[0], q[2], (NUM[lab] / 8.0) ** 2, np.median(sizes[lab])))
        res['glint_' + lab] = [float(v) for v in q]
    # 2. body texture: blocks free of glints in every arm
    tot = {lab: np.zeros(len(BANDS)) for lab in ARMS}
    nblk = 0
    for c in CROPS:
        meds = {lab: np.median(0.5 * (arms[lab][c][2] + arms[lab][c][3])) for lab in ARMS}
        for by in range(0, 512 - B + 1, B):
            for bx in range(0, 512 - B + 1, B):
                # allow +-4 px of drift between arms: the glint test uses a block grown by 4
                y0, y1, x0, x1 = max(by - 4, 0), min(by + B + 4, 512), max(bx - 4, 0), min(bx + B + 4, 512)
                if any(max(arms[lab][c][2][y0:y1, x0:x1].max(), arms[lab][c][3][y0:y1, x0:x1].max()) > 3 * meds[lab] for lab in ARMS):
                    continue
                nblk += 1
                for lab in ARMS:
                    tot[lab] += block_power(arms[lab][c][2][by:by + B, bx:bx + B], arms[lab][c][3][by:by + B, bx:bx + B])
    print('--- body texture: %d glint-free 32-px blocks (of %d); contrast power ratio to f/8 in 0.06-0.15 and 0.15-0.25 cycles/px' % (nblk, 3 * (512 // B) ** 2))
    for lab in ARMS:
        r = tot[lab] / tot['f8']
        print('  %-5s  %.2f  %.2f      (all tiles, section 3.2: see the record)' % (lab, r[0], r[1]))
        res['body_' + lab] = [float(v) for v in r]
    res['blocks'] = nblk
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
