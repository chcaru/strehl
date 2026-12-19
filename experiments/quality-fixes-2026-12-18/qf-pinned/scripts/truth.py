"""qf-pinned: is the white arm nearer the ladder capture (2026-12-06, whose 1/125 s rung pins nothing) than the off
arm, where white changed the export? A reference, not ground truth: another capture of the same subject, framed
about (7, 11) px away, with its own noise, focus steps and its own green speckle at some band edges.

    python -I truth.py <off.npy> <white.npy> <ladder.npy> <out.txt> [ladder luma floor, of reference white]

Per 128 px tile with a change: the ladder's integer shift (+-8 px around (7, 11)) that best matches the off arm's
2 x 2-pooled luma; then, on 16 px blocks where off and white differ by more than 8 codes on average, the colour of
each arm and of the ladder in linear Rec.709 (block means): chroma distance as |log2(R/G)| + |log2(B/G)| to the
ladder's, and the luma ratio. Reports, over those blocks, how often white is nearer the ladder in chroma, and the
medians. Control: the off arm scored against itself reads distance 0; the ladder against itself too.
"""
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from rv import pq_to_rel, M2020_TO_709  # noqa: E402

o, w, l = (np.load(p, mmap_mode='r') for p in sys.argv[1:4])
H, W = o.shape[:2]


def lin(a, x, y, s):
    return pq_to_rel(np.asarray(a[y:y + s, x:x + s])) @ M2020_TO_709.T


def luma(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


rows = []
T, B = 128, 16
for ty in range(0, H - T, T):
    for tx in range(0, W - T, T):
        co = np.asarray(o[ty:ty + T, tx:tx + T]).astype(np.int32)
        cw = np.asarray(w[ty:ty + T, tx:tx + T]).astype(np.int32)
        d = np.abs(cw - co).max(2)
        if d.mean() < 2:
            continue
        lo = lin(o, tx, ty, T)
        lw = lin(w, tx, ty, T)
        ref = luma(lo)
        best = None
        for sy in range(11 - 8, 11 + 9):
            for sx in range(7 - 8, 7 + 9):
                if tx + sx < 0 or ty + sy < 0 or tx + sx + T > W or ty + sy + T > H:
                    continue
                ll = luma(lin(l, tx + sx, ty + sy, T))
                e = np.mean((np.log2(ll + 1e-3) - np.log2(ref + 1e-3)) ** 2)
                if best is None or e < best[0]:
                    best = (e, sx, sy)
        _, sx, sy = best
        ll = lin(l, tx + sx, ty + sy, T)
        for by in range(0, T, B):
            for bx in range(0, T, B):
                if d[by:by + B, bx:bx + B].mean() < 8:
                    continue
                m = [x[by:by + B, bx:bx + B].reshape(-1, 3).mean(0) for x in (lo, lw, ll)]
                if min(v.min() for v in m) <= 1e-4:
                    continue
                ch = [np.log2(v[0] / v[1]) for v in m], [np.log2(v[2] / v[1]) for v in m]
                dist = [abs(ch[0][i] - ch[0][2]) + abs(ch[1][i] - ch[1][2]) for i in (0, 1)]
                lum = [luma(v) for v in m]
                rows.append((tx + bx, ty + by, sx, sy, dist[0], dist[1], lum[0] / lum[2], lum[1] / lum[2], lum[2]))
r = np.array(rows)
np.save(sys.argv[4] + '.npy', r)
LMIN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
r = r[r[:, 8] >= LMIN] if len(r) else r
with open(sys.argv[4], 'w') as f:
    f.write('# blocks of 16 px where white and off differ by > 8 codes on average, ladder luma >= %g of white: %d\n' % (LMIN, len(r)))
    if len(r):
        f.write('white nearer the ladder in chroma: %d of %d (%.1f %%)\n' % ((r[:, 5] < r[:, 4]).sum(), len(r),
                                                                          100 * (r[:, 5] < r[:, 4]).mean()))
        f.write('chroma distance to the ladder, median: off %.3f, white %.3f (log2 units, R/G + B/G)\n' % (
            np.median(r[:, 4]), np.median(r[:, 5])))
        f.write('luma over the ladder, median: off %.3f, white %.3f; p10-p90 off %.3f-%.3f, white %.3f-%.3f\n' % (
            np.median(r[:, 6]), np.median(r[:, 7]), *np.percentile(r[:, 6], [10, 90]),
            *np.percentile(r[:, 7], [10, 90])))
        f.write('# blocks where white is farther from the ladder than off by > 0.3 (x y shift dist_off dist_white)\n')
        worse = r[r[:, 5] - r[:, 4] > 0.3]
        for b in worse[np.argsort(-(worse[:, 5] - worse[:, 4]))][:40]:
            f.write('%d %d (%d,%d) %.3f %.3f lum %.2f %.2f\n' % (b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]))
print(open(sys.argv[4]).read()[:1500])
