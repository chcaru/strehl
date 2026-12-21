"""Review qf-smallfixes, Q63: the core of a change between two linear masters (pixels changed by at least <thr>).

    python -I q63core.py <base master> <head master> <out prefix> <thr>

Prints the count, the bbox, and over those pixels each master's mean R, G, B, the green share G / max(R, B) and
the hue angle (degrees, from the RGB of the linear master); writes <prefix>-base.png and <prefix>-head.png, a
native 128 px crop round the core, identical display transform (divided by the larger 99.5th percentile, clip 1,
sRGB), and a 4x nearest-neighbour enlargement of each for reading.
"""
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def hue(px):
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    return np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360


a = tifffile.memmap(sys.argv[1], mode='r')
b = tifffile.memmap(sys.argv[2], mode='r')
prefix, thr = sys.argv[3], float(sys.argv[4])
d = np.abs(np.asarray(a, np.float32) - np.asarray(b, np.float32)).max(axis=2)
ys, xs = np.nonzero(d >= thr)
print('pixels changed by >= %g: %d; bbox x %d..%d y %d..%d' % (thr, len(ys), xs.min(), xs.max(), ys.min(), ys.max()))
for name, m in (('base', a), ('head', b)):
    px = np.asarray(m[ys, xs], np.float64)
    share = px[:, 1] / np.maximum(np.maximum(px[:, 0], px[:, 2]), 1e-12)
    h = hue(px)
    print('%s mean RGB %.4f %.4f %.4f; green share median %.3f (p10 %.3f, p90 %.3f); hue median %.1f deg' % (
        name, *px.mean(axis=0), np.median(share), np.percentile(share, 10), np.percentile(share, 90), np.median(h)))
cy, cx = int(np.median(ys)), int(np.median(xs))
y0, x0 = max(0, cy - 64), max(0, cx - 64)
ca = np.asarray(a[y0:y0 + 128, x0:x0 + 128], np.float32)
cb = np.asarray(b[y0:y0 + 128, x0:x0 + 128], np.float32)
scale = max(np.percentile(ca, 99.5), np.percentile(cb, 99.5))
if len(sys.argv) > 5:
    # A fixed display divisor (the same on both sides), so that colour inside a bright block shows.
    scale = float(sys.argv[5])
for name, c in (('base', ca), ('head', cb)):
    im = Image.fromarray((srgb(c / scale) * 255 + 0.5).astype(np.uint8))
    im.save('%s-%s.png' % (prefix, name))
    im.resize((512, 512), Image.NEAREST).save('%s-%s-x4.png' % (prefix, name))
print('crop origin x %d y %d size 128 x 128; display / %.4g (larger 99.5th percentile), clip 1, sRGB' % (x0, y0, scale))
