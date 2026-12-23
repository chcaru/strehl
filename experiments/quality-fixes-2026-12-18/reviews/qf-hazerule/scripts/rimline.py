"""The dark line round bright things against the raws: how much of it is really there?

    python -B rimline.py <tag> <default master> <rule master> <scan folder> <whole.py's npz>         about 4 GB

Outlines of the captured sharp plane's bright parts (over 0.13 of the pin, 40 to 15000 half px, smoothed by 0.7). From each outline px outwards, 0 to 6 half px: a DIP
is a least value within 5 half px that lies 15 % and 50 DN under what follows in the next 3. Counted on the raws, the default and the rule, on the same px; and
the px where an arm dips and the raws do not (a false line), and where the raws dip and the arm does not (a real gap filled). Fails if: the raws' reference changes
plane at the outline (its own false dip), so only px where the plane number is steady along the ray count (spread 3 or less).
Made fault: the default with a ring of 1.5 half px darkened by 30 % round every part must raise the false count.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

tag, f0, f1, scan, npz = sys.argv[1:]
A = np.load(npz)['A']
R = np.array(np.load(pathlib.Path(scan) / 'refc.npy', mmap_mode='r')[1], np.float32)
idx = np.load(pathlib.Path(scan) / 'cidx.npy').astype(np.float32)
L = [np.asarray(tifffile.memmap(f, mode='r')[..., :3]).reshape(3168, 2, 4752, 2, 3).mean((1, 3), dtype=np.float32) @ A for f in (f0, f1)]
m = cv2.GaussianBlur(R, (0, 0), .7) > .13
n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
k = (st[:, 4] >= 40) & (st[:, 4] < 15000)
k[0] = 0
q = ndi.binary_fill_holes(k[lab])
d = cv2.distanceTransform((~q).astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 5)
g = cv2.GaussianBlur(d, (0, 0), 1)
gy, gx = np.gradient(g)
s = np.hypot(gx, gy) + 1e-6
ys, xs = np.nonzero((d > 0) & (d < 1.2))
t = np.arange(0, 8.01, .5)
ray = lambda v, o=1: np.stack([cv2.remap(v, (xs + u * (gx / s)[ys, xs]).astype(np.float32)[None], (ys + u * (gy / s)[ys, xs]).astype(np.float32)[None], cv2.INTER_LINEAR if o else cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)[0] for u in t], 1)  # noqa: E731
i = ray(idx, 0)
ok = i.max(1) - i.min(1) <= 3


def dip(p):
    o = np.zeros(len(p), bool)
    for j in range(1, 11):
        f = p[:, j + 1:j + 7].max(1)
        o |= (p[:, j] <= p[:, :j + 1].min(1) + 1e-9) & (f > 1.15 * p[:, j]) & (f > p[:, j] + 50 / 15872)
    return o


r = dip(ray(R))
ring = np.where((d > .5) & (d < 2), .7, 1).astype(np.float32)
print('%s: %d outline px, plane steady along the ray at %d; the raws dip at %.1f %%' % (tag, len(ys), ok.sum(), 100 * r[ok].mean()))
for n, v in (('default', L[0]), ('rule', L[1]), ('made fault', L[0] * ring)):
    a = dip(ray(v))
    print('   %-10s dips %.1f %%; false line %.2f %%; real gap filled %.2f %%' % (n, 100 * a[ok].mean(), 100 * (a & ~r)[ok].mean(), 100 * (r & ~a)[ok].mean()))
