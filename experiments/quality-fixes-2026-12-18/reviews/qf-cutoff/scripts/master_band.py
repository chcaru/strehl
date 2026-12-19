"""Review qf-cutoff: the engine model's green cutoff on the close-up's unrestored masters, two disjoint halves.

    python -I master_band.py <out.json> <even unrestored dir> <odd unrestored dir> [clip=0.9]

The lane's c-nr-even and c-nr-odd: restoration off, even and odd planes, one alignment, so their noise is
independent and their cross-spectrum is the master's own green signal (four-shot: green at every pixel, no
folding inside 0.5 cycles/px on the axes). Per 256 px tile, Hann window, the cross power (no translation: same
map) and both auto powers per 0.01 cycles/px radial bin, all angles and the axis lines alone. Tiles with green over
`clip` x the brighter master's 99.9th percentile are dropped; kept by cross-power signal-to-noise at 0.10-0.20.
The engine's `fit_cutoff` (grid floor 0.30 here) on the mean (the null band 0.55-0.70 all angles as control), with a bootstrap and random subsets of 3, 5, 9 tiles.
The master carries the fold's blend and gather on top of the lens, so this is the fold output's band, a bound
from below on the lens's own.
"""
import json
import os
import pathlib
import sys

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bandlib as bl  # noqa: E402

out, de, do = sys.argv[1:4]
clipf = float(sys.argv[4]) if len(sys.argv) > 4 else 0.9
A = tifffile.memmap(os.path.join(de, 'master.tiff'))
B = tifffile.memmap(os.path.join(do, 'master.tiff'))
h, w = A.shape[:2]
S = bl.TILE
top = max(float(np.percentile(np.asarray(A[::8, ::8, 1]), 99.9)), float(np.percentile(np.asarray(B[::8, ::8, 1]), 99.9)))
ALL = bl.BIN < bl.BINS
rows = []
for y in range(0, h - S + 1, S):
    ga = np.asarray(A[y:y + S, :, 1], np.float64)
    gb = np.asarray(B[y:y + S, :, 1], np.float64)
    for x in range(0, w - S + 1, S):
        a, b = ga[:, x:x + S], gb[:, x:x + S]
        if max(a.max(), b.max()) > clipf * top or a.mean() < 0.004:
            continue
        fa = np.fft.fft2((a - a.mean()) * bl.WINDOW)
        fb = np.fft.fft2((b - b.mean()) * bl.WINDOW)
        c = np.real(fa * np.conj(fb))
        pa, pb = np.abs(fa) ** 2, np.abs(fb) ** 2
        res = []
        for m in (ALL, bl.AXIS):
            n = np.maximum(np.bincount(bl.BIN[m], minlength=bl.BINS + 1)[:bl.BINS], 1)
            res.append([np.bincount(bl.BIN[m], weights=v[m], minlength=bl.BINS + 1)[:bl.BINS] / n
                        for v in (c, pa, pb)])
        rows.append(res)
X = np.array(rows)  # tiles, (all, axis), (cross, a, b), bins
sel = slice(10, 20)
noise_sel = (0.5 * (X[:, 0, 1, sel] + X[:, 0, 2, sel]) - X[:, 0, 0, sel]).mean(-1)
snr_sel = X[:, 0, 0, sel].mean(-1) / np.maximum(noise_sel, 1e-30)
rng = np.random.default_rng(11)
rep = {'tiles_lit_unclipped': int(len(X)), 'runs': []}
for thr in (1.0, 4.0, 16.0):
    idx = np.where(snr_sel >= thr)[0]
    if len(idx) < 3:
        continue
    for gi, geom in enumerate(('all-angles', 'axis')):
        cross = X[idx, gi, 0].mean(0)
        noise = 0.5 * (X[idx, gi, 1] + X[idx, gi, 2]).mean(0) - cross
        snr = cross / np.maximum(noise, 1e-30)
        fc, alpha, r = bl.fit_cutoff(cross, floor=0.30)
        cube = bl.cube_root_cutoff(cross, fc)
        boots = [bl.fit_cutoff(X[rng.choice(idx, len(idx)), gi, 0].mean(0), floor=0.30)[0] for _ in range(100)]
        subs = {}
        for k in (3, 5, 9):
            if len(idx) >= 2 * k:
                v = [bl.fit_cutoff(X[rng.choice(idx, k, replace=False), gi, 0].mean(0), floor=0.30)[0]
                     for _ in range(100)]
                subs[k] = [float(np.percentile(v, q)) for q in (10, 50, 90)]
        row = {'selection_snr_min': thr, 'geometry': geom, 'tiles': int(len(idx)), 'fit_fc': fc, 'alpha': alpha,
               'cube_root': cube, 'boot_p10_p50_p90': [float(np.percentile(boots, q)) for q in (10, 50, 90)],
               'subsets_p10_p50_p90': subs,
               'snr': {('%.3f' % c): round(float(s), 4) for c, s in zip(bl.CENTRES, snr) if 0.30 < c < 0.50},
               'null_snr_0.55_0.70': float(cross[55:70].mean() / max(noise[55:70].mean(), 1e-30))}
        rep['runs'].append(row)
        s = row['snr']
        print('thr %4.1f %-10s tiles %4d fit %.3f alpha %.2f cube %s boot %s subsets %s snr .395 %.3f .425 %.3f '
              '.455 %.3f .485 %.3f null %.3f' % (thr, geom, len(idx), fc, alpha, None if cube is None else round(cube, 3),
                                       [round(v, 3) for v in row['boot_p10_p50_p90']],
                                       {k: [round(z, 3) for z in v] for k, v in subs.items()},
                                       s['0.395'], s['0.425'], s['0.455'], s['0.485'], row['null_snr_0.55_0.70']), flush=True)
json.dump(rep, open(out, 'w'), indent=1)
