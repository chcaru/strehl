"""The plate made in the program against the trial's plain plate (both 16-bit, the owner's Print preset).
Framing: the shift between the two on 24 tiles of the animal, by phase correlation with a parabola. Pixels: how far the
codes differ, on the animal and away from it."""
import json
import sys

import numpy as np
import tifffile

from common import *  # noqa: F403


def shift(a, b):
    a, b = a - a.mean(), b - b.mean()
    win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    f = np.fft.rfft2(a * win) * np.conj(np.fft.rfft2(b * win))
    c = np.fft.irfft2(f / (np.abs(f) + 1e-9 * np.abs(f).max()), a.shape)
    y, x = np.unravel_index(c.argmax(), c.shape)
    def sub(m, z, p):
        d = m - 2 * z + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    h, w = c.shape
    dy = y + sub(c[y - 1, x], c[y, x], c[(y + 1) % h, x])
    dx = x + sub(c[y, x - 1], c[y, x], c[y, (x + 1) % w])
    return (dy - h if dy > h / 2 else dy), (dx - w if dx > w / 2 else dx)


for n in sys.argv[1:] or RUN:
    a = tifffile.imread(W / 'plates' / (n + '-16bit.tif'))
    b = tifffile.imread(TRIAL / 'plates' / (n + '-plain-16bit.tif'))
    res = {'sizes': [list(a.shape), list(b.shape)]}
    if a.shape == b.shape:
        ga, gb = a[..., 1].astype(np.float32), b[..., 1].astype(np.float32)
        T, tiles = 512, []
        for y in range(0, a.shape[0] - T, T):
            for x in range(0, a.shape[1] - T, T):
                if ga[y:y + T, x:x + T].mean() > 3000:
                    tiles.append((ga[y:y + T, x:x + T].std(), y, x))
        s = np.array([shift(ga[y:y + T, x:x + T], gb[y:y + T, x:x + T]) for _, y, x in sorted(tiles)[-24:]])
        d = np.abs(a.astype(np.int32) - b.astype(np.int32)).max(2)
        lit = np.maximum(a.max(2), b.max(2)) > 0
        res.update({'shift px, median (down, across)': [round(float(v), 4) for v in np.median(s, 0)], 'shift px, largest': round(float(np.abs(s).max()), 4),
                    'pixels equal, %': round(100 * float((d == 0).mean()), 3), 'of the lit pixels, %': round(100 * float((d[lit] == 0).mean()), 3),
                    'difference in 16-bit codes, lit: median, 99 %, largest': [float(np.median(d[lit])), float(np.percentile(d[lit], 99)), int(d.max())],
                    'lit in one only': int(((a.max(2) > 0) != (b.max(2) > 0)).sum())})
        y, x = np.unravel_index(d.argmax(), d.shape)
        res['largest at (x, y)'] = [int(x), int(y), a[y, x].tolist(), b[y, x].tolist()]
    out = json.loads((W / 'result.json').read_text())
    out['against ' + n] = res
    (W / 'result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    say('against', n, json.dumps(res))
