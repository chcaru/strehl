"""qf-clidevelop, Part 2A: the heal's change and the violet place in numbers, at native and Web size.

    python -I vnum.py        (run from the lane's scratch folder; paths below are relative to it)

Per size: the pixels the heal changed (any channel, in nits), inside the heal's oval (radius 7 x 8 px plus one,
scaled) and outside it (the encoder's ripple); the mean luminance inside the oval and in a 3 px ring outside it,
today and healed; and the violet pixels near the place (blue and red both above 2 nits, green under 0.8 of the
lesser; BT.2020 nits).
"""
import pathlib
import sys

import imagecodecs
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pairs_lib import LUMA_2020, nits  # noqa: E402


def load(p, box):
    a = imagecodecs.avif_decode(pathlib.Path(p).read_bytes())
    x0, y0, s = box
    return nits(a[y0:y0 + s, x0:x0 + s, :3])


for tag, A, B, box, sc in [('hdr', 'acc/ggs-cli-HDR.avif', 'p2/ggs-heal-d-HDR.avif', (4240, 4603, 160), 1.0),
                           ('web', 'acc/ggs-cli-Web.avif', 'p2/ggs-heal-d-Web.avif', (1125, 1222, 64), 2546 / 9504)]:
    a, b = load(A, box), load(B, box)
    yy, xx = np.mgrid[box[1]:box[1] + box[2], box[0]:box[0] + box[2]] + 0.5
    cx, cy = 4319.5 * sc, 4683.5 * sc
    inside = ((xx - cx) / (7 * sc + 1)) ** 2 + ((yy - cy) / (8 * sc + 1)) ** 2 <= 1
    ring = (((xx - cx) / (7 * sc + 4)) ** 2 + ((yy - cy) / (8 * sc + 4)) ** 2 <= 1) & ~inside
    la, lb = a @ LUMA_2020, b @ LUMA_2020
    d = np.abs(a - b).max(2)
    for n, m in (('inside', inside), ('outside', ~inside)):
        print(tag, n, 'px', int(m.sum()), 'max %.2f' % d[m].max(), 'p99 %.3f' % np.percentile(d[m], 99),
              'over 5 nits', int((d[m] > 5).sum()), 'luma today %.1f healed %.1f' % (la[m].mean(), lb[m].mean()))
    print(tag, 'ring 3 px outside: luma today %.1f healed %.1f' % (la[ring].mean(), lb[ring].mean()))
    near = 12 * sc + 3
    for n, x in (('today', a), ('healed', b)):
        r, g, bl = x[..., 0], x[..., 1], x[..., 2]
        v = (g < 0.8 * np.minimum(r, bl)) & (np.minimum(r, bl) > 2)
        close = v & (np.abs(xx - 0.5 - 4318 * sc) < near) & (np.abs(yy - 0.5 - 4682 * sc) < near)
        print(tag, n, 'violet pixels in crop', int(v.sum()), 'near the place', int(close.sum()))
