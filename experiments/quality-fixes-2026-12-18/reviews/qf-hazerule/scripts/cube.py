"""Is a thing real? The planes themselves round a place, from refscan.py's cube (every plane, 360 x 360 picture px at half size, laid on the picture).

    python -B cube.py <cube npy> <cube middle x> <cube middle y> <out png> <x>,<y>[,<half width in picture px>] ...

For each place: the fine contrast of the raws' green in the window, plane by plane; the plane where it peaks; the peak over the median plane; and
the window (enlarged 6 times) in five planes, from two before the peak to two after, each on the window's own scale. A thing that is there has a peak a few planes wide and
keeps its place across them; noise has no peak, light of another depth has a broad one and no fine shape.
"""
import sys

import cv2
import numpy as np

q = np.load(sys.argv[1], mmap_mode='r')
mx, my, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
x0, y0 = max(mx // 2 - 90, 0), max(my // 2 - 90, 0)
rows = []
for at in sys.argv[5:]:
    x, y, *w = (int(v) for v in at.split(','))
    w = (w[0] if w else 40) // 2
    cx, cy = x // 2 - x0, y // 2 - y0
    s = np.s_[max(cy - w, 0):cy + w, max(cx - w, 0):cx + w]
    g = np.array(q[(slice(None), 1) + s], np.float32)
    d = np.stack([cv2.GaussianBlur(p, (0, 0), .8) - cv2.GaussianBlur(p, (0, 0), 1.8) for p in g])
    e = np.sqrt((d ** 2).mean((1, 2))) / np.maximum(g.mean((1, 2)), 1e-4)
    j = int(e.argmax())
    wide = int((e > .5 * (e.max() + np.median(e))).sum())
    corr = [float(np.corrcoef(d[j].ravel(), d[np.clip(j + k, 0, len(d) - 1)].ravel())[0, 1]) for k in (-2, -1, 1, 2)]
    print('%d,%d: planes %d, peak at %d, contrast %.3f, median plane %.3f, planes over half %d; fine detail of the peak against its neighbours -2 -1 +1 +2: %s; light there %.1f DN, least plane %.1f, most %.1f' % (
        x, y, len(q), j, e[j], np.median(e), wide, ' '.join('%.2f' % c for c in corr), 15872 * g[j].mean(), 15872 * g.mean((1, 2)).min(), 15872 * g.mean((1, 2)).max()))
    lo, hi = np.percentile(g[j], (1, 99.7))
    t = [cv2.resize((np.clip((g[np.clip(j + k, 0, len(g) - 1)] - lo) / max(hi - lo, 1e-6), 0, 1) ** .6 * 255).astype(np.uint8), (240, 240), interpolation=cv2.INTER_NEAREST) for k in (-2, -1, 0, 1, 2)]
    rows.append(np.concatenate([np.pad(v, 3, constant_values=90) for v in t], 1))
cv2.imwrite(out, np.concatenate(rows))
