"""Seam measure localised on smooth surfaces (placement lane, fix round 2026-12-09).

  python seam.py <config.json> <out.json> [--win=16] [--smooth=3.0]

config: {"ref": tag, "arms": [tag, ...], "frames": {"<k>": tag}, "tiles": [[x, y, a], ...], "T": 128}
(tags are C:/strehl-scratch/sw/placement/out/<tag>/master.tiff; frames are single planes rendered
through the stack's own map on the master's lattice, singles-run.sh).

Why: U (bt.py) cannot tell seams from legitimately selected other-plane detail (review.md, row 4). Seams
are fold-made structure where neither bracketing plane has any. So, per tile, on the linear green:
  * the fine band  HP(img) = img - Gaussian(img, 1.5 px), divided by the tile's mean;
  * planes a and a + 1, each registered to the ref arm by phase correlation (1/50 px, Fourier shift);
  * smooth windows: win x win windows where BOTH planes' fine-band power is at most --smooth times the
    tile's lowest-quartile window power of the same plane (no texture in either plane; noise and
    shading only);
  * seam ratio R = mean over the smooth windows of the arm's fine-band power / mean of the two planes'.
A fold that adds nothing on a smooth surface reads R below 1 (it averages noise down); arcs drawn by
selection boundaries across misregistration add power there and raise R. Every arm is read on the same
windows (chosen from the planes alone). Controls in the results: plane a against itself (R = 1 by
construction of the denominator only when a = b; reported as R_self = P_a / mean(P_a, P_b)), and a
planted seam: the ref arm with a 0.5 px shifted copy of itself pasted over a disc's half (a synthetic
selection boundary across misregistration) must raise R.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from scipy import ndimage
from skimage.registration import phase_cross_correlation

O = pathlib.Path('C:/strehl-scratch/sw/placement/out')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
cfg = json.load(open(args[0]))
WIN = int(opt.get('win', 16))
SMOOTH = float(opt.get('smooth', 3.0))
T = cfg.get('T', 128)
P = 16
mm = {t: tifffile.memmap(O / t / 'master.tiff') for t in set(cfg['arms']) | {cfg['ref']} | set(cfg['frames'].values())}


def green(t, x, y, w, h):
    return np.asarray(mm[t][y:y + h, x:x + w, 1], np.float64)


def fshift(img, dy, dx):
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


bp = lambda g: ndimage.gaussian_filter(g, 1.0) - ndimage.gaussian_filter(g, 4.0)
hp = lambda g: g - ndimage.gaussian_filter(g, 1.5)


def winpow(img):
    h = hp(img)[P:P + T, P:P + T] / max(img[P:P + T, P:P + T].mean(), 1e-6)
    n = T // WIN
    return (h[:n * WIN, :n * WIN] ** 2).reshape(n, WIN, n, WIN).mean(axis=(1, 3))


def plant_seam(img):
    """A synthetic selection boundary: right of a vertical line through a disc, the image moved 0.5 px."""
    yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
    c = img.shape[0] / 2
    m = ((yy - c) ** 2 + (xx - c) ** 2 < (T / 2.5) ** 2) & (xx > c)
    out = img.copy()
    out[m] = fshift(img, 0.5, 0.0)[m]
    return out


res = {'win': WIN, 'smooth': SMOOTH, 'tiles': []}
for x, y, a in cfg['tiles']:
    ka, kb = str(a), str(a + 1)
    if ka not in cfg['frames'] or kb not in cfg['frames']:
        continue
    ref = green(cfg['ref'], x - P, y - P, T + 2 * P, T + 2 * P)
    planes = []
    for k in (ka, kb):
        f = green(cfg['frames'][k], x - P, y - P, T + 2 * P, T + 2 * P)
        s, _, _ = phase_cross_correlation(bp(ref), bp(f), upsample_factor=50, normalization=None)
        planes.append(fshift(f, s[0], s[1]) if np.max(np.abs(s)) <= 6 else f)
    pa, pb = winpow(planes[0]), winpow(planes[1])
    qa, qb = np.percentile(pa, 25), np.percentile(pb, 25)
    smooth = (pa <= SMOOTH * qa) & (pb <= SMOOTH * qb)
    if smooth.sum() < 4:
        continue
    den = 0.5 * (pa[smooth].mean() + pb[smooth].mean())
    row = {'x': x, 'y': y, 'a': a, 'smooth_windows': int(smooth.sum()), 'R_self': float(pa[smooth].mean() / den), 'R': {}}
    for t in cfg['arms']:
        w = green(t, x - P, y - P, T + 2 * P, T + 2 * P)
        row['R'][t] = float(winpow(w)[smooth].mean() / den)
    row['R']['plant-seam(' + cfg['ref'] + ')'] = float(winpow(plant_seam(ref))[smooth].mean() / den)
    res['tiles'].append(row)
    print(x, y, a, smooth.sum(), ' '.join('%s %.3f' % (t, v) for t, v in row['R'].items()), flush=True)
arms = list(res['tiles'][0]['R']) if res['tiles'] else []
res['pooled'] = {}
for t in arms:
    v = np.array([r['R'][t] for r in res['tiles']])
    wts = np.array([r['smooth_windows'] for r in res['tiles']], float)
    lo, hi = [], []
    rng = np.random.default_rng(3)
    boots = [np.average(v[i], weights=wts[i]) for i in (rng.integers(0, len(v), len(v)) for _ in range(2000))]
    res['pooled'][t] = {'mean': float(np.average(v, weights=wts)), 'median': float(np.median(v)),
                        'ci90': [float(np.percentile(boots, 5)), float(np.percentile(boots, 95))]}
print('pooled (window-weighted mean, 90 % bootstrap over tiles; median):')
for t, p in res['pooled'].items():
    print('  %-40s %.3f [%.3f, %.3f]  median %.3f' % (t, p['mean'], *p['ci90'], p['median']))
json.dump(res, open(args[1], 'w'), indent=1)
