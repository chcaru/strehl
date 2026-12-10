"""Fusion lane: native crops of the engine's own fold beside the prototypes built from the engine's own
single-plane renders (every plane, the shipping step), at one contrast and one display transform.

  python engcrops.py <name> <run.json> --planes 20:52 [--tiles a,b,c] [--n 4]

Per tile: the engine's fold-only master (green), the one-pass energy-matched estimate and the depth-window
matched estimate, each brought to the engine fold's amplitude level by level (one gain per fine level and
tile). Writes C:/strehl-scratch/frontier/shared/fusion/<name>-eng-t<tile>-<what>.png, 384 px native,
display = (linear / white)^(1 / 2.2), white = 1.25 x the engine fold's 99.5th percentile in the tile; and a
strip <name>-eng-t<tile>-strip.png of the central 256 px side by side, no resampling: engine fold, energy-matched,
energy-matched with the width check (falls back to the prototype election), depth-window matched.
Also prints the residual noise proxy: rms of (estimate - engine fold) and the level gains.
"""
import argparse
import json
import pathlib

import numpy as np
from PIL import Image

import core
import fz

ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('run')
ap.add_argument('--planes', default='')
ap.add_argument('--tiles', default='')
ap.add_argument('--n', type=int, default=4)
ap.add_argument('--em-smooth', type=float, default=3.0)
ap.add_argument('--cap', type=float, default=8.0)
a = ap.parse_args()
R = json.load(open(a.run))
meta = fz.meta(a.name)
planes = fz.planes_available(a.name)
if a.planes:
    lo, hi = (int(v) for v in a.planes.split(':'))
    planes = [k for k in planes if lo <= k <= hi]
arrs = {k: fz.load(a.name, 'p%03d' % k) for k in planes}
fold = fz.load(a.name, 'fold')
s_ring = np.array(R['s_ring'])
s_ring = np.where(np.isfinite(s_ring), s_ring, np.nanmedian(s_ring))
s_level = core.level_widths_from_rings(s_ring)
by = {t['t']: t for t in R['tiles']}
if a.tiles:
    tiles = [int(v) for v in a.tiles.split(',')]
else:
    # the darkest and the brightest of the analysed tiles
    order = sorted(by, key=lambda t: by[t]['level'])
    tiles = order[:max(a.n - 1, 1)] + order[-1:]
shared = pathlib.Path('C:/strehl-scratch/frontier/shared/fusion')
shared.mkdir(parents=True, exist_ok=True)
c = slice(fz.M, fz.M + fz.T)
for t in tiles:
    rep = {k: [np.asarray(arrs[k][t, :, :, 1], float)] for k in planes}
    tl = core.prepare(planes, rep, int(a.cap), do_register=False)
    if tl is None:
        print('tile', t, 'skipped')
        continue
    ks = [k for k in tl.near if abs(k - tl.D) <= a.cap]
    sp, Dh = core.spatial_estimates(tl, ks, s_level, em_smooth=a.em_smooth, v0=core.empirical_var_map(tl), kappa_ref=R.get('kappa_ref'))
    sp.pop('_kappa')
    sp.pop('_kappa_med')
    E = np.asarray(fold[t, :, :, 1], float)
    img = {'engine-fold': E}
    for src, dst in (('energy-matched', 'energy-matched'), ('energy-matched, checked', 'energy-matched-checked'),
                     ('matched', 'depth-window-matched'), ('election', 'prototype-election')):
        le, be = core.lap(E, 3)
        lm, bm = core.lap(sp[src][0], 3)
        gains = []
        for lev in range(3):
            cc = slice(fz.M >> lev, (fz.M + fz.T) >> lev)
            g = float((le[lev][cc, cc] * lm[lev][cc, cc]).sum() / (lm[lev][cc, cc] ** 2).sum())
            gains.append(g)
            lm[lev] = g * lm[lev]
        img[dst] = core.collapse(lm, bm)
        print('tile %d level %.4f D %.1f %-22s level gains to the engine fold %s; rms difference from it over its rms contrast %.3f' % (
            t, tl.level, tl.D, dst, fz.fmt(gains), float(np.sqrt(np.mean((img[dst][c, c] - E[c, c]) ** 2)) / E[c, c].std())), flush=True)
    white = 1.25 * np.percentile(E[c, c], 99.5)
    disp = {}
    for lb, v in img.items():
        d = (np.clip(v / white, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)
        disp[lb] = d
        Image.fromarray(d).save(shared / ('%s-eng-t%02d-%s.png' % (a.name, t, lb)))
    strip = np.concatenate([disp[lb][c, c] for lb in ('engine-fold', 'energy-matched', 'energy-matched-checked', 'depth-window-matched')], 1)
    Image.fromarray(strip).save(shared / ('%s-eng-t%02d-strip.png' % (a.name, t)))
