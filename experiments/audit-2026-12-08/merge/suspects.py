"""Merge-stage verdicts on the finish lane's hand-offs (finish.md, census #5-#8).

  python suspects.py parity  <subject> <x> <y> <arm|pK> [...]   2-px row/column pattern (#8)
  python suspects.py chroma  <subject> <x> <y> <arm|pK> [...]   fine chroma speckle (#5)
  python suspects.py glints  <subject> <x> <y> <arm|pK> [...]   red/blue split at glints (#7)

All on the linear master of out/<subject>-<arm>/master.tiff (planes pK: rendered through the
stack's own map, so the same lattice), 256 x 256 px window at (x, y).

parity: per channel, the four site-parity means (y % 2, x % 2) of the window after removing a
  smooth fit (Gaussian sigma 8 px), as a fraction of the window mean; and the power at the (pi, 0)
  and (0, pi) bins over the median power of the spectrum (the finish lane's statistic). A pattern
  fixed to the photosite parity reads as parity offsets; noise reads as offsets of about
  sd / sqrt(n/4).
chroma: c_r = R / G - smooth(R / G), c_b likewise (smooth = Gaussian sigma 2 px), over pixels with
  G above 0.2 x the window's 99th percentile; reported as rms. Single-pixel speckle lives there.
glints: SUPERSEDED -- FAILS ITS CONTROL (a planted +1 px R shift read -0.6 px): use glintsplit.py
  (phase correlation per glint patch; the same plant reads +0.90). Kept for the record:
  glint cores = G above 0.5 x the window max, labelled; per core, the intensity-weighted
  centroids of R, G and B over a 7 px disc around it; the R - B centroid offset, its median vector
  and its radial component (along the direction from the frame centre), in px.
"""
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/audit-merge/out')
mode, subj, x, y = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
arms = sys.argv[5:]
S = 256


def win(arm):
    mm = tifffile.memmap(O / f'{subj}-{arm}' / 'master.tiff')
    return np.asarray(mm[y:y + S, x:x + S], np.float64), mm.shape


for arm in (arms if mode != 'chanreg' else []):
    w, shape = win(arm)
    if mode == 'parity':
        out = []
        for c, name in enumerate('RGB'):
            ch = w[..., c]
            r = ch - ndimage.gaussian_filter(ch, 8)
            m = max(ch.mean(), 1e-9)
            par = [r[i::2, j::2].mean() / m for i in (0, 1) for j in (0, 1)]
            F = np.abs(np.fft.fft2(ch - ch.mean())) ** 2
            med = np.median(F)
            out.append('%s parity %s  (pi,0) %.1f (0,pi) %.1f (pi,pi) %.1f x median' % (
                name, ' '.join('%+.5f' % p for p in par), F[S // 2, 0] / med, F[0, S // 2] / med, F[S // 2, S // 2] / med))
        print('%-10s' % arm, '\n           '.join(out))
    elif mode == 'chroma':
        G = np.maximum(w[..., 1], 1e-9)
        sel = w[..., 1] > 0.2 * np.percentile(w[..., 1], 99)
        res = []
        for c in (0, 2):
            q = w[..., c] / G
            q = np.clip(q, 0, 10)
            hp = q - ndimage.gaussian_filter(q, 2)
            res.append(np.sqrt((hp[sel] ** 2).mean()))
        lum = w[..., 1] / max(w[..., 1][sel].mean(), 1e-9)
        lh = lum - ndimage.gaussian_filter(lum, 2)
        print('%-10s fine chroma rms R/G %.4f B/G %.4f; fine luma rms %.4f (relative); %d px' % (
            arm, res[0], res[1], np.sqrt((lh[sel] ** 2).mean()), sel.sum()))
    elif mode == 'glints':
        G = w[..., 1]
        core = G > 0.5 * G.max()
        lab, n = ndimage.label(core)
        H, W = shape[:2]
        cy0, cx0 = H / 2, W / 2
        off, rad = [], []
        yy, xx = np.mgrid[0:S, 0:S]
        for k in range(1, n + 1):
            cy, cx = ndimage.center_of_mass(core, lab, k)
            disc = np.hypot(yy - cy, xx - cx) <= 7
            if disc.sum() < 100:
                continue
            cen = []
            for c in (0, 2):
                v = np.where(disc, w[..., c] - np.median(w[..., c][disc]), 0.0)
                v = np.clip(v, 0, None)
                cen.append(((yy * v).sum() / max(v.sum(), 1e-12), (xx * v).sum() / max(v.sum(), 1e-12)))
            d = np.array(cen[0]) - np.array(cen[1])
            u = np.array([y + cy - cy0, x + cx - cx0])
            u = u / max(np.hypot(*u), 1e-9)
            off.append(d)
            rad.append(float(d @ u))
        off = np.array(off)
        if len(off):
            print('%-10s glints %3d  R-B centroid median (dy %+.3f, dx %+.3f) px, |R-B| median %.3f, radial median %+.3f px' % (
                arm, len(off), np.median(off[:, 0]), np.median(off[:, 1]), np.median(np.hypot(off[:, 0], off[:, 1])), np.median(rad)))
        else:
            print(arm, 'no glints')


def chanreg(subject, arm, tiles, plant=None):
    """Residual lateral colour in a master: per tile, the shift of band-passed R and B against G
    (phase correlation, 1/50 px), and its component along the radius from the frame centre.
    plant=(dx, dy) shifts R by a known amount first (Fourier shift): the read-back control."""
    from skimage.registration import phase_cross_correlation
    from scipy.ndimage import fourier_shift
    mm = tifffile.memmap(O / f'{subject}-{arm}' / 'master.tiff')
    H, W = mm.shape[:2]
    rows = []
    for (tx, ty) in tiles:
        w = np.asarray(mm[ty:ty + S, tx:tx + S], np.float64)
        bp = [ndimage.gaussian_filter(w[..., c], 1.0) - ndimage.gaussian_filter(w[..., c], 4.0) for c in range(3)]
        if plant is not None:
            bp[0] = np.real(np.fft.ifft2(fourier_shift(np.fft.fft2(bp[0]), (plant[1], plant[0]))))
        g = bp[1]
        if g.std() < 1e-9:
            continue
        r = []
        for c in (0, 2):
            s, _, _ = phase_cross_correlation(bp[c], g, upsample_factor=50, normalization=None)
            r.append((s[1], s[0]))  # (dx, dy) of the channel relative to green (plant read-back: +)
        u = np.array([tx + S / 2 - W / 2, ty + S / 2 - H / 2])
        rad = np.hypot(*u)
        u = u / max(rad, 1e-9)
        rows.append((tx, ty, rad, *r[0], *r[1], r[0][0] * u[0] + r[0][1] * u[1], r[1][0] * u[0] + r[1][1] * u[1]))
    return np.array(rows)


if mode == 'chanreg':
    import json
    t = json.load(open(f'C:/strehl-scratch/sw/audit-merge/{subj}-tiles.json'))
    # every subject-level grid tile, not only flat-depth ones: lateral colour is a field property
    tiles = [(a[0], a[1]) for a in t['tiles']]
    for arm in arms:
        plant = None
        if ':' in arm:
            arm, p = arm.split(':')
            plant = tuple(float(v) for v in p.split(','))
        R = chanreg(subj, arm, tiles, plant)
        q = lambda v: '%+.3f [%+.3f..%+.3f]' % (np.median(v), np.percentile(v, 10), np.percentile(v, 90))
        print('%-8s plant %s tiles %d' % (arm, plant, len(R)))
        print('   R-G dx %s dy %s | radial %s px' % (q(R[:, 3]), q(R[:, 4]), q(R[:, 7])))
        print('   B-G dx %s dy %s | radial %s px' % (q(R[:, 5]), q(R[:, 6]), q(R[:, 8])))
        far = R[:, 2] > np.median(R[:, 2])
        print('   radial outer half R %+.3f B %+.3f, inner half R %+.3f B %+.3f px' % (
            np.median(R[far, 7]), np.median(R[far, 8]), np.median(R[~far, 7]), np.median(R[~far, 8])))
