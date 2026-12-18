"""Review qf-cutoff: where the steady cutoff's harder restoration lands in the close-up, by tile class.

    python -I master_grain.py <out.json> <unrestored dir> <off dir> <on dir> [black white]

The three renders share frames and alignment (the lane's c-nr-full, c-off-full, c-on-full). Per 128 px tile of the
green plane: the unrestored tile's level and its power at 0.10-0.25 cycles/px. Classes: ground (level under 0.004),
smooth (lit, the lowest 30 % of 0.10-0.25 power among lit tiles), textured (the top 20 %). Per class, per band, the
median over tiles of sqrt(P restored / P unrestored) for off (joint 0.460) and on (green 0.428), and of on over off.
Also, in display codes (one transform, (v - black) / (white - black), sRGB curve, 8 bit), the median per tile of the
standard deviation of green minus its 2 px Gaussian (the grain a viewer sees at native scale) for each render.
"""
import json
import os
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

out, dnr, doff, don = sys.argv[1:5]
black = float(sys.argv[5]) if len(sys.argv) > 5 else 0.00025
white = float(sys.argv[6]) if len(sys.argv) > 6 else 1.1539
S = 128
BANDS = [(0.10, 0.25), (0.25, 0.35), (0.35, 0.43), (0.43, 0.50)]
f = np.hypot(np.fft.fftfreq(S)[:, None], np.fft.fftfreq(S)[None, :])
win = np.outer(np.hanning(S), np.hanning(S))
masks = [(f >= lo) & (f < hi) for lo, hi in BANDS]


def powers(t):
    t = t - t.mean()
    p = np.abs(np.fft.fft2(t * win)) ** 2
    return [float(p[m].mean()) for m in masks]


def srgb(v):
    v = np.clip((v - black) / (white - black), 0, 1)
    return 255 * np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


M = [tifffile.memmap(os.path.join(d, 'master.tiff')) for d in (dnr, doff, don)]
h, w = M[0].shape[:2]
rows = []
for y in range(0, h - S + 1, S):
    band = [np.asarray(m[y:y + S, :, 1], np.float64) for m in M]
    for x in range(0, w - S + 1, S):
        t = [b[:, x:x + S] for b in band]
        lvl = float(t[0].mean())
        if t[0].max() > 0.9 * white:
            continue
        p = [powers(z) for z in t]
        g = []
        for z in t:
            c = srgb(z)
            g.append(float((c - gaussian_filter(c, 2.0)).std()))
        rows.append((lvl, p, g))
lvl = np.array([r[0] for r in rows])
P = np.array([r[1] for r in rows])  # tiles, render, band
G = np.array([r[2] for r in rows])  # tiles, render
lit = lvl >= 0.004
q30, q80 = np.percentile(P[lit, 0, 0], [30, 80])
classes = {'ground': ~lit, 'smooth': lit & (P[:, 0, 0] <= q30), 'textured': lit & (P[:, 0, 0] >= q80)}
rep = {'tiles': int(len(rows)), 'tile_px': S, 'bands': BANDS, 'display': [black, white], 'classes': {}}
for name, m in classes.items():
    r = {'tiles': int(m.sum())}
    for i, (lo, hi) in enumerate(BANDS):
        off = np.sqrt(P[m, 1, i] / P[m, 0, i])
        on = np.sqrt(P[m, 2, i] / P[m, 0, i])
        r['%.2f-%.2f' % (lo, hi)] = {'off': float(np.median(off)), 'on': float(np.median(on)),
                                     'on_over_off': float(np.median(on / off))}
    r['grain_codes_median'] = {'unrestored': float(np.median(G[m, 0])), 'off': float(np.median(G[m, 1])),
                               'on': float(np.median(G[m, 2]))}
    rep['classes'][name] = r
    print(name, json.dumps(r))
json.dump(rep, open(out, 'w'), indent=1)
