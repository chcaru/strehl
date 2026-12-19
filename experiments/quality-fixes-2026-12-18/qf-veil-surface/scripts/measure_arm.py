"""Lane qf-veil-surface (copied from the qf-review-veil review): read an arm's rebuild against today's rebuild (both from coarse_window.py's npz).

    python -I measure_arm.py <npz> <controls.json> <out.json> [scale]

scale: master px per plane px (2 for every master here). controls.json is the lane's format (master px):
{"eye": {...} or null, "hairs": [{name,x,y,s}], "ground": [[x,y,s]], "dark": [{name,x,y,s}]}. Windows outside the
dump's level-0 cut are skipped and reported.
- eye: veil_profile's method at plane scale; arm read on its own edges AND on today's edges; the pronotum side too;
- hairs: band-pass contrast (DoG sigma 1 and 4 master px, rms over the window over its mean) and ridge (p99 - median),
  arm over today (the lane's measure, at plane scale: sigma 0.5 and 2 plane px);
- ground and dark windows: mean and p99 of luminance, arm and today (dark windows: pits and dark bands, where a haze
  would show as a rise of the mean);
- change: share of the cut's pixels moved by more than 2 % of the local level and 0.002 absolute (the lane's rule).
"""
import json
import pathlib
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
from veil_profile import profile_array, profile_rows  # noqa: E402

z = np.load(sys.argv[1])
ctl = json.load(open(sys.argv[2]))
outp = sys.argv[3]
S = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
T, A = z['today'].astype(np.float64), z['arm'].astype(np.float64)
x0, y0, x1, y1 = [int(v) for v in z['cut0']]
res = {'npz': sys.argv[1], 'opt': z['opt'].tolist() if 'opt' in z else None}


def win(a, x, y, s):
    X, Y_, n = int(round(x / S)) - x0, int(round(y / S)) - y0, int(round(s / S))
    if X < 0 or Y_ < 0 or X + n > a.shape[1] or Y_ + n > a.shape[0]:
        return None
    return a[Y_:Y_ + n, X:X + n]


e = ctl.get('eye')
if e and not (y0 <= e['y0'] / S and e['y1'] / S <= y1 and x0 <= e['x0'] / S - 80 and e['x1'] / S + 20 <= x1):
    res['eye'] = 'outside the dump'
    e = None
if e:
    ex0, ex1, ey0, ey1 = int(e['x0'] / S), int(e['x1'] / S), int(e['y0'] / S), int(e['y1'] / S)
    sc = 1 / S
    pt = profile_array(T[ey0 - y0:ey1 - y0], x0, ex0, ex1, 0, ey1 - ey0, 'today rebuild', sc)
    pa = profile_array(A[ey0 - y0:ey1 - y0], x0, ex0, ex1, 0, ey1 - ey0, 'arm rebuild', sc)
    rows = [T[y - y0, ex0 - x0 - 80:ex1 - x0 + 15] for y in range(ey0, ey1)]
    _, edges = profile_rows(rows, ex0, ex1, sc)
    D = np.round(np.arange(-150, 21) * sc).astype(int)
    pr = []
    for y, ed in zip(range(ey0, ey1), edges.astype(int)):
        r = A[y - y0]
        base = r[ed - x0 - 75:ed - x0 - 50].mean()
        pr.append(r[ed - x0 + D] / base)
    med = np.median(np.array(pr), 0)
    Dm = np.arange(-150, 21)
    res['eye_today'] = pt['excess_over_baseline']
    res['eye_arm_own_edges'] = pa['excess_over_baseline']
    res['eye_arm_today_edges'] = {int(dd): round(float(med[Dm == dd][0] - 1), 3)
                                  for dd in (-80, -64, -48, -32, -24, -16, -8, -4, 0, 8)}
    # the bright side: 4..40 master px past today's edge, arm over today (a dark halo would read under 1)
    side = {}
    for dd in (4, 8, 16, 24, 32, 40):
        ratios = []
        for y, ed in zip(range(ey0, ey1), edges.astype(int)):
            c = ed - x0 + int(round(dd * sc))
            if c < A.shape[1]:
                ratios.append(A[y - y0, c] / T[y - y0, c])
        side[dd] = round(float(np.median(ratios)), 3)
    res['bright_side_arm_over_today'] = side


def measure(Lw):
    dog = gaussian_filter(Lw, 1 / S) - gaussian_filter(Lw, 4 / S)
    return dog.std() / Lw.mean(), np.percentile(Lw, 99) - np.median(Lw)


res['hairs'] = []
for h in ctl.get('hairs', []):
    t, a = win(T, h['x'], h['y'], h['s']), win(A, h['x'], h['y'], h['s'])
    if t is None:
        res['hairs'].append({'name': h['name'], 'skipped': 'outside the dump'})
        continue
    bt, rt = measure(t)
    ba, ra = measure(a)
    res['hairs'].append({'name': h['name'], 'bandpass_ratio': round(ba / bt, 3), 'ridge_ratio': round(ra / rt, 3)})
for key in ('ground', 'dark'):
    out = []
    for g in ctl.get(key, []):
        x, y, s = (g['x'], g['y'], g['s']) if isinstance(g, dict) else g
        t, a = win(T, x, y, s), win(A, x, y, s)
        if t is None:
            out.append({'at': [x, y, s], 'skipped': 'outside the dump'})
            continue
        out.append({'at': [x, y, s], 'today_mean_p99': [float(t.mean()), float(np.percentile(t, 99))],
                    'arm_mean_p99': [float(a.mean()), float(np.percentile(a, 99))],
                    'mean_ratio': round(float(a.mean() / t.mean()), 3)})
    res[key] = out
loc = uniform_filter(np.abs(T), 9)
moved = (np.abs(A - T) > 0.02 * np.maximum(loc, 1e-9)) & (np.abs(A - T) > 0.002 * max(T.max(), 1e-9))
res['moved_share'] = round(float(moved.mean()), 4)
json.dump(res, open(outp, 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ('npz',)}, indent=None))
