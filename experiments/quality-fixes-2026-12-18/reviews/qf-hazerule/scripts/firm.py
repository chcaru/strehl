"""whole.py's blocks again, by how far the reference can be trusted.   python -B firm.py <whole npz> <scan folder>      light

firm: the plane chosen over a small patch (refc) and over a large one (refc6) show the same detail (E under 0.15) and the same light (3 %). loose: E over 0.5 or light over 20 %.
Also: the lane's question whether the reference leans. Where the default and the switch differ in light by over 5 %, who is nearer, for blocks where the switch is the brighter one and for
those where it is the darker one: a reference that leans to one side would favour one of the two only. And every block's best plane against the light of all planes."""
import pathlib
import sys

import cv2
import numpy as np

z = np.load(sys.argv[1])
s = pathlib.Path(sys.argv[2])
H, W, N, PIN = 3168, 4752, 16, 15872.
G = lambda a, q: cv2.GaussianBlur(a, (0, 0), q)  # noqa: E731
band = lambda a: G(a, .7) - G(a, 4)  # noqa: E731
blk = lambda a: a.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
r = np.array(np.load(s / 'refc.npy', mmap_mode='r')[1], np.float32)
q = np.load(s / 'refc6.npy', mmap_mode='r')
q = np.array(q if q.ndim == 2 else q[1], np.float32)
b = band(r)
E = np.sqrt((blk(band(q) - b).astype(np.float64) ** 2).mean(-1)) / np.maximum(np.sqrt((blk(b).astype(np.float64) ** 2).mean(-1)), 1e-9)
dl = np.abs(blk(q).mean(-1) / np.maximum(blk(r).mean(-1), 1e-6) - 1)
t = z['tex']
firm, loose = t & (E < .15) & (dl < .03), t & ((E > .5) | (dl > .2))
e0, e1, l0, l1 = z['e0'], z['e1'], z['l0'], z['l1']
print('textured %d, firm %d, loose %d; of the %d blocks where the default fails (E over 0.5): firm %d, loose %d' % (t.sum(), firm.sum(), loose.sum(), (t & (e0 > .5)).sum(), (firm & (e0 > .5)).sum(), (loose & (e0 > .5)).sum()))
for n, k in (('firm, all', firm), ('firm, default fails', firm & (e0 > .5)), ('firm, default E over 0.3', firm & (e0 > .3)), ('firm, the switch E over 0.3', firm & (e1 > .3)), ('firm, neither: under 60 DN', firm & (z['mR'] * PIN < 60)), ('loose', loose)):
    if k.sum() < 5:
        print('   %-28s %d blocks' % (n, k.sum()))
        continue
    a, c = np.abs(l0[k]), np.abs(l1[k])
    print('   %-28s %6d blocks | E %.3f to %.3f | light off %.1f to %.1f %% | E better by 0.1 %d, worse %d | light better by 5 points %d, worse %d' % (
        n, k.sum(), np.median(e0[k]), np.median(e1[k]), 100 * np.median(a), 100 * np.median(c), (e1[k] - e0[k] < -.1).sum(), (e1[k] - e0[k] > .1).sum(), (c - a < -.05).sum(), (c - a > .05).sum()))
ch = np.log((1 + l1) / np.maximum(1 + l0, 1e-3))
for n, base in (('all textured', t), ('firm', firm)):
    for m, k in (('switch brighter by over 5 %', ch > .05), ('switch darker by over 5 %', ch < -.05)):
        k = k & base
        if k.sum():
            print('   %-12s %-28s %5d blocks: nearer in light %.1f %%, more like it in E %.1f %%; light off %.1f to %.1f %%, E %.3f to %.3f' % (n, m, k.sum(), 100 * (np.abs(l1[k]) < np.abs(l0[k])).mean(), 100 * (e1[k] < e0[k]).mean(),
                  100 * np.median(np.abs(l0[k])), 100 * np.median(np.abs(l1[k])), np.median(e0[k]), np.median(e1[k])))
