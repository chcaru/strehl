"""Lane relief, round 2: is the difference from round 1 the hold and nothing else?

Three full-size SDR renditions at 1.00 of one photograph (16-bit sRGB codes, `gain_map_renditions`, rounded to
8 bits, the owner crops' transform):
- r1: round 1's build (`relief-measure-r2.exe`, a8df7b61f; folder RELIEF_M1, default r2/m1);
- half: this build with the hold over the brighter half, as round 1 (RELIEF_EVIDENCE_HOLD_FROM=0.5; r2/m-half);
- r2: this build as it ships, the brightest quarter (r2/m).
Today (0.00) must be equal in r1 and r2 (the control). Then: half against r1 is what the new field moved (its
look-free matte and the per-edit ease); r2 against half is the hold alone.

  python r1r2.py <tag>
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage as ndi

import rr

tag = sys.argv[1]
M1 = rr.pathlib.Path(os.environ.get('RELIEF_M1', str(rr.SCR / 'm1'))) / tag
MH = rr.pathlib.Path(os.environ.get('RELIEF_MH', str(rr.SCR / 'm-half'))) / tag
W, H = rr.sizes(tag)['full']


def load(folder, name):
    return np.memmap(folder / name, np.uint16, 'r', shape=(H, W, 3))


today = load(rr.M / tag, 'sdr-full-0.00.u16')
today1 = load(M1, 'sdr-full-0.00.u16')
res = {'tag': tag, 'today_r1_vs_r2_max_code16': int(np.abs(np.asarray(today, np.int32) - today1).max())}
t8 = rr.to8(today)
lt = rr.light8(t8)
m = lt > 1e-3
q = np.quantile(lt[m][::5], np.linspace(0, 1, 11))
arms = {'r1': load(M1, 'sdr-full-1.00.u16'), 'half': load(MH, 'sdr-full-1.00.u16'),
        'r2': load(rr.M / tag, 'sdr-full-1.00.u16')}
a8 = {k: rr.to8(v) for k, v in arms.items()}
la = {k: rr.light8(v) for k, v in a8.items()}


def compare(a, b):
    d = np.abs(a8[a].astype(np.int16) - a8[b]).max(-1)
    lr = np.log2(np.maximum(la[a][m], 1e-6) / np.maximum(la[b][m], 1e-6))
    rows = []
    for i in range(10):
        sel = (lt[m] >= q[i]) & (lt[m] <= q[i + 1])
        rows.append([i + 1, round(float(np.median(lr[sel])), 3)])
    win = ndi.uniform_filter(d.astype(np.float32), 200, mode='constant')
    cy, cx = np.unravel_index(np.argmax(win), win.shape)
    ground = ~m & (lt < 0.9e-3)
    return {'codes_subject_mean_p95_p99_max': [round(float(d[m].mean()), 3), float(np.percentile(d[m], 95)),
                                               float(np.percentile(d[m], 99)), int(d[m].max())],
            'pixels_differing': int((d > 0).sum()),
            'ground_pixels_differing': int((d[ground] > 0).sum()),
            'stops_subject_p5_p50_p95': [round(float(np.percentile(lr, p)), 3) for p in (5, 50, 95)],
            'tenths_of_today_median_stops': rows,
            'worst_200px_window_xy_mean_codes': [int(max(0, cx - 100)), int(max(0, cy - 100)),
                                                 round(float(win[cy, cx]), 2)]}


res['half_vs_r1'] = compare('half', 'r1')
res['r2_vs_half'] = compare('r2', 'half')
res['r2_vs_r1'] = compare('r2', 'r1')
x0, y0, _ = res['half_vs_r1']['worst_200px_window_xy_mean_codes']
sl = (slice(y0, y0 + 200), slice(x0, x0 + 200))
diff = np.clip(np.abs(a8['half'][sl].astype(int) - a8['r1'][sl]) * 8, 0, 255).astype(np.uint8)
res['panel_half_vs_r1_worst'] = str(rr.panel(
    rr.PICS / f'r1r2-{tag}-full-x{x0}-y{y0}-s200-today-r1-r2half-r2-absdiffx8.png',
    [t8[sl], a8['r1'][sl], a8['half'][sl], a8['r2'][sl], diff]))
print(json.dumps(res, indent=1))
(rr.RES / f'r1r2-{tag}.json').write_text(json.dumps(res, indent=1))
