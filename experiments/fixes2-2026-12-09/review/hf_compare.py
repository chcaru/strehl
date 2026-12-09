"""Review lane (fix2-review-2026-12-09): what the optical restoration adds on E1 arm B (0.4 s base,
restoration measured at the x4 ceiling under STREHL_RESTORE_CLIP=step) against arm A (the same scene
with 1/10 s as the base, restoration measured at the base's range), per 256 px tile of the linear
masters' green.

  python hf_compare.py <out dir>   (expects e1a-main, e1b-main, e1a-off, e1b-off under it)

Contrast power (green / the tile's mean, Hann window) in 0.20-0.30, 0.30-0.40 and 0.40-0.50 cycles/px;
restoration gain = restored / unrestored power of the same arm (registration-free: one master against
the same capture's master with STREHL_OPTICAL_RESTORE=off). Tiles grouped by the unrestored arm A's
power at 0.20-0.30 (in focus: top third). B against A: power of B's master over A's master in the same
tile (contrast units, so exposure-free for signal; registration-free).
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

out = pathlib.Path(sys.argv[1])
T = 256
BANDS = [(0.20, 0.30), (0.30, 0.40), (0.40, 0.50)]


def green(tag):
    a = tifffile.imread(out / tag / 'master.tiff')
    g = np.ascontiguousarray(a[..., 1], dtype=np.float64)
    del a
    return g


fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
win = np.outer(np.hanning(T), np.hanning(T))
masks = [(fr >= lo) & (fr < hi) for lo, hi in BANDS]


def tile_power(g):
    h, w = g.shape
    rows = []
    for y in range(0, h - T + 1, T):
        for x in range(0, w - T + 1, T):
            t = g[y:y + T, x:x + T]
            m = t.mean()
            if not np.isfinite(m) or m <= 0:
                rows.append([np.nan] * (len(BANDS) + 1))
                continue
            c = (t / m - 1.0) * win
            p = np.abs(np.fft.fft2(c)) ** 2
            rows.append([m] + [float(p[k].mean()) for k in masks])
    return np.array(rows)


P = {tag: tile_power(green(tag)) for tag in ('e1a-off', 'e1a-main', 'e1b-off', 'e1b-main')}
ok = np.all([np.isfinite(v).all(axis=1) for v in P.values()], axis=0)
sharp = P['e1a-off'][:, 1]
q = np.nanquantile(sharp[ok], [1 / 3, 2 / 3])
groups = {'all': ok, 'in focus (top third)': ok & (sharp >= q[1]), 'defocused (bottom third)': ok & (sharp < q[0])}
level = P['e1b-off'][:, 0] / P['e1a-off'][:, 0]
res = {'tiles': int(ok.sum()), 'B/A level median': float(np.nanmedian(level[ok])), 'groups': {}}
for name, sel in groups.items():
    g = {}
    for j, (lo, hi) in enumerate(BANDS):
        k = j + 1
        g[f'{lo:.2f}-{hi:.2f}'] = {
            'gain A (main/off)': float(np.median(P['e1a-main'][sel, k] / P['e1a-off'][sel, k])),
            'gain B (main/off)': float(np.median(P['e1b-main'][sel, k] / P['e1b-off'][sel, k])),
            'B/A unrestored': float(np.median(P['e1b-off'][sel, k] / P['e1a-off'][sel, k])),
            'B/A restored': float(np.median(P['e1b-main'][sel, k] / P['e1a-main'][sel, k])),
        }
    res['groups'][name] = {'n': int(sel.sum()), 'bands': g}
print(json.dumps(res, indent=1))
