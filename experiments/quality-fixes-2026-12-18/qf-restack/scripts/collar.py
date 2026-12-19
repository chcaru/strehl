"""qf-restack: where does the ground key's collar show worst? In a keyed HDR export (PQ codes, .npy), the key
cuts the dim glow beside the subject to black along a line. The cut's step is the light of the kept pixels
that touch keyed-black pixels (8-neighbours), counted only where that light is dim (under 2 nits: glow, not
the subject's own lit edge). Per 128 px block: the number of such pixels and their mean nits; the score is
mean nits x sqrt(count). Prints the top blocks.

    python -I collar.py <keyed.npy> [top]       python -I collar.py --control

Control: a disc with a 0.3 nit glow cut hard at radius 40 scores high at the cut; the same glow faded smoothly
to zero scores about zero. Fooled by: a dim real edge of the subject beside black (counted as collar), and
by a collar brighter than 2 nits (missed).
"""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv import pq_to_rel  # noqa: E402

Y2020 = np.array([0.2627, 0.6780, 0.0593], np.float32)
B = 128


def score_map(nits, zero):
    touch = ndi.binary_dilation(zero, structure=np.ones((3, 3))) & ~zero
    edge = touch & (nits < 2.0) & (nits > 0)
    H, W = nits.shape
    rows = []
    for y in range(0, H - B + 1, B):
        for x in range(0, W - B + 1, B):
            e = edge[y:y + B, x:x + B]
            n = int(e.sum())
            if n:
                m = float(nits[y:y + B, x:x + B][e].mean())
                rows.append((m * np.sqrt(n), m, n, x, y))
    rows.sort(reverse=True)
    return rows


if sys.argv[1] == '--control':
    yy, xx = np.mgrid[0:512, 0:512]
    r = np.hypot(xx - 256, yy - 256)
    glow = np.where(r < 20, 50.0, 0.3 * np.exp(-(r - 20) / 30))
    hard = np.where(r < 40, glow, 0.0)
    soft = glow * np.clip((60 - r) / 20, 0, 1)
    soft[r >= 60] = 0
    for name, n in (('hard cut at 40 px', hard), ('smooth fade to zero', soft)):
        rows = score_map(n, n == 0)
        print('control %s: best score %.3f' % (name, rows[0][0] if rows else 0.0))
    sys.exit()
a = np.load(sys.argv[1], mmap_mode='r')
top = int(sys.argv[2]) if len(sys.argv) > 2 else 8
rows = []
for y0 in range(0, a.shape[0], 1024):
    blk = np.asarray(a[y0:y0 + 1024])
    nits = (pq_to_rel(blk) @ Y2020) * 203
    zero = blk.max(-1) == 0
    for s, m, n, x, y in score_map(nits, zero):
        rows.append((s, m, n, x, y + y0))
rows.sort(reverse=True)
print('%s: blocks with a cut %d' % (pathlib.Path(sys.argv[1]).name, len(rows)))
for s, m, n, x, y in rows[:top]:
    print('  block (%d,%d) 128 px: %d cut pixels, mean %.3f nits, score %.2f' % (x, y, n, m, s))
