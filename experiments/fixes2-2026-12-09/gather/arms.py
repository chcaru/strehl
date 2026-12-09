"""Gather lane (fix round 2026-12-09): band power of kernel arms against the Catmull-Rom arm, on the same
tiles, plus dark holes beside glints.

  python arms.py <subject> <tiles.json> <ref-arm> <arm> [<arm> ...] [--out=<json>]

Arms are C:/strehl-scratch/sw/fix2-gather/out/<subject>-<arm>/master.tiff (linear masters, one lattice: the
gather kernel moves no placement). Tiles: the audit's tiles file (experiments/audit-2026-12-08/merge/
results/<subject>-tiles.json: subject tiles [x, y, a] and ground tiles), T x T master px.

Per tile and band (the capture lane's unit: green, tile mean removed, Hann, axis bins left out; B1 0.06-0.15,
B2 0.15-0.30, B3 0.30-0.50 cycles per photosite), absolute power P (not contrast, so the black ground's
tiny mean does not divide). Reported per arm, pooled over tiles (sum P_arm / sum P_ref) with a 90 %
bootstrap interval over tiles:
  subject  = signal + noise on in-focus subject tiles
  ground   = noise (and veil) on the dark ground
  C_ref    = Re sum F_arm conj(F_ref) / sum P_ref over subject tiles: the part of the arm coherent with the
             reference arm (both share frames and noise, so this is not a noise-free signal estimate; it
             says whether the extra power has the reference's structure)
A gather that keeps more signal at an unchanged signal-to-noise ratio moves subject and ground by the same
factor; one that also raises SNR moves subject more than ground.

Plants (scored as extra arms, built from the ref arm, must move the numbers as stated or the run is not
used): blur0.4 (Gaussian sigma 0.4 px: subject and ground B3 fall, about 0.87^2 at 0.4 cy/px),
noise (white noise of the ground tiles' own B3 sd: ground B3 about doubles, subject barely moves),
self (the ref arm itself: exactly 1).

Dark holes beside glints: glints = pixels whose green reaches 0.5 of the ref arm's 99.99th percentile
(the same pixels for every arm); ring = 1-3 px around them (dilation), minus the glints. A ring pixel is
a hole when its green is at most 0.25 of the median green of its own 9 x 9 neighbourhood in the ref arm
(dark against what the ref shows there), or zero. Counted per arm with zeros separately.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage

O = pathlib.Path('C:/strehl-scratch/sw/fix2-gather/out')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {a[2:].split('=')[0]: a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--')}
subj, tiles_path, ref, arms = args[0], args[1], args[2], args[3:]
tl = json.load(open(tiles_path))
T = tl['T']
BANDS = {'B1': (0.06, 0.15), 'B2': (0.15, 0.30), 'B3': (0.30, 0.50)}
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)
masks = {b: (fr >= lo) & (fr < hi) & ~axis for b, (lo, hi) in BANDS.items()}
hann = np.outer(np.hanning(T), np.hanning(T))
mm = {a: tifffile.memmap(O / f'{subj}-{a}' / 'master.tiff') for a in [ref] + arms}
rng = np.random.default_rng(11)


def g(a, x, y):
    return np.asarray(mm[a][y:y + T, x:x + T, 1], np.float64)


def F(t):
    return np.fft.fft2((t - t.mean()) * hann)


# the ground's B3 noise sd in the ref arm (for the noise plant)
gsd = []
for x, y, *_ in tl['ground']:
    z = F(g(ref, x, y))
    gsd.append(np.sqrt((np.abs(z[masks['B3']]) ** 2).sum() / masks['B3'].sum() / (hann ** 2).sum()))
gsd = float(np.median(gsd))


def arm_tile(a, x, y):
    if a == 'plant-blur0.4':
        w = np.asarray(mm[ref][max(0, y - 8):y + T + 8, max(0, x - 8):x + T + 8, 1], np.float64)
        w = ndimage.gaussian_filter(w, 0.4)
        oy, ox = y - max(0, y - 8), x - max(0, x - 8)
        return w[oy:oy + T, ox:ox + T]
    if a == 'plant-noise':
        return g(ref, x, y) + rng.normal(0, gsd, (T, T))
    if a == 'plant-self':
        return g(ref, x, y)
    return g(a, x, y)


all_arms = arms + ['plant-blur0.4', 'plant-noise', 'plant-self']
res = {'subject': subj, 'ref': ref, 'T': T, 'ground_b3_sd': gsd, 'kinds': {}}
for kind, tiles in (('subject', tl['tiles']), ('ground', tl['ground'])):
    rows = []
    for x, y, *_ in tiles:
        fr_ = F(g(ref, x, y))
        pr = {b: float((np.abs(fr_[m]) ** 2).sum()) for b, m in masks.items()}
        row = {'x': x, 'y': y, 'ref': pr, 'mean': float(g(ref, x, y).mean()), 'arms': {}}
        for a in all_arms:
            fa = F(arm_tile(a, x, y))
            row['arms'][a] = {
                'P': {b: float((np.abs(fa[m]) ** 2).sum()) for b, m in masks.items()},
                'C': {b: float((fa[m] * np.conj(fr_[m])).real.sum()) for b, m in masks.items()},
            }
        rows.append(row)
    res['kinds'][kind] = rows


def pooled(rows, a, key, b, idx=None):
    idx = range(len(rows)) if idx is None else idx
    num = sum(rows[i]['arms'][a][key][b] for i in idx)
    den = sum(rows[i]['ref'][b] for i in idx)
    return num / den if den > 0 else float('nan')


summary = {}
print(f'{subj}: ref {ref}; ratios to the ref arm, pooled over tiles [90 % bootstrap]; ground B3 sd {gsd:.3g}')
for kind, rows in res['kinds'].items():
    n = len(rows)
    print(f'  {kind} ({n} tiles)')
    for a in all_arms:
        cells = []
        for b in BANDS:
            for key in (('P', 'C') if kind == 'subject' else ('P',)):
                v = pooled(rows, a, key, b)
                bs = [pooled(rows, a, key, b, rng.integers(0, n, n)) for _ in range(400)]
                lo, hi = np.percentile(bs, [5, 95])
                summary.setdefault(a, {}).setdefault(kind, {})[f'{key}_{b}'] = [v, lo, hi]
                cells.append(f'{key}{b} {v:.3f} [{lo:.3f},{hi:.3f}]')
        print(f'    {a:16s} ' + '  '.join(cells))
res['summary'] = summary

# dark holes beside glints
G = np.asarray(mm[ref][..., 1], np.float32)
thr = float(np.percentile(G[::4, ::4], 99.99)) * 0.5
glint = G >= thr
ring = ndimage.binary_dilation(glint, iterations=3) & ~glint
ys, xs = np.nonzero(ring)
med = ndimage.median_filter(G, size=9)
holes = {}
for a in [ref] + arms:
    v = np.asarray(mm[a][..., 1], np.float32)[ys, xs]
    m = med[ys, xs]
    holes[a] = {'ring_px': int(len(ys)), 'glint_px': int(glint.sum()), 'zero': int((v <= 0).sum()),
                'dark': int(((v <= 0.25 * m) & (m > 0)).sum() + ((v <= 0) & (m <= 0)).sum()),
                'ring_mean': float(v.mean())}
    print(f'  holes {a:12s} glint px {holes[a]["glint_px"]}  ring px {len(ys)}  zero {holes[a]["zero"]}  '
          f'dark(<=0.25 local median) {holes[a]["dark"]}  ring mean {holes[a]["ring_mean"]:.4g}')
res['holes'] = holes
res['glint_threshold'] = thr
if 'out' in opt:
    json.dump(res, open(opt['out'], 'w'))
