"""What the floor's number should follow: where the floor gives gain back, by the captured contrast and by the captured light of the blocks.

    python -B contrast.py <meas folder> <tag>:<scan folder> ...        after meas.py; about 2 GB each

Firm blocks as in measure.py. Contrast is the captured detail (rms of the band 0.7 to 4 half-size px) over the captured light of the block, light in DN.
`kept` is the share of the rule's fall in E that the floor keeps, from the medians of the blocks where the default fails (E over 0.5)."""
import pathlib
import sys

import cv2
import numpy as np

O = pathlib.Path(sys.argv[1])
H, W, N = 3168, 4752, 16
G = lambda v, q: cv2.GaussianBlur(v, (0, 0), q)  # noqa: E731
band = lambda v: G(v, .7) - G(v, 4)  # noqa: E731
blk = lambda v: v.reshape(H // N, N, W // N, N).transpose(0, 2, 1, 3).reshape(H // N, W // N, -1)  # noqa: E731
green = lambda q: np.array(q if q.ndim == 2 else q[1], np.float32)  # noqa: E731
C, L = [0, .03, .04, .06, .08, .12, .16, .25, .5, 9], [0, 15, 30, 60, 120, 250, 500, 1e9]


def lines(name, v, edges, k, e):
    for lo, hi in zip(edges, edges[1:]):
        q = k & (v >= lo) & (v < hi)
        f = q & (e[0] > .5)
        if q.sum() < 5:
            continue
        m = [np.median(x[f]) for x in e] if f.sum() > 4 else None
        print('   %-9s %5.4g to %-5.4g firm %6d, default fails %5d%s' % (name, lo, hi, q.sum(), f.sum(), ' | E %.3f, %.3f, %.3f, kept %.0f %%' % (*m, 100 * (m[0] - m[2]) / (m[0] - m[1]) if m[0] != m[1] else 0) if m else ''))


for q in sys.argv[2:]:
    tag, S = q.split(':', 1)
    a, b = (np.load(O / ('whole-%s-%s.npz' % (tag, n))) for n in ('rule', 'floor'))
    r, s = (green(np.load(pathlib.Path(S) / n, mmap_mode='r')) for n in ('refc.npy', 'refc6.npy'))
    br = band(r)
    sR = np.sqrt((blk(br).astype(np.float64) ** 2).mean(-1))
    E = np.sqrt((blk(band(s) - br).astype(np.float64) ** 2).mean(-1)) / np.maximum(sR, 1e-9)
    dl = np.abs(blk(s).mean(-1) / np.maximum(blk(r).mean(-1), 1e-6) - 1)
    firm = a['tex'] & (E < .15) & (dl < .03)
    c, light, e = sR / np.maximum(a['mR'], 1e-9), a['mR'] * 15872, [a['e0'], a['e1'], b['e1']]
    k = firm & (e[0] > .5)
    print('%s: contrast of the firm blocks, 5/25/50/75/95 %%: %s; of those where the default fails: %s' % (tag, *(' '.join('%.3f' % v for v in np.percentile(c[m], [5, 25, 50, 75, 95])) if m.any() else '-' for m in (firm, k))))
    lines('contrast', c, C, firm, e)
    lines('light', light, L, firm, e)
