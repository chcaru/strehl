"""Lane p4a, P4 step 6: red and green plane shifts between two renders' linear masters.

  python measure-red.py <master A.tiff> <master B.tiff> [<out.json>]

On the 40 tiles of 256 px with the most green structure in A (inside 512 px of the edges, no value over 0.7 of
white), registers B's red onto A's red and B's green onto A's green (mean removed, Hann window, cross-correlation
peak refined to 1/100 px: skimage phase_cross_correlation, normalization None, as the round's instruments).
Prints the rms and mean of each, and of red's shift less green's per tile: the displacement of red that is not the
plane's. Shifts are (x, y) px registering B onto A.
Control: A against itself reads 0 (run it with A twice).
"""
import json
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

T = 256
a = tifffile.memmap(sys.argv[1])
b = tifffile.memmap(sys.argv[2])
H, W = a.shape[:2]
g = np.asarray(a[::4, ::4, 1], np.float32)
cand = []
for y in range(512, H - 512 - T, T):
    for x in range(512, W - 512 - T, T):
        t = np.asarray(a[y:y + T, x:x + T, 1], np.float32)
        if t.max() > 0.7:
            continue
        e = float((np.diff(t, axis=0) ** 2).mean() + (np.diff(t, axis=1) ** 2).mean())
        cand.append((e, y, x))
cand.sort(reverse=True)
tiles = [(y, x) for _, y, x in cand[:40]]
w = np.hanning(T)[:, None] * np.hanning(T)[None, :]


def shift(p, q):
    s, _, _ = phase_cross_correlation((p - p.mean()) * w, (q - q.mean()) * w, upsample_factor=100, normalization=None)
    return [float(s[1]), float(s[0])]


rows = []
for y, x in tiles:
    ta = np.asarray(a[y:y + T, x:x + T, :3], np.float64)
    tb = np.asarray(b[y:y + T, x:x + T, :3], np.float64)
    r, gg, bl = shift(ta[..., 0], tb[..., 0]), shift(ta[..., 1], tb[..., 1]), shift(ta[..., 2], tb[..., 2])
    rows.append(dict(y=y, x=x, red=r, green=gg, blue=bl, red_less_green=[r[0] - gg[0], r[1] - gg[1]],
                     blue_less_green=[bl[0] - gg[0], bl[1] - gg[1]]))


def stats(key):
    v = np.array([r[key] for r in rows])
    ok = np.all(np.abs(v) < 3, axis=1)
    v = v[ok]
    return dict(rms=float(np.sqrt((v ** 2).sum(1).mean())), mean=v.mean(0).tolist(), tiles=int(ok.sum()))


out = {k: stats(k) for k in ('red', 'green', 'blue', 'red_less_green', 'blue_less_green')}
for k, v in out.items():
    print('%-16s rms %.3f px  mean (%+.3f, %+.3f)  over %d tiles' % (k, v['rms'], v['mean'][0], v['mean'][1], v['tiles']))
if len(sys.argv) > 3:
    json.dump(dict(a=sys.argv[1], b=sys.argv[2], summary=out, tiles=rows), open(sys.argv[3], 'w'), indent=1)
