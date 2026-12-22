"""python halves.py BASE.tiff HALVES_DIR x,y,n [...]
How much of the hairs' fine colour is noise in the finished merge? STREHL_HALVES_DUMP writes two merges of every second
plane each, before restoration and colour smoothing. What the two share is taken as real, what they do not is noise and
their differences of focus and placement, so the noise share is an upper figure. The mean of the
halves carries half the rms of their difference. With and without the 1 px colour smoothing."""
import json
import pathlib
import sys

import numpy as np
import tifffile

from detect import hair, white
from planes import INV, corr, fine, rms, smooth
from rawplane import A7CR

SITES = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 2),                       # merge_cmd.rs BAND_PLANE_OFFSETS: (dx, dy, colour)
         (0, 0, 1), (0, 0, 2), (1, 0, 0), (1, 0, 2), (0, 1, 0), (0, 1, 2), (1, 1, 0), (1, 1, 1)]     # CARRIED_SITES

d = pathlib.Path(sys.argv[2])
j = json.load(open(d / 'halves.json'))
im, w = tifffile.memmap(sys.argv[1], mode='r'), white(sys.argv[1])


def cut(half, x, y, n):
    out = np.zeros((n, n, 3), np.float32)
    for p, (dx, dy, c) in enumerate(SITES):
        a = np.memmap(d / ('%s-%d.f32' % (half, p)), np.float32, 'r', shape=(j['height'], j['width']))
        out[dy::2, dx::2, c] = a[y // 2:(y + n) // 2, x // 2:(x + n) // 2]
    return out


for a in sys.argv[3:]:
    x, y, n = (int(v) for v in a.split(','))
    assert x % 2 == y % 2 == n % 2 == 0
    t = np.nan_to_num(np.asarray(im[y:y + n, x:x + n, :3], np.float32))
    tc, m = t @ A7CR.T.astype(np.float32), hair(t / w)
    m[:12] = m[-12:] = m[:, :12] = m[:, -12:] = False
    e, o = cut('even', x, y, n), cut('odd', x, y, n)
    g = np.array([((e + o)[..., c] * tc[..., c]).sum() / ((e + o)[..., c] ** 2).sum() * 2 for c in range(3)], np.float32)
    for name, f in (('as merged', lambda v: v), ('smoothed 1 px', smooth)):
        A, B, M = (fine(f(v * g) @ INV / w) for v in (e, o, (e + o) / 2))
        nn = rms(A - B, m) / 2
        print('%-16s %-14s fine colour rms %.2f; halves agree %.3f; not shared, for the whole stack, %.2f rms: %.0f %% of its variance' % (
            a, name, rms(M, m), corr(A, B, m), nn, 100 * (nn / rms(M, m)) ** 2))
