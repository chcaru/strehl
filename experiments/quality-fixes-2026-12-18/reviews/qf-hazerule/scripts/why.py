"""After whole.py: which of the blocks that still fail with the rule are the fold's fault, and which the reference's? Added after the first figures were seen.

    python -B why.py <tag> <scan folder> <whole.py's out folder> [<cube npy> <x> <y> ...]

1 The reference against itself: `refc` (pooled over sigma 2.5) beside `refc6` (sigma 6), E between them per block. Where the two choose
  different light the reference has no firm answer, and a block there says little of either arm. The classes are counted again on firm blocks (under 0.15).
2 By the light next to the block (the most light within 48 half px, over the block's own mean).
3 On the cubes: each master block against EVERY plane, not only the sharpest: E to the reference's plane, and the least E over all planes. A block far
  from every plane is a mixture (haze); one near a plane that is not the sharp one took the wrong plane.
"""
import pathlib
import sys

import cv2
import numpy as np

tag, scan, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
H, W, N = 3168, 4752, 16
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)  # noqa: E731
band = lambda a: G(a, .7) - G(a, 4)  # noqa: E731
blk = lambda a: a.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
rms = lambda a: np.sqrt((blk(a).astype(np.float64) ** 2).mean(-1))  # noqa: E731
z = dict(np.load(out / ('whole-%s.npz' % tag)))
R = np.array(np.load(scan / 'refc.npy', mmap_mode='r')[1], np.float32)
R6 = np.array(np.load(scan / 'refc6.npy', mmap_mode='r')[1], np.float32)
bR = band(R)
own = rms(band(R6) - bR) / np.maximum(rms(bR), 1e-9)
tex, firm = z['tex'], own < .15
near = blk(cv2.dilate(G(R, 1), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (97, 97)))).max(-1) / np.maximum(z['mR'], 1e-6)


def line(n, k):
    if k.sum() < 5:
        return print('   %-44s %d blocks' % (n, k.sum()))
    m = lambda a: np.median(np.abs(z[a][k]))  # noqa: E731
    print('   %-44s %6d blocks | E %.3f to %.3f | after one gain %.3f to %.3f | light off %.1f to %.1f %% | better %d, worse %d' % (
        n, k.sum(), m('e0'), m('e1'), m('g0'), m('g1'), 100 * m('l0'), 100 * m('l1'), (z['e1'] - z['e0'] < -.1)[k].sum(), (z['e1'] - z['e0'] > .1)[k].sum()))


print('%s: firm reference in %d of %d textured blocks' % (tag, (tex & firm).sum(), tex.sum()))
line('firm, all', tex & firm)
line('firm, the default fails', tex & firm & (z['e0'] > .5))
line('firm, the rule fails', tex & firm & (z['e1'] > .5))
line('not firm, the default fails', tex & ~firm & (z['e0'] > .5))
line('not firm, the rule fails', tex & ~firm & (z['e1'] > .5))
for lo, hi in ((0, 3), (3, 10), (10, 30), (30, 1e9)):
    line('firm, light near it %g to %g times' % (lo, hi), tex & firm & (near >= lo) & (near < hi))
    line('   of these the default fails', tex & firm & (near >= lo) & (near < hi) & (z['e0'] > .5))
    line('   of these the rule fails', tex & firm & (near >= lo) & (near < hi) & (z['e1'] > .5))
k = tex & firm & (z['e1'] > .5)
c = cv2.boxFilter(k.astype(np.float32), -1, (12, 12), normalize=False)
o = []
for _ in range(10):
    j = np.unravel_index(c.argmax(), c.shape)
    o.append('%d,%d (%d)' % (j[1] * 32, j[0] * 32, c[j]))
    c[max(j[0] - 12, 0):j[0] + 12, max(j[1] - 12, 0):j[1] + 12] = -1
print('   where firm blocks still fail with the rule, 384 px windows, middle x,y (blocks): ' + '; '.join(o))
if len(sys.argv) > 4:
    import tifffile
    L = [np.asarray(tifffile.memmap('C:/strehl-scratch/impl/qf-hazerule/runs/%s-%s/master.tiff' % (a, tag), mode='r')[..., :3]) for a in ('u', 'on')]
    for f, x, y in zip(*[iter(sys.argv[4:])] * 3):
        q = np.load(f, mmap_mode='r')
        x0, y0 = max(int(x) // 2 - 90, 0), max(int(y) // 2 - 90, 0)
        h, w = q.shape[2:]
        g = np.array(q[:, 1], np.float32)
        b = np.stack([band(p) for p in g])
        ms = [band(v[2 * y0:2 * (y0 + h), 2 * x0:2 * (x0 + w)].astype(np.float32).reshape(h, 2, w, 2, 3).mean((1, 3)) @ z['A']) for v in L]
        rows = []
        for by in range((y0 + 23) // 16, (y0 + h - 8) // 16):
            for bx in range((x0 + 23) // 16, (x0 + w - 8) // 16):
                s = np.s_[by * 16 - y0:by * 16 - y0 + 16, bx * 16 - x0:bx * 16 - x0 + 16]
                if not tex[by, bx] or not firm[by, bx] or by * 16 < y0 or bx * 16 < x0:
                    continue
                p = b[(slice(None),) + s]
                r = np.sqrt((p ** 2).mean((1, 2)))
                j = int(np.abs(p - bR[by * 16:by * 16 + 16, bx * 16:bx * 16 + 16]).mean((1, 2)).argmin())
                e = [np.sqrt(((m[s] - p) ** 2).mean((1, 2))) / np.maximum(r[j], 1e-9) for m in ms]
                rows.append((z['e0'][by, bx], z['e1'][by, bx], e[0].min(), e[1].min(), abs(int(e[0].argmin()) - j), abs(int(e[1].argmin()) - j), bx * 32, by * 32))
        r = np.array(rows)
        if not len(r):
            print('   cube %s,%s: no firm block' % (x, y))
            continue
        for n, k in (('the default fails', r[:, 0] > .5), ('the rule fails', r[:, 1] > .5)):
            if k.any():
                print('   cube %s,%s, %d firm blocks, %s in %d: E to the sharp plane %.2f, %.2f; least E to any plane %.2f, %.2f; that plane is off by (median) %.0f, %.0f planes%s' % (
                    x, y, len(r), n, k.sum(), *np.median(r[k], 0)[:6], '; at ' + ' '.join('%d,%d' % (q[6], q[7]) for q in r[k][:5])))
