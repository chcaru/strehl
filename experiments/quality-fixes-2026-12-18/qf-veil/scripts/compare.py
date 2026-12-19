"""Lane qf-veil: judge an arm's master against today's.

    python -I compare.py <today master> <arm master> <controls.json> <out.json>

controls.json: {"eye": {"x0":700,"x1":760,"y0":4100,"y1":4250},
                "hairs": [{"name":..., "x":..., "y":..., "s":...}, ...],
                "ground": [[x, y, s], ...]}
Readings (MEASURED on the linear masters, BT.709 luminance):
- the eye profile (veil_profile's method) of each master on its own edges, and of the arm on TODAY's edges per row
  (so a moved edge cannot fake a fall);
- per hair window: the band-pass contrast (difference of Gaussians sigma 1 and 4 master px, rms over the window,
  over the window's mean level) and the 99th percentile minus the median of the luminance (a bright hair's ridge
  above its surround), arm over today;
- per ground window: mean, 99th percentile luminance (pure black stays near 0);
- the whole frame: share of pixels whose luminance moves by more than 2 % of the local level and 0.002 absolute, and
  the 4096-px tiles that hold most of them (where to look for a new edge).
"""
import json
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else __file__.rsplit('/', 1)[0])
from veil_profile import DS, Y, profile_master, profile_rows  # noqa: E402

tp, ap, cp, outp = sys.argv[1:5]
ctl = json.load(open(cp))
T, A = tifffile.memmap(tp), tifffile.memmap(ap)


def lum(m, x, y, w, h):
    return np.asarray(m[y:y + h, x:x + w, :3], np.float64) @ Y


res = {'today': tp, 'arm': ap}
e = ctl.get('eye')
if e:
    res['eye_today'] = profile_master(tp, e['x0'], e['x1'], e['y0'], e['y1'], 'today')['excess_over_baseline']
    res['eye_arm_own_edges'] = profile_master(ap, e['x0'], e['x1'], e['y0'], e['y1'], 'arm')['excess_over_baseline']
    # arm on today's edges
    rows_t = [lum(T, e['x0'] - 160, y, e['x1'] - e['x0'] + 190, 1)[0] for y in range(e['y0'], e['y1'])]
    _, edges = profile_rows(rows_t, e['x0'], e['x1'])
    pr = []
    for y, ex in zip(range(e['y0'], e['y1']), edges):
        row = lum(A, ex - 160, y, 200, 1)[0]
        base = row[10:60].mean()
        pr.append(row[160 + np.arange(-150, 21)] / base)
    med = np.median(np.array(pr), 0)
    D = np.arange(-150, 21)
    res['eye_arm_today_edges'] = {int(d): round(float(med[D == d][0] - 1), 3) for d in DS}


hairs = []
for h in ctl.get('hairs', []):
    x, y, s = h['x'], h['y'], h['s']
    row = {'name': h['name'], 'x': x, 'y': y, 's': s}
    for lab, m in (('today', T), ('arm', A)):
        L = lum(m, x, y, s, s)
        dog = gaussian_filter(L, 1) - gaussian_filter(L, 4)
        row[lab] = dict(bandpass_rms_over_mean=float(dog.std() / L.mean()),
                        ridge=float(np.percentile(L, 99) - np.median(L)), mean=float(L.mean()))
    row['bandpass_ratio'] = row['arm']['bandpass_rms_over_mean'] / row['today']['bandpass_rms_over_mean']
    row['ridge_ratio'] = row['arm']['ridge'] / row['today']['ridge']
    hairs.append(row)
res['hairs'] = hairs

ground = []
for x, y, s in ctl.get('ground', []):
    g = {'xy': [x, y], 's': s}
    for lab, m in (('today', T), ('arm', A)):
        L = lum(m, x, y, s, s)
        g[lab] = [float(L.mean()), float(np.percentile(L, 99))]
    ground.append(g)
res['ground'] = ground

H, W = T.shape[:2]
moved, tiles = 0, []
for y in range(0, H, 512):
    lt = np.asarray(T[y:y + 512, :, :3], np.float64) @ Y
    la = np.asarray(A[y:y + 512, :, :3], np.float64) @ Y
    loc = gaussian_filter(lt, 8)
    m = (np.abs(la - lt) > np.maximum(0.02 * loc, 0.002))
    moved += int(m.sum())
    for x in range(0, W, 512):
        n = int(m[:, x:x + 512].sum())
        if n:
            tiles.append((n, x, y))
res['moved_share'] = moved / (H * W)
res['moved_tiles_top'] = sorted(tiles, reverse=True)[:12]
json.dump(res, open(outp, 'w'), indent=1)
if e:
    print('eye today', res['eye_today'])
    print('eye arm (own edges)', res['eye_arm_own_edges'])
    print('eye arm (today edges)', res['eye_arm_today_edges'])
for h in hairs:
    print('hair', h['name'], 'bandpass x%.3f ridge x%.3f' % (h['bandpass_ratio'], h['ridge_ratio']))
for g in ground:
    print('ground', g['xy'], 'today', [round(v, 5) for v in g['today']], 'arm', [round(v, 5) for v in g['arm']])
print('moved share %.5f' % res['moved_share'], 'top tiles', res['moved_tiles_top'][:6])
