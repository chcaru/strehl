"""Where the px at or under 0 that the rule adds are, and whether they can be seen.

    python -B zeros.py <tag> <default master> <rule master> <default avif> <rule avif>          about 3 GB

A px counts when any colour of the master is 0 or less. New: so in the rule's, not in the default's. Seen: the finished export's light at that px is under a third
of the median light of the 5 x 5 round it and that median is over 0.1 nits (a dark dot on lit ground). The same for the px the rule clears.
"""
import pathlib
import sys

import cv2
import imagecodecs
import numpy as np
import tifffile

m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
p = np.power(np.arange(1024) / 1023, 1 / m2)
LUT = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
tag, f0, f1, e0, e1 = sys.argv[1:]
z0, z1 = ((np.asarray(tifffile.memmap(f, mode='r')[..., :3]) <= 0).any(-1) for f in (f0, f1))
out = []
for f in (e0, e1):
    a = imagecodecs.avif_decode(pathlib.Path(f).read_bytes())
    y = .2627 * LUT[a[..., 0]] + .678 * LUT[a[..., 1]] + .0593 * LUT[a[..., 2]]
    out.append((y == 0, (cv2.medianBlur(y, 5) > .1) & (y < cv2.medianBlur(y, 5) / 3), (a == 0).any(-1) & (y > .1)))
for n, k, arm in (('new with the rule', z1 & ~z0, 1), ('gone with the rule', z0 & ~z1, 0), ('all, default', z0, 0), ('all, rule', z1, 1)):
    b, dot, col = out[arm]
    c = cv2.boxFilter(k.astype(np.float32), -1, (400, 400), normalize=False)
    j = np.unravel_index(c.argmax(), c.shape)
    d = cv2.boxFilter((k & dot).astype(np.float32), -1, (400, 400), normalize=False)
    i = np.unravel_index(d.argmax(), d.shape)
    print('%s, %s: %d px; on exactly black in the export %.1f %%; dark dots on lit places %d; lit px with one colour at 0 %d; most in a 400 px window: %d round %d,%d; most dots %d round %d,%d' % (
        tag, n, k.sum(), 100 * b[k].mean(), (k & dot).sum(), (k & col).sum(), c[j], j[1], j[0], d[i], i[1], i[0]), flush=True)
