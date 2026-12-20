"""Review of qf-clidevelop Part 2B: does the collar's number depend on where the outline is drawn, and how
much of the light at 3/8/16 px is faint subject (hair under the lane's outline) rather than keyed ground?

    python -I collar-review.py <master.tiff> <pedestal> <threshold> <out.json> <name>=<export.avif> [...]

The lane's collar.py draws the outline at master luma (BT.709) - pedestal > 4 x threshold. Here the same
measure is repeated with the outline at k = 1, 2 and 4 thresholds (k = 1 is the key's own threshold). For each
k and each arm: mean nits on open ground at 2.5-3.5, 7.5-8.5 and 15.5-16.5 px from that outline, and the far
ground (96 px or more). For k = 4 only: the share of the 8 px band whose master luma is above the key's own
threshold (pedestal + 1 x threshold: light the key treats as subject, so faint hair or the subject's own soft
edge, not ground), and the mean nits of the arms on those pixels and on the rest of the band.
Read-only inputs; under about 3 GB.
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / 'qf-clidevelop' / 'scripts'))
from pairs_lib import LUMA_2020, nits  # noqa: E402

BAND, TILE, PAD = 512, 1024, 128
master, ped, thr, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), pathlib.Path(sys.argv[4])
arms = [a.split('=', 1) for a in sys.argv[5:]]
m = tifffile.memmap(master)
h, w = m.shape[:2]
luma = np.empty((h, w), np.float32)
for y0 in range(0, h, BAND):
    luma[y0:y0 + BAND] = np.asarray(m[y0:y0 + BAND, :, :3], np.float32) @ np.array([0.2126, 0.7152, 0.0722],
                                                                                    np.float32) - ped
del m


def geometry(k):
    subject = luma > k * thr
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
    bands = {'3px': (2.5, 3.5), '8px': (7.5, 8.5), '16px': (15.5, 16.5), 'far': (96, 1e9)}
    return {b: open_ground & (dist >= lo) & (dist < hi) for b, (lo, hi) in bands.items()}


masks = {k: geometry(k) for k in (1, 2, 4)}
faint = luma > thr  # above the key's own threshold
b8 = masks[4]['8px']
res = {'master': master, 'pedestal': ped, 'threshold': thr,
       'band_pixels': {str(k): {b: int(v.sum()) for b, v in mk.items()} for k, mk in masks.items()},
       'k4_8px_share_above_key_threshold': round(float(faint[b8].mean()), 4), 'arms': {}}
for name, path in arms:
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    assert a.shape[:2] == (h, w), (path, a.shape)
    y = np.empty((h, w), np.float32)
    for y0 in range(0, h, BAND):
        y[y0:y0 + BAND] = nits(a[y0:y0 + BAND, :, :3]) @ LUMA_2020
    del a
    r = {str(k): {b: round(float(y[v].mean()), 4) for b, v in mk.items()} for k, mk in masks.items()}
    r['k4_8px_above_key_threshold_mean'] = round(float(y[b8 & faint].mean()), 4) if (b8 & faint).any() else None
    r['k4_8px_below_key_threshold_mean'] = round(float(y[b8 & ~faint].mean()), 4)
    res['arms'][name] = r
    print(name, json.dumps(r), flush=True)
    del y
out.write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps({k: v for k, v in res.items() if k != 'arms'}, indent=1))
