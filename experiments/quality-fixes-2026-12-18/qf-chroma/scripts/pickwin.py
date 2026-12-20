"""qf-chroma: pick 400 px windows on a capture not tuned on: the tiles with the most dark-side pixels where the
default lends most against the raw arm (both masters, classes on the raw arm), plus the hairiest lit tile.
    python pickwin.py <default master> <raw master> <render log>
"""
import sys
import numpy as np
import chromalib as L
d, r, log = sys.argv[1:4]
white, black = L.baseline(r)
c = L.cam_from_out(log)
H, W = L.shape(r)[:2]
rows = []
for y in range(0, H - 400, 400):
    for x in range(0, W - 400, 400):
        rr = L.read_crop(r, x, y, 400).astype(np.float64)
        cl = L.classes(rr, rr @ c.T, white, black)
        n = int(cl['dark'].sum())
        if n < 500:
            continue
        dd = L.read_crop(d, x, y, 400).astype(np.float64)
        lr, ld = L.oklab(rr), L.oklab(dd)
        m = cl['dark']
        ratio = np.hypot(ld[m][:, 1], ld[m][:, 2]).mean() / np.hypot(lr[m][:, 1], lr[m][:, 2]).mean()
        rows.append((n * (ratio - 1), x, y, n, ratio, int(cl['bright'].sum()), int(cl['lit'].sum())))
rows.sort(reverse=True)
for s, x, y, n, ratio, nb, nl in rows[:12]:
    print('tile (%d, %d): dark %d px lent x%.3f, bright %d px, lit %d px' % (x, y, n, ratio, nb, nl))
