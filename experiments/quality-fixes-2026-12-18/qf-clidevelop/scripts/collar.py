"""qf-clidevelop, Part 2B: the ground key's collar in HDR exports, in nits by distance from the outline.

    python -I collar.py <master.tiff> <pedestal> <threshold> <out.json> <name>=<export.avif> [...]

Subject: the master's luma (BT.709) over pedestal + 4 x threshold (the hunt lane qh-code-06's definition).
Distance from the outline: the Euclidean distance to the nearest subject pixel, computed in 1024 px tiles with a
128 px margin (exact up to 128 px; 'far' is 96 px or more). Open ground: non-subject pixels joined to far ground
(enclosed pockets left out). Per export: decoded PQ codes -> nits (BT.2020 luminance), then over open ground the
mean, the 95th percentile and the share of zeros at distance bands from the outline: 3 px (2.5-3.5), 8 px
(7.5-8.5), 16 px (15.5-16.5), and the hunt's 3-6, 6-10, 10-16 px for comparison; far ground as the floor.
Thin structures: subject pixels removed by a binary opening of two steps (setae, hair, membrane edges about 4 px
wide or less); their mean and median nits per export, and against the arm named `today` the share of lit thin
pixels that keep under half their light. Every export must have the master's size (full-size HDR, no crop).
Computed in bands to stay under about 3 GB.
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pairs_lib import LUMA_2020, nits  # noqa: E402

BAND, TILE, PAD = 512, 1024, 128

master, ped, thr, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), pathlib.Path(sys.argv[4])
arms = [a.split('=', 1) for a in sys.argv[5:]]
m = tifffile.memmap(master)
h, w = m.shape[:2]
subject = np.empty((h, w), bool)
for y0 in range(0, h, BAND):
    blk = np.asarray(m[y0:y0 + BAND, :, :3], np.float32)
    subject[y0:y0 + BAND] = blk @ np.array([0.2126, 0.7152, 0.0722], np.float32) - ped > 4 * thr
del m
dist = np.full((h, w), 1e4, np.float32)
for y0 in range(0, h, TILE):
    for x0 in range(0, w, TILE):
        ya, yb, xa, xb = max(y0 - PAD, 0), min(y0 + TILE + PAD, h), max(x0 - PAD, 0), min(x0 + TILE + PAD, w)
        win = subject[ya:yb, xa:xb]
        if win.any():
            d = ndi.distance_transform_edt(~win).astype(np.float32)
            dist[y0:y0 + TILE, x0:x0 + TILE] = d[y0 - ya:y0 - ya + TILE, x0 - xa:x0 - xa + TILE]
dist[subject] = 0
far = (~subject) & (dist >= 96)
lab, _ = ndi.label(~subject)
keep = np.unique(lab[far])
open_ground = np.isin(lab, keep[keep > 0])
del lab
thin = subject & ~ndi.binary_opening(subject, structure=ndi.generate_binary_structure(2, 1), iterations=2)
bands = {'3px': (2.5, 3.5), '8px': (7.5, 8.5), '16px': (15.5, 16.5), '3-6px': (3, 6), '6-10px': (6, 10),
         '10-16px': (10, 16), 'far': (96, 1e9)}
masks = {k: open_ground & (dist >= lo) & (dist < hi) for k, (lo, hi) in bands.items()}
res = {'master': master, 'pedestal': ped, 'threshold': thr, 'size': [w, h],
       'subject_share': round(float(subject.mean()), 5), 'open_ground_share': round(float(open_ground.mean()), 5),
       'band_pixels': {k: int(v.sum()) for k, v in masks.items()}, 'thin_pixels': int(thin.sum()), 'arms': {}}
thin_y = {}
for name, path in arms:
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    assert a.shape[:2] == (h, w), (path, a.shape)
    y = np.empty((h, w), np.float32)
    for y0 in range(0, h, BAND):
        y[y0:y0 + BAND] = nits(a[y0:y0 + BAND, :, :3]) @ LUMA_2020
    del a
    r = {k: {'mean_nits': round(float(y[v].mean()), 4), 'p95_nits': round(float(np.percentile(y[v], 95)), 4),
             'zero_share': round(float((y[v] <= 0).mean()), 4)} for k, v in masks.items()}
    r['thin'] = {'mean_nits': round(float(y[thin].mean()), 4), 'median_nits': round(float(np.median(y[thin])), 4)}
    r['subject'] = {'mean_nits': round(float(y[subject].mean()), 4)}
    res['arms'][name] = r
    thin_y[name] = y[thin]
    del y
    print(name, json.dumps(r), flush=True)
if 'today' in thin_y:
    base = thin_y['today']
    lit = base > 0
    for n, y in thin_y.items():
        if n == 'today':
            continue
        lost = lit & (y < 0.5 * base)
        res['arms'][n]['thin_against_today'] = {
            'lit_thin_pixels': int(lit.sum()),
            'losing_over_half': int(lost.sum()),
            'losing_over_half_share': round(float(lost.sum() / max(lit.sum(), 1)), 5),
            'their_today_mean_nits': round(float(base[lost].mean()), 4) if lost.any() else 0.0,
            'thin_light_ratio': round(float(y[lit].sum() / base[lit].sum()), 5)}
        print(n, 'against today, thin:', json.dumps(res['arms'][n]['thin_against_today']), flush=True)
out.write_text(json.dumps(res, indent=1), encoding='utf-8')
print('written', out)
