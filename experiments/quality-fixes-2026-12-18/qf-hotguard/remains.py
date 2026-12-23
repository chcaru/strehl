"""What a hot site leaves in the highlight frames, which the correction does not touch.   python remains.py CUT.npz SHORT.npz TELL.json

The real sites of the pass (tell.py). For each: its excess over the median of its eight neighbours in the base frames and in the highlight
frames of either exposure time, medians over the shots whose ring is dim enough to tell (under 300 DN). The frames of
one time stand in where those of the next longer time are near clipping, so what a site leaves is given against the least light there: the
clip point of the longer time, brought to the shorter by the ratio of the two."""
import json
import sys

import numpy as np

import light

a, b, tell = np.load(sys.argv[1]), np.load(sys.argv[2]), json.load(open(sys.argv[3]))
real = sorted((r['x'], r['y']) for r in tell if r['hot'])
times = [float(a['shutter'][0])] + sorted(set(np.round(b['shutter'], 4).tolist()), reverse=True)


def excess(p, x, y):
    p = p.reshape(-1, 9, 9).astype(np.float32)
    r = np.median(np.stack([p[:, 4 + dy, 4 + dx] for dy, dx in (light.GR if (x + y) % 2 else light.RB)], 1), 1)
    k = r < 300
    return np.median((p[:, 4, 4] - r)[k]) if k.sum() >= 8 else np.nan


rows = []
for x, y in real:
    i, j = (np.flatnonzero((c['x'] == x) & (c['y'] == y))[0] for c in (a, b))
    rows.append([excess(a['p'][:, :, i], x, y)] + [excess(b['p'][np.isclose(b['shutter'], t, atol=.001)][:, :, j], x, y) for t in times[1:]])
r = np.array(rows)
o = np.argsort(-r[:, 0])
print('exposure times', times, 's; real sites', len(real), '; read noise 1.3 DN')
for i in o[:8]:
    print(real[i], ' '.join('%7.1f DN' % v for v in r[i]))
for k, t in enumerate(times):
    clip = .95 * (15360 - 512) * t / times[max(k - 1, 0)]
    print('%.3f s: excess median %.1f, largest %.1f DN; used from %.0f DN on: largest excess %.1f %% of that, next %.1f %%, median %.2f %%' % (
        t, np.nanmedian(r[:, k]), np.nanmax(r[:, k]), clip, 100 * np.nanmax(r[:, k]) / clip, 100 * np.sort(r[:, k])[-2] / clip, 100 * np.nanmedian(r[:, k]) / clip))
