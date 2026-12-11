"""Lane p4b, bar 6: native crops of two linear masters under one display transform.

  python crops.py <default master> <exact master> <out prefix> [N=384] [count=3]

Crops of N x N pixels, no resampling, at the `count` tiles of the default master with the most fine detail over level
(the 99.9th-percentile cut as masters2.py); one transform for both: each channel times the same gain (the default
master's 99.5th percentile of luma to 0.9), clipped, then the sRGB curve, 8 bits. Writes <prefix>-<i>-default.png,
<prefix>-<i>-exact.png and <prefix>-crops.json (origins [x, y], size).
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def main(a_p, b_p, prefix, n=384, count=3):
    n, count = int(n), int(count)
    a = tifffile.imread(a_p).astype(np.float32)[..., :3]
    b = tifffile.imread(b_p).astype(np.float32)[..., :3]
    lum = a.mean(2)
    gain = 0.9 / np.percentile(lum, 99.5)
    top = np.percentile(lum, 99.9)
    h, w = lum.shape
    cand = []
    for y in range(64, h - n - 64, n // 2):
        for x in range(64, w - n - 64, n // 2):
            t = lum[y:y + n, x:x + n]
            lvl = float(t.mean())
            if not (0.05 * top <= lvl <= 0.6 * top):
                continue
            hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
            cand.append(((hp ** 2).mean() / lvl, y, x))
    cand.sort(reverse=True)
    chosen = []
    for _, y, x in cand:
        if all(abs(y - cy) >= n or abs(x - cx) >= n for cy, cx in chosen):
            chosen.append((y, x))
        if len(chosen) == count:
            break
    for i, (y, x) in enumerate(chosen):
        for name, img in (('default', a), ('exact', b)):
            c = (srgb(img[y:y + n, x:x + n] * gain) * 255 + 0.5).astype(np.uint8)
            Image.fromarray(c).save('%s-%d-%s.png' % (prefix, i, name))
    json.dump({'size': n, 'origins_xy': [[x, y] for y, x in chosen], 'gain': float(gain),
               'transform': 'linear x gain, clip 0-1, sRGB curve, 8 bit; no resampling'},
              open(prefix + '-crops.json', 'w'), indent=1)
    print(prefix, 'origins [x, y]', [[x, y] for y, x in chosen])


if __name__ == '__main__':
    main(*sys.argv[1:])
